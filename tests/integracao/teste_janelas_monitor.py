"""
Janelas extras abrem no monitor do app (item 25).

    python teste_janelas_monitor.py [email] [senha]

Bug: sem posicao, o Windows abria cada janela nova no monitor principal,
mesmo com o app em outro. Coloca o app no ULTIMO monitor (com 1 monitor so,
na metade da direita dele), abre cada janela extra de verdade e confere
que ela ficou inteira na area util desse monitor e perto do meio do app.
So le: as janelas sao fechadas sem salvar.
"""

import _raiz  # noqa: F401  (coloca src/ no sys.path)
import sys
import time

import auth
from app_grandchase import GrandChaseApp
from credenciais_teste import conta_teste
from janelas import _area_do_monitor


def _monitores():
    import ctypes
    from ctypes import wintypes
    achados = []
    tipo = ctypes.WINFUNCTYPE(ctypes.c_int, wintypes.HMONITOR, wintypes.HDC,
                              ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)

    def anotar(_h, _dc, r, _l):
        achados.append((r.contents.left, r.contents.top,
                        r.contents.right, r.contents.bottom))
        return 1
    ctypes.windll.user32.EnumDisplayMonitors(0, 0, tipo(anotar), 0)
    return achados


def _esperar(app, segundos):
    fim = time.time() + segundos
    while time.time() < fim:
        app.update()
        time.sleep(0.02)


def main(argv):
    email, senha = conta_teste(argv)
    sb, resp = auth.login(email, senha)
    user = getattr(resp, "user", None)
    if user is None:
        print("FALHA NO LOGIN")
        return 1

    monitores = _monitores()
    esq, topo, dir_, baixo = monitores[-1]
    if len(monitores) == 1:
        esq = (esq + dir_) // 2            # 1 monitor: metade da direita
    print(f"monitores: {monitores} | app em x={esq}..{dir_}")

    app = GrandChaseApp(user=user, supabase=sb)
    _esperar(app, 1.5)
    app.state("normal")
    app.geometry(f"1152x820+{esq + 60}+{topo + 60}")
    _esperar(app, 1.0)
    area = _area_do_monitor(app)
    print(f"app: {app.winfo_rootx()},{app.winfo_rooty()} | area util: {area}")
    nome = app.cards_personagem[0].dados["nome"]

    abrir = [
        ("Personagem", lambda: app._abrir_personagem({"nome": nome})),
        ("Cartas", lambda: app._abrir_cartas(nome, "arma")),
        ("Propriedades", lambda: app._abrir_propriedades(nome, "arma")),
        ("Pet", lambda: app._abrir_pet(nome)),
        ("Perfil", app._abrir_perfil),
        ("Level Chaser", app._abrir_nivel),
        ("Coleção", app._abrir_colecao),
        ("Missão rápida", app._abrir_painel_missao),
        ("Andares", lambda: app._perguntar_andares(nome, "void123",
                                                    lambda _a: None)),
    ]
    falhas = []
    try:
        for rotulo, acao in abrir:
            antes = set(app.winfo_children())
            acao()
            _esperar(app, 1.2)
            novas = [w for w in app.winfo_children()
                     if w not in antes and w.winfo_toplevel() is w
                     and w.winfo_exists()]
            if not novas:
                falhas.append(f"{rotulo}: nenhuma janela abriu")
                continue
            for janela in novas:
                x, y = janela.winfo_rootx(), janela.winfo_rooty()
                w, h = janela.winfo_width(), janela.winfo_height()
                cx = x + w / 2
                meio_app = app.winfo_rootx() + app.winfo_width() / 2
                dentro = (area[0] <= x and x + w <= area[2]
                          and area[1] <= y and y + h <= area[3] + 40)
                print(f"   {rotulo}: {w}x{h} em {x},{y} "
                      f"{'OK' if dentro else 'FORA DO MONITOR'}")
                if not dentro:
                    falhas.append(f"{rotulo} abriu em {x},{y} ({w}x{h}), "
                                  f"fora de {area}")
                elif abs(cx - meio_app) > 40:
                    falhas.append(f"{rotulo} nao ficou no meio do app "
                                  f"({cx} x {meio_app})")
                try:
                    janela.grab_release()
                except Exception:
                    pass
                janela.destroy()
            for atributo in ("_janela_cartas", "_janela_propriedades",
                             "_janela_pet", "_janela_perfil",
                             "_painel_missao"):
                setattr(app, atributo, None)
            _esperar(app, 0.3)
    finally:
        app.destroy()

    if falhas:
        print("\nFALHOU:")
        for f in falhas:
            print("  -", f)
        return 1
    print("\nJANELAS NO MONITOR DO APP OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
