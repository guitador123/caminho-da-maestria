# -*- coding: utf-8 -*-
"""
Sobreposicao no jogo (Fase 1, painel A, 11/12).

Um painel pequeno e transparente por cima do Grand Chase com o personagem,
o Ataque Total, as 7 dungeons semanais (clique marca/desmarca) e o status.

Como funciona (e o que NAO faz):
- e uma janela do proprio app, sem borda e sempre por cima. Ela so le a
  POSICAO da janela do jogo (titulo "GrandChase ..."): nao tira print, nao
  le a memoria e nao mexe no processo do jogo
- clicar no painel nao tira o foco do jogo (WS_EX_NOACTIVATE)
- aparece so com o jogo na frente; com o app ou outra janela na frente,
  some sozinha. Ligar/desligar fica em Minha conta (preferencia deste PC)
- desligada, nada roda

Fase 2 (11/12): com a janela Status do jogo aberta, o painel le os numeros
(o mesmo leitor do bot do Discord, src/leitor_status.py) e oferece salvar
no personagem escolhido no painel. Para isso ele tira um print SO da area do
painel Status (como um programa de captura de tela), a cada ~1,6 s e so com
o jogo na frente, em qualquer resolucao 16:9 (a area e escalada na
proporcao e ampliada/reduzida para a escala de 1920x1080). A leitura completa so roda quando a linha
laranja do Ataque Total aparece e a imagem mudou. Pode ser desligada em
Minha conta ("Ler o status na tela").

Level Chaser e colecao (12/12): o "(460)" ao lado do icone e o nivel de
colecao (o selo da janela Colecao ou o "Nivel de Colecao Total") sao lidos
junto com o icone; o painel mostra os do app e, quando o do jogo e
diferente, oferece Salvar / Ignorar.

Void com andar (12/12): nas linhas do Void 4 e do Void (1, 2 e 3), uma
etiqueta mostra o andar ("3F +10", comeca sempre em 3F). Botao direito troca
o andar (3F -> 1F -> 2F); botao esquerdo marca ja com ele, sem a janela
1F/2F/3F. Ja marcado, o botao direito troca o andar e corrige a soma.

Arvore do Despertar (21/12): com a tela "Arvore de Talentos -> Despertar"
aberta, o painel le os 22 nucleos (src/leitor_arvore.py) num print so da
janela do jogo e, quando a leitura se repete e difere do app, oferece
Salvar / Ignorar no personagem escolhido no painel. Nas outras telas so o
teste rapido da arvore roda (a lista nao e lida).

Fase 3 (11/12): o painel reconhece o personagem pelo icone do canto
inferior esquerdo do jogo (src/identificar_personagem.py) e troca sozinho
quando ele muda. Icone que ainda nao conhece: o painel oferece "Estou
jogando com <nome>" para guardar (uma vez por personagem, neste PC).

Prints e lives (25/12): por padrao o painel fica fora de qualquer captura de
tela, senao o app leria o proprio painel. A preferencia "aparecer_captura"
(Minha conta) deixa o painel aparecer, para ver a tela de outra pessoa; ai ele
so se esconde no instante do print do app, e so quando esta por cima do que
vai ser lido.
"""

import json
import os
import re
import sys
import tkinter as tk

from PIL import Image, ImageDraw, ImageTk

from registro import falha
from sobreposicao_visual import VisualNaTelaMixin

ARQUIVO = "sobreposicao.json"
TITULO_DO_JOGO = re.compile(r"^\s*grand\s*chase", re.I)
INTERVALO_MS = 400                  # acompanhar a janela do jogo
LARGURA = 270
OPACIDADE_PARADA = 0.72
OPACIDADE_MOUSE = 0.96
FUNDO = "#100d1e"
CORES = {"texto": "#f2f0fa", "suave": "#bdb7d8", "fraco": "#8f8aad",
         "roxo": "#a78bfa", "verde": "#22c55e", "ouro": "#f5c451",
         "linha": "#2b2545", "hover": "#231d3a"}


# ------------------------------------------------------- preferencias ----
def _pasta():
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    pasta = os.path.join(base, "Caminho da Maestria")
    os.makedirs(pasta, exist_ok=True)
    return pasta


def ler_prefs():
    padrao = {"ligada": False, "personagem": "", "dx": -16, "dy": 140,
              "recolhida": False, "ler_status": True,
              "aparecer_captura": False}
    try:
        with open(os.path.join(_pasta(), ARQUIVO), encoding="utf-8") as arq:
            padrao.update(json.load(arq))
    except FileNotFoundError:
        pass
    except Exception:
        falha("ler as preferencias da sobreposicao")
    return padrao


def salvar_prefs(prefs):
    """Grava num arquivo ao lado e troca de uma vez: o app fechando no meio
    deixava o arquivo vazio, e tudo voltava ao padrao (desligada e no canto
    de cima)."""
    try:
        arquivo = os.path.join(_pasta(), ARQUIVO)
        temporario = arquivo + ".tmp"
        with open(temporario, "w", encoding="utf-8") as arq:
            json.dump(prefs, arq, ensure_ascii=False)
            arq.flush()
            os.fsync(arq.fileno())
        os.replace(temporario, arquivo)
    except Exception:
        falha("salvar as preferencias da sobreposicao")


# -------------------------------------------------- janela do jogo -------
CANTOS = ("cima_direita", "cima_esquerda", "baixo_esquerda", "baixo_direita")
NOMES_DOS_CANTOS = {"cima_direita": "canto de cima, à direita",
                    "cima_esquerda": "canto de cima, à esquerda",
                    "baixo_esquerda": "canto de baixo, à esquerda",
                    "baixo_direita": "canto de baixo, à direita"}


def _dentro_do_jogo(jogo, largura, altura, x, y):
    """(x, y) sem deixar o painel sair de cima do jogo."""
    gx, gy, gw, gh = jogo
    x = max(gx, min(x, gx + gw - largura))
    y = max(gy, min(y, gy + gh - altura))
    return int(x), int(y)


def posicao_valida(pos):
    """A posicao guardada (dict canto/x/y) ou None se nao serve."""
    try:
        if pos["canto"] in CANTOS and int(pos["x"]) >= 0 and int(pos["y"]) >= 0:
            return {"canto": pos["canto"], "x": int(pos["x"]), "y": int(pos["y"])}
    except (KeyError, TypeError, ValueError):
        pass
    return None


def posicao_atual(prefs):
    """Onde o painel esta: a posicao guardada pelo canto, ou a do formato
    antigo (dx = distancia da borda direita, dy = do topo)."""
    pos = posicao_valida(prefs.get("posicao") or {})
    if pos:
        return pos
    try:
        return {"canto": "cima_direita", "x": max(0, -int(prefs.get("dx", -16))),
                "y": max(0, int(prefs.get("dy", 140)))}
    except (TypeError, ValueError):
        return {"canto": "cima_direita", "x": 16, "y": 140}


def posicao_na_tela(jogo, largura, altura, pos):
    """(x, y) do painel na tela a partir da posicao guardada pelo canto: a
    distancia ate o canto se mantem se o jogo mudar de tamanho."""
    gx, gy, gw, gh = jogo
    pos = posicao_valida(pos) or posicao_atual({})
    canto, a, b = pos["canto"], pos["x"], pos["y"]
    x = gx + a if canto.endswith("esquerda") else gx + gw - largura - a
    y = gy + b if canto.startswith("cima") else gy + gh - altura - b
    return _dentro_do_jogo(jogo, largura, altura, x, y)


def posicao_pelo_canto(jogo, largura, altura, x, y):
    """O contrario: guarda (x, y) da tela pelo canto do jogo mais perto do
    painel, ja sem sair de cima do jogo (arrastar alem da borda nao acumula)."""
    gx, gy, gw, gh = jogo
    x, y = _dentro_do_jogo(jogo, largura, altura, x, y)
    esquerda = x + largura / 2 < gx + gw / 2
    cima = y + altura / 2 < gy + gh / 2
    return {"canto": ("cima" if cima else "baixo") + "_" + ("esquerda" if esquerda else "direita"),
            "x": x - gx if esquerda else gx + gw - largura - x,
            "y": y - gy if cima else gy + gh - altura - y}


