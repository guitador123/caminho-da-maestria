# -*- mode: python ; coding: utf-8 -*-

import os
import sys

from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo,
    VarStruct, VSVersionInfo)

block_cipher = None

# o OpenSSL tem que ser o do proprio Python do build: sem isto o PyInstaller
# pega o primeiro do PATH (vinha o do Git)
_dlls = os.path.join(sys.base_prefix, 'Library', 'bin')
if os.path.isdir(_dlls):
    os.environ['PATH'] = _dlls + os.pathsep + os.environ.get('PATH', '')

# nome e versao em Propriedades > Detalhes do .exe (um programa sem
# identificacao parece mais suspeito para os antivirus)
sys.path.insert(0, os.path.join(SPECPATH, 'src'))
from versao_app import VERSAO  # noqa: E402
_numeros = tuple(int(n) for n in VERSAO.split('.')) + (0,)
identificacao = VSVersionInfo(
    ffi=FixedFileInfo(filevers=_numeros, prodvers=_numeros),
    kids=[StringFileInfo([StringTable('041604B0', [
        StringStruct('CompanyName', 'Caminho da Maestria'),
        StringStruct('FileDescription', 'Caminho da Maestria'),
        StringStruct('FileVersion', VERSAO),
        StringStruct('InternalName', 'Caminho da Maestria'),
        StringStruct('OriginalFilename', 'Caminho da Maestria.exe'),
        StringStruct('ProductName', 'Caminho da Maestria'),
        StringStruct('ProductVersion', VERSAO)])]),
          VarFileInfo([VarStruct('Translation', [0x0416, 1200])])])

a = Analysis(
    # o codigo do app fica em src/ (o app_grandchase.py da raiz e so o
    # atalho para rodar pelo codigo-fonte)
    [os.path.join(SPECPATH, 'src', 'app_grandchase.py')],
    pathex=[os.path.join(SPECPATH, 'src')],
    binaries=[],
    datas=[(os.path.join(SPECPATH, 'assets', 'background.jpg'), 'assets'),
           (os.path.join(SPECPATH, 'assets', 'login.png'), 'assets'),
           # as insignias da faixa Visual Chase (uma por nivel)
           (os.path.join(SPECPATH, 'assets', 'visual_chase_*.png'), 'assets'),
           (os.path.join(SPECPATH, 'assets', 'app.ico'), 'assets'),
           # o QR Code do Pix (imagem pronta do usuario)
           (os.path.join(SPECPATH, 'assets', 'qrcode-pix.png'), 'assets'),
           # a versao (commit) em que este .exe foi feito
           (os.path.join(SPECPATH, 'assets', 'versao.txt'), 'assets'),
           (os.path.join(SPECPATH, 'assets', 'personagens'), 'assets/personagens'),
           (os.path.join(SPECPATH, 'assets', 'chaser'), 'assets/chaser'),
           # os modelos de digitos do leitor do Status (sobreposicao, fase 2)
           (os.path.join(SPECPATH, 'src', 'modelos_digitos.json'), 'assets'),
           # e os das outras telas (Level Chaser, colecao)
           (os.path.join(SPECPATH, 'src', 'modelos_fontes.json'), 'assets'),
           # e os da lista da direita da arvore do Despertar
           (os.path.join(SPECPATH, 'src', 'modelos_lista_arvore.json'), 'assets'),
           # os icones do canto do jogo (sobreposicao, fase 3)
           (os.path.join(SPECPATH, 'assets', 'hud'), 'assets/hud'),
           # so os PNGs (a pasta tem um .venv de 400 MB e varios logs)
           (os.path.join(SPECPATH, 'assets', 'perfil', '*.png'), 'assets/perfil'),
           # a doacao: so os arquivos que o app usa em tempo de execucao
           # (o script gerador e o __pycache__ ficam de fora)
           (os.path.join(SPECPATH, 'assets', 'doacao', 'pix.txt'), 'assets/doacao'),
           (os.path.join(SPECPATH, 'assets', 'doacao', 'nome.txt'), 'assets/doacao'),
           (os.path.join(SPECPATH, 'assets', 'doacao', 'pix_payload.txt'), 'assets/doacao'),
           (os.path.join(SPECPATH, 'assets', 'doacao', 'qr_pix.png'), 'assets/doacao')],
    # a assinatura das releases (atualizacao.py importa dentro da funcao)
    hiddenimports=['assinatura',
                   'cryptography.hazmat.primitives.asymmetric.ed25519',
                   # OCR do Windows (ocr_windows importa dentro das funcoes)
                   'winrt.windows.media.ocr', 'winrt.windows.globalization',
                   'winrt.windows.graphics.imaging',
                   'winrt.windows.storage.streams', 'winrt.windows.foundation',
                   'winrt.windows.foundation.collections'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'PyQt6', 'PySide6', 'PyQt5', 'PySide2',
        'scipy', 'sympy', 'gmpy2', 'matplotlib', 'sklearn',
        'skimage', 'patsy', 'statsmodels', 'xarray', 'altair',
        'plotly', 'bokeh', 'dask', 'distributed', 'numba',
        'llvmlite', 'h5py', 'tables', 'pyarrow', 'fsspec',
        'botocore', 's3fs', 'gcsfs', 'adlfs', 'sqlalchemy',
        'psycopg2', 'MySQLdb', 'pymysql', 'cx_Oracle',
        'ipython', 'jupyter', 'jupyterlab', 'notebook',
        'nbconvert', 'nbformat', 'ipywidgets', 'traitlets',
        'sphinx', 'jinja2', 'pygments', 'docutils',
        'pytest', 'astroid', 'pylint', 'black', 'yapf',
        'isort', 'flake8', 'mypy', 'nbclient', 'nbclassic',
        'qtpy', 'panel', 'pyviz_comms', 'hvplot', 'datashader',
        'geoviews', 'holoviews', 'datashape', 'odo',
        'blaze', 'odo', 'smart_open', 'sshtunnel',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Caminho da Maestria',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=os.path.join(SPECPATH, 'assets', 'app.ico'),
    version=identificacao,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Caminho da Maestria',
)
