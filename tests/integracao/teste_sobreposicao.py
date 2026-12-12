"""
Sobreposicao no jogo (Fase 1): o painel de verdade, com os dados da conta.

    python teste_sobreposicao.py [email] [senha]

Nao precisa do jogo aberto: finge que a janela do "jogo" e a do proprio
app (o painel aparece por cima dele) e confere:
  1. o painel aparece com o jogo "na frente" e some quando o app vai
     para a frente
  2. fica no canto direito da janela do jogo
  3. clicar numa dungeon (clique de verdade no painel) chama a marcacao
     (simulada: nada e gravado no banco)
  4. tira um print do painel (para conferir o visual)
As preferencias vao para uma pasta temporaria (a do PC nao muda).
"""

import _raiz  # noqa: F401  (coloca src/ no sys.path)
import os
import sys
import tempfile
import time

import auth
from app_grandchase import GrandChaseApp
from credenciais_teste import conta_teste


def _esperar(app, segundos):
    fim = time.time() + segundos
    while time.time() < fim:
        app.update()
        time.sleep(0.02)


def main(argv):
    email, senha = conta_teste(argv)
    os.environ["LOCALAPPDATA"] = tempfile.mkdtemp()
    sb, resp = auth.login(email, senha)
    user = getattr(resp, "user", None)
    if user is None:
        print("FALHA NO LOGIN")
        return 1
    import sobreposicao as so

    app = GrandChaseApp(user=user, supabase=sb)
    _esperar(app, 1.5)
    marcadas = []
    app.alternar_semanal = lambda nome, chave: marcadas.append((nome, chave)) or True
    frente = {"hwnd": 1}
    so.achar_jogo = lambda: 1
    so.area_do_jogo = lambda h: ((app.winfo_rootx(), app.winfo_rooty(),
                                  app.winfo_width(), app.winfo_height())
                                 if h == 1 else None)
    so.em_primeiro_plano = lambda: frente["hwnd"]
    so.pid_da_janela = lambda h: 0
    falhas = []
    painel = so.ligar(app)
    try:
        _esperar(app, 1.5)
        print("1) com o jogo na frente")
        if not painel.winfo_viewable():
            falhas.append("o painel nao apareceu")
        else:
            print(f"   OK: {painel.nome} | {painel.winfo_width()}x{painel.winfo_height()}")
        direita_jogo = app.winfo_rootx() + app.winfo_width()
        direita_painel = painel.winfo_rootx() + painel.winfo_width()
        print("2) no canto direito do jogo")
        if not (0 <= direita_jogo - direita_painel <= 40):
            falhas.append(f"fora do canto: painel {direita_painel}, jogo {direita_jogo}")
        else:
            print(f"   OK: {direita_jogo - direita_painel} px da borda")

        print("3) clique de verdade na dungeon 'Caminho Abissal'")
        c = painel.canvas
        x1, y1, x2, y2 = c.bbox("dg_caminhoabissal")
        c.event_generate("<Button-1>", x=(x1 + x2) // 2, y=(y1 + y2) // 2)
        _esperar(app, 0.5)
        if marcadas != [(painel.nome, "caminhoabissal")]:
            falhas.append(f"marcou {marcadas}")
        else:
            print(f"   OK: {marcadas[0]}")

        print("4) fases 2 e 3: o icone do Zero no canto e a janela Status (recorte do Ereb)")
        from PIL import Image, ImageGrab
        grab_de_verdade = ImageGrab.grab
        recorte = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                          "..", "dados", "bot_discord",
                                          "status_ereb_verde.png")).convert("RGB")
        icone_zero = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                             "..", "..", "assets", "hud",
                                             "zero.png")).convert("RGB")
        # o "print": o recorte do Status ou o icone do canto, pelo tamanho
        ImageGrab.grab = lambda bbox=None, all_screens=False: (
            icone_zero if bbox == (0, 0, 40, 40) else recorte)
        so.caixa_do_status = lambda area: (0, 0, 405, 310)
        import identificar_personagem as ip
        ip.caixa_na_tela = lambda area: (0, 0, 40, 40)
        salvos = []
        so.aplicar_no_app = lambda a, nome, leitura: salvos.append(nome) or True
        # (trocar de personagem descarta a leitura anterior: mais 2 leituras)
        _esperar(app, 7.0)
        if painel.nome != "Zero" or painel._detectado != "Zero":
            falhas.append(f"fase 3: nao trocou para o Zero ({painel.nome})")
        else:
            print("   OK fase 3: reconheceu o Zero pelo icone e trocou sozinho")
        if not painel._leitura:
            falhas.append("o bloco Status na tela nao apareceu")
        else:
            print(f"   OK: leu Ataque Total {painel._leitura['ataque_total']}")
        saida = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "..", "..", "_capturas", "sobreposicao_painel.png")
        try:
            x, y = painel.winfo_rootx(), painel.winfo_rooty()
            grab_de_verdade((x, y, x + painel.winfo_width(), y + painel.winfo_height()),
                            all_screens=True).save(saida)
            print(f"   print: {os.path.normpath(saida)}")
        except Exception as erro:
            print(f"   sem print: {erro}")
        c = painel.canvas
        x1, y1, x2, y2 = c.bbox("salvar_status")
        c.event_generate("<Button-1>", x=(x1 + x2) // 2, y=(y1 + y2) // 2)
        _esperar(app, 0.5)
        if salvos != [painel.nome]:
            falhas.append(f"o Salvar nao gravou: {salvos}")
        else:
            print(f"   OK: Salvar -> {salvos[0]} (simulado)")

        print("5) o app na frente: o painel some")
        frente["hwnd"] = 2
        so.pid_da_janela = lambda h: os.getpid()
        painel._hwnd_do_app = lambda: 2
        _esperar(app, 1.0)
        if painel.winfo_viewable():
            falhas.append("o painel continuou com o app na frente")
        else:
            print("   OK")
    finally:
        so.desligar(app)
        app.destroy()

    if falhas:
        print("\nFALHOU:")
        for f in falhas:
            print("  -", f)
        return 1
    print("\nSOBREPOSICAO OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
