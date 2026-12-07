# Bot do Discord: passo a passo

A pessoa manda o print da tela de **Status** do jogo para o bot (`/status uno` + o print). O bot lê os números, mostra o que leu (só para ela) com **Salvar / Corrigir / Cancelar** e só grava no personagem ao apertar **Salvar**.

Como funciona: o bot **não precisa de um PC ligado**. A cada comando, o Discord chama a Edge Function `bot-discord` do Supabase. Ela confere a assinatura do Discord, lê os números do print **ali mesmo, sem nenhum serviço pago** e grava no banco só na conta **vinculada** àquele usuário do Discord.

Arquivos:
- `sql/discord_bot.sql`: a parte do banco (vínculos, códigos e leituras)
- `supabase/functions/bot-discord/index.ts`: a Edge Function
- `scripts/registrar_comandos_discord.py`: registra `/vincular` e `/status` no Discord

> Segredos (token do bot): **nunca** mande no chat nem em print, e nunca coloque no app ou no repositório. Eles ficam só nos segredos do Supabase. O token do bot é usado uma vez, no passo 6, e não fica gravado.

---

## Parte 1: o aplicativo do bot (Discord Developer Portal)

1. Abra https://discord.com/developers/applications → **New Application** → nome **Caminho da Maestria** → crie.
2. Na página **General Information**, copie e guarde no Bloco de Notas:
   - **Application ID**
   - **Public Key**
3. (Opcional) Troque o ícone pelo do app.
4. Aba **Bot** → **Reset Token** → copie o token e guarde por enquanto (é usado na Parte 5).
5. Aba **Installation**:
   - Em **Installation Contexts**, deixe **Guild Install** marcado.
   - Em **Default Install Settings → Guild Install**, o escopo **applications.commands** basta (não precisa do escopo `bot`).
   - Copie o **Install Link**, abra no navegador e adicione ao servidor da guilda.

## Parte 2: custo

**Nenhum.** O Discord não cobra, a Edge Function fica no plano gratuito do Supabase (milhares de comandos por mês) e a leitura do print é feita pela própria função, comparando cada dígito com modelos tirados de prints de verdade. Não há chave de API nem cartão.

## Parte 3: o banco (SQL)

1. Supabase → **SQL Editor** → cole o arquivo inteiro `sql/discord_bot.sql` → **Run**.
2. A conferência no fim deve mostrar `rls = true` nas tabelas `discord_*` e `anon_pode = false / logado_pode = true`.

## Parte 4: os segredos e a Edge Function

1. Supabase → **Edge Functions → Secrets** → adicione:
   - `DISCORD_PUBLIC_KEY` = a **Public Key** da Parte 1
2. **Edge Functions → Deploy a new function → Via Editor**.
3. Nome: **`bot-discord`** (exatamente assim).
4. Apague o código de exemplo, cole **todo** o conteúdo de `supabase/functions/bot-discord/index.ts` → **Deploy**.
5. Nos detalhes da função, **desligue** **Verify JWT** / **Enforce JWT verification** e salve. Quem protege a função é a assinatura do Discord: sem ela, responde 401 e não faz nada.

## Parte 5: ligar o Discord na função

1. Developer Portal → **General Information** → **Interactions Endpoint URL**:
   `https://<seu-projeto>.supabase.co/functions/v1/bot-discord`
   (o endereço do projeto é o mesmo de Supabase → Project Settings → API → Project URL)
2. **Save Changes**. O Discord testa a função na hora: se salvar sem erro, está ligado.

## Parte 6: registrar os comandos

No PowerShell, na pasta do projeto:

```powershell
python scripts/registrar_comandos_discord.py
```

Ele pede o **Application ID** e o **token do bot** (o token não aparece enquanto digita). No fim mostra `OK: comandos registrados: /vincular, /status`. Os comandos podem levar alguns minutos para aparecer.

Depois disso, o token do bot não é mais necessário: pode apagar do Bloco de Notas.

## Parte 7: testar

1. No app: **Minha conta → Discord → Vincular Discord**. Aparece `/vincular 123 456`.
2. No Discord: `/vincular` e o código (vale 10 minutos).
3. No Discord: `/status uno` e anexe o print da tela Status. Confira o que o bot leu e aperte **Salvar**.
4. Com o app aberto, em até uns 10 segundos o card do Uno mostra os valores novos, sozinho.

---

## Atualizar (quem já configurou antes da 1.8.6)

1. Rode de novo o `sql/discord_bot.sql` inteiro no SQL Editor (pode rodar quantas vezes quiser).
2. Publique de novo a função: cole o `index.ts` novo no editor da `bot-discord` → **Deploy**.

## Se algo der errado

| O que acontece | O que fazer |
|---|---|
| O Portal não salva o Interactions Endpoint URL | confira o nome `bot-discord`, o **Verify JWT** desligado e o segredo `DISCORD_PUBLIC_KEY` (Parte 4) |
| "O aplicativo não respondeu" | veja os logs da função (Edge Functions → bot-discord → Logs) |
| "Não consegui ler o print agora" | veja os logs da função; mande o print de novo |
| Algum número lido errado | use **Corrigir**. Se acontecer sempre, mande o print para recalibrar (veja abaixo) |
| "Seu Discord ainda não está vinculado" | faça a Parte 7, itens 1 e 2 |
| "Não achei o personagem na sua conta" | o personagem precisa existir na conta: salve-o pelo app uma vez |
| `/status` não aparece | espere alguns minutos depois da Parte 6, ou rode o script de novo |

## O print

O bot entende 2 formatos, **sem diminuir nem esticar a imagem**:
- a **tela inteira** do jogo em **1920x1080** (PNG ou JPG), com a janela Status aberta onde ela abre normalmente;
- o **recorte só do painel Status**, do título "Status" até a linha "Resistência a Contaminação".

Outro tamanho de tela (ex.: 1280x720) ou imagem redimensionada não é lida: o bot pede o print de novo.

### Recalibrar a leitura

Os modelos dos dígitos saem dos prints em `tests/dados/bot_discord/`. Se o jogo mudar a fonte ou um número for lido errado com frequência: ponha o print nessa pasta, anote os valores dele em `CALIBRACAO` dentro de `tools/calibrar_bot_discord.py`, rode `python tools/calibrar_bot_discord.py` e publique de novo a função (Parte 4).

## Limites conhecidos

- O **Dano nas Costas** costuma sair cortado no print: quando não aparece inteiro, o bot mantém o valor do app e avisa.
- A janela **Corrigir** tem 5 campos (limite do Discord): Ataque Total, Ataque, Ataque Especial, Crítico e Dano Crítico.
- Com o app aberto, ele confere a cada 10 segundos se o bot salvou algo e atualiza só o card daquele personagem (edições ainda não salvas de outros personagens continuam). Precisa do `sql/discord_bot.sql` atualizado (colunas `ultima_gravacao` e `ultimo_personagem`).
- O `/status` tem 1 subcomando por personagem (`/status uno`). O Discord aceita até 25: um 26º personagem precisa de outro comando.
