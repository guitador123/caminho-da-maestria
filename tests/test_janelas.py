"""Janelas extras no monitor do app (item 25)."""

import pytest

from janelas import posicao_centralizada

MONITOR_2 = (1920, 0, 3840, 1040)          # 2o monitor, a direita


@pytest.mark.parametrize("app, tamanho, area, posicao", [
    # app no meio do 2o monitor: a janela fica no meio do app
    ((2304, 110, 1152, 820), (460, 450), MONITOR_2, (2650, 295)),
    # janela mais alta que o app (perfil 620x900): nao passa do topo
    ((2304, 0, 1152, 820), (620, 900), MONITOR_2, (2570, 0)),
    # e nem do pe (barra de tarefas)
    ((2304, 300, 1152, 820), (620, 900), MONITOR_2, (2570, 140)),
    # app colado na borda esquerda do 2o monitor: nao vaza para o 1o
    ((1900, 100, 300, 600), (460, 450), MONITOR_2, (1920, 175)),
    # monitor a esquerda do principal (coordenadas negativas)
    ((-1500, 200, 1152, 820), (420, 330), (-1920, 0, 0, 1040),
     (-1134, 445)),
    # sem saber o monitor: so centraliza
    ((100, 100, 800, 600), (400, 300), None, (300, 250)),
])
def test_centraliza_no_app_dentro_do_monitor_dele(app, tamanho, area, posicao):
    assert posicao_centralizada(app, *tamanho, area) == posicao


def test_janela_abre_no_meio_do_app(raiz):
    import customtkinter as ctk
    from janelas import centralizar_no_app
    import tkinter as tk
    app = tk.Toplevel(raiz)              # a raiz e de toda a suite: nao mexe
    app.geometry("800x600+200+150")
    app.update()
    janela = ctk.CTkToplevel(app)
    try:
        janela.geometry("400x300")
        centralizar_no_app(janela, app)
        import time
        fim = time.time() + 1           # o CTk aplica o tamanho depois
        while time.time() < fim:
            app.update()
            time.sleep(0.01)
        cx = janela.winfo_rootx() + janela.winfo_width() / 2
        cy = janela.winfo_rooty() + janela.winfo_height() / 2
        ax = app.winfo_rootx() + app.winfo_width() / 2
        ay = app.winfo_rooty() + app.winfo_height() / 2
        assert janela.winfo_width() == 400
        assert abs(cx - ax) < 20 and abs(cy - ay) < 40
    finally:
        janela.destroy()
        app.destroy()


# ------------------------------- escala do Windows (125%, 150%), 11/12 ----
class _WidgetEscalado:
    """Um widget do CustomTkinter com a escala do Windows em `escala`."""

    def __init__(self, escala):
        self.escala, self.config, self.lugar = escala, None, None

    def _get_widget_scaling(self):
        return self.escala

    def configure(self, **k):
        self.config = k

    def place(self, **k):
        self.lugar = k


@pytest.mark.parametrize("escala", [1.0, 1.25, 1.5, 1.75])
def test_widget_fica_onde_o_canvas_desenhou(escala):
    """Bug (11/12): com o Windows em 125% os campos do Login saiam para
    baixo/direita. O CustomTkinter multiplica pela escala: entra dividido."""
    from janelas import posicionar_widget
    w = _WidgetEscalado(escala)
    posicionar_widget(w, 80, 364, 400, 38)
    # o que o CustomTkinter vai desenhar = o pedido x escala
    assert round(w.lugar["x"] * escala) == pytest.approx(80, abs=1)
    assert round(w.lugar["y"] * escala) == pytest.approx(364, abs=1)
    assert round(w.config["width"] * escala) == pytest.approx(400, abs=1)
    assert round(w.config["height"] * escala) == pytest.approx(38, abs=1)


def test_janela_alta_cabe_no_monitor_com_escala(monkeypatch):
    """Minha conta (620x900) em 125% vira 1125 px e passava de um monitor
    de 1080: agora encolhe para a area util (ela tem rolagem)."""
    import janelas

    class App:
        def update_idletasks(self): pass
        def winfo_rootx(self): return 0
        def winfo_rooty(self): return 0
        def winfo_width(self): return 1440
        def winfo_height(self): return 1025

    class Janela:
        _current_width, _current_height = 620, 900
        def __init__(self): self.pedidos = []
        def _get_window_scaling(self): return 1.25
        def winfo_reqwidth(self): return 100
        def winfo_reqheight(self): return 100
        def geometry(self, texto): self.pedidos.append(texto)

    monkeypatch.setattr(janelas, "_area_do_monitor", lambda app: (0, 0, 1920, 1032))
    j = Janela()
    janelas.centralizar_no_app(j, App())
    assert j.pedidos[0] == f"620x{round((1032 - 8) / 1.25)}"     # 819 logicos
    assert j.pedidos[-1].startswith("+") and ",+0" not in j.pedidos[-1]
    # num monitor alto (1440) nao mexe no tamanho
    monkeypatch.setattr(janelas, "_area_do_monitor", lambda app: (0, 0, 2560, 1400))
    j2 = Janela()
    janelas.centralizar_no_app(j2, App())
    assert len(j2.pedidos) == 1 and j2.pedidos[0].startswith("+")
