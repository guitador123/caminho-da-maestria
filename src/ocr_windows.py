# -*- coding: utf-8 -*-
"""
OCR do Windows (winrt) para ler texto de imagens PIL.

Usa o motor de OCR do Windows (Windows.Media.Ocr). O texto sai por linha,
com o y do centro de cada linha na imagem original (antes da ampliacao 2x).
"""

import asyncio

import registro

_motor = None
_tentou = False
_falhou = False


def disponivel():
    """True se os imports do winrt funcionam e ha um motor de OCR."""
    global _motor, _tentou
    if _tentou:
        return _motor is not None
    _tentou = True
    try:
        from winrt.windows.globalization import Language
        from winrt.windows.media.ocr import OcrEngine
    except Exception:
        _motor = None
        return False
    try:
        motor = OcrEngine.try_create_from_language(Language("pt-BR"))
    except Exception:
        motor = None
    if motor is None:
        try:
            motor = OcrEngine.try_create_from_user_profile_languages()
        except Exception:
            motor = None
    _motor = motor
    return _motor is not None


def ler_linhas(img):
    """Le linhas de texto da PIL.Image.

    Devolve lista de (texto, y_centro) ordenada por y, com y na escala da
    imagem original, ou None se indisponivel ou em erro.
    """
    global _falhou
    if not disponivel():
        return None
    try:
        from PIL import Image
        from winrt.windows.graphics.imaging import (
            BitmapAlphaMode,
            BitmapPixelFormat,
            SoftwareBitmap,
        )
        from winrt.windows.storage.streams import DataWriter

        rgba = img.convert("RGBA")
        r, g, b, a = rgba.split()
        bgra = Image.merge("RGBA", (b, g, r, a))
        w, h = bgra.size
        ampliada = bgra.resize((w * 2, h * 2), Image.LANCZOS)
        dados = ampliada.tobytes()
        largura, altura = ampliada.size

        escritor = DataWriter()
        escritor.write_bytes(dados)
        buffer = escritor.detach_buffer()
        bitmap = SoftwareBitmap.create_copy_from_buffer(
            buffer, BitmapPixelFormat.BGRA8, largura, altura,
            BitmapAlphaMode.PREMULTIPLIED)

        async def _rodar():
            return await _motor.recognize_async(bitmap)

        resultado = asyncio.run(_rodar())

        linhas = []
        for linha in resultado.lines:
            palavras = list(linha.words)
            if not palavras:
                continue
            soma = 0.0
            for palavra in palavras:
                ret = palavra.bounding_rect
                soma += ret.y + ret.height / 2.0
            y_original = (soma / len(palavras)) / 2.0
            linhas.append((linha.text, y_original))
        linhas.sort(key=lambda item: item[1])
        return linhas
    except Exception as erro:
        if not _falhou:
            _falhou = True
            registro.falha("[OCR] ler linhas", erro)
        return None
