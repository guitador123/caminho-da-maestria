"""Bot do Discord (item 26): leitura do print, conferencia, comandos e app.

A logica pura da Edge Function (supabase/functions/bot-discord/index.ts) e
testada rodando o proprio arquivo no Node (que ja entende TypeScript simples).
"""

import json
import os
import re
import shutil
import struct
import subprocess
import sys

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUNCAO = os.path.join(RAIZ, "supabase", "functions", "bot-discord", "index.ts")
sys.path.insert(0, os.path.join(RAIZ, "scripts"))


def _node(codigo):
    """Roda `codigo` (JS) com o modulo da funcao em `m`; devolve o JSON."""
    node = shutil.which("node")
    if not node:
        pytest.skip("sem Node para testar a Edge Function")
    url = "file:///" + FUNCAO.replace("\\", "/")
    script = (f"const m = await import({json.dumps(url)});\n"
              f"const r = await (async () => {{ {codigo} }})();\n"
              "console.log(JSON.stringify(r));")
    saida = subprocess.run([node, "--input-type=module", "-e", script],
                           capture_output=True, text=True, encoding="utf-8",
                           timeout=60)
    if saida.returncode != 0 and "ERR_UNKNOWN_FILE_EXTENSION" in saida.stderr:
        pytest.skip("este Node nao roda .ts")
    assert saida.returncode == 0, saida.stderr
    return json.loads(saida.stdout.strip().splitlines()[-1])


# os 2 prints de exemplo (Uno e Zero), como o modelo devolveria
UNO = {"tela_de_status": True, "ataque_total": 1909713, "ataque": 45368,
       "ataque_especial": 31658, "critico": 120.52, "dano_critico": 1074.6,
       "dano_costas": None}
ZERO = {"tela_de_status": True, "ataque_total": 1344318, "ataque": 40593,
        "ataque_especial": 23038, "critico": 102.68, "dano_critico": 946.13,
        "dano_costas": None}


@pytest.mark.parametrize("bruta, esperado", [
    (UNO, {**UNO}), (ZERO, {**ZERO}),
])
def test_leitura_dos_prints_de_exemplo(bruta, esperado):
    r = _node(f"return m.validarLeitura({json.dumps(bruta)});")
    esperado.pop("tela_de_status")
    assert r == {"valores": esperado}


def test_costas_cortado_mantem_o_do_app_e_o_resto_e_obrigatorio():
    r = _node(f"""
        const sem = m.colunasParaGravar(m.validarLeitura({json.dumps(UNO)}).valores);
        const faltando = m.validarLeitura({{...{json.dumps(UNO)}, ataque: null}});
        const outra = m.validarLeitura({{...{json.dumps(UNO)}, tela_de_status: false}});
        return {{sem, faltando, outra}};""")
    assert r["sem"] == {"poder": 1909713, "ataque": 45368,
                        "ataque_especial": 31658, "critico": 120.52,
                        "dano_critico": 1074.6}         # sem dano_costas
    assert "Ataque" in r["faltando"]["erro"]
    assert "Status" in r["outra"]["erro"]


@pytest.mark.parametrize("tipo, valor, lido", [
    ("inteiro", "1.909.713", 1909713), ("inteiro", "1909713", 1909713),
    ("inteiro", 45368, 45368), ("inteiro", "abc", None), ("inteiro", "0", None),
    ("inteiro", 12.5, None),
    ("percentual", "120,52", 120.52), ("percentual", "120.52%", 120.52),
    ("percentual", "1.074,60", 1074.6), ("percentual", "35,259", 35.25),
    ("percentual", 1074.6, 1074.6), ("percentual", "-3", None),
    ("percentual", "doze", None), ("percentual", "", None),
])
def test_numeros_como_no_app(tipo, valor, lido):
    assert _node(f"return m.lerCampo({json.dumps(tipo)}, {json.dumps(valor)});") == lido


def test_conferencia_mostra_valor_diferenca_e_os_3_botoes():
    atuais = {"poder": 1897313, "ataque": 45368, "ataque_especial": 30758,
              "critico": 120.52, "dano_critico": 1071.5, "dano_costas": 92.57}
    r = _node(f"""
        const v = m.validarLeitura({json.dumps(UNO)}).valores;
        return m.montarConferencia("Uno", v, {json.dumps(atuais)},
                                   "11111111-2222-3333-4444-555555555555");""")
    texto = r["embeds"][0]["description"]
    assert "**Ataque Total:** 1.909.713  ·  +12.400" in texto
    assert "**Ataque:** 45.368  ·  igual" in texto
    assert "**Dano Crítico:** 1074,60%  ·  +3,10%" in texto
    assert "cortado no print (fica 92,57%)" in texto
    botoes = r["components"][0]["components"]
    assert [b["label"] for b in botoes] == ["Salvar", "Corrigir", "Cancelar"]
    assert botoes[0]["custom_id"] == "salvar:11111111-2222-3333-4444-555555555555"


