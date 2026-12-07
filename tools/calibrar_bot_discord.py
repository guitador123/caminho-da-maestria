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
ZERO = ["1344318", "40593", "102.68%", "946.13%", "23038", "11.60%",
        "10.00%", "5407", "42.76%"]
CALIBRACAO = {
    "tela_cheia_zero.png": ZERO,          # print inteiro, JPG
    "status_zero.png": ZERO,              # recorte do painel, PNG
}
# conferidos depois (nao entram nos modelos)
CONFERENCIA = {
    "status_uno.png": ["1909713", "45368", "120.52%", "1074.60%", "31658",
                       "11.60%", "10.00%", "140", "36.45%"],
}


def pixels(caminho, pasta):
    """Grava os pixels RGBA crus (largura, altura, dados) para o Node."""
    imagem = Image.open(caminho).convert("RGBA")
    destino = os.path.join(pasta, os.path.basename(caminho) + ".rgba")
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
                const glifos = linhas[i].glifos.filter((g) => g.bh > 4);
                const cars = texto.replace(".", "").split("");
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
        if "--conferir" in argv:
            print("iguais ao index.ts" if novo == texto else "DIFERENTES do index.ts")
        elif novo != texto:
            with open(FUNCAO, "w", encoding="utf-8", newline="\n") as arquivo:
                arquivo.write(novo)
            print("index.ts atualizado")

        # (a conferencia usa os modelos que estao no index.ts)
        todos = {**CALIBRACAO, **CONFERENCIA}
        lidos = rodar_node(f"""
            const saida = {{}};
            for (const [nome, arquivo] of Object.entries({json.dumps(arquivos)})) {{
              const linhas = m.glifosDoPrint(...ler(arquivo));
              saida[nome] = linhas.slice(0, 9).map((l) =>
                l.glifos.map((g) => m.classificar(g)).join(""));
            }}
            return saida;""")
        erros = 0
        for nome, esperado in todos.items():
            certos = [_numero(a) == _numero(b) for a, b in zip(lidos[nome], esperado)]
            erros += certos.count(False)
            print(f"  {nome}: {'OK' if all(certos) else 'ERROS'}  "
                  f"{' | '.join(lidos[nome])}")
        return 1 if erros else 0


def _numero(texto):
    achado = re.match(r"(\d+)(?:\.(\d\d))?", texto.replace("%", ""))
    return achado.group(0) if achado else None


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
