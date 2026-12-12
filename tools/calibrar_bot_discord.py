"""
Recalibra o leitor de numeros do bot do Discord (item 26).

    python tools/calibrar_bot_discord.py            # regera o bloco MODELOS
    python tools/calibrar_bot_discord.py --conferir # so confere, nao grava

O bot le o print da janela Status comparando cada digito com "modelos"
tirados de prints de verdade. Os modelos saem dos prints de CALIBRACAO
abaixo (com os valores certos de cada linha) e vao para o bloco
MODELOS-INICIO/FIM de supabase/functions/bot-discord/index.ts.

Para melhorar a leitura: ponha um print novo em tests/dados/bot_discord/,
anote os valores dele em CALIBRACAO e rode de novo. Precisa do Node.
"""

import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile

from PIL import Image

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUNCAO = os.path.join(RAIZ, "supabase", "functions", "bot-discord", "index.ts")
DADOS = os.path.join(RAIZ, "tests", "dados", "bot_discord")

# o texto de cada linha, do Ataque Total para baixo (ate o Resistencia)
UNO = ["1909713", "45368", "120.52%", "1074.60%", "31658", "11.60%",
       "10.00%", "140", "36.45%"]
EREB = ["1300406", "36444", "120.91%", "938.09%", "22065", "41.10%",
        "10.00%", "3730", "42.84%"]
ZERO = ["1344318", "40593", "102.68%", "946.13%", "23038", "11.60%",
        "10.00%", "5407", "42.76%"]
CALIBRACAO = {
    "tela_cheia_zero.png": ZERO,          # print inteiro, JPG
    "status_zero.png": ZERO,              # recorte do painel, PNG
    # o mesmo print com o jogo em 1128x634 (a menor resolucao recomendada):
    # nela os digitos laranja ficam com ~9 px e precisam de modelos proprios
    "tela_cheia_zero.png@1128x634": ZERO,
    # (o Zero nao tem 6 nem 0 laranja: o Ereb completa)
    "tela_cheia_ereb_verde.jpg@1128x634": EREB,
}
# conferidos depois (nao entram nos modelos)
CONFERENCIA = {
    "tela_cheia_ereb_verde.jpg@1280x720": EREB,
    "status_ereb_verde.png": EREB,
    # o recorte do Uno como se o jogo estivesse em 1128x634 e 1366x768
    "status_uno.png@1128x634": UNO,
    "status_uno.png@1366x768": UNO,
    "status_uno.png": UNO,
}


def pixels(caminho, pasta):
    """Grava os pixels RGBA crus (largura, altura, dados) para o Node.
    "arquivo.png@1128x634": o print inteiro como o jogo ficaria nessa
    resolucao, ja com o painel Status de volta na escala de 1920x1080 (o
    mesmo caminho que a sobreposicao faz)."""
    arquivo, _, resolucao = caminho.partition("@")
    imagem = Image.open(arquivo).convert("RGB")
    if resolucao:
        sys.path.insert(0, os.path.join(RAIZ, "src"))
        import leitor_status
        w, h = (int(n) for n in resolucao.split("x"))
        if imagem.size == (1920, 1080):
            imagem = leitor_status.recorte_do_status(imagem.resize((w, h), Image.LANCZOS))
        else:
            # um recorte: reduz na proporcao e volta para a escala de 1080
            menor = (round(imagem.width * w / 1920), round(imagem.height * h / 1080))
            imagem = leitor_status.para_1080(imagem.resize(menor, Image.LANCZOS),
                                             imagem.size)
    imagem = imagem.convert("RGBA")
    nome = os.path.basename(caminho).replace("@", "_")
    destino = os.path.join(pasta, nome + ".rgba")
    with open(destino, "wb") as arquivo:
        arquivo.write(struct.pack("<II", *imagem.size) + imagem.tobytes())
    return destino


def rodar_node(codigo):
    node = shutil.which("node")
    if not node:
        raise SystemExit("precisa do Node (https://nodejs.org)")
    url = "file:///" + FUNCAO.replace("\\", "/")
    script = (f"import fs from 'node:fs';\nconst m = await import({json.dumps(url)});\n"
              "const ler = (n) => { const b = fs.readFileSync(n); "
              "return [b.subarray(8), b.readUInt32LE(0), b.readUInt32LE(4)]; };\n"
              f"const r = await (async () => {{ {codigo} }})();\n"
              "console.log(JSON.stringify(r));")
    saida = subprocess.run([node, "--input-type=module", "-e", script],
                           capture_output=True, text=True, encoding="utf-8")
    if saida.returncode != 0:
        raise SystemExit(saida.stderr)
    return json.loads(saida.stdout.strip().splitlines()[-1])