def test_corrigir_abre_5_campos_preenchidos_e_le_de_volta():
    r = _node(f"""
        const v = m.validarLeitura({json.dumps(UNO)}).valores;
        const modal = m.montarModal("Uno", v, "x");
        const linhas = modal.components.map((l) => ({{type: 1,
            components: [{{custom_id: l.components[0].custom_id,
                           value: l.components[0].value}}]}}));
        linhas[1].components[0].value = "45.400";
        const ok = m.lerModal(linhas, v);
        linhas[3].components[0].value = "muito";
        const ruim = m.lerModal(linhas, v);
        return {{modal, ok, ruim}};""")
    campos = [l["components"][0] for l in r["modal"]["components"]]
    assert len(campos) == 5                            # limite do Discord
    assert [c["value"] for c in campos] == ["1.909.713", "45.368", "31.658",
                                            "120,52", "1074,60"]
    assert all(len(c["label"]) <= 45 for c in campos)
    assert r["ok"]["valores"]["ataque"] == 45400
    assert r["ok"]["valores"]["ataque_total"] == 1909713
    assert "Acerto Crítico" in r["ruim"]["erro"]


# ------------------------------------------------ leitura do print ------
DADOS = os.path.join(RAIZ, "tests", "dados", "bot_discord")


def _pixels(tmp_path, imagem):
    """Grava os pixels RGBA crus para o Node ler (largura, altura, dados)."""
    from PIL import Image
    if isinstance(imagem, str):
        imagem = Image.open(os.path.join(DADOS, imagem))
    imagem = imagem.convert("RGBA")
    destino = tmp_path / "print.rgba"
    destino.write_bytes(struct.pack("<II", *imagem.size) + imagem.tobytes())
    return str(destino)


def _ler(tmp_path, imagem):
    arquivo = _pixels(tmp_path, imagem)
    return _node(f"""
        const fs = await import("node:fs");
        const b = fs.readFileSync({json.dumps(arquivo)});
        return m.validarLeitura(m.lerStatusDosPixels(
            b.subarray(8), b.readUInt32LE(0), b.readUInt32LE(4)));""")


VALORES_ZERO = {k: v for k, v in ZERO.items() if k != "tela_de_status"}
VALORES_UNO = {k: v for k, v in UNO.items() if k != "tela_de_status"}
VALORES_EREB = {"ataque_total": 1300406, "ataque": 36444, "ataque_especial": 22065,
                "critico": 120.91, "dano_critico": 938.09, "dano_costas": None}


@pytest.mark.parametrize("arquivo, esperado", [
    ("status_zero.png", VALORES_ZERO),        # recorte do painel (calibracao)
    ("tela_cheia_zero.png", VALORES_ZERO),    # print inteiro 1920x1080 (JPG)
    # o Uno NAO entrou na calibracao: outros numeros, o critico em verde e
    # digitos (9, 0, 7) que nunca apareceram em laranja no Ataque Total
    ("status_uno.png", VALORES_UNO),
    # (07/12) o critico verde ao lado da lampada amarela: no print inteiro em
    # JPG ele nao era lido (a lampada subia o limiar e o JPG borra o verde)
    ("status_ereb_verde.png", VALORES_EREB),
    ("tela_cheia_ereb_verde.jpg", VALORES_EREB),
])
def test_le_os_numeros_do_print_sem_servico_externo(tmp_path, arquivo, esperado):
    assert _ler(tmp_path, arquivo) == {"valores": esperado}


def test_print_de_outro_tamanho_ou_de_outra_tela_e_recusado(tmp_path):
    from PIL import Image
    grande = Image.new("RGB", (1280, 720), (86, 105, 143))
    assert "1920x1080" in _ler(tmp_path, grande)["erro"]
    # do tamanho certo, mas sem o painel Status (sem a linha laranja)
    vazio = Image.new("RGB", (400, 300), (86, 105, 143))
    assert "Status" in _ler(tmp_path, vazio)["erro"]


