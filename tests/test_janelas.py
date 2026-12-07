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
