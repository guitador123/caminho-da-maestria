"""
Login com a escala do Windows em 100%, 125% e 150% (bug de 11/12).

    python teste_login_escala.py

Com o Windows em 125% os campos e o botao do Login saiam para baixo/direita
do que o canvas desenhou (o CustomTkinter multiplica posicao e tamanho pela
escala). Abre o Login em cada escala (um processo por escala) e confere que
a janela e os campos ficam nos mesmos pixels de 100%. Nao usa o Supabase.
"""

import _raiz  # noqa: F401  (coloca src/ no sys.path)
import json
import subprocess
import sys

MEDIR = r'''
import sys, time, json
sys.path.insert(0, {src!r})
import customtkinter as ctk
ctk.set_widget_scaling({e}); ctk.set_window_scaling({e})
from login import LoginApp
app = LoginApp({{}})
fim = time.time() + 1.2
while time.time() < fim: app.update(); time.sleep(0.02)
campos = {{n: [getattr(app, n).winfo_x(), getattr(app, n).winfo_y(),
              getattr(app, n).winfo_width(), getattr(app, n).winfo_height()]
          for n in ("ent_email", "ent_senha")}}
print(json.dumps({{"janela": [app.winfo_width(), app.winfo_height()], **campos}}))
app.destroy()
'''


def main(_argv):
    src = _raiz.os.path.join(_raiz.RAIZ, "src")
    medidas = {}
    for e in (1.0, 1.25, 1.5):
        saida = subprocess.run([sys.executable, "-c", MEDIR.format(src=src, e=e)],
                               capture_output=True, text=True, timeout=60)
        medidas[e] = json.loads(saida.stdout.strip().splitlines()[-1])
        print(f"{int(e * 100)}%: {medidas[e]}")
    falhas = []
    base = medidas[1.0]
    for e in (1.25, 1.5):
        for chave, valores in medidas[e].items():
            for a, b in zip(valores, base[chave]):
                if abs(a - b) > 3:
                    falhas.append(f"{int(e * 100)}% {chave}: {valores} (100%: {base[chave]})")
                    break
    if falhas:
        print("\nFALHOU:")
        for f in falhas:
            print("  -", f)
        return 1
    print("\nLOGIN EM TODAS AS ESCALAS OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