def test_formato_pelos_primeiros_bytes_e_nao_pelo_discord():
    """Bug (07/12): o recorte do Win + Shift + S colado no Discord dava
    "O print precisa ser PNG ou JPG": o tipo informado pelo Discord nao
    batia. Agora vale o formato real do arquivo."""
    png = list(open(os.path.join(DADOS, "status_zero.png"), "rb").read(16))
    jpg = list(open(os.path.join(DADOS, "tela_cheia_ereb_verde.jpg"), "rb").read(16))
    webp = list(b"RIFF") + [16, 0, 0, 0] + list(b"WEBPVP8 ")
    r = _node(f"""return [{png}, {jpg}, {webp}, []].map((b) =>
        m.formatoDaImagem(new Uint8Array(b)));""")
    assert r == ["png", "jpeg", None, None]


def test_numero_lido_vira_valor():
    r = _node("""return [m.textoParaNumero("120.523%", true),
                        m.textoParaNumero("10.00%", true),
                        m.textoParaNumero("1344318", false),
                        m.textoParaNumero("13.44", false),
                        m.textoParaNumero("12%", true)];""")
    assert r == [120.52, 10, 1344318, None, None]


def test_modelos_cobrem_todos_os_digitos_e_a_calibracao_esta_em_dia():
    cars = _node("return [...new Set(m.MODELOS.map((x) => x.car))].sort();")
    assert cars == sorted("0123456789%")
    saida = subprocess.run([sys.executable, os.path.join(RAIZ, "tools",
                                                         "calibrar_bot_discord.py"),
                            "--conferir"], capture_output=True, text=True,
                           encoding="utf-8", timeout=120)
    assert saida.returncode == 0, saida.stdout + saida.stderr
    assert "iguais ao index.ts" in saida.stdout
    assert "iguais ao app" in saida.stdout          # src/modelos_digitos.json


# ------------------------------------------------- comandos no Discord ----
def test_status_tem_1_subcomando_por_personagem():
    from registrar_comandos_discord import LIMITE_SUBCOMANDOS, comandos
    from opcoes import PERSONAGENS
    vincular, status = comandos()
    assert vincular["name"] == "vincular"
    subs = status["options"]
    assert len(subs) == len(PERSONAGENS) <= LIMITE_SUBCOMANDOS
    for sub, nome in zip(subs, PERSONAGENS):
        assert sub["type"] == 1 and sub["name"] == nome.lower()
        assert re.fullmatch(r"[a-z0-9_-]{1,32}", sub["name"])
        assert len(sub["description"]) <= 100
        assert sub["options"][0]["type"] == 11          # o print (anexo)
        assert sub["options"][0]["required"] is True
    # a funcao reconhece todos os subcomandos e tem a mesma lista do app
    nomes = _node("return m.PERSONAGENS;")
    assert nomes == PERSONAGENS
    achados = _node("return m.PERSONAGENS.map((p) => "
                    "m.personagemDoSubcomando(p.toLowerCase()));")
    assert achados == PERSONAGENS
    assert _node('return m.personagemDoSubcomando("xyz");') is None


# --------------------------------------------------------------- app ------
class _Resp:
    def __init__(self, data):
        self.data = data


class _SbFalso:
    def __init__(self, linhas=None, codigo="482913", erro=None):
        self.linhas, self.codigo, self.erro = linhas or [], codigo, erro
        self.apagou = False

    def rpc(self, nome, _args):
        assert nome == "gerar_codigo_discord"
        return self

    def table(self, nome):
        assert nome == "discord_vinculos"
        if self.erro:
            raise RuntimeError(self.erro)
        return self

    def select(self, *_a):
        return self

    def delete(self):
        self.apagou = True
        return self

    def eq(self, *_a):
        return self

    def execute(self):
        return _Resp(self.codigo if not self.linhas and not self.apagou
                     else self.linhas)


def test_app_gera_codigo_e_le_o_vinculo():
    import supabase_db as db
    assert db.gerar_codigo_discord(_SbFalso(codigo="482913")) == "482913"
    with pytest.raises(RuntimeError):
        db.gerar_codigo_discord(_SbFalso(codigo="12"))
    assert db.discord_vinculado(
        _SbFalso(linhas=[{"discord_nome": "guilherme"}]), "u") == "guilherme"
    assert db.discord_vinculado(_SbFalso(linhas=[], codigo=[]), "u") == ""
    # sem o SQL do bot: None (o app mostra "ainda nao disponivel")
    assert db.discord_vinculado(
        _SbFalso(erro='relation "discord_vinculos" does not exist'), "u") is None
    sb = _SbFalso()
    assert db.desvincular_discord(sb, "u") == "" and sb.apagou


