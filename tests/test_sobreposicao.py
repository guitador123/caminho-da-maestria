"""Sobreposicao no jogo (Fase 1, painel A)."""

import pytest

import sobreposicao as so


@pytest.mark.parametrize("jogo, dx, dy, esperado", [
    ((0, 0, 1920, 1080), -16, 140, (1634, 140)),        # canto direito
    ((2560, 0, 1920, 1080), -16, 140, (4194, 140)),     # jogo no 2o monitor
    ((100, 50, 1280, 720), -2000, 140, (100, 190)),     # nao sai pela esquerda
    ((0, 0, 1920, 1080), 500, 5000, (1650, 1020)),      # nem pela direita/baixo
])
def test_painel_fica_em_cima_do_jogo(jogo, dx, dy, esperado):
    assert so.posicao_do_painel(jogo, 270, dx, dy) == esperado


@pytest.mark.parametrize("frente, pid_frente, aparece", [
    (111, 999, True),       # o jogo na frente
    (555, 42, True),        # uma janelinha nossa (os andares do Void)
    (777, 42, False),       # o app principal na frente
    (333, 999, False),      # outro programa
])
def test_so_aparece_com_o_jogo_na_frente(frente, pid_frente, aparece):
    assert so.deve_aparecer(111, (0, 0, 1920, 1080), frente, pid_frente,
                            42, 777) is aparece


def test_sem_jogo_ou_minimizado_nao_aparece():
    assert so.deve_aparecer(None, None, 111, 999, 42, 777) is False
    assert so.deve_aparecer(111, None, 111, 999, 42, 777) is False


def test_titulo_da_janela_do_jogo():
    assert so.TITULO_DO_JOGO.match("GrandChase v.1.102.21")
    assert so.TITULO_DO_JOGO.match("Grand Chase")
    assert not so.TITULO_DO_JOGO.match("Caminho da Maestria - Grand Chase")


