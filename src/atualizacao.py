# -*- coding: utf-8 -*-
"""
Atualizacao automatica.

Toda vez que o programa abre, ele confere no GitHub se tem commit novo
e, se tiver, atualiza sozinho e abre de novo.

Duas situacoes (o app se adapta):

1. **Instalado do repositorio** (tem a pasta `.git` ao lado): ele roda
   `git pull` e atualiza as dependencias. Como o codigo ja esta carregado
   na memoria, so precisa reiniciar.

2. **Instalado do .exe / instalador** (sem `.git`): ele baixa a ultima
   Release do GitHub, troca os arquivos e abre de novo. Como o .exe esta
   rodando (o Windows nao deixa trocar um arquivo em uso), a troca e feita
   por um script auxiliar depois que o app fecha.

Nada aqui trava o programa: se a internet cair, o GitHub estiver fora do
ar ou der qualquer erro, o app abre normalmente.
"""

import http.client
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import zipfile

REPOSITORIO = "guitador123/caminho-da-maestria"
BRANCH = "main"
API = f"https://api.github.com/repos/{REPOSITORIO}"
SITE = f"https://github.com/{REPOSITORIO}"
# os feeds Atom do GitHub NAO tem limite de requisicoes (a API tem 60/hora
# por IP, o que acabaria com varios PCs da guilda ao mesmo tempo)
FEED_COMMITS = f"{SITE}/commits/{BRANCH}.atom"
FEED_RELEASES = f"{SITE}/releases.atom"
# o nome do arquivo da release (sem espaco: o GitHub troca por ponto)
NOME_ASSET = "Caminho-da-Maestria.zip"
URL_DOWNLOAD = f"{SITE}/releases/latest/download/{NOME_ASSET}"
ARQUIVO_VERSAO = os.path.join("assets", "versao.txt")
TIMEOUT = 5           # segundos de espera pela rede (o app nao pode
                      # ficar segurado na tela de atualizacao)
# o download (~70 MB) tem outra regra: a internet que engasga nao pode fazer
# a pessoa ficar na versao antiga
TIMEOUT_DOWNLOAD = 30     # segundos sem chegar NADA para contar uma falha
FALHAS_SEGUIDAS = 5       # desiste depois de tantas falhas sem avancar
TEMPO_MAXIMO = 20 * 60    # e nunca passa disto no total
# a troca falhou: o app reabre com esta variavel e nao tenta de novo sozinho
# (senao ficaria baixando, falhando e reabrindo sem parar)
SEM_ATUALIZAR = "CM_SEM_ATUALIZAR"
AVISO_TROCA_FALHOU = ("A atualização não terminou. Feche outras janelas do app "
                      "e abra de novo.")


# ------------------------------------------------------------- ferramentas
LOG = os.path.join(os.environ.get("LOCALAPPDATA",
                                    os.path.expanduser("~")),
                     "Caminho da Maestria", "log_atualizacao.log")


def _registrar(texto):
    """Deixa um registro do que a atualizacao fez (para depurar)."""
    try:
        from datetime import datetime
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as arquivo:
            arquivo.write(f"{datetime.now():%d/%m %H:%M:%S} | {texto}\n")
    except OSError:
        pass        # sem onde gravar: o log e o ultimo recurso


def _falhou(contexto):
    """Registra no log a excecao atual (tipo e mensagem)."""
    erro = sys.exc_info()[1]
    _registrar(f"ERRO {contexto}: {type(erro).__name__}: {erro}")