# ------------------------------- o app se atualiza quando o bot salva -----
class _SbAviso:
    def __init__(self, linhas=None, erro=None):
        self.linhas, self.erro = linhas or [], erro

    def table(self, _nome):
        return self

    def select(self, *_a):
        return self

    def eq(self, *_a):
        return self

    def execute(self):
        if self.erro:
            raise RuntimeError(self.erro)
        return _Resp(self.linhas)


def test_marca_da_ultima_gravacao_do_bot():
    import supabase_db as db
    sb = _SbAviso([{"ultima_gravacao": "2026-12-07T10:00:00Z",
                    "ultimo_personagem": "Uno"}])
    assert db.aviso_discord(sb, "u") == "2026-12-07T10:00:00Z|Uno"
    assert db.aviso_discord(_SbAviso([]), "u") == ""          # sem Discord
    assert db.aviso_discord(_SbAviso([{"ultima_gravacao": None}]), "u") == ""
    # SQL antigo (sem a coluna): None, e o app para de conferir
    assert db.aviso_discord(_SbAviso(
        erro="column discord_vinculos.ultima_gravacao does not exist"), "u") is None
    with pytest.raises(RuntimeError):                          # sem internet
        db.aviso_discord(_SbAviso(erro="ConnectError"), "u")


class _AppFalso:
    """So o que o DiscordMixin usa do app."""

    def __init__(self):
        import pandas as pd
        from app_discord import DiscordMixin
        from config_app import ABA_GERAL
        self.__class__ = type("App", (_AppFalso, DiscordMixin), {})
        geral = pd.DataFrame({"Nome": ["Uno", "Zero"], "Poder": [100, 200],
                              "Ataque": [10, 20], "Ataque Especial": [5, 6],
                              "Acerto Crítico %": [1.5, 2.5],
                              "Dano Crítico %": [3.0, 4.0],
                              "Dano nas Costas %": [9.0, 9.0]})
        self.dfs = {ABA_GERAL: geral}
        self.originals = {ABA_GERAL: geral.copy()}
        self.modified = False
        self.redesenhados, self.copias, self.avisos, self.agendados = [], [], [], []
        self.buscados = []

    def _atualizar_card(self, nome):
        self.redesenhados.append(nome)

    def _guardar_copia(self, pendente):
        self.copias.append(pendente)

    def status(self, texto):
        self.avisos.append(texto)

    def after(self, _ms, funcao):
        self.agendados.append(funcao)

    def _buscar_do_discord(self, nome):
        self.buscados.append(nome)


def test_so_uma_marca_nova_busca_o_personagem():
    app = _AppFalso()
    app._marca_discord = None
    app._marca_discord_lida(True, "t1|Uno")       # 1a leitura: so guarda
    app._marca_discord_lida(True, "t1|Uno")       # igual: nada
    assert app.buscados == []
    app._marca_discord_lida(True, "t2|Zero")      # o bot salvou o Zero
    assert app.buscados == ["Zero"]
    app._marca_discord_lida(False, None)          # sem internet: tenta depois
    assert len(app.agendados) == 4
    app._marca_discord_lida(True, None)           # SQL antigo: para
    assert len(app.agendados) == 4


def test_valores_do_bot_vao_para_o_card_e_para_os_originais():
    from config_app import ABA_GERAL
    app = _AppFalso()
    app.modified = True                           # outra edicao ainda nao salva
    app.dfs[ABA_GERAL].loc[1, "Ataque"] = 999
    novos = {"poder": 1909713, "ataque": 45368, "ataque_especial": 31658,
             "critico": 120.52, "dano_critico": 1074.6, "dano_costas": None}
    assert app._aplicar_do_discord("Uno", novos) is True
    for tabela in (app.dfs[ABA_GERAL], app.originals[ABA_GERAL]):
        uno = tabela[tabela["Nome"] == "Uno"].iloc[0]
        assert uno["Poder"] == 1909713 and uno["Ataque"] == 45368
        assert uno["Acerto Crítico %"] == 120.52
        assert uno["Dano nas Costas %"] == 9.0    # o bot nao mandou: fica
    # a edicao nao salva do Zero continua (so no df, nao nos originais)
    assert app.dfs[ABA_GERAL].loc[1, "Ataque"] == 999
    assert app.originals[ABA_GERAL].loc[1, "Ataque"] == 20
    assert app.redesenhados == ["Uno"] and app.copias == [True]
    assert "Uno" in app.avisos[-1]
    assert app._aplicar_do_discord("Uno", {}) is False