if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes
    _u32 = ctypes.windll.user32
    _u32.GetForegroundWindow.restype = wintypes.HWND
    _u32.GetParent.restype = wintypes.HWND
    _u32.GetParent.argtypes = [wintypes.HWND]
    _ENUM = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def _titulo(hwnd):
        n = _u32.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(n + 1)
        _u32.GetWindowTextW(hwnd, buf, n + 1)
        return buf.value

    def pid_da_janela(hwnd):
        pid = wintypes.DWORD()
        _u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        return pid.value

    def achar_jogo():
        """A janela principal do Grand Chase (ou None)."""
        achada = []
        meu = os.getpid()

        def ver(hwnd, _l):
            if (_u32.IsWindowVisible(hwnd) and TITULO_DO_JOGO.match(_titulo(hwnd))
                    and pid_da_janela(hwnd) != meu):
                achada.append(hwnd)
                return False
            return True
        _u32.EnumWindows(_ENUM(ver), 0)
        return achada[0] if achada else None

    def area_do_jogo(hwnd):
        """(x, y, largura, altura) da area do jogo na tela; None se
        minimizado ou fechado."""
        if not hwnd or not _u32.IsWindow(hwnd) or _u32.IsIconic(hwnd):
            return None
        r = wintypes.RECT()
        if not _u32.GetClientRect(hwnd, ctypes.byref(r)):
            return None
        p = wintypes.POINT(0, 0)
        _u32.ClientToScreen(hwnd, ctypes.byref(p))
        if r.right <= 0 or r.bottom <= 0:
            return None
        return p.x, p.y, r.right, r.bottom

    def em_primeiro_plano():
        return _u32.GetForegroundWindow()

    def sem_roubar_foco(janela):
        """Clicar no painel nao tira o foco do jogo; fora da barra de tarefas."""
        hwnd = _u32.GetParent(janela.winfo_id()) or janela.winfo_id()
        GWL_EXSTYLE, NOACTIVATE, TOOLWINDOW = -20, 0x08000000, 0x00000080
        estilo = _u32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        _u32.SetWindowLongW(hwnd, GWL_EXSTYLE, estilo | NOACTIVATE | TOOLWINDOW)
        return hwnd

    def _definir_afinidade(hwnd, flag):
        """SetWindowDisplayAffinity (Windows 10 2004+ para 0x11)."""
        _u32.SetWindowDisplayAffinity.argtypes = [wintypes.HWND, wintypes.DWORD]
        _u32.SetWindowDisplayAffinity.restype = wintypes.BOOL
        if not _u32.SetWindowDisplayAffinity(hwnd, flag):
            raise ctypes.WinError()
        return True

    def _hwnd_de(janela):
        return _u32.GetParent(janela.winfo_id()) or janela.winfo_id()

    def retangulo_da_janela(hwnd):
        """(x1, y1, x2, y2) da janela na tela; None se ela fechou."""
        r = wintypes.RECT()
        if not _u32.GetWindowRect(hwnd, ctypes.byref(r)):
            return None
        return r.left, r.top, r.right, r.bottom

    def _esperar_quadro():
        """Espera o Windows redesenhar a tela (um quadro, ~16 ms)."""
        try:
            ctypes.windll.dwmapi.DwmFlush()
        except Exception:
            pass
else:                                   # (o app e so para Windows)
    def pid_da_janela(_h): return 0
    def achar_jogo(): return None
    def area_do_jogo(_h): return None
    def em_primeiro_plano(): return None
    def sem_roubar_foco(janela): return janela.winfo_id()
    def _definir_afinidade(_h, _f): return False
    def _hwnd_de(janela): return janela.winfo_id()
    def retangulo_da_janela(_h): return None
    def _esperar_quadro(): pass


# as janelas do painel ficam fora dos prints (o do jogo, que o painel le, e
# qualquer outro): sem isso o painel, por cima da lista da direita, se le
WDA_NONE = 0x00
WDA_EXCLUDEFROMCAPTURE = 0x11
_AVISOU_CAPTURA = [False]


def fora_da_captura(hwnd):
    """Tira a janela dos prints de tela. Windows antigo (ou erro): segue
    sem isso, com um aviso so no registro."""
    try:
        if _definir_afinidade(hwnd, WDA_EXCLUDEFROMCAPTURE):
            return True
        erro = OSError("SetWindowDisplayAffinity nao disponivel")
    except Exception as e:
        erro = e
    if not _AVISOU_CAPTURA[0]:
        _AVISOU_CAPTURA[0] = True
        falha("[Sobreposicao] tirar o painel dos prints", erro)
    return False


def dentro_da_captura(hwnd):
    """Deixa a janela aparecer nos prints e nas lives (o normal do Windows)."""
    try:
        return bool(_definir_afinidade(hwnd, WDA_NONE))
    except Exception as erro:
        falha("[Sobreposicao] mostrar o painel nos prints", erro)
        return False


