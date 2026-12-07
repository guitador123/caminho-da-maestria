"""Posicao das janelas extras (item 25).

Sem posicao, o Windows abre cada janela nova onde quer (em geral no
monitor principal), mesmo com o app em outro monitor. Aqui a janela e
centralizada sobre o app e mantida dentro da area util do monitor DELE.
"""

import sys
import tkinter as tk

from registro import falha


def _area_do_monitor(widget):
    """(esquerda, topo, direita, baixo) da area util (sem a barra de
    tarefas) do monitor onde o widget esta; None fora do Windows."""
    if sys.platform != "win32":
        return None
    import ctypes
    from ctypes import wintypes

    class MONITORINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                    ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]

    user32 = ctypes.windll.user32
    user32.MonitorFromWindow.restype = wintypes.HMONITOR
    user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
    user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR,
                                       ctypes.POINTER(MONITORINFO)]
    hwnd = int(widget.winfo_toplevel().wm_frame(), 16)
    monitor = user32.MonitorFromWindow(hwnd, 2)      # o mais proximo
    info = MONITORINFO()
    info.cbSize = ctypes.sizeof(MONITORINFO)
    if not monitor or not user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
        return None
    r = info.rcWork
    return r.left, r.top, r.right, r.bottom


def posicao_centralizada(app, largura, altura, area):
    """(x, y) para uma janela largura x altura no meio do app, sem sair
    da area (esquerda, topo, direita, baixo) do monitor do app."""
    ax, ay, aw, ah = app
    x = ax + (aw - largura) // 2
    y = ay + (ah - altura) // 2
    if area:
        esq, topo, dir_, baixo = area
        x = max(esq, min(x, dir_ - largura))
        y = max(topo, min(y, baixo - altura))
    return int(x), int(y)


def _tamanho(janela):
    """Tamanho em pixels de tela: o maior entre o pedido em geometry()
    (escalado pelo CustomTkinter) e o que o conteudo pede."""
    escala = getattr(janela, "_get_window_scaling", lambda: 1.0)()
    largura = round(getattr(janela, "_current_width", 0) * escala)
    altura = round(getattr(janela, "_current_height", 0) * escala)
    return (max(largura, janela.winfo_reqwidth()),
            max(altura, janela.winfo_reqheight()))


def centralizar_no_app(janela, app):
    """Abre a janela no meio do app, no mesmo monitor dele."""
    try:
        app.update_idletasks()
        caixa = (app.winfo_rootx(), app.winfo_rooty(),
                 app.winfo_width(), app.winfo_height())
        largura, altura = _tamanho(janela)
        try:
            area = _area_do_monitor(app)
        except Exception:
            falha("area do monitor do app")
            area = None
        x, y = posicao_centralizada(caixa, largura, altura, area)
        janela.geometry(f"+{x}+{y}")
    except tk.TclError:
        pass                          # janela ja fechada
    except Exception:
        falha("centralizar janela no app")