def _app_dir():
    """A pasta do programa: no .exe, a do executavel; no fonte, a raiz do
    projeto (onde ficam o .git e o atalho app_grandchase.py; o codigo fica
    em src/)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _caminho_versao():
    """O arquivo com o commit em que esta versao foi montada."""
    candidatos = []
    if getattr(sys, "frozen", False):
        # no .exe, a pasta _internal fica IRMA do executavel
        candidatos.append(os.path.join(os.path.dirname(sys.executable),
                                       "_internal", ARQUIVO_VERSAO))
    candidatos.append(os.path.join(_app_dir(), "_internal", ARQUIVO_VERSAO))
    candidatos.append(os.path.join(_app_dir(), ARQUIVO_VERSAO))
    for caminho in candidatos:
        if os.path.exists(caminho):
            return caminho
    return candidatos[-1]


def versao_local():
    """O commit com que esta versao foi montada.

    - rodando de um clone do git: e o HEAD local (exatamente o que esta
      rodando);
    - rodando do .exe: e o commit gravado em `assets/versao.txt` na hora
      do build.
    """
    if tem_git():
        try:
            return _git("rev-parse", "HEAD").stdout.strip()[:40]
        except Exception:
            _falhou("ler o commit local (git)")
            return ""
    try:
        with open(_caminho_versao(), "r", encoding="utf-8") as arquivo:
            return arquivo.read().strip().splitlines()[0].strip()[:40]
    except Exception:
        _falhou("ler assets/versao.txt")
        return ""


def troca_falhou():
    """O app foi reaberto porque a troca dos arquivos nao deu certo?"""
    return bool(os.environ.get(SEM_ATUALIZAR))


def _baixar(url, destino, progresso=None):
    """Baixa o arquivo, continuando de onde parou quando a internet cai.

    `progresso(feito, total)` e chamado a cada pedaco (total 0 = nao se sabe).
    """
    feito, total, marca, falhas = 0, 0, "", 0
    limite = time.monotonic() + TEMPO_MAXIMO
    while True:
        cabecalhos = {"User-Agent": "Caminho-da-Maestria"}
        # sem a marca (ETag) nao da para saber se o arquivo ainda e o mesmo
        if feito and marca:
            cabecalhos.update({"Range": f"bytes={feito}-", "If-Range": marca})
        else:
            feito = 0
        try:
            requisicao = urllib.request.Request(url, headers=cabecalhos)
            with urllib.request.urlopen(
                    requisicao, timeout=TIMEOUT_DOWNLOAD) as resposta:
                if resposta.status != 206:
                    feito = 0
                marca = resposta.headers.get("ETag") or ""
                falta = int(resposta.headers.get("Content-Length") or 0)
                total = feito + falta if falta else 0
                with open(destino, "ab" if feito else "wb") as arquivo:
                    while True:
                        pedaco = resposta.read(64 * 1024)
                        if not pedaco:
                            break
                        arquivo.write(pedaco)
                        feito += len(pedaco)
                        falhas = 0
                        if progresso:
                            progresso(feito, total)
                        if time.monotonic() > limite:
                            break
            if feito >= total:
                return
            raise ConnectionError(f"parou em {feito} de {total} bytes")
        except (OSError, http.client.HTTPException) as erro:
            codigo = getattr(erro, "code", 0)
            if codigo == 416:                 # o pedaco pedido nao existe
                feito = 0
            elif 400 <= codigo < 500:
                raise                         # ex.: 404: insistir nao adianta
            falhas += 1
            _registrar(f"download interrompido em {feito} bytes "
                       f"(falha {falhas}): {type(erro).__name__}: {erro}")
            if falhas >= FALHAS_SEGUIDAS or time.monotonic() > limite:
                raise
            time.sleep(2)


def _atom(url):
    """Baixa um feed Atom do GitHub (sem limite de requisicoes)."""
    requisicao = urllib.request.Request(
        url, headers={"User-Agent": "Caminho-da-Maestria"})
    with urllib.request.urlopen(requisicao, timeout=TIMEOUT) as resposta:
        return resposta.read().decode("utf-8", errors="replace")


def commit_remoto():
    """(sha, mensagem) do ultimo commit da branch principal."""
    texto = _atom(FEED_COMMITS)
    sha = ""
    mensagem = ""
    achado = re.search(r"Grit::Commit/([0-9a-f]{40})", texto)
    if achado:
        sha = achado.group(1)
    achado = re.search(r"<entry>.*?<title>(.*?)</title>", texto, re.S)
    if achado:
        mensagem = achado.group(1).strip()
    return sha, mensagem


GIT_PADRAO = [
    r"C:\Program Files\Git\cmd\git.exe",
    r"C:\Program Files (x86)\Git\cmd\git.exe",
    os.path.join(os.environ.get("LOCALAPPDATA", ""),
                 "Programs", "Git", "cmd", "git.exe"),
]


def caminho_git():
    """O executavel do git (no PATH ou nos caminhos padrao)."""
    achado = shutil.which("git")
    if achado:
        return achado
    for caminho in GIT_PADRAO:
        if caminho and os.path.exists(caminho):
            return caminho
    return "git"


def _git(*argumentos):
    """Roda um comando do git na pasta do programa."""
    return subprocess.run([caminho_git()] + list(argumentos), cwd=_app_dir(),
                          capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=60)


def tem_git():
    """O programa esta rodando de dentro de um clone do git?"""
    return os.path.isdir(os.path.join(_app_dir(), ".git"))


# --------------------------------------------------------------- atualizar
def _atualizar_com_git():
    """git pull + dependencias (o app esta num clone)."""
    pasta = _app_dir()
    resultado = subprocess.run([caminho_git(), "pull", "--ff-only"], cwd=pasta,
                               capture_output=True, text=True,
                               encoding="utf-8", errors="replace",
                               timeout=180)
    if resultado.returncode != 0:
        return False
    # atualiza as dependencias (se houver um venv)
    python = os.path.join(pasta, ".venv", "Scripts", "python.exe")
    if os.path.exists(python) and os.path.exists(
            os.path.join(pasta, "requirements.txt")):
        subprocess.run([python, "-m", "pip", "install", "-r",
                        "requirements.txt", "--quiet"], cwd=pasta,
                       capture_output=True, timeout=900)
    # quem abre o programa de novo e o auxiliar (o app vai sair).
    # Num clone NAO existe o .exe: abre de novo pelo Python.
    _agendar_troca(pasta, copiar=False, abrir=_comando_python())
    return True


def _comando_python():
    """Linha de comando (cmd) que abre o app pelo Python (modo clone)."""
    pasta = _app_dir()
    python = ""
    for nome in ("pythonw.exe", "python.exe"):
        candidato = os.path.join(pasta, ".venv", "Scripts", nome)
        if os.path.exists(candidato):
            python = candidato
            break
    if not python:
        python = sys.executable
        # prefere o pythonw (sem a janela preta do console)
        pythonw = os.path.join(os.path.dirname(python), "pythonw.exe")
        if os.path.exists(pythonw):
            python = pythonw
    script = os.path.join(pasta, "app_grandchase.py")
    return f'start "" /d "{pasta}" "{python}" "{script}"'


def _sha_da_release(tag):
    """O commit de uma release, pelo nome da tag (v2026.11.17-9008aef)."""
    parte = (tag or "").rsplit("-", 1)[-1].strip()
    if parte and all(c in "0123456789abcdefABCDEF" for c in parte) \
            and 7 <= len(parte) <= 40:
        return parte.lower()
    return ""


def _ultima_release():
    """(url_do_zip, sha_do_commit) da release mais recente."""
    return URL_DOWNLOAD, _versao_da_release()


def _numero_da_versao(titulo):
    """'Caminho da Maestria 1.4.0' -> '1.4.0' ("" se o titulo nao tiver)."""
    # o numero solto (nao a data da tag antiga, "v2026.11.23-053f554")
    achado = re.search(r"(?<![\w.])([0-9]+\.[0-9]+\.[0-9]+)(?![\w.-])",
                       titulo or "")
    return achado.group(1) if achado else ""


def ultima_release():
    """(sha, versao) da release mais recente; ("", "") se nao houver.

    O sha vem do NOME da release (v<data>-<sha>: e com ele que o app sabe
    se e mais nova). A versao ("1.4.0") vem do TITULO; releases antigas,
    sem numero no titulo, devolvem "".

    O feed vem em ordem de criacao, entao a gente procura a entrada com a
    data de `updated` mais nova (e a mesma que o GitHub chama de "latest").
    """
    try:
        texto = _atom(FEED_RELEASES)
    except Exception:
        _falhou("ler o feed de releases")
        return "", ""
    melhor = ("", "", "")
    for entrada in re.findall(r"<entry>(.*?)</entry>", texto, re.S):
        tag = re.search(r"/v[0-9]{4}\.[0-9]{2}\.[0-9]{2}-([0-9a-f]{7,40})",
                        entrada)
        quando = re.search(r"<updated>(.*?)</updated>", entrada)
        if not tag or not quando:
            continue
        if quando.group(1) > melhor[1]:
            titulo = re.search(r"<title>(.*?)</title>", entrada, re.S)
            melhor = (tag.group(1).lower(), quando.group(1),
                      _numero_da_versao(titulo.group(1) if titulo else ""))
    return melhor[0], melhor[2]


def _versao_da_release():
    """O sha da release mais recente, ou "" se nao houver."""
    return ultima_release()[0]


def procurar_atualizacao():
    """So VERIFICA (nao baixa nem instala nada). Para o botao "Versao".

    Devolve {"nova": bool, "versao": "1.4.0" ou "", "erro": "" ou texto}.
    Sem internet/GitHub: nova=False e erro preenchido.
    """
    try:
        sha_local = versao_local()
        if tem_git():
            sha_remoto, _mensagem = commit_remoto()
            if not sha_remoto:
                return {"nova": False, "versao": "",
                        "erro": "nao deu para ler o GitHub"}
            nova = not (sha_local and sha_local[:40] == sha_remoto[:40])
            return {"nova": nova, "versao": "", "erro": ""}
        sha_release, versao = ultima_release()
        if not sha_release:
            return {"nova": False, "versao": "",
                    "erro": "nao deu para ler as releases"}
        nova = not (sha_local and sha_local.lower().startswith(sha_release))
        return {"nova": nova, "versao": versao, "erro": ""}
    except Exception as erro:
        _falhou("procurar atualizacao")
        return {"nova": False, "versao": "", "erro": str(erro)}


def _assinatura_confere(url_zip, zip_arquivo, temporario):
    """Baixa o `<zip>.sig` e confere (Ed25519). False = NAO instalar."""
    sig_arquivo = os.path.join(temporario, "programa.zip.sig")
    try:
        _baixar(url_zip + ".sig", sig_arquivo)
        with open(sig_arquivo, "r", encoding="ascii",
                  errors="replace") as arquivo:
            conteudo = arquivo.read(4096)
    except Exception as erro:
        _registrar(f"RECUSADA: release sem assinatura ({erro!r})")
        return False
    try:
        import assinatura
        if assinatura.verificar(zip_arquivo, conteudo):
            _registrar("assinatura da release: OK")
            return True
    except Exception as erro:
        _registrar(f"RECUSADA: erro ao conferir a assinatura ({erro!r})")
        return False
    _registrar("RECUSADA: a assinatura da release NAO confere "
               "(arquivo adulterado ou chave errada)")
    return False


def _atualizar_com_release(progresso=None):
    """Baixa a ultima Release e troca os arquivos (depois de fechar)."""
    url, _sha = _ultima_release()
    if not url:
        return False
    temporario = tempfile.mkdtemp(prefix="cm_atualizacao_")
    try:
        zip_arquivo = os.path.join(temporario, "programa.zip")
        _baixar(url, zip_arquivo, progresso)
        # SO instala se a assinatura bater com a chave publica embutida
        # (assim uma release falsa, mesmo no GitHub certo, e recusada)
        if not _assinatura_confere(url, zip_arquivo, temporario):
            shutil.rmtree(temporario, ignore_errors=True)
            return False
        destino = os.path.join(temporario, "programa")
        with zipfile.ZipFile(zip_arquivo) as pacote:
            pacote.extractall(destino)
        # o zip (~200 MB) ja foi extraido: nao precisa ficar no Temp
        for arquivo in (zip_arquivo, zip_arquivo + ".sig"):
            try:
                os.remove(arquivo)
            except OSError:
                _falhou("apagar o zip baixado")   # limpar_sobras tenta depois
        # a release pode ter uma pasta dentro do zip
        if not os.path.exists(os.path.join(destino, "Caminho da Maestria.exe")):
            for item in os.listdir(destino):
                sub = os.path.join(destino, item)
                if os.path.isdir(sub) and os.path.exists(
                        os.path.join(sub, "Caminho da Maestria.exe")):
                    destino = sub
                    break
        if not os.path.exists(os.path.join(destino, "Caminho da Maestria.exe")):
            _registrar("o zip da release nao tem o executavel")
            shutil.rmtree(temporario, ignore_errors=True)
            return False
        _registrar(f"release baixada: {url}")
        _agendar_troca(destino, limpar=temporario)
        _registrar("troca agendada; o programa vai abrir de novo")
        # NAO apaga a pasta temporaria agora: o auxiliar precisa dela
        # para copiar os arquivos (e ele apaga a pasta INTEIRA no final)
        return True
    except Exception as erro:
        _registrar(f"ERRO ao baixar a release: {erro!r}")
        shutil.rmtree(temporario, ignore_errors=True)
        return False


# O script de troca. Os caminhos chegam por variaveis de ambiente (CM_*): o cmd
# le o arquivo na codificacao antiga do Windows, e um caminho com acento (o
# usuario "Joao" com til) virava outra pasta e a pessoa nunca atualizava.
_TROCA = r"""
set "MOTIVO=o pacote baixado nao tem o programa (antivirus?)"
if not exist "%CM_NOVOS%\Caminho da Maestria.exe" goto :falhou
:copia
rem 1) a pasta nova inteira vai para o lado; 2) a troca e so de nome
rem    (renomear falha se algo estiver em uso: nunca fica metade de cada)
set "MOTIVO=nao deu para copiar a pasta _internal"
robocopy "%CM_NOVOS%\_internal" "%CM_DESTINO%\_internal.novo" /MIR {opcoes}
if errorlevel 8 goto :de_novo
set "MOTIVO=arquivos do programa em uso (outra janela aberta ou antivirus)"
rem sem _internal, a .antigo e a unica copia boa: nunca apagar
if not exist "%CM_DESTINO%\_internal" goto :colocar
if exist "%CM_DESTINO%\_internal.antigo" rmdir /s /q "%CM_DESTINO%\_internal.antigo" >nul 2>&1
ren "%CM_DESTINO%\_internal" "_internal.antigo" >nul 2>&1 || goto :de_novo
:colocar
ren "%CM_DESTINO%\_internal.novo" "_internal" >nul 2>&1 || goto :desfazer
robocopy "%CM_NOVOS%" "%CM_DESTINO%" /XF login_prefs.json *.log *.log.1 {opcoes}
if errorlevel 8 goto :desfazer
goto :copiou
:desfazer
if exist "%CM_DESTINO%\_internal" ren "%CM_DESTINO%\_internal" "_internal.novo" >nul 2>&1
if exist "%CM_DESTINO%\_internal.antigo" ren "%CM_DESTINO%\_internal.antigo" "_internal" >nul 2>&1
:de_novo
set /a tentativas+=1
if %tentativas% GEQ 10 goto :falhou
ping 127.0.0.1 -n 3 >nul
goto :copia
:copiou
rmdir /s /q "%CM_DESTINO%\_internal.antigo" >nul 2>&1
>>"%CM_LOG%" echo %date% %time:~0,8% ^| troca dos arquivos: OK
""".replace("{opcoes}", "/R:2 /W:2 /NFL /NDL /NJH /NJS /NP >nul")
_FALHOU = f"""
:falhou
rem a troca falhou: abre a versao que ja estava instalada
if not exist "%CM_DESTINO%\\_internal" ren "%CM_DESTINO%\\_internal.antigo" "_internal" >nul 2>&1
rmdir /s /q "%CM_DESTINO%\\_internal.novo" >nul 2>&1
>>"%CM_LOG%" echo %date% %time:~0,8% ^| ERRO troca dos arquivos: %MOTIVO%
set "{SEM_ATUALIZAR}=1"
"""
_FIM = """
%CM_ABRIR%
if defined CM_LIMPAR rmdir /s /q "%CM_LIMPAR%" >nul 2>&1
(del /q "%~f0" >nul 2>&1 & exit /b 0)
"""


def _agendar_troca(novos, copiar=True, abrir=None, limpar=None):
    """Cria o script que troca os arquivos e abre o programa de novo.

    O Windows nao deixa trocar um arquivo que esta em uso, entao a troca
    so pode acontecer DEPOIS que o programa atual fecha. Por isso quem
    abre de novo e este script (e nao o app).

    O programa e instalado em %LOCALAPPDATA%\\Caminho da Maestria, a MESMA
    pasta das preferencias, da copia offline e das contas memorizadas: so a
    pasta _internal e trocada inteira; na raiz os arquivos sao so copiados.

    `abrir` e a linha (cmd) que abre o programa; o padrao e o .exe. Mesmo
    se a troca falhar, o programa (a versao antiga) e aberto de novo.
    `limpar` e a pasta temporaria a apagar no final (padrao: `novos`).
    """
    destino = _app_dir()
    if abrir is None:
        exe = os.path.join(destino, "Caminho da Maestria.exe")
        abrir = f'start "" "{exe}"'
    # um nome por processo: dois scripts nunca escrevem no mesmo arquivo
    nome = f"cm_trocar_arquivos_{os.getpid()}.cmd"
    pasta = tempfile.gettempdir()
    texto = ("@echo off\nsetlocal\nset /a tentativas=0\n"
             f'set "{SEM_ATUALIZAR}="\n'
             "rem espera o programa atual fechar, troca os arquivos e abre\n"
             "ping 127.0.0.1 -n 5 >nul\n"
             + (_TROCA if copiar else "") + _FIM
             + (_FALHOU + _FIM if copiar else ""))
    with open(os.path.join(pasta, nome), "w", encoding="ascii",
              newline="\r\n") as arquivo:
        arquivo.write(texto)
    ambiente = {**os.environ, "CM_DESTINO": destino, "CM_LOG": LOG,
                "CM_NOVOS": novos or "", "CM_ABRIR": abrir,
                "CM_LIMPAR": (limpar or novos or "") if copiar else ""}
    subprocess.Popen(["cmd", "/c", ".\\" + nome], cwd=pasta, env=ambiente,
                     creationflags=0x08000000)


def aplicar_atualizacao(progresso=None):
    """Aplica a atualizacao. Devolve True se deu certo."""
    if tem_git():
        return _atualizar_com_git()
    return _atualizar_com_release(progresso)


def reiniciar():
    """Abre o programa de novo e fecha este."""
    if getattr(sys, "frozen", False):
        comando = [sys.executable]
    else:
        comando = [sys.executable,
                   os.path.join(_app_dir(), "app_grandchase.py")]
    try:
        subprocess.Popen(comando, cwd=_app_dir(),
                         creationflags=0x08000000 if os.name == "nt" else 0)
    except Exception:
        _falhou("reabrir o programa")
    os._exit(0)


# ------------------------------------------------------------------ splash
def _splash(texto):
    """Uma janelinha mostrando o que esta acontecendo (some depois)."""
    try:
        import tkinter as tk
        janela = tk.Tk()
        janela.title("Caminho da Maestria")
        janela.configure(bg="#16112b")
        janela.resizable(False, False)
        # fechar a janelinha nao pode deixar a atualizacao rodando escondida
        janela.protocol("WM_DELETE_WINDOW", lambda: None)
        tk.Label(janela, text=texto, bg="#16112b", fg="#f2f0fa",
                 font=("Segoe UI", 11)).pack(padx=26, pady=18)
        janela.update()
        janela.attributes("-topmost", True)
        return janela
    except Exception:
        _falhou("abrir a janelinha")
        return None


def _aplicar_com_progresso(splash):
    """aplicar_atualizacao() numa thread, com a janelinha viva e a % baixada."""
    if splash is None:
        return aplicar_atualizacao()
    import segundo_plano
    estado = {"certo": False, "texto": "Atualizando..."}

    def progresso(feito, total):
        estado["texto"] = (
            f"Baixando a versão nova... {feito * 100 // total}%" if total else
            f"Baixando a versão nova... {feito // 2**20} MB")

    def alvo():
        try:
            estado["certo"] = aplicar_atualizacao(progresso)
        except Exception:
            _falhou("aplicar a atualizacao")

    # o gc numa thread nao pode encontrar objetos do Tk (a tela de login
    # acabou de fechar)
    segundo_plano.comecar()
    try:
        thread = threading.Thread(target=alvo, daemon=True)
        thread.start()
        while thread.is_alive():
            _escrever_no_splash(splash, estado["texto"])
            thread.join(0.1)
    finally:
        segundo_plano.terminar()
    return estado["certo"]


def _escrever_no_splash(splash, texto):
    try:
        splash.children[next(iter(splash.children))].configure(text=texto)
        splash.update()
    except Exception:
        _falhou("escrever na janelinha")


def limpar_sobras(idade_minima=3600):
    """Apaga pastas `cm_atualizacao_*` antigas do Temp (~200 MB cada).

    Versoes antigas do auxiliar apagavam so a pasta extraida e deixavam o
    zip para tras. So mexe nas pastas com mais de `idade_minima` segundos
    (uma atualizacao em andamento nunca e tocada). Devolve quantas apagou.
    """
    apagadas = 0
    agora = time.time()
    try:
        temp = tempfile.gettempdir()
        for nome in os.listdir(temp):
            if not nome.startswith("cm_atualizacao_"):
                continue
            caminho = os.path.join(temp, nome)
            try:
                if not os.path.isdir(caminho) or os.path.islink(caminho):
                    continue
                if agora - os.path.getmtime(caminho) < idade_minima:
                    continue
                shutil.rmtree(caminho, ignore_errors=True)
                if not os.path.exists(caminho):
                    apagadas += 1
            except OSError:
                _falhou(f"limpar {nome}")
    except OSError:
        _falhou("listar a pasta temporaria")
    if apagadas:
        _registrar(f"limpeza: {apagadas} pasta(s) antiga(s) de atualizacao "
                   "apagada(s) do Temp")
    return apagadas


def verificar_e_atualizar(mostrar=True):
    """Confere o GitHub e atualiza se precisar. Devolve True se atualizou."""
    limpar_sobras()
    splash = _splash("Verificando atualizacoes...") if mostrar else None

    def fechar_splash():
        if splash is not None:
            try:
                splash.destroy()
            except Exception:
                _falhou("fechar a janelinha")

    try:
        sha_local = versao_local()
        if tem_git():
            # num clone: compara com o commit do GitHub
            sha_remoto, mensagem = commit_remoto()
            if not sha_remoto:
                fechar_splash()
                return False
            if sha_local and sha_local[:40] == sha_remoto[:40]:
                fechar_splash()
                return False   # ja esta na ultima
        else:
            # no .exe: compara com a ULTIMA RELEASE (assim o app nao fica
            # tentando atualizar sem ter release nova)
            sha_release = _versao_da_release()
            if not sha_release:
                _registrar("nao ha release nova (ou sem rede)")
                fechar_splash()
                return False
            if sha_local and sha_local.lower().startswith(sha_release):
                fechar_splash()
                return False   # ja esta na ultima release
            mensagem = "versao nova disponivel"
    except Exception:
        _falhou("verificar a versao")
        fechar_splash()
        return False      # sem internet/GitHub: segue normal

    # tem coisa nova: avisa na MESMA janelinha (ela continua aberta) e
    # atualiza
    _registrar(f"versao nova encontrada: {mensagem}")
    try:
        deu_certo = _aplicar_com_progresso(splash)
    except Exception:
        _falhou("aplicar a atualizacao")
        deu_certo = False

    if not deu_certo and splash is not None:
        # avisa (sem travar) que vai seguir na versao atual
        _escrever_no_splash(splash, "Não foi possível atualizar agora.\n"
                                    "Abrindo a versão atual...")
        time.sleep(2.5)
    fechar_splash()
    if deu_certo:
        _registrar("atualizacao aplicada; o programa vai abrir de novo")
        # o app sai agora: quem abre de novo e o auxiliar (que ja foi
        # criado). Se o app abrisse agora, os arquivos ficariam em uso e
        # a troca nao aconteceria.
        os._exit(0)
    return deu_certo


def procurar_com_a_janela_aberta():
    """Comeca a procurar versao nova numa thread e devolve quem responde.

    A janela de login aparece na hora (antes ela esperava o GitHub, ate
    5 s sem rede). So rede e arquivo aqui: nada de Tk nem import novo.
    `pronto()` diz se acabou; `tem_nova()` se achou versao nova.
    """
    # a troca acabou de falhar: abre a versao atual sem tentar de novo
    pular = troca_falhou()
    estado = {"pronto": pular, "nova": False}

    def alvo():
        try:
            limpar_sobras()
            estado["nova"] = bool(procurar_atualizacao().get("nova"))
        except Exception:
            _falhou("procurar com a janela aberta")
        finally:
            estado["pronto"] = True

    thread = threading.Thread(target=(lambda: None) if pular else alvo,
                              daemon=True)
    thread.start()

    class _Busca:
        def pronto(self):
            return estado["pronto"]

        def tem_nova(self):
            return estado["nova"]

        def esperar(self, segundos):
            thread.join(segundos)
            return estado["pronto"]

    return _Busca()


def checar_em_segundo_plano(callback):
    """Roda a verificacao numa thread (para nao travar a abertura)."""
    def alvo():
        try:
            verificar_e_atualizar(mostrar=False)
        except Exception:
            _falhou("verificar em segundo plano")
        try:
            callback()
        except Exception:
            _falhou("callback apos verificar")

    thread = threading.Thread(target=alvo, daemon=True)
    thread.start()
    return thread
