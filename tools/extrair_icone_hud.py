"""
Tira o icone do personagem (canto inferior esquerdo) de um print do jogo e
guarda em assets/hud/<personagem>.png (sobreposicao, Fase 3).

    python tools/extrair_icone_hud.py <print> <personagem>
    python tools/extrair_icone_hud.py print_ereb.png Ereb

O print pode ser a tela inteira (qualquer resolucao 16:9) ou so o icone
recortado (o circulo com o selo), em qualquer tamanho.

Assim o app ja reconhece esse personagem em todos os PCs, sem precisar
ensinar ("Estou jogando com ...").
"""

import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "src"))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import identificar_personagem as ip  # noqa: E402
from opcoes import PERSONAGENS  # noqa: E402


def main(argv):
    if len(argv) != 3:
        raise SystemExit(__doc__)
    caminho, nome = argv[1], argv[2].strip().capitalize()
    if nome not in PERSONAGENS:
        raise SystemExit(f"personagem desconhecido: {nome}")
    import leitor_status
    imagem = Image.open(caminho).convert("RGB")
    if leitor_status.eh_16_9(*imagem.size):
        caixa = ip.caixa_na_tela((0, 0, *imagem.size))
        recorte = np.asarray(leitor_status.para_1080(imagem.crop(caixa), (40, 40)))
    else:
        recorte = ip.recorte_de_um_icone(imagem)
        if recorte is None:
            raise SystemExit("nao achei o circulo do icone nesse print")
    outros = {n: i for n, i in ip.icones_guardados().items() if n != nome}
    parecido = ip.identificar(recorte, outros) if outros else None
    if parecido:
        raise SystemExit(f"esse icone e igual ao do {parecido}: o print e mesmo do {nome}?")
    destino = os.path.join(RAIZ, "assets", "hud", f"{nome.lower()}.png")
    Image.fromarray(recorte).save(destino)
    print(f"OK: {destino}")


if __name__ == "__main__":
    main(sys.argv)