def main(argv):
    with tempfile.TemporaryDirectory() as pasta:
        arquivos = {nome: pixels(os.path.join(DADOS, nome), pasta)
                    for nome in {**CALIBRACAO, **CONFERENCIA}}
        pares = [[arquivos[n], textos] for n, textos in CALIBRACAO.items()]
        modelos = rodar_node(f"""
            const modelos = [];
            for (const [arquivo, textos] of {json.dumps(pares)}) {{
              const linhas = m.glifosDoPrint(...ler(arquivo));
              textos.forEach((texto, i) => {{
                let glifos = linhas[i].glifos.filter((g) => g.bh > 4);
                let cars = texto.replace(".", "").split("");
                if (texto.endsWith("%") && arquivo.includes("x634")) {{
                  // o "%" pequeno sai em pedacos: como o leitor, tira pela
                  // posicao e aprende so os digitos
                  const direita = Math.max(...glifos.map((g) => g.x1));
                  const altura = Math.max(...glifos.map((g) => g.bh));
                  glifos = glifos.filter((g) => g.x0 < direita - 1.05 * altura);
                  cars = cars.filter((c) => c !== "%");
                }}
                if (glifos.length !== cars.length) {{
                  throw new Error(`${{arquivo}} linha ${{i}}: ${{glifos.length}} glifos para "${{texto}}"`);
                }}
                glifos.forEach((g, k) => modelos.push({{
                  car: cars[k], aspecto: +g.aspecto.toFixed(3),
                  f: g.f.map((x) => +x.toFixed(2)) }}));
              }});
            }}
            return modelos;""")
        print(f"{len(modelos)} modelos: "
              f"{''.join(sorted({m['car'] for m in modelos}))}")

        texto = open(FUNCAO, encoding="utf-8").read()
        bloco = ("export const MODELOS = [\n"
                 + "".join("  " + json.dumps(m, separators=(",", ":")) + ",\n"
                           for m in modelos)
                 + "];\n")
        novo = re.sub(r"(// MODELOS-INICIO[^\n]*\n).*?(// MODELOS-FIM)",
                      lambda r: r.group(1) + bloco + r.group(2), texto,
                      flags=re.S)
        # os mesmos modelos para o leitor do app (sobreposicao, fase 2)
        arq_app = os.path.join(RAIZ, "src", "modelos_digitos.json")
        json_novo = json.dumps(modelos, separators=(",", ":"))
        json_atual = open(arq_app, encoding="utf-8").read() if os.path.exists(arq_app) else ""
        if "--conferir" in argv:
            print("iguais ao index.ts" if novo == texto else "DIFERENTES do index.ts")
            print("iguais ao app" if json_novo == json_atual else "DIFERENTES do app")
        else:
            if novo != texto:
                with open(FUNCAO, "w", encoding="utf-8", newline="\n") as arquivo:
                    arquivo.write(novo)
                print("index.ts atualizado")
            if json_novo != json_atual:
                with open(arq_app, "w", encoding="utf-8") as arquivo:
                    arquivo.write(json_novo)
                print("src/modelos_digitos.json atualizado")

        # a conferencia usa o leitor do bot (index.ts) com os modelos dele:
        # os 5 valores que o Salvar grava
        lidos = rodar_node(f"""
            const saida = {{}};
            for (const [nome, arquivo] of Object.entries({json.dumps(arquivos)})) {{
              saida[nome] = m.lerStatusDosPixels(...ler(arquivo));
            }}
            return saida;""")
        campos = [("ataque_total", 0), ("ataque", 1), ("critico", 2),
                  ("dano_critico", 3), ("ataque_especial", 4)]
        erros = 0
        for nome, esperado in {**CALIBRACAO, **CONFERENCIA}.items():
            lido = lidos[nome]
            certos = [lido.get(chave) == float(esperado[i].replace("%", ""))
                      for chave, i in campos]
            erros += certos.count(False)
            valores = " | ".join(str(lido.get(chave)) for chave, _i in campos)
            print(f"  {nome}: {'OK' if all(certos) else 'ERROS'}  {valores}")
        return 1 if erros else 0


def _numero(texto):
    achado = re.match(r"(\d+)(?:\.(\d\d))?", texto.replace("%", ""))
    return achado.group(0) if achado else None


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
