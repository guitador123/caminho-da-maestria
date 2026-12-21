# -*- coding: utf-8 -*-
"""
Cliente da funcao Supabase `ler-lista-ia` (Gemini de reserva).

Recebe a imagem da lista, manda como PNG base64 e devolve as linhas no
mesmo formato usado por `ler_arvore`: (texto, None, cor ou None).

Nunca lanca: qualquer falha vira None e e registrada uma vez no log.
"""

import base64
import io
import json

from PIL import Image

import registro

LIMITE_BYTES = int(1.5 * 1024 * 1024)
CORES = {"comum", "raro", "epico", "lendario", "ancestral"}


def _png_base64(img):
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    dados = buffer.getvalue()
    if len(dados) > LIMITE_BYTES:
        return None
    return base64.b64encode(dados).decode("ascii")


def _cor_ou_none(cor):
    if isinstance(cor, str) and cor in CORES:
        return cor
    return None


def ler_lista_ia(supabase, img):
    """Le a lista pela funcao ler-lista-ia. Devolve lista de tuplas ou None."""
    try:
        if supabase is None:
            return None
        imagem = _png_base64(img)
        if imagem is None:
            return None
        resposta = supabase.functions.invoke(
            "ler-lista-ia", invoke_options={"body": {"imagem": imagem}}
        )
        if isinstance(resposta, (bytes, bytearray)):
            resposta = resposta.decode("utf-8")
        if isinstance(resposta, str):
            resposta = json.loads(resposta)
        if not isinstance(resposta, dict):
            return None
        linhas = resposta.get("linhas")
        if not isinstance(linhas, list):
            return None
        saida = []
        for item in linhas:
            if not isinstance(item, dict):
                return None
            texto = item.get("texto")
            if not isinstance(texto, str):
                return None
            texto = texto.strip()
            if not texto:
                continue
            saida.append((texto, None, _cor_ou_none(item.get("cor"))))
        return saida
    except Exception as erro:
        try:
            registro.falha("[IA] ler lista", erro)
        except Exception:
            pass
        return None