def _se_cruzam(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def deve_aparecer(jogo, area, frente, pid_frente, meu_pid, app_hwnd):
    """Regra de quando o painel aparece: o jogo aberto (nao minimizado) e,
    na frente, o proprio jogo ou uma janelinha nossa (ex.: os andares do
    Void) - mas nao o app principal."""
    if not jogo or area is None:
        return False
    if frente == jogo:
        return True
    return pid_frente == meu_pid and frente != app_hwnd


# ---------------------------------------------- fase 2: status na tela ----
# a area do painel Status dentro do jogo em 1920x1080 (x, y, largura, altura)
AREA_DO_STATUS = (50, 690, 405, 310)
CICLOS_DO_STATUS = 4                 # le a cada 4 x 0,4 s = 1,6 s
CICLOS_DO_ICONE = 5                  # icone do personagem: a cada 2 s
SEGUNDOS_PARA_REMONTAR_OS_DADOS = 2.0  # sem mudanca, o painel confere a cada 2 s
ANDARES = ["1F", "2F", "3F"]
ANDAR_INICIAL = "3F"


def proximo_andar(andar):
    """3F -> 1F -> 2F -> 3F (o botao direito)."""
    return ANDARES[(ANDARES.index(andar) + 1) % len(ANDARES)] if andar in ANDARES else ANDAR_INICIAL
CAMPOS_DO_STATUS = [("ataque_total", "poder", "Ataque Total", False),
                    ("ataque", "ataque", "Ataque", False),
                    ("ataque_especial", "ataque_especial", "Ataque Especial", False),
                    ("critico", "critico", "Acerto Crítico", True),
                    ("dano_critico", "dano_critico", "Dano Crítico", True),
                    ("dano_costas", "dano_costas", "Dano nas Costas", True)]


def caixa_do_status(jogo):
    """Onde fica o painel Status na tela. O jogo poe a interface no mesmo
    lugar na proporcao: vale para qualquer resolucao 16:9 (1128x634 a
    2560x1440). Outra proporcao: None."""
    import leitor_status
    if jogo is None or not leitor_status.eh_16_9(*jogo[2:]):
        return None
    gx, gy, gw, gh = jogo
    x, y, w, h = AREA_DO_STATUS
    x1, y1, x2, y2 = leitor_status.escalar_caixa((x, y, x + w, y + h), gw, gh)
    return gx + x1, gy + y1, gx + x2, gy + y2


def caixa_da_fonte(jogo, fonte):
    """Onde fica o numero de uma fonte (leitor_status.FONTES) na tela."""
    import leitor_status
    if jogo is None or not leitor_status.eh_16_9(*jogo[2:]):
        return None
    gx, gy, gw, gh = jogo
    x1, y1, x2, y2 = leitor_status.escalar_caixa(leitor_status.FONTES[fonte]["area"], gw, gh)
    return gx + x1, gy + y1, gx + x2, gy + y2


def caixa_do_nivel(jogo):
    """Onde fica a linha "Lv.90(460)Nick" na tela (resolucoes 16:9)."""
    return caixa_da_fonte(jogo, "nivel")


# os valores da conta que o painel le do jogo (um por conta, nao por
# personagem): de onde ler, o que esta no app e como salvar
VALORES_DA_CONTA = {
    "nivel": {"fontes": ["nivel"], "titulo": "LEVEL CHASER NO JOGO",
              "nome": "Level Chaser", "app": "nivel_chaser",
              "salvar": "definir_nivel_chaser", "maximo": 999},
    "colecao": {"fontes": ["colecao_total", "colecao_selo"],
                "titulo": "COLEÇÃO NO JOGO", "nome": "Coleção de cartas",
                "app": "colecao_cartas", "salvar": "definir_colecao_cartas",
                "maximo": 2500},
}


def tem_ataque_total(rgb):
    """Teste rapido: a linha laranja do Ataque Total esta no recorte?"""
    r, g, b = (rgb[..., i].astype(int) for i in range(3))
    laranja = (r > 200) & (b < 100) & (g > 130) & (g < 215)
    return int(laranja.sum()) > 60


def _formatar(valor, percentual):
    if percentual:
        return f"{valor:.2f}".replace(".", ",") + "%"
    return f"{int(valor):,}".replace(",", ".")


def diferencas(leitura, dados):
    """[(rotulo, valor lido, diferenca em texto, mudou)] dos campos lidos."""
    linhas = []
    for chave, coluna, rotulo, pct in CAMPOS_DO_STATUS:
        novo = leitura.get(chave)
        if novo is None:
            continue
        atual = float((dados or {}).get(coluna) or 0)
        d = round(float(novo) - atual, 2)
        if d == 0:
            texto = "igual"
        elif not atual:
            texto = "novo"
        else:
            texto = ("+" if d > 0 else "−") + _formatar(abs(d), pct)
        linhas.append((rotulo, _formatar(novo, pct), texto, d != 0))
    return linhas


def aplicar_no_app(app, nome, leitura):
    """Grava os valores lidos no personagem (como a edicao do app: conta
    alterada, card na hora e salvamento)."""
    from config_app import ABA_GERAL
    from dados_app import _coluna_no_df
    df = app.dfs.get(ABA_GERAL)
    if df is None or df.empty:
        return False
    col_nome = _coluna_no_df(df, "character_name") or "Nome"
    linha = df[col_nome].astype(str) == str(nome)
    if not linha.any():
        return False
    for chave, coluna, _r, pct in CAMPOS_DO_STATUS:
        valor = leitura.get(chave)
        col = _coluna_no_df(df, coluna)
        if valor is None or col is None:
            continue
        if pct and df[col].dtype != object:
            df[col] = df[col].astype(float)
        df.loc[linha, col] = valor
    app._marcar_modificado()
    app._atualizar_card(str(nome))
    if getattr(app, "usar_supabase", False):
        app.salvar_supabase()
    app.status(f"{nome}: status salvo pela sobreposição.")
    return True


# ------------------------------------- arvore do Despertar na tela ----
def caixa_do_jogo(jogo):
    """A janela do jogo inteira na tela (a arvore ocupa a tela toda), so em
    16:9 (como o Status). Outra proporcao: None."""
    import leitor_status
    if jogo is None or not leitor_status.eh_16_9(*jogo[2:]):
        return None
    gx, gy, gw, gh = jogo
    return gx, gy, gx + gw, gy + gh


def caixa_dos_losangos(jogo):
    """Onde ficam os nucleos da arvore na tela: o teste rapido "e a tela da
    arvore?" so olha aqui."""
    import leitor_arvore
    import leitor_status
    if jogo is None or not leitor_status.eh_16_9(*jogo[2:]):
        return None
    gx, gy, gw, gh = jogo
    xs, ys = zip(*leitor_arvore.centros())
    folga = leitor_arvore._R_TELA + 2
    x1, y1, x2, y2 = leitor_status.escalar_caixa(
        (min(xs) - folga, min(ys) - folga, max(xs) + folga, max(ys) + folga), gw, gh)
    return gx + x1, gy + y1, gx + x2, gy + y2


def np_da_tela(img):
    """O print da janela do jogo levado a 1920x1080, como array RGB."""
    import numpy as np
    import leitor_status
    return np.asarray(leitor_status.para_1080(img, (1920, 1080)).convert("RGB"))


_DIAGNOSTICOS = [0]
_DIAGNOSTICOS_MAX = 8


def diagnosticar_arvore(rgb, tamanho_print, leitura):
    """So texto no registro (nenhuma imagem): quando a leitura da arvore
    falha ou tem apoio sem dados, grava o tamanho do print, o deslocamento,
    as linhas que o OCR leu e o resultado de cada apoio. No maximo 8 vezes
    por sessao."""
    try:
        if _DIAGNOSTICOS[0] >= _DIAGNOSTICOS_MAX:
            return
        nucleos = (leitura or {}).get("nucleos")
        ruins = [i for i, n in enumerate(nucleos or [])
                 if n and n.get("apoio") and (n.get("status") is None or n.get("cor") is None)]
        if nucleos and not ruins:
            return
        _DIAGNOSTICOS[0] += 1
        import leitor_arvore
        import ocr_windows
        from registro import registrar
        linhas = ocr_windows.ler_linhas(leitor_arvore.recorte_da_lista(rgb)) or []
        resumo = "; ".join(f"{i}:{n.get('status')}/{n.get('valor')}/{n.get('cor')}"
                           for i, n in enumerate(nucleos or []) if n and n.get("apoio"))
        cores = []
        try:
            import arvore_despertar
            import interpretar_lista
            import leitor_lista_arvore
            achados = interpretar_lista.indices([t for t, _y in linhas])
            ias = achados[1] if achados else []
            centros = leitor_arvore.centros()
            abertos = [i for i, n in enumerate(leitor_arvore.ler_nucleos(rgb))
                       if n and n.get('apoio')]
            for k, i in enumerate(abertos):
                x, y = centros[i]
                borda = leitor_arvore.cor_da_borda(rgb, x, y)
                icone = None
                if k < len(ias):
                    icone = leitor_lista_arvore.rgb_do_icone_na_altura(
                        rgb, linhas[ias[k]][1] + leitor_arvore.CAIXA_DA_LISTA[1])
                cores.append(f"{i}:borda={borda}/{leitor_arvore.classificar_cor(borda) if borda else None}"
                             f",icone={icone}")
        except Exception as erro_cor:
            cores.append(f"erro={erro_cor!r}")
        registrar(f"[Diagnostico arvore] print={tamanho_print} "
                  f"desloc={leitor_arvore.deslocamento(rgb)} "
                  f"ocr_disponivel={ocr_windows.disponivel()} "
                  f"sem_lista={bool((leitura or {}).get('sem_lista'))} "
                  f"linhas={[round(y) for _t, y in linhas]} "
                  f"texto={[t for t, _y in linhas]} apoios=[{resumo}] "
                  f"cores=[{'; '.join(cores)}]")
    except Exception as erro:
        falha("[Sobreposicao] diagnostico da arvore", erro)


def juntar_com_o_app(lidos, atuais):
    """A arvore lida, sem apagar o que o app ja sabe: uma leitura que falta
    (cor coberta, linha sem certeza) nunca apaga dado. Cor None fica a do
    app; status/valor None ficam os do app quando a cor e a mesma (cor
    nova = outro nucleo: fica sem dados). Cadeado e principal valem como
    lidos. Devolve uma lista nova."""
    saida = []
    for lido, atual in zip(lidos, atuais):
        if lido is None or not lido.get("apoio") or not (atual and atual.get("apoio")):
            saida.append(dict(lido) if lido is not None else None)
            continue
        novo = dict(lido)
        if novo.get("cor") is None and atual.get("cor"):
            novo["cor"] = atual["cor"]
        if (novo.get("status") is None and novo.get("valor") is None
                and atual.get("status") and atual.get("valor") is not None
                and novo.get("cor") == atual.get("cor")):
            novo["status"], novo["valor"] = atual["status"], atual["valor"]
        saida.append(novo)
    return saida


def comparar_arvore(leitura, dados):
    """O que salvar a leitura muda no app: {"nucleos": a arvore a gravar,
    "mudam": quantos nucleos mudam, "libertacao": o Estado vira "feita",
    "libertacao_aberta"}. Nada muda: None."""
    import arvore_despertar as arvore
    dados = dados or {}
    atuais = arvore.ler(dados.get("arvore"))
    nucleos = juntar_com_o_app(leitura["nucleos"], atuais)
    novos = arvore.juntar(nucleos).split("|")
    antes = arvore.juntar(atuais).split("|")
    mudados = [i for i, (a, b) in enumerate(zip(novos, antes)) if a != b]
    mudam = len(mudados)
    libertacao = bool(leitura["libertacao_aberta"]) and \
        arvore.estado(dados.get("libertacao")) != "VERDADEIRO"
    if not mudam and not libertacao:
        return None
    return {"nucleos": nucleos, "mudam": mudam, "libertacao": libertacao,
            "libertacao_aberta": bool(leitura["libertacao_aberta"]),
            "exemplos": [texto_da_mudanca(i, nucleos[i])
                         for i in mudados[:EXEMPLOS_DA_ARVORE]]}


EXEMPLOS_DA_ARVORE = 3          # quantos nucleos que mudam o bloco mostra
_LARGURA_EXEMPLO = 46           # caracteres (fonte 8 no painel de 270 px)


def texto_da_mudanca(indice, pos):
    """'2º apoio · HAB: Dano Crítico 26,83%' (o que fica no nucleo depois
    de salvar), para conferir a leitura antes do Salvar."""
    import pagina_arvore as pa
    n = pa.arvore.NUCLEOS[indice]
    onde = (pa._posicao_do_apoio(indice) if n["tipo"] == "apoio"
            else pa.rotulo_curto(indice))
    if pos is None:
        novo = "bloqueado"
    elif pos.get("apoio") and pos.get("status") and pos.get("valor") is not None:
        novo = pa.texto_do_valor(indice, pos)
    else:
        novo = "desbloqueado"
    texto = f"{onde}: {novo}"
    if len(texto) > _LARGURA_EXEMPLO:
        texto = texto[:_LARGURA_EXEMPLO - 1] + "…"
    return texto


def aplicar_arvore_no_app(app, nome, nucleos, libertacao_aberta):
    """Grava a arvore lida no personagem e salva (como o Status). O Estado
    da Libertacao so vai para "VERDADEIRO" (nunca para FALSO)."""
    estado = "VERDADEIRO" if libertacao_aberta else None
    mudou = app.gravar_arvore(nome, nucleos, estado=estado)
    if mudou and getattr(app, "usar_supabase", False):
        app.salvar_supabase()           # erro aqui sobe para quem chamou
    if mudou:
        app.status(f"{nome}: árvore do Despertar salva pela sobreposição.")
    return bool(mudou)


# ------------------------------------------------------------- painel ----
class Sobreposicao(VisualNaTelaMixin, tk.Toplevel):
    """O painel por cima do jogo."""

    def __init__(self, app, prefs=None):
        super().__init__(app)
        self.app = app
        self.prefs = prefs or ler_prefs()
        # posicao fixada: o painel sempre comeca nela (arrastar durante o
        # jogo nao muda onde ele abre)
        fixa = posicao_valida(self.prefs.get("fixa") or {})
        if fixa:
            self.prefs["posicao"] = dict(fixa)
        self.withdraw()
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-alpha", OPACIDADE_PARADA)
        self.configure(bg=FUNDO)
        self.canvas = tk.Canvas(self, bg=FUNDO, highlightthickness=1,
                                highlightbackground="#4c3d86", bd=0,
                                width=LARGURA, height=100)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Enter>", lambda e: self.attributes("-alpha", OPACIDADE_MOUSE))
        self.canvas.bind("<Leave>", lambda e: self._ao_sair())
        self._fotos = {}
        self._assinatura = None
        self._jogo = None
        self._visivel = False
        self._arrasto = None
        self._ciclo = 0
        self._leitura = None             # status lido na tela (fase 2)
        self._ultima_leitura = None
        self._ignorada = None
        self._ultimo_recorte = None
        self._arvore = None              # arvore lida na tela (a oferta)
        self._ultima_arvore = None
        self._arvore_ignorada = None
        self._ultimo_print_arvore = None
        self._arvore_falhas = 0          # leituras seguidas que nao confirmam a oferta
        self._fora_da_arvore = False     # a ultima vez nao era a tela da arvore
        self._vez_arvore = 0
        self._arvore_ocupada = False
        self._ia_tentada = False
        self._leituras_arvore = []       # ultimas leituras para votar
        self._sem_lista_seguidas = 0
        # Level Chaser e colecao lidos no jogo: {chave: valor a mostrar}
        self._lido = {}
        self._lido_antes = {}
        self._ignorado = {}
        self._iniciar_visual()           # Visual Chase (item 39)
        self._andar = {}                 # Void: o andar escolhido (botao direito)
        self._previa = None              # o texto da previa do andar
        self._icone = None               # fase 3: o icone do canto do jogo
        self._icone_hash = None
        self._detectado = None
        self._desconhecido = 0           # vezes seguidas com icone nao reconhecido
        self.update_idletasks()
        self.hwnd = sem_roubar_foco(self)
        self._janelinhas = []            # as dos andares do Void
        self._acertar_captura(self.hwnd)
        self.nome = self._personagem_inicial()
        self._agendado = self.after(50, self._acompanhar)

    # ------------------------------------------------------------ dados --
    def _nomes(self):
        return [str(c.dados.get("nome"))
                for c in getattr(self.app, "cards_personagem", [])]

    def _personagem_inicial(self):
        nomes = self._nomes()
        for nome in (self.prefs.get("personagem"),
                     getattr(self.app, "ultimo_personagem_missao", None)):
            if nome and str(nome) in nomes:
                return str(nome)
        return nomes[0] if nomes else ""

    def _dados(self):
        try:
            return self.app._dados_personagem(self.nome) if self.nome else None
        except Exception as erro:
            falha("[Sobreposicao] ler o personagem", erro)
            return None

    # ------------------------------------------------------------- tela --
    def _texto(self, x, y, texto, tam, cor, peso="normal", ancora="nw", tags=()):
        return self.canvas.create_text(x, y, text=texto, fill=cor, anchor=ancora,
                                       font=("Segoe UI", tam, peso), tags=tags)

    def _retrato(self, lado):
        chave = (self.nome, lado)
        if chave not in self._fotos:
            try:
                import caminhos
                arq = os.path.join(caminhos.assets_dir(), "assets", "personagens",
                                   f"{self.nome.lower()}.png")
                img = Image.open(arq).convert("RGBA").resize((lado, lado), Image.LANCZOS)
                mascara = Image.new("L", (lado, lado), 0)
                ImageDraw.Draw(mascara).ellipse((0, 0, lado - 1, lado - 1), fill=255)
                redonda = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
                redonda.paste(img, (0, 0), mascara)
                self._fotos[chave] = ImageTk.PhotoImage(redonda, master=self)
            except Exception:
                self._fotos[chave] = None
        return self._fotos[chave]

    def _botao(self, x, y, texto, acao, tag, largura=22, fundo="#2a2440"):
        self.canvas.create_rectangle(x, y, x + largura, y + 22, fill=fundo,
                                     outline="", tags=(tag,))
        self._texto(x + largura / 2, y + 11, texto, 11, CORES["texto"], "bold",
                    "center", tags=(tag,))
        self.canvas.tag_bind(tag, "<Button-1>", lambda e: acao())
        self.canvas.tag_bind(tag, "<Enter>", lambda e: self.canvas.configure(cursor="hand2"))
        self.canvas.tag_bind(tag, "<Leave>", lambda e: self.canvas.configure(cursor=""))

    def desenhar(self):
        from card_personagem import DUNGEONS, _verdadeiro
        from dados_app import abreviar_ataque, formatar_percentual
        c = self.canvas
        c.delete("all")
        dados = self._dados() or {"nome": self.nome}
        w = LARGURA
        # --- topo: arrastar, retrato, nome, setas -----------------------
        c.create_rectangle(0, 0, w, 64, fill=FUNDO, outline="", tags=("arrastar",))
        foto = self._retrato(42)
        if foto:
            c.create_image(10, 10, image=foto, anchor="nw", tags=("arrastar",))
        self._texto(60, 9, self.nome or "Sem personagem", 14, CORES["texto"], "bold",
                    tags=("arrastar",))
        poder = int(dados.get("poder") or 0)
        self._texto(60, 31, f"Ataque Total {poder:,}".replace(",", "."), 10,
                    CORES["ouro"], "bold", tags=("arrastar",))
        for evento, func in (("<Button-1>", self._comecar_arrasto),
                             ("<B1-Motion>", self._arrastar),
                             ("<ButtonRelease-1>", self._soltar)):
            c.tag_bind("arrastar", evento, func)
        self._botao(w - 78, 8, "‹", lambda: self.andar(-1), "seta_esq")
        self._botao(w - 52, 8, "›", lambda: self.andar(1), "seta_dir")
        self._botao(w - 26, 8, "–", self.recolher, "recolher", 20)
        # fixar aqui: o painel sempre abre neste lugar (roxo = fixado)
        fixada = posicao_valida(self.prefs.get("fixa") or {}) == \
            posicao_valida(self.prefs.get("posicao") or {}) and bool(self.prefs.get("fixa"))
        self._botao(w - 26, 34, "📌", self.fixar_aqui, "fixar", 20,
                    fundo=CORES["roxo"] if fixada else "#2a2440")
        if self.prefs.get("recolhida"):
            semanais = dados.get("semanais") or {}
            feitas = sum(1 for chave, _r in DUNGEONS if _verdadeiro(semanais.get(chave)))
            self._texto(60, 50, f"Semanais {feitas}/{len(DUNGEONS)}", 9, CORES["suave"],
                        tags=("arrastar",))
            self._ajustar(70)
            return
        topo_fim = 66
        if self._detectado and self._detectado == self.nome:
            # (linha propria: ao lado, um Ataque Total grande cobria o selo)
            self._texto(60, 50, "● detectado no jogo", 8, CORES["verde"], "bold")
        elif self._detectado is None and self._desconhecido >= 2 and self._icone is not None:
            # icone que o painel ainda nao conhece: ensinar (1 vez por personagem)
            self._texto(10, 70, "Não reconheci o personagem no jogo.", 8, CORES["suave"])
            self._botao(10, 86, f"Estou jogando com {self.nome}", self.ensinar_icone,
                        "ensinar", w - 20)
            topo_fim = 116
        c.create_line(10, topo_fim, w - 10, topo_fim, fill=CORES["linha"])
        # --- semanais (clique marca/desmarca) ---------------------------
        semanais = dados.get("semanais") or {}
        feitas = sum(1 for chave, _r in DUNGEONS if _verdadeiro(semanais.get(chave)))
        self._texto(10, topo_fim + 6, f"SEMANAIS  {feitas}/{len(DUNGEONS)}", 9,
                    CORES["roxo"], "bold")
        y = topo_fim + 28
        for chave, rotulo in DUNGEONS:
            feito = _verdadeiro(semanais.get(chave))
            tag = f"dg_{chave}"
            fundo = c.create_rectangle(6, y - 3, w - 6, y + 23, fill=FUNDO,
                                       outline="", tags=(tag,))
            if feito:
                c.create_oval(12, y + 2, 28, y + 18, fill=CORES["verde"], outline="",
                              tags=(tag,))
                c.create_line(16, y + 10, 19, y + 14, 25, y + 6, fill="#ffffff",
                              width=2, tags=(tag,))
            else:
                c.create_oval(12, y + 2, 28, y + 18, outline=CORES["fraco"], width=2,
                              tags=(tag,))
            self._texto(36, y + 1, rotulo, 11, CORES["fraco"] if feito else CORES["texto"],
                        "normal" if feito else "bold", tags=(tag,))
            if chave in ("void4", "void123"):
                self._etiqueta_andar(chave, feito, y, tag)
                c.tag_bind(tag, "<Button-3>", lambda e, k=chave: self.trocar_andar(k))
            c.tag_bind(tag, "<Button-1>", lambda e, k=chave: self.alternar(k))
            c.tag_bind(tag, "<Enter>", lambda e, f=fundo: (
                c.itemconfigure(f, fill=CORES["hover"]), c.configure(cursor="hand2")))
            c.tag_bind(tag, "<Leave>", lambda e, f=fundo: (
                c.itemconfigure(f, fill=FUNDO), c.configure(cursor="")))
            y += 28
        c.create_line(10, y + 2, w - 10, y + 2, fill=CORES["linha"])
        # --- status -----------------------------------------------------
        self._texto(10, y + 8, "STATUS", 9, CORES["roxo"], "bold")
        pares = [(f"ATQ {abreviar_ataque(dados.get('ataque'))}",
                  f"ESP {abreviar_ataque(dados.get('ataque_especial'))}"),
                 (f"CRIT {formatar_percentual(dados.get('critico'))}",
                  f"D.CRIT {formatar_percentual(dados.get('dano_critico'))}")]
        for i, (a, b) in enumerate(pares):
            self._texto(10, y + 28 + i * 20, a, 10, CORES["texto"], "bold")
            self._texto(132, y + 28 + i * 20, b, 10, CORES["texto"], "bold")
        nivel = int(getattr(self.app, "nivel_chaser", 0) or 0)
        colecao = int(getattr(self.app, "colecao_cartas", 0) or 0)
        self._texto(10, y + 68, f"Lv. Chaser {nivel}  ·  Coleção {colecao:,}".replace(",", "."),
                    9, CORES["suave"], "bold")
        self._desenhar_voids(y + 90, dados)
        y += 120
        for chave in VALORES_DA_CONTA:
            if self._lido.get(chave) is not None:
                y = self._desenhar_valor(y, chave)
        if self._visual:
            y = self._desenhar_visual_lido(y)
        if self._leitura:
            y = self._desenhar_leitura(y, dados)
        if self._arvore:
            y = self._desenhar_arvore(y)
        if self._previa:
            c.create_rectangle(6, y - 4, w - 6, y + 34, fill="#1c1636", outline=CORES["roxo"])
            self._texto(14, y, self._previa[0], 9, CORES["texto"], "bold")
            self._texto(14, y + 16, self._previa[1], 9, CORES["suave"])
            y += 44
        self._texto(10, y, "Clique na dungeon para marcar.", 8, CORES["fraco"])
        self._texto(10, y + 16, "Void: botão direito troca o andar.", 8, CORES["fraco"])
        self._texto(10, y + 32, "Void com 40+: clique no número (−40).", 8, CORES["fraco"])
        self._texto(10, y + 48, "Arraste pelo topo · – recolhe.", 8, CORES["fraco"])
        self._ajustar(y + 68)

    # ------------------------- Void Unificado/Apocalipse no 40 (12/12) ----
    def _desenhar_voids(self, y, dados):
        """'Unificado 46  Apocalipse 40': com 40+ o numero vira um botao
        dourado (o mouse mostra -40); logo depois de usar, fica roxo e o
        mouse mostra 'Desfazer' (como no card)."""
        from dados_app import pode_usar_void
        c = self.canvas
        try:
            pendentes = set(self.app.void40_pendentes(self.nome))
        except Exception:
            pendentes = set()
        x = 10
        for coluna, rotulo in (("vazio_uni", "Unificado"), ("vazio_apo", "Apocalipse")):
            valor = str(int(dados.get(coluna) or 0))
            self._texto(x, y + 3, rotulo, 9, CORES["suave"], "bold")
            vx = x + 72
            if coluna in pendentes or pode_usar_void(valor):
                desfazer = coluna in pendentes
                cor = CORES["roxo"] if desfazer else CORES["ouro"]
                tag = f"v40_{coluna}"
                c.create_rectangle(vx, y, vx + 52, y + 22, outline=cor, width=2,
                                   fill="#2e2650" if desfazer else "#40301a", tags=(tag,))
                item = self._texto(vx + 26, y + 11, valor, 10, cor, "bold", "center",
                                   tags=(tag,))
                no_mouse = "Desfazer" if desfazer else "\u221240"
                c.tag_bind(tag, "<Enter>", lambda e, i=item, t=no_mouse: (
                    c.itemconfigure(i, text=t), c.configure(cursor="hand2")))
                c.tag_bind(tag, "<Leave>", lambda e, i=item, t=valor: (
                    c.itemconfigure(i, text=t), c.configure(cursor="")))
                c.tag_bind(tag, "<Button-1>", lambda e, k=coluna, d=desfazer:
                           self.usar_void40(k, d))
            else:
                self._texto(vx + 26, y + 11, valor, 10, CORES["texto"], "bold", "center")
            x += 132

    def usar_void40(self, coluna, desfazer=False):
        """Clique no numero do Void: o app tira (ou devolve) 40, salva e
        redesenha o painel (depois do clique: apagar o item no meio do
        evento travava o proximo clique)."""
        def fazer():
            try:
                self.app.clicar_void40(self.nome, coluna, desfazer)
            except Exception as erro:
                falha("[Sobreposicao] usar 40 do Void", erro)
            self.desenhar()
        self.after_idle(fazer)

    # ------------------------------ Level Chaser e colecao (12/12) --------
    def _valor_no_app(self, chave):
        return int(getattr(self.app, VALORES_DA_CONTA[chave]["app"], 0) or 0)

    def _desenhar_valor(self, y, chave):
        c = self.canvas
        lido = self._lido[chave]
        c.create_rectangle(6, y, LARGURA - 6, y + 84, fill="#1c1636", outline=CORES["roxo"])
        self._texto(14, y + 8, VALORES_DA_CONTA[chave]["titulo"], 9, CORES["roxo"], "bold")
        self._texto(14, y + 26, f"{lido}", 12, CORES["texto"], "bold")
        self._texto(LARGURA - 14, y + 30, f"no app: {self._valor_no_app(chave)}", 9,
                    CORES["suave"], "normal", "ne")
        self._botao(14, y + 54, "Salvar", lambda: self.salvar_valor(chave),
                    f"salvar_{chave}", 110)
        c.itemconfigure(c.find_withtag(f"salvar_{chave}")[0], fill="#1f7a4d")
        self._botao(132, y + 54, "Ignorar", lambda: self.ignorar_valor(chave),
                    f"ignorar_{chave}", 90)
        return y + 92

    def salvar_valor(self, chave):
        lido = self._lido.get(chave)
        if lido is not None:
            info = VALORES_DA_CONTA[chave]
            try:
                getattr(self.app, info["salvar"])(lido)
                self.app.status(f"{info['nome']} {lido} salvo pela sobreposição.")
            except Exception as erro:
                falha(f"[Sobreposicao] salvar {info['nome']}", erro)
        self._lido[chave] = None
        self.after(150, self.desenhar)

    def ignorar_valor(self, chave):
        self._ignorado[chave] = self._lido.get(chave)
        self._lido[chave] = None
        self.desenhar()

    # (os nomes de antes, do Level Chaser)
    def salvar_nivel(self):
        self.salvar_valor("nivel")

    def ignorar_nivel(self):
        self.ignorar_valor("nivel")

    @property
    def _nivel_lido(self):
        return self._lido.get("nivel")

    @_nivel_lido.setter
    def _nivel_lido(self, valor):
        self._lido["nivel"] = valor

    def _ler_fonte(self, area, fonte):
        caixa = caixa_da_fonte(area, fonte)
        if caixa is None:
            return None
        import numpy as np
        import leitor_status
        x1, y1, x2, y2 = leitor_status.FONTES[fonte]["area"]
        recorte = np.asarray(leitor_status.para_1080(
            self._print(caixa), (x2 - x1, y2 - y1)).convert("RGB"))
        return leitor_status.ler_numero(recorte, fonte)

    def _conferir_valor(self, area, chave):
        """Le o valor no jogo (a 1a fonte que achar); mostra quando se repete,
        e diferente do app e nao foi ignorado."""
        info = VALORES_DA_CONTA[chave]
        lido = None
        try:
            for fonte in info["fontes"]:
                lido = self._ler_fonte(area, fonte)
                if lido is not None:
                    break
        except Exception as erro:
            falha(f"[Sobreposicao] ler {info['nome']}", erro)
            return
        anterior = self._lido_antes.get(chave)
        self._lido_antes[chave] = lido
        mostrar = (lido is not None and lido == anterior and lido != self._valor_no_app(chave)
                   and lido != self._ignorado.get(chave) and 0 <= lido <= info["maximo"])
        novo = lido if mostrar else None
        if novo != self._lido.get(chave) and (mostrar or self._lido.get(chave) is not None):
            self._lido[chave] = novo
            self.desenhar()

    def _conferir_nivel(self, area):
        self._conferir_valor(area, "nivel")

    # -------------------------------------------- Void com andar (12/12) --
    def andar_do_void(self, chave, feito):
        """O andar da etiqueta: o marcado nesta semana ou o escolhido."""
        if feito:
            try:
                marcado = self.app.andar_marcado(self.nome, chave)
            except Exception:
                marcado = None
            if marcado:
                return marcado
        return self._andar.get(chave, ANDAR_INICIAL)

    def _etiqueta_andar(self, chave, feito, y, tag):
        from dados_app import ANDARES_VOID
        andar = self.andar_do_void(chave, feito)
        texto = f"{andar} +{ANDARES_VOID[andar]}"
        x2 = LARGURA - 12
        x1 = x2 - 54
        if feito:
            self.canvas.create_rectangle(x1, y + 1, x2, y + 19, fill="#1f7a4d",
                                         outline="", tags=(tag, f"andar_{chave}"))
            cor = "#ffffff"
        else:
            self.canvas.create_rectangle(x1, y + 1, x2, y + 19, fill=FUNDO,
                                         outline=CORES["roxo"] if chave in self._andar
                                         else "#5a5478", tags=(tag, f"andar_{chave}"))
            cor = CORES["texto"] if chave in self._andar else CORES["suave"]
        self._texto((x1 + x2) / 2, y + 10, texto, 8, cor, "bold", "center",
                    tags=(tag, f"andar_{chave}"))

    def trocar_andar(self, chave):
        """Botao direito: escolhe o proximo andar. Ja marcado, troca o andar
        no app (desfaz a soma antiga e aplica a nova)."""
        from card_personagem import _verdadeiro
        from dados_app import ANDARES_VOID
        dados = self._dados() or {}
        feito = _verdadeiro((dados.get("semanais") or {}).get(chave))
        novo = proximo_andar(self.andar_do_void(chave, feito))
        rotulo = "Void 4" if chave == "void4" else "Void (1, 2 e 3)"
        try:
            contador, atual = self.app.contador_void(self.nome, chave)
        except Exception:
            contador, atual = "", 0
        if feito:
            antigo = self.andar_do_void(chave, True)
            try:
                self.app.trocar_andar_void(self.nome, chave, novo)
            except Exception as erro:
                falha("[Sobreposicao] trocar o andar do Void", erro)
                return
            depois = atual - ANDARES_VOID.get(antigo, 0) + ANDARES_VOID[novo]
            self._previa = (f"{rotulo}: {antigo} → {novo} · salvo",
                            f"{contador}: {atual} → {depois}")
        else:
            self._andar[chave] = novo
            self._previa = (f"{rotulo} · {novo}: +{ANDARES_VOID[novo]} (clique para marcar)",
                            f"{contador}: {atual} → {atual + ANDARES_VOID[novo]}")
        self.desenhar()

    def _desenhar_leitura(self, y, dados):
        """O bloco "Status na tela" com Salvar / Ignorar (fase 2)."""
        c = self.canvas
        linhas = diferencas(self._leitura, dados)
        altura = 34 + len(linhas) * 18 + 40
        c.create_rectangle(6, y, LARGURA - 6, y + altura, fill="#1c1636",
                           outline=CORES["roxo"])
        self._texto(14, y + 8, f"STATUS NA TELA → {self.nome}", 9, CORES["roxo"], "bold")
        yy = y + 30
        for rotulo, valor, dif, mudou in linhas:
            self._texto(14, yy, rotulo, 9, CORES["suave"])
            self._texto(140, yy, valor, 9, CORES["texto"], "bold")
            self._texto(LARGURA - 14, yy, dif, 9,
                        CORES["verde"] if dif.startswith("+") or dif == "novo" else
                        ("#fb7185" if mudou else CORES["fraco"]), "normal", "ne")
            yy += 18
        self._botao(14, yy + 6, "Salvar", self.salvar_leitura, "salvar_status", 110)
        c.itemconfigure(c.find_withtag("salvar_status")[0], fill="#1f7a4d")
        self._botao(132, yy + 6, "Ignorar", self.ignorar_leitura, "ignorar_status", 90)
        return y + altura + 8

    def _conferir_personagem(self, area):
        """Fase 3: print do icone do canto do jogo; troca o personagem do
        painel quando o icone (reconhecido) muda."""
        import identificar_personagem as ip
        caixa = ip.caixa_na_tela(area)
        if caixa is None:
            return
        try:
            import numpy as np
            import leitor_status
            recorte = np.asarray(leitor_status.para_1080(
                self._print(caixa), ip.MASCARA.shape[::-1]
            ).convert("RGB"))
        except Exception as erro:
            falha("[Sobreposicao] print do icone do personagem", erro)
            return
        marca = hash(recorte.tobytes())
        if marca == self._icone_hash:
            if self._detectado is None:
                self._desconhecido += 1
                if self._desconhecido == 2:
                    self.desenhar()          # mostra o "Estou jogando com..."
            return
        self._icone_hash = marca
        self._icone = recorte
        nome = ip.identificar(recorte)
        anterior, self._detectado = self._detectado, nome
        self._desconhecido = 0 if nome else 1
        if nome and nome != anterior and nome in self._nomes() and nome != self.nome:
            self._trocar_para(nome)
        elif nome != anterior:
            self.desenhar()

    def _trocar_para(self, nome):
        self.nome = nome
        self._andar, self._previa = {}, None
        self._ultima_leitura = None
        self._ultimo_recorte = None
        self._leitura = None
        self._esquecer_arvore()
        self.prefs["personagem"] = nome
        salvar_prefs(self.prefs)
        self.desenhar()

    def _esquecer_arvore(self):
        """Outro personagem no painel: le a arvore de novo para ele."""
        self._arvore = None
        self._ultima_arvore = None
        self._ultimo_print_arvore = None
        self._arvore_ignorada = None
        self._arvore_falhas = 0
        self._fora_da_arvore = False

    def ensinar_icone(self):
        """Guarda o icone do canto do jogo como o personagem do painel."""
        if self._icone is None:
            return
        import identificar_personagem as ip
        ip.ensinar(self.nome, self._icone)
        self._detectado = self.nome
        self._desconhecido = 0
        self.app.status(f"Sobreposição: ícone do {self.nome} guardado.")
        self.desenhar()

    def salvar_leitura(self):
        if self._leitura and aplicar_no_app(self.app, self.nome, self._leitura):
            self._ignorada = tuple(sorted(self._leitura.items()))
        self._leitura = None
        self.after(150, self.desenhar)

    def ignorar_leitura(self):
        if self._leitura:
            self._ignorada = tuple(sorted(self._leitura.items()))
        self._leitura = None
        self.desenhar()

    def _desenhar_arvore(self, y):
        """O bloco "Despertar na tela" com Salvar / Ignorar."""
        c = self.canvas
        o = self._arvore
        linhas = []
        if o["mudam"]:
            linhas.append(f"{o['mudam']} núcleo muda" if o["mudam"] == 1
                          else f"{o['mudam']} núcleos mudam")
        if o["libertacao"]:
            linhas.append("Libertação: feita")
        altura = 34 + len(linhas) * 18 + 40
        caixa = c.create_rectangle(6, y, LARGURA - 6, y + altura, fill="#1c1636",
                                   outline=CORES["roxo"])
        self._texto(14, y + 8, f"DESPERTAR NA TELA → {self.nome}", 9, CORES["roxo"], "bold")
        yy = y + 30
        for linha in linhas:
            self._texto(14, yy, linha, 9, CORES["texto"], "bold")
            yy += 18
        for exemplo in o.get("exemplos", []):
            self._texto(14, yy, exemplo, 8, CORES["suave"])
            yy += 15
        altura += 15 * len(o.get("exemplos", []))
        c.coords(caixa, 6, y, LARGURA - 6, y + altura)
        self._botao(14, yy + 6, "Salvar", self.salvar_arvore, "salvar_arvore", 110)
        c.itemconfigure(c.find_withtag("salvar_arvore")[0], fill="#1f7a4d")
        self._botao(132, yy + 6, "Ignorar", self.ignorar_arvore, "ignorar_arvore", 90)
        return y + altura + 8

    def salvar_arvore(self):
        o = self._arvore
        if not o:
            return
        try:
            salvou = aplicar_arvore_no_app(self.app, self.nome, o["nucleos"],
                                           o["libertacao_aberta"])
        except Exception as erro:
            falha("[Sobreposicao] salvar a arvore", erro)
            salvou = False
        if not salvou:
            # a oferta continua (da para tentar de novo)
            self.app.status("Não deu para salvar a árvore agora.")
            return
        self._arvore_ignorada = o["chave"]
        self._arvore = None
        self.after(150, self.desenhar)

    def ignorar_arvore(self):
        if self._arvore:
            self._arvore_ignorada = self._arvore["chave"]
        self._arvore = None
        self.desenhar()

    def _conferir_arvore(self, area):
        """Print so da janela do jogo; le a arvore do Despertar se a tela
        dela estiver aberta. Nas outras telas so o teste barato dos 9
        losangos (e so a cada 2 ciclos). Um erro aqui nao para as outras
        leituras do ciclo."""
        try:
            self._ler_arvore_na_tela(area)
        except Exception as erro:
            falha("[Sobreposicao] arvore", erro)

    def _ler_arvore_na_tela(self, area):
        if not self.prefs.get("ler_status", True) or self.prefs.get("recolhida"):
            return
        caixa = caixa_do_jogo(area)
        if caixa is None:
            return
        if self._fora_da_arvore and self._arvore is None:
            self._vez_arvore += 1
            if self._vez_arvore % 2:
                return                      # fora da arvore: a cada 3,2 s
        try:
            import leitor_arvore
            img = self._print(caixa, importa=caixa_dos_losangos(area))
            e_a_arvore = leitor_arvore.pode_ser_a_arvore(img)
            if e_a_arvore:
                img = self._print(caixa)    # agora com a lista da direita
        except Exception as erro:
            falha("[Sobreposicao] print da arvore", erro)
            return
        if not e_a_arvore:
            self._fora_da_arvore = True
            self._ultimo_print_arvore = None
            self._ultima_arvore = None
            self._ia_tentada = False
            self._leituras_arvore = []
            self._sem_lista_seguidas = 0
            self._aplicar_arvore(None, None)
            return
        self._fora_da_arvore = False
        self._vez_arvore = 0
        rgb = np_da_tela(img)
        assinatura = hash(rgb.tobytes())
        if assinatura == self._ultimo_print_arvore:
            return
        if self._arvore_ocupada:
            return
        self._arvore_ocupada = True
        self._ultimo_print_arvore = assinatura

        tamanho_print = img.size

        def trabalho():
            import leitor_arvore
            leitura = leitor_arvore.ler_arvore(rgb)
            diagnosticar_arvore(rgb, tamanho_print, leitura)
            return leitura

        def ao_terminar(ok, leitura):
            self._arvore_ocupada = False
            if not ok:
                return
            if leitura is None:
                return
            if leitura.get("sem_lista"):
                self._sem_lista_seguidas += 1
                if (self._sem_lista_seguidas >= 3 and not self._ia_tentada
                        and getattr(self.app, "supabase", None)):
                    self._ia_tentada = True
                    self._arvore_ocupada = True

                    def trabalho_ia():
                        import leitor_arvore, leitor_ia
                        linhas = leitor_ia.ler_lista_ia(
                            self.app.supabase, leitor_arvore.recorte_da_lista(rgb))
                        if linhas is None:
                            return None
                        return leitor_arvore.ler_arvore(rgb, linhas=linhas)

                    def ao_terminar_ia(ok2, leitura2):
                        self._arvore_ocupada = False
                        if not ok2:
                            return
                        if leitura2 is not None and leitura2.get("sem_lista"):
                            leitura2 = None
                        self._ultima_arvore = leitura2
                        # a IA ja confirmou: nao precisa repetir
                        self._aplicar_arvore(leitura2, leitura2)

                    try:
                        self.app._em_segundo_plano(trabalho_ia, ao_terminar_ia)
                    except Exception:
                        self._arvore_ocupada = False
                        raise
                    return
                return
            import votacao_arvore
            self._sem_lista_seguidas = 0
            self._leituras_arvore.append(leitura)
            self._leituras_arvore = self._leituras_arvore[-6:]
            junta = votacao_arvore.juntar(self._leituras_arvore)
            if junta is not None and (votacao_arvore.confirmada(junta)
                                      or len(self._leituras_arvore) >= 6):
                self._ultima_arvore = junta
                self._aplicar_arvore(junta, junta)
            return

        try:
            self.app._em_segundo_plano(trabalho, ao_terminar)
        except Exception:
            self._arvore_ocupada = False
            raise

    def _aplicar_arvore(self, leitura, anterior):
        if leitura is not None and leitura.get("sem_lista"):
            leitura = None
        import arvore_despertar
        chave = (None if leitura is None else
                 (arvore_despertar.juntar(leitura["nucleos"]), leitura["libertacao_aberta"]))
        if self._arvore is not None:
            # histerese: a oferta mostrada so some com 2 leituras seguidas
            # que nao a confirmam (o painel crescendo, um floco de neve)
            if chave == self._arvore["chave"]:
                self._arvore_falhas = 0
            else:
                self._arvore_falhas += 1
        if leitura is None or leitura != anterior:
            # fora da tela, leitura que nao vale ou que ainda nao se repetiu
            if self._arvore is not None and self._arvore_falhas >= 2:
                self._arvore = None
                self.desenhar()
            return
        oferta = (None if chave == self._arvore_ignorada
                  else comparar_arvore(leitura, self._dados()))
        if oferta is not None:
            oferta["chave"] = chave
        if oferta != self._arvore:
            self._arvore = oferta
            self._arvore_falhas = 0
            self.desenhar()

    def _conferir_status(self, area):
        """Fase 2: print so da area do painel Status; le se ele esta aberto."""
        if not self.prefs.get("ler_status", True) or self.prefs.get("recolhida"):
            return
        caixa = caixa_do_status(area)
        if caixa is None:
            return
        try:
            import numpy as np
            import leitor_status
            x, y, w, h = AREA_DO_STATUS
            recorte = np.asarray(leitor_status.para_1080(
                self._print(caixa), (w, h)).convert("RGB"))
        except Exception as erro:
            falha("[Sobreposicao] print da area do Status", erro)
            return
        assinatura = hash(recorte.tobytes())
        if assinatura == self._ultimo_recorte:
            # a tela nao mudou: nao le de novo (e isso confirma a leitura)
            leitura = anterior = self._ultima_leitura
        else:
            self._ultimo_recorte = assinatura
            leitura = None
            if tem_ataque_total(recorte):
                import leitor_status
                leitura = leitor_status.ler_status(recorte)
            anterior, self._ultima_leitura = self._ultima_leitura, leitura
        if leitura is None:
            if self._leitura is not None:
                self._leitura = None                # o painel Status fechou
                self.desenhar()
            return
        # so mostra quando a leitura se repete (a janela parou de animar),
        # mudou algo e nao foi ignorada/salva
        if leitura != anterior or tuple(sorted(leitura.items())) == self._ignorada:
            return
        if not any(m for *_x, m in diferencas(leitura, self._dados())):
            return
        if leitura != self._leitura:
            self._leitura = leitura
            self.desenhar()

    def _ajustar(self, altura):
        self.canvas.configure(width=LARGURA, height=altura)
        self._altura = altura
        self._posicionar(forcar=True)

    def _ao_sair(self):
        self.attributes("-alpha", OPACIDADE_PARADA)
        self.canvas.configure(cursor="")

    # ------------------------------------------------------------ acoes --
    def andar(self, passo):
        nomes = self._nomes()
        if not nomes:
            return
        indice = nomes.index(self.nome) if self.nome in nomes else -passo
        self.nome = nomes[(indice + passo) % len(nomes)]
        self._andar, self._previa = {}, None
        self._ultima_leitura = None          # le de novo para o novo personagem
        self._ultimo_recorte = None
        self._leitura = None
        self._esquecer_arvore()
        self.prefs["personagem"] = self.nome
        salvar_prefs(self.prefs)
        self.desenhar()

    def fixar_aqui(self):
        """O painel passa a abrir sempre onde esta agora (guardado pelo canto
        do jogo mais perto dele)."""
        pos = posicao_atual(self.prefs)
        area = area_do_jogo(getattr(self, "_jogo", None))
        if area is not None:
            altura = getattr(self, "_altura", 100)
            pos = posicao_pelo_canto(area, LARGURA, altura,
                                     *posicao_na_tela(area, LARGURA, altura, pos))
        self.prefs["fixa"] = dict(pos)
        self.prefs["posicao"] = dict(self.prefs["fixa"])
        salvar_prefs(self.prefs)
        self.desenhar()

    def soltar_posicao_fixa(self):
        """Volta a abrir onde ficou por ultimo."""
        self.prefs.pop("fixa", None)
        salvar_prefs(self.prefs)
        self.desenhar()

    def recolher(self):
        self.prefs["recolhida"] = not self.prefs.get("recolhida")
        salvar_prefs(self.prefs)
        self.desenhar()

    def alternar(self, chave):
        """Marca/desmarca a dungeon (salva na hora, como no card)."""
        from card_personagem import _verdadeiro
        dados = self._dados() or {}
        feito = _verdadeiro((dados.get("semanais") or {}).get(chave))
        self._previa = None
        if chave in ("void4", "void123") and not feito:
            # ja com o andar da etiqueta (sem a janela 1F/2F/3F)
            try:
                self.app.marcar_void_com_andar(self.nome, chave,
                                               self._andar.get(chave, ANDAR_INICIAL))
            except Exception as erro:
                falha("[Sobreposicao] marcar o Void", erro)
            self._andar.pop(chave, None)
            self.after(150, self.desenhar)
            return
        try:
            janela = self.app.alternar_semanal(self.nome, chave)
            if janela is not None and hasattr(janela, "attributes"):
                # os andares do Void: por cima do jogo, ao lado do painel
                janela.attributes("-topmost", True)
                hwnd = _hwnd_de(janela)
                self._janelinhas = [hwnd]
                self._acertar_captura(hwnd)
                janela.geometry(f"+{max(0, self.winfo_x() - 400)}+{self.winfo_y()}")
        except Exception as erro:
            falha("[Sobreposicao] marcar a dungeon", erro)
        self.after(150, self.desenhar)

    def _comecar_arrasto(self, e):
        area = area_do_jogo(self._jogo)
        if area is None:
            return
        xy = posicao_na_tela(area, LARGURA, getattr(self, "_altura", 100),
                             posicao_atual(self.prefs))
        self._arrasto = (e.x_root, e.y_root) + xy

    def _arrastar(self, e):
        if not self._arrasto:
            return
        area = area_do_jogo(self._jogo)
        if area is None:
            return
        mx, my, x, y = self._arrasto
        self.prefs["posicao"] = posicao_pelo_canto(
            area, LARGURA, getattr(self, "_altura", 100),
            x + (e.x_root - mx), y + (e.y_root - my))
        self._posicionar(forcar=True)

    def _soltar(self, _e):
        if self._arrasto:
            self._arrasto = None
            salvar_prefs(self.prefs)

    # ------------------------------------------------ acompanhar o jogo --
    def _posicionar(self, forcar=False):
        area = area_do_jogo(self._jogo)
        if area is None:
            return
        x, y = posicao_na_tela(area, LARGURA, getattr(self, "_altura", 100),
                               posicao_atual(self.prefs))
        if forcar or (x, y) != getattr(self, "_xy", None):
            self._xy = (x, y)
            self.geometry(f"{LARGURA}x{getattr(self, '_altura', 100)}+{x}+{y}")

    def _acompanhar(self):
        """A cada 0,4 s: acha o jogo, mostra/esconde e segue a janela dele
        (posicao e titulo das janelas). Com a leitura na tela ligada (Minha
        conta), tira tambem prints so da janela do jogo, em memoria (nada e
        gravado em disco): a area do Status, o icone, os numeros da conta e
        a janela inteira para a arvore do Despertar."""
        try:
            self._ciclo += 1
            # procura o jogo a cada 2 s enquanto nao acha (ou se ele fechou)
            if (not self._jogo or area_do_jogo(self._jogo) is None) and \
                    self._ciclo % 5 == 1:
                self._jogo = achar_jogo()
            area = area_do_jogo(self._jogo)
            frente = em_primeiro_plano()
            aparecer = deve_aparecer(
                self._jogo, area, frente, pid_da_janela(frente) if frente else 0,
                os.getpid(), self._hwnd_do_app())
            # um print so da janela do jogo serve todas as leituras do ciclo
            self._area_do_ciclo, self._foto_do_ciclo = area, None
            if aparecer:
                assinatura = self._assinatura_dos_dados()
                if assinatura != self._assinatura or not self._visivel:
                    self._assinatura = assinatura
                    self.desenhar()
                if not self._visivel:
                    self.deiconify()
                    self.attributes("-topmost", True)
                    self._visivel = True
                self._posicionar()
                if self._ciclo % CICLOS_DO_STATUS == 0:
                    self._conferir_status(area)
                    self._conferir_arvore(area)
                    self._conferir_visual(area)
                if self._ciclo % CICLOS_DO_ICONE == 0:
                    self._conferir_personagem(area)
                    for chave in VALORES_DA_CONTA:
                        self._conferir_valor(area, chave)
            elif self._visivel:
                self.withdraw()
                self._visivel = False
        except tk.TclError:
            return                          # fechou
        except Exception as erro:
            falha("[Sobreposicao] acompanhar o jogo", erro)
        finally:
            # o print fica so na memoria e so durante o ciclo
            self._area_do_ciclo, self._foto_do_ciclo = None, None
        self._agendado = self.after(INTERVALO_MS, self._acompanhar)

    def _assinatura_dos_dados(self):
        """O retrato dos dados do personagem, para saber se o painel muda.

        Montar os dados filtra 4 tabelas (~10 ms) e isso rodava a cada
        0,4 s. Agora so remonta quando muda o personagem, a versao dos
        dados (cada edicao) ou as tabelas (recarga), e no maximo a cada 2 s
        mesmo sem mudanca (o que mudar por outro caminho aparece em 2 s)."""
        import time
        app = self.app
        chave = (self.nome, getattr(app, "_versao", None),
                 tuple(id(df) for df in (getattr(app, "dfs", None) or {}).values()))
        agora = time.monotonic()
        guardada = getattr(self, "_chave_dos_dados", None)
        if guardada and guardada[0] == chave and \
                agora - guardada[1] < SEGUNDOS_PARA_REMONTAR_OS_DADOS:
            return self._assinatura
        self._chave_dos_dados = (chave, agora)
        return repr(self._dados())

    # -------------------------------------- aparecer em prints e lives --
    def _aparece_na_captura(self):
        return bool(self.prefs.get("aparecer_captura", False))

    def _acertar_captura(self, hwnd):
        if self._aparece_na_captura():
            return dentro_da_captura(hwnd)
        return fora_da_captura(hwnd)

    def mudar_captura(self, aparecer):
        """A preferencia de Minha conta, com o painel ja aberto."""
        self.prefs["aparecer_captura"] = bool(aparecer)
        for hwnd in [self.hwnd] + self._janelinhas:
            if retangulo_da_janela(hwnd) is not None:
                self._acertar_captura(hwnd)

    def _painel_por_cima(self, caixa):
        """O painel (visivel na captura) cobre parte de `caixa`?"""
        if not self._aparece_na_captura():
            return False
        cantos = (retangulo_da_janela(h) for h in [self.hwnd] + self._janelinhas)
        return any(r is not None and _se_cruzam(r, caixa) for r in cantos)

    def _tirar_print(self, bbox, sem_painel):
        """O print da tela. `sem_painel`: esconde o painel da captura so
        neste instante (na tela da pessoa ele nao pisca)."""
        from PIL import ImageGrab
        escondidas = []
        try:
            if sem_painel:
                for hwnd in [self.hwnd] + self._janelinhas:
                    if retangulo_da_janela(hwnd) is not None and fora_da_captura(hwnd):
                        escondidas.append(hwnd)
                _esperar_quadro()
            return ImageGrab.grab(bbox=bbox, all_screens=True)
        finally:
            for hwnd in escondidas:
                dentro_da_captura(hwnd)

    def _print(self, caixa, importa=None):
        """O pedaco `caixa` (x1, y1, x2, y2 na tela) do print do jogo DESTE
        ciclo. Antes eram ate 4 prints por ciclo, e no Windows cada um copia
        a area de trabalho inteira antes de recortar; agora e um so, da
        janela do jogo, e as leituras recortam dele. Fora do ciclo (ou
        caixa fora do jogo): print direto, como antes.

        Com o painel aparecendo nas capturas: se ele cobre `importa` (o que
        vai ser lido; por padrao a caixa toda), o print sai sem ele."""
        coberto = self._painel_por_cima(importa or caixa)
        area = getattr(self, "_area_do_ciclo", None)
        jogo = caixa_do_jogo(area) if area else None
        if not jogo or not (jogo[0] <= caixa[0] and jogo[1] <= caixa[1]
                            and caixa[2] <= jogo[2] and caixa[3] <= jogo[3]):
            return self._tirar_print(caixa, coberto)
        foto = getattr(self, "_foto_do_ciclo", None)
        if foto is None or (coberto and not self._foto_sem_painel):
            foto = self._tirar_print(jogo, coberto)
            self._foto_do_ciclo, self._foto_sem_painel = foto, coberto
        gx, gy = jogo[0], jogo[1]
        return foto.crop((caixa[0] - gx, caixa[1] - gy,
                          caixa[2] - gx, caixa[3] - gy))

    def _hwnd_do_app(self):
        try:
            return _u32.GetParent(self.app.winfo_id()) if sys.platform == "win32" else 0
        except Exception:
            return 0

    def fechar(self):
        try:
            self.after_cancel(self._agendado)
        except Exception:
            pass
        try:
            self.destroy()
        except tk.TclError:
            pass


# ---------------------------------------------------- ligar / desligar ----
def ligar(app):
    """Abre o painel (e lembra neste PC)."""
    prefs = ler_prefs()
    prefs["ligada"] = True
    salvar_prefs(prefs)
    atual = getattr(app, "_sobreposicao", None)
    if atual is not None and atual.winfo_exists():
        return atual
    app._sobreposicao = Sobreposicao(app, prefs)
    return app._sobreposicao


def desligar(app):
    prefs = ler_prefs()
    prefs["ligada"] = False
    salvar_prefs(prefs)
    atual = getattr(app, "_sobreposicao", None)
    if atual is not None:
        atual.fechar()
    app._sobreposicao = None


def ligada():
    return bool(ler_prefs().get("ligada"))


def aparecer_na_captura(app, aparecer):
    """Liga/desliga o painel nos prints e lives (vale na hora e fica
    guardado neste PC)."""
    prefs = ler_prefs()
    prefs["aparecer_captura"] = bool(aparecer)
    salvar_prefs(prefs)
    atual = getattr(app, "_sobreposicao", None)
    try:
        if atual is not None and atual.winfo_exists():
            atual.mudar_captura(aparecer)
    except tk.TclError:
        pass


def onde_comeca(prefs=None):
    """Texto para Minha conta: onde o painel abre."""
    prefs = ler_prefs() if prefs is None else prefs
    fixa = posicao_valida(prefs.get("fixa") or {})
    if not fixa:
        return "Começa onde ficou por último (arraste e aperte 📌 para fixar)."
    return f"Começa na posição fixada ({NOMES_DOS_CANTOS[fixa['canto']]})."


def soltar_posicao_fixa(app):
    """Tira a posicao fixada (no painel aberto, ou so no arquivo)."""
    atual = getattr(app, "_sobreposicao", None)
    try:
        if atual is not None and atual.winfo_exists():
            atual.soltar_posicao_fixa()
            return
    except tk.TclError:
        pass
    prefs = ler_prefs()
    prefs.pop("fixa", None)
    salvar_prefs(prefs)
