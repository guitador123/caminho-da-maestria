// =============================================================================
// Caminho da Maestria - ler-lista-ia (Edge Function, item 36)
//
// Le a lista da arvore a partir de um PNG (base64) usando o Gemini como
// reserva quando o OCR local nao le nada. Devolve as linhas de texto, de cima
// para baixo, com a cor do losango de cada linha de apoio.
//
// POST com Authorization: Bearer <jwt do usuario> e corpo {"imagem": "<png base64>"}.
// Respostas de erro: 401 {"erro":"login"}, 400 {"erro":"imagem"},
// 429 {"erro":"limite"}, 503 {"erro":"indisponivel"}, 502 {"erro":"ia"}.
//
// Segredos (Supabase > Edge Functions > Secrets):
//   GEMINI_API_KEY   chave do Google AI Studio
//   GEMINI_MODELO    opcional (padrao: gemini-3.6-flash)
// SUPABASE_URL e SUPABASE_SERVICE_ROLE_KEY o Supabase ja fornece sozinho.
//
// Nunca loga a imagem nem a chave.
// =============================================================================

import { createClient } from "https://esm.sh/@supabase/supabase-js@2";

const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};

const LIMITE_DIARIO = 30;
const TAMANHO_MAXIMO = 2_000_000; // caracteres em base64 (~1,5 MB de PNG)

const PROMPT = `Voce esta olhando um print da lista da arvore de um jogo.
Transcreva EXATAMENTE, de cima para baixo, cada linha de texto da lista, incluindo os cabecalhos "[Nucleo Principal]" e "[Nucleo de Apoio]". Nao corrija erros de escrita, nao complete palavras e nao invente nenhuma linha que nao esteja na imagem.
Para cada linha de apoio (linhas que nao sao cabecalho), diga a cor do losango pequeno que aparece antes do texto:
- comum: losango branco ou cinza
- raro: losango azul
- epico: losango dourado
- lendario: losango roxo
- ancestral: losango vermelho
Se a linha for um cabecalho ou se nao houver losango visivel, use null.
Responda SOMENTE com JSON valido no formato exato:
{"linhas":[{"texto":"...","cor":null}]}
O campo "cor" deve ser um destes valores: "comum", "raro", "epico", "lendario", "ancestral" ou null.`;

function json(corpo: unknown, status: number): Response {
  return new Response(JSON.stringify(corpo), {
    status,
    headers: { ...CORS, "Content-Type": "application/json" },
  });
}

if (typeof Deno !== "undefined") {
  Deno.serve(async (req) => {
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: CORS });
    if (req.method !== "POST") return json({ erro: "metodo" }, 405);

    const auth = req.headers.get("Authorization") ?? "";
    const jwt = auth.toLowerCase().startsWith("bearer ") ? auth.slice(7).trim() : "";
    if (!jwt) return json({ erro: "login" }, 401);

    const supabase = createClient(
      Deno.env.get("SUPABASE_URL")!,
      Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!,
      { auth: { persistSession: false, autoRefreshToken: false } },
    );

    const { data: usuario, error: erroAuth } = await supabase.auth.getUser(jwt);
    if (erroAuth || !usuario?.user) return json({ erro: "login" }, 401);
    const user = usuario.user;

    const chave = Deno.env.get("GEMINI_API_KEY");
    if (!chave) return json({ erro: "indisponivel" }, 503);

    let corpo: { imagem?: unknown } = {};
    try {
      corpo = await req.json();
    } catch {
      return json({ erro: "imagem" }, 400);
    }
    const imagem = corpo?.imagem;
    if (typeof imagem !== "string" || imagem.length === 0 || imagem.length > TAMANHO_MAXIMO) {
      return json({ erro: "imagem" }, 400);
    }

    const { data: dentro, error: erroLimite } = await supabase.rpc("contar_leitura_ia", {
      p_user: user.id,
      p_limite: LIMITE_DIARIO,
    });
    if (erroLimite) {
      console.error("falha ao contar leitura");
      return json({ erro: "ia" }, 502);
    }
    if (!dentro) return json({ erro: "limite" }, 429);

    const modelo = Deno.env.get("GEMINI_MODELO") || "gemini-3.6-flash";
    const url = `https://generativelanguage.googleapis.com/v1beta/models/${modelo}:generateContent`;

    let resposta: Response;
    try {
      resposta = await fetch(url, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "x-goog-api-key": chave,
        },
        body: JSON.stringify({
          contents: [{
            parts: [
              { inline_data: { mime_type: "image/png", data: imagem } },
              { text: PROMPT },
            ],
          }],
          generationConfig: { responseMimeType: "application/json", temperature: 0 },
        }),
      });
    } catch {
      return json({ erro: "ia" }, 502);
    }
    if (!resposta.ok) {
      console.error("gemini status", resposta.status);
      return json({ erro: "ia" }, 502);
    }

    try {
      const dados = await resposta.json();
      const texto = dados?.candidates?.[0]?.content?.parts?.[0]?.text;
      if (typeof texto !== "string") return json({ erro: "ia" }, 502);
      const lido = JSON.parse(texto);
      if (!lido || !Array.isArray(lido.linhas)) return json({ erro: "ia" }, 502);
      return json({ linhas: lido.linhas }, 200);
    } catch {
      return json({ erro: "ia" }, 502);
    }
  });
}
