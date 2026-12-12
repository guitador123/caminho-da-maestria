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
        self.semanais[chave] = "Verdadeiro"
        return True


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
