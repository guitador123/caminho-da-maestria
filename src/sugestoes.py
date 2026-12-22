"""
Guia "Sugestao" (item 35, sql/sugestoes.sql): chamadas ao banco e preparo
dos prints. Sem Tk: a tela fica em pagina_sugestao.py.

As chamadas levantam o erro do supabase-py; quem chama roda em segundo plano
e traduz o erro com `mensagem_do_erro`.
"""

import base64
import ctypes
import io

from PIL import Image

import versao_app
from registro import falha

STATUS = ("recebida", "em_analise", "resolvida", "recusada")
_NOMES_DOS_STATUS = {
    "recebida": "Recebida",
    "em_analise": "Em análise",
    "resolvida": "Resolvida",
    "recusada": "Não vai ser feita",
}

TIPOS = ("sugestao", "bug")
MAX_TEXTO = 1000
MAX_PRINTS = 3
MAX_LADO = 1600
MAX_BYTES_PRINT = 400 * 1024

_ERRO_GENERICO = "Não deu para enviar agora (sem internet?)."
# o banco levanta o erro com um destes codigos no comeco da mensagem
_ERROS_DO_BANCO = {
    "limite_diario": "Você já mandou 3 hoje. Tente amanhã.",
    "tipo_invalido": "Escolha entre sugestão e bug.",
    "texto_invalido": "O texto precisa ter de 1 a 1000 caracteres.",
    "prints_demais": "No máximo 3 prints.",
    "print_grande": "Um dos prints é grande demais.",
    "print_invalido": ("Um dos prints não é uma imagem válida. "
                       "Tire ele e anexe de novo."),
    "status_invalido": "Status inválido.",
    "resposta_invalida": "A resposta pode ter até 500 caracteres.",
    "so_admin": "Só a conta admin pode fazer isso.",
}


def nome_do_status(status: str, tipo: str) -> str:
    """O nome na tela; "resolvida" numa sugestao vira "Implementada"."""
    if status == "resolvida" and tipo == "sugestao":
        return "Implementada"
    return _NOMES_DOS_STATUS.get(status, status)


# ----------------------------------------------------------------- preparo --
def preparar_print(img: Image.Image) -> bytes:
    """JPEG com lado maior de ate 1600 px e ate 400 KB (nao altera `img`)."""
    if "A" in img.getbands() or "transparency" in img.info:
        # transparencia vira fundo branco (no JPEG ficaria preta)
        rgba = img.convert("RGBA")
        rgb = Image.new("RGB", rgba.size, "white")
        rgb.paste(rgba, mask=rgba.getchannel("A"))
    else:
        rgb = img.convert("RGB")

    lado = MAX_LADO
    while True:
        rgb.thumbnail((lado, lado), Image.LANCZOS)
        for qualidade in (85, 75, 65, 55, 45, 40):
            saida = io.BytesIO()
            rgb.save(saida, "JPEG", quality=qualidade)
            if saida.tell() <= MAX_BYTES_PRINT:
                return saida.getvalue()
        lado = int(max(rgb.size) * 0.8)


def abrir_print(dados: bytes) -> Image.Image:
    """Um print vindo do servidor. Qualquer conta pode mandar bytes por fora do
    app: so decodifica JPEG de ate 1600 px; o resto levanta erro."""
    img = Image.open(io.BytesIO(dados))      # so o cabecalho
    if img.format != "JPEG" or max(img.size) > MAX_LADO:
        raise ValueError(f"print recusado: {img.format} {img.size}")
    img.load()
    return img


def _fator_de_escala() -> int:
    """Escala do Windows em % (ex.: 125)."""
    return ctypes.windll.shcore.GetScaleFactorForDevice(0)


def dados_tecnicos(app) -> dict:
    """Vai junto com o relato de bug. O banco nao filtra as chaves: aqui so
    entram estas tres, nunca nick, e-mail ou conta."""
    try:
        fator = _fator_de_escala()
        escala = f"{fator}%" if fator else "?"
    except Exception as erro:
        falha("ler a escala do Windows", erro)
        escala = "?"
    return {
        "versao": versao_app.VERSAO,
        "resolucao": f"{app.winfo_screenwidth()}x{app.winfo_screenheight()}",
        "escala": escala,
    }


def validar(tipo: str, texto: str, prints: list) -> str:
    """"" se pode enviar; senao a mensagem para o player."""
    if tipo not in TIPOS:
        return _ERROS_DO_BANCO["tipo_invalido"]
    texto = texto.strip()
    if not texto:
        return "Escreva o que aconteceu."
    if len(texto) > MAX_TEXTO:
        return f"Texto muito longo (máximo {MAX_TEXTO} caracteres)."
    if len(prints) > MAX_PRINTS:
        return _ERROS_DO_BANCO["prints_demais"]
    return ""


def mensagem_do_erro(erro: Exception, generico: str = _ERRO_GENERICO) -> str:
    """Traduz o erro de uma chamada para a tela; `generico` para o resto."""
    bruto = f"{getattr(erro, 'message', '')} {erro}"
    for codigo, mensagem in _ERROS_DO_BANCO.items():
        if codigo in bruto:
            return mensagem
    falha("guia Sugestao", erro)
    return generico


# ---------------------------------------------------------------- chamadas --
def _rpc(sb, nome: str, params: dict = None):
    return getattr(sb.rpc(nome, params or {}).execute(), "data", None)


def enviar(sb, tipo: str, texto: str, dados: dict, prints: list) -> dict:
    """{"codigo", "prints", "sem_espaco"}. Os dados tecnicos so vao no bug."""
    return dict(_rpc(sb, "enviar_sugestao", {
        "p_tipo": tipo,
        "p_texto": texto.strip(),
        "p_dados": dados if tipo == "bug" else None,
        "p_prints": [base64.b64encode(p).decode("ascii") for p in prints or []],
    }) or {})


def minhas(sb) -> list:
    return list(_rpc(sb, "minhas_sugestoes") or [])


def tem_novidade(sb) -> bool:
    return bool(_rpc(sb, "tem_novidade_sugestao"))


def marcar_vistas(sb) -> None:
    _rpc(sb, "marcar_sugestoes_vistas")


def sou_admin(sb) -> bool:
    return bool(_rpc(sb, "sou_admin"))


def caixa(sb, status: str = None) -> list:
    """So a conta admin; `status` None traz tudo."""
    return list(_rpc(sb, "caixa_de_sugestoes", {"p_status": status}) or [])


def prints_de(sb, id) -> list:
    """Os JPEG de um relato (o base64 do Postgres vem com quebras de linha,
    que o b64decode padrao ignora)."""
    return [base64.b64decode(p)
            for p in _rpc(sb, "prints_da_sugestao", {"p_id": id}) or []]


def responder(sb, id, status: str, resposta: str) -> None:
    _rpc(sb, "responder_sugestao",
         {"p_id": id, "p_status": status, "p_resposta": resposta})


def apagar(sb, id) -> None:
    _rpc(sb, "apagar_sugestao", {"p_id": id})