def test_preferencias_deste_pc(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert so.ligada() is False                      # padrao: desligada
    prefs = so.ler_prefs()
    prefs.update(ligada=True, personagem="Ereb", dx=-40)
    so.salvar_prefs(prefs)
    assert so.ligada() is True
    assert so.ler_prefs()["personagem"] == "Ereb"
    assert so.ler_prefs()["dy"] == 140                # o que faltar vem do padrao


class _Card:
    def __init__(self, nome):
        self.dados = {"nome": nome}


class _App:
    def __init__(self, raiz):
        self.raiz = raiz
        self.cards_personagem = [_Card("Ai"), _Card("Ereb")]
        self.ultimo_personagem_missao = "Ereb"
        self.marcadas = []
        self.semanais = {"void4": "Verdadeiro"}

    def _dados_personagem(self, nome):
        return {"nome": nome, "poder": 1300406, "ataque": 36444,
                "ataque_especial": 22065, "critico": 120.91,
                "dano_critico": 938.09, "semanais": dict(self.semanais)}

    def status(self, _texto):
        pass

    def alternar_semanal(self, nome, chave):
        self.marcadas.append((nome, chave))
        self.semanais[chave] = ("Falso" if self.semanais.get(chave) == "Verdadeiro"
                                else "Verdadeiro")
        return True

    # Void com andar (12/12)
    andares = None

    def andar_marcado(self, nome, chave):
        return (self.andares or {}).get(chave)

    def marcar_void_com_andar(self, nome, chave, andar):
        self.andares = {**(self.andares or {}), chave: andar}
        self.semanais[chave] = "Verdadeiro"
        self.marcadas.append((nome, chave, andar))
        return True

    def trocar_andar_void(self, nome, chave, andar):
        self.marcadas.append(("trocar", chave, andar))
        self.andares[chave] = andar
        return True

    def contador_void(self, nome, chave):
        return ("Void Apocalipse" if chave == "void4" else "Void Unificado"), 20


def test_painel_desenha_e_o_clique_marca_a_dungeon(raiz, tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    app = _App(raiz)
    painel = so.Sobreposicao(raiz, so.ler_prefs())
    painel.app = app
    try:
        painel.nome = painel._personagem_inicial()
        assert painel.nome == "Ereb"                  # o ultimo usado
        painel.desenhar()
        textos = " ".join(painel.canvas.itemcget(i, "text")
                          for i in painel.canvas.find_all()
                          if painel.canvas.type(i) == "text")
        assert "Ereb" in textos and "Ataque Total 1.300.406" in textos
        assert "SEMANAIS  1/7" in textos and "Terra do Julgamento" in textos
        painel.alternar("caminhoabissal")
        assert app.marcadas == [("Ereb", "caminhoabissal")]
        painel.andar(1)
        assert painel.nome == "Ai" and so.ler_prefs()["personagem"] == "Ai"
        painel.recolher()
        assert so.ler_prefs()["recolhida"] is True
    finally:
        painel.fechar()


# ----------------------------------------------- fase 2: status na tela --
def test_area_do_status_na_proporcao_16_9():
    assert so.caixa_do_status((0, 0, 1920, 1080)) == (50, 690, 455, 1000)
    assert so.caixa_do_status((2560, 0, 1920, 1080)) == (2610, 690, 3015, 1000)
    assert so.caixa_do_status((0, 0, 1280, 720)) == (33, 460, 303, 667)
    assert so.caixa_do_status((0, 0, 2560, 1440)) == (67, 920, 607, 1333)
    assert so.caixa_do_status((0, 0, 1024, 768)) is None        # 4:3
    assert so.caixa_do_status(None) is None


def test_diferencas_para_o_que_esta_no_app():
    leitura = {"ataque_total": 1300406, "ataque": 36444, "ataque_especial": 22065,
               "critico": 120.91, "dano_critico": 938.09, "dano_costas": None}
    atual = {"poder": 1290000, "ataque": 36444, "ataque_especial": 0,
             "critico": 121.0, "dano_critico": 938.09}
    linhas = so.diferencas(leitura, atual)
    assert linhas[0] == ("Ataque Total", "1.300.406", "+10.406", True)
    assert linhas[1][2:] == ("igual", False)
    assert linhas[2][2] == "novo"
    assert linhas[3] == ("Acerto Crítico", "120,91%", "−0,09%", True)
    assert len(linhas) == 5                          # o Costas cortado fica de fora


def _recorte(nome):
    import numpy as np
    from PIL import Image
    import os
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    im = Image.open(os.path.join(raiz, "tests", "dados", "bot_discord", nome)).convert("RGB")
    return im


def test_status_na_tela_aparece_salva_e_ignora(raiz, tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    from PIL import ImageGrab
    tela = {"img": _recorte("status_ereb_verde.png")}
    monkeypatch.setattr(ImageGrab, "grab", lambda bbox=None, all_screens=False: tela["img"])
    app = _App(raiz)
    dados_antigos = app._dados_personagem
    # no app o Ereb ainda esta com o Ataque Total antigo
    app._dados_personagem = lambda n: {**dados_antigos(n), "poder": 1290000}
    salvos = []
    monkeypatch.setattr(so, "aplicar_no_app",
                        lambda a, nome, leitura: salvos.append((nome, leitura)) or True)
    painel = so.Sobreposicao(raiz, so.ler_prefs())
    painel.app = app
    painel.nome = "Ereb"
    jogo = (0, 0, 1920, 1080)
    try:
        painel._conferir_status(jogo)
        assert painel._leitura is None               # 1a vez: espera confirmar
        painel._conferir_status(jogo)                # mesma tela: confirma
        assert painel._leitura["ataque_total"] == 1300406
        textos = " ".join(painel.canvas.itemcget(i, "text") for i in painel.canvas.find_all()
                          if painel.canvas.type(i) == "text")
        assert "STATUS NA TELA → Ereb" in textos and "1.300.406" in textos
        painel.salvar_leitura()
        assert salvos and salvos[0][0] == "Ereb"
        assert painel._leitura is None
        painel._conferir_status(jogo)                # a mesma leitura nao volta
        assert painel._leitura is None
        # outra tela (sem o painel Status): nada aparece
        tela["img"] = so.Image.new("RGB", (405, 310), (20, 24, 36))
        painel._conferir_status(jogo)
        painel._conferir_status(jogo)
        assert painel._leitura is None
        # desligado em Minha conta: nem tira o print
        painel.prefs["ler_status"] = False
        monkeypatch.setattr(ImageGrab, "grab", lambda **k: 1 / 0)
        painel._conferir_status(jogo)
    finally:
        painel.fechar()


def test_aplicar_no_app_grava_e_salva(raiz):
    import pandas as pd
    from config_app import ABA_GERAL

    class App:
        usar_supabase = True
        def __init__(self):
            self.dfs = {ABA_GERAL: pd.DataFrame({
                "Nome": ["Ereb", "Ai"], "Poder": [1, 2], "Ataque": [1, 2],
                "Ataque Especial": [1, 2], "Acerto Crítico %": [1.0, 2.0],
                "Dano Crítico %": [1.0, 2.0], "Dano nas Costas %": [5.0, 6.0]})}
            self.feito = []
        def _marcar_modificado(self): self.feito.append("modificado")
        def _atualizar_card(self, n): self.feito.append(f"card {n}")
        def salvar_supabase(self): self.feito.append("salvar")
        def status(self, t): self.feito.append(t)

    app = App()
    leitura = {"ataque_total": 1300406, "ataque": 36444, "ataque_especial": 22065,
               "critico": 120.91, "dano_critico": 938.09, "dano_costas": None}
    assert so.aplicar_no_app(app, "Ereb", leitura) is True
    df = app.dfs[ABA_GERAL]
    ereb = df[df["Nome"] == "Ereb"].iloc[0]
    assert ereb["Poder"] == 1300406 and ereb["Acerto Crítico %"] == 120.91
    assert ereb["Dano nas Costas %"] == 5.0          # cortado: fica o do app
    assert df[df["Nome"] == "Ai"].iloc[0]["Poder"] == 2
    assert app.feito[:3] == ["modificado", "card Ereb", "salvar"]


# ------------------------------------------- fase 3: qual personagem ----
def test_icone_do_jogo_troca_o_personagem_e_ensina(raiz, tmp_path, monkeypatch):
    import numpy as np
    from PIL import Image, ImageGrab
    import os
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    raiz_proj = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    zero = Image.open(os.path.join(raiz_proj, "assets", "hud", "zero.png")).convert("RGB")
    desconhecido = Image.new("RGB", (40, 40), (120, 30, 30))
    tela = {"icone": zero}
    monkeypatch.setattr(ImageGrab, "grab",
                        lambda bbox=None, all_screens=False: tela["icone"])
    app = _App(raiz)
    app.cards_personagem.append(_Card("Zero"))
    painel = so.Sobreposicao(raiz, so.ler_prefs())
    painel.app = app
    painel.nome = "Ai"
    jogo = (0, 0, 1920, 1080)
    try:
        painel._conferir_personagem(jogo)
        assert painel.nome == "Zero" and painel._detectado == "Zero"
        assert so.ler_prefs()["personagem"] == "Zero"
        # as setas continuam livres: o icone igual nao puxa de volta
        painel.andar(1)
        painel._conferir_personagem(jogo)
        assert painel.nome != "Zero"
        # icone que nao conhece: depois de repetir, oferece ensinar
        tela["icone"] = desconhecido
        painel.nome = "Ereb"
        painel._conferir_personagem(jogo)
        painel._conferir_personagem(jogo)
        assert painel._detectado is None
        assert painel.canvas.find_withtag("ensinar")
        painel.ensinar_icone()
        assert painel._detectado == "Ereb"
        import identificar_personagem as ip
        assert ip.identificar(np.asarray(desconhecido)) == "Ereb"
        # fora de 16:9 nem tira o print
        monkeypatch.setattr(ImageGrab, "grab", lambda **k: 1 / 0)
        painel._conferir_personagem((0, 0, 1024, 768))
    finally:
        painel.fechar()



# ----------------------------------------- Void com andar (12/12) -------
def test_proximo_andar():
    assert [so.proximo_andar(a) for a in ("3F", "1F", "2F", "x")] == ["1F", "2F", "3F", "3F"]


def _textos(painel):
    return " ".join(painel.canvas.itemcget(i, "text") for i in painel.canvas.find_all()
                    if painel.canvas.type(i) == "text")


def test_botao_direito_escolhe_e_o_esquerdo_marca_com_o_andar(raiz, tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    app = _App(raiz)
    app.semanais = {}
    painel = so.Sobreposicao(raiz, so.ler_prefs())
    painel.app = app
    painel.nome = "Ereb"
    try:
        painel.desenhar()
        assert "3F +10" in _textos(painel)                  # comeca em 3F
        painel.trocar_andar("void4")                        # botao direito
        assert painel._andar["void4"] == "1F"
        assert "Void 4 · 1F: +4" in _textos(painel)
        assert "Void Apocalipse: 20 → 24" in _textos(painel)
        assert app.marcadas == []                           # so escolheu
        painel.trocar_andar("void4")
        painel.alternar("void4")                            # botao esquerdo
        assert app.marcadas == [("Ereb", "void4", "2F")]    # sem a janela
        painel.desenhar()
        assert "2F +8" in _textos(painel)                   # o andar marcado
        # ja marcado: o botao direito troca no app (2F -> 3F)
        painel.trocar_andar("void4")
        assert app.marcadas[-1] == ("trocar", "void4", "3F")
        assert "Void 4: 2F → 3F · salvo" in _textos(painel)
        # esquerdo num Void marcado desmarca (o caminho de sempre)
        painel.alternar("void4")
        assert app.marcadas[-1] == ("Ereb", "void4")
        # trocar de personagem volta para 3F
        painel.trocar_andar("void123")
        painel.andar(1)
        assert painel._andar == {} and painel._previa is None
        # a linha do Void tem o botao direito ligado
        assert painel.canvas.tag_bind("dg_void4", "<Button-3>")
        assert not painel.canvas.tag_bind("dg_caminhoabissal", "<Button-3>")
    finally:
        painel.fechar()


# ---------------------------------------------- Level Chaser (12/12) ----
def test_caixa_do_nivel_na_proporcao():
    assert so.caixa_do_nivel((0, 0, 1920, 1080)) == (75, 1012, 330, 1048)
    assert so.caixa_do_nivel((0, 0, 1280, 720)) == (50, 675, 220, 699)
    assert so.caixa_do_nivel((0, 0, 1024, 768)) is None


def test_level_chaser_do_jogo_aparece_e_salva(raiz, tmp_path, monkeypatch):
    import os
    from PIL import Image, ImageGrab
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    raiz_proj = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    tela = {"img": Image.open(os.path.join(raiz_proj, "tests", "dados", "nivel",
                                           "460.png")).convert("RGB")}
    monkeypatch.setattr(ImageGrab, "grab", lambda bbox=None, all_screens=False: tela["img"])
    app = _App(raiz)
    app.nivel_chaser = 448
    salvos = []
    app.definir_nivel_chaser = lambda v: (salvos.append(v), setattr(app, "nivel_chaser", v))
    painel = so.Sobreposicao(raiz, so.ler_prefs())
    painel.app = app
    painel.nome = "Ereb"
    jogo = (0, 0, 1920, 1080)
    try:
        painel.desenhar()
        assert "Lv. Chaser 448" in _textos(painel)
        painel._conferir_nivel(jogo)
        assert painel._nivel_lido is None            # espera repetir
        painel._conferir_nivel(jogo)
        assert painel._nivel_lido == 460
        assert "LEVEL CHASER NO JOGO" in _textos(painel) and "no app: 448" in _textos(painel)
        painel.salvar_nivel()
        assert salvos == [460]
        painel._conferir_nivel(jogo)
        painel._conferir_nivel(jogo)
        assert painel._nivel_lido is None            # agora igual ao app
        # outro valor ignorado nao volta
        app.nivel_chaser = 100
        painel._conferir_nivel(jogo)
        painel.ignorar_nivel() if painel._nivel_lido else None
        painel._nivel_lido = 460
        painel.ignorar_nivel()
        painel._conferir_nivel(jogo)
        painel._conferir_nivel(jogo)
        assert painel._nivel_lido is None
    finally:
        painel.fechar()



def test_colecao_do_jogo_aparece_e_salva(raiz, tmp_path, monkeypatch):
    import os
    from PIL import Image, ImageGrab
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    raiz_proj = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    total = Image.open(os.path.join(raiz_proj, "tests", "dados", "colecao_total",
                                    "1501.png")).convert("RGB")
    vazio = Image.new("RGB", (40, 18), (20, 24, 36))
    # o "print" da area do painel grande traz o 1501; o resto, nada
    monkeypatch.setattr(ImageGrab, "grab", lambda bbox=None, all_screens=False:
                        total if bbox == (1250, 330, 1334, 370) else vazio)
    app = _App(raiz)
    app.nivel_chaser, app.colecao_cartas = 460, 1480
    salvos = []
    app.definir_colecao_cartas = lambda v: (salvos.append(v), setattr(app, "colecao_cartas", v))
    app.definir_nivel_chaser = lambda v: salvos.append(("nivel", v))
    painel = so.Sobreposicao(raiz, so.ler_prefs())
    painel.app = app
    painel.nome = "Ereb"
    jogo = (0, 0, 1920, 1080)
    try:
        painel.desenhar()
        assert "Lv. Chaser 460  ·  Coleção 1.480" in _textos(painel)
        for _ in range(2):
            for chave in so.VALORES_DA_CONTA:
                painel._conferir_valor(jogo, chave)
        assert painel._lido.get("colecao") == 1501 and painel._lido.get("nivel") is None
        assert "COLEÇÃO NO JOGO" in _textos(painel) and "no app: 1480" in _textos(painel)
        painel.salvar_valor("colecao")
        assert salvos == [1501]
        painel._conferir_valor(jogo, "colecao")
        painel._conferir_valor(jogo, "colecao")
        assert painel._lido.get("colecao") is None        # agora igual ao app
    finally:
        painel.fechar()


def test_void_com_40_vira_botao_e_tira_40(raiz, tmp_path, monkeypatch):
    """Void Unificado/Apocalipse no 40 (12/12): o numero vira botao."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    app = _App(raiz)
    app.contadores = {"vazio_uni": 46, "vazio_apo": 39}
    app.pendentes = []
    app.cliques = []
    base = app._dados_personagem
    app._dados_personagem = lambda nome: {**base(nome), **app.contadores}
    app.void40_pendentes = lambda nome: list(app.pendentes)

    def clicar(nome, coluna, desfazer=False):
        app.cliques.append((nome, coluna, desfazer))
        app.contadores[coluna] += 40 if desfazer else -40
        app.pendentes = [] if desfazer else [coluna]
        return True
    app.clicar_void40 = clicar
    painel = so.Sobreposicao(raiz, so.ler_prefs())
    painel.app = app
    try:
        painel.nome = "Ai"
        painel.desenhar()
        c = painel.canvas
        assert c.find_withtag("v40_vazio_uni")          # 46: botao
        assert not c.find_withtag("v40_vazio_apo")      # 39: so o numero
        assert "Unificado" in _textos(painel) and "39" in _textos(painel)
        painel.usar_void40("vazio_uni")
        raiz.update()
        assert app.cliques == [("Ai", "vazio_uni", False)]
        assert app.contadores["vazio_uni"] == 6
        assert c.find_withtag("v40_vazio_uni")          # agora: Desfazer
        painel.usar_void40("vazio_uni", True)
        raiz.update()
        assert app.contadores["vazio_uni"] == 46
    finally:
        painel.fechar()
