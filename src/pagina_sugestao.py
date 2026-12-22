"""
A guia "Sugestao" (item 35), lado do player: mandar uma sugestao ou um bug
(ate 3 prints) e acompanhar "Minhas sugestoes". A conta admin ve embaixo a
caixa de entrada (caixa_sugestoes.py). As chamadas ao banco e o preparo dos
prints ficam em sugestoes.py.

Tudo e desenhado no canvas; a unica caixa de verdade do player e o tk.Text.
Como uma
janela embutida no canvas fica SEMPRE por cima dos desenhos, ela e escondida
quando a rolagem a levaria para cima da barra de guias.
"""

import io
import tkinter as tk
from datetime import datetime
from tkinter import filedialog
from tkinter import font as tkfont

from PIL import Image, ImageDraw, ImageFont, ImageGrab, ImageTk

import sugestoes
import tema_visual as tv
from caixa_sugestoes import CaixaDeEntradaMixin
from paginas import (LILAS, ROXO, TEXTO_INATIVO, TOPO_ABAS, PaginaBase,
                     _pilula, _vidro)
from registro import falha

_AVISO_OFFLINE = "A guia Sugestão precisa de internet."
_ERRO_AO_CARREGAR = "Não deu para carregar agora (sem internet?)."
_SEM_IMAGEM = "Não tem imagem copiada."
_TIPOS = {"sugestao": ("\U0001F4A1", "Sugestão"), "bug": ("\U0001F41E", "Bug")}
_COR_STATUS = {
    "recebida": (88, 80, 130),
    "em_analise": (161, 98, 7),
    "resolvida": (21, 128, 61),
    "recusada": (159, 58, 76),
}
_ERRO, _OK = "#fb7185", "#34d399"
_LADO_MINIATURA = 64


def _icone(glifo, lado):
    """O emoji assado pelo PIL (o Tk nao desenha emoji colorido)."""
    img = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    try:
        fonte = ImageFont.truetype(tv.FONTE_EMOJI, lado)
        x1, y1, x2, y2 = fonte.getbbox(glifo)
        ImageDraw.Draw(img).text(
            ((lado - (x2 - x1)) / 2 - x1, (lado - (y2 - y1)) / 2 - y1), glifo,
            font=fonte, embedded_color=True)
    except OSError as erro:
        falha("[Sugestao] desenhar o icone", erro)
    return img


def _cabem(texto, fonte, largura, sufixo=""):
    """Quantos caracteres do inicio de `texto` (+ `sufixo`) cabem na largura.
    Busca binaria: cada `measure` e uma ida ao Tcl."""
    menor, maior = 0, len(texto)
    while menor < maior:
        meio = (menor + maior + 1) // 2
        if fonte.measure(texto[:meio] + sufixo) <= largura:
            menor = meio
        else:
            maior = meio - 1
    return menor


def _cortar(texto, fonte, largura, linhas=2):
    """`texto` quebrado em ate `linhas` linhas (com "…" no que sobrar)."""
    resto, saida = " ".join(str(texto or "").split()), []
    while resto and len(saida) < linhas:
        fim = max(1, _cabem(resto, fonte, largura))
        if fim < len(resto):
            espaco = resto.rfind(" ", 0, fim + 1)
            if espaco > 0:
                fim = espaco
        saida.append(resto[:fim].rstrip())
        resto = resto[fim:].lstrip()
    if resto:
        ultima = saida[-1]
        ultima = ultima[:_cabem(ultima, fonte, largura, "…")]
        saida[-1] = ultima.rstrip() + "…"
    return "\n".join(saida)


def _data_curta(iso):
    """"2026-12-21T15:00:00+00:00" -> "21/12" (no fuso do PC)."""
    try:
        data = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
        return f"{data.astimezone():%d/%m}"
    except (ValueError, OverflowError, OSError):
        return ""


class PaginaSugestao(CaixaDeEntradaMixin, PaginaBase):
    """Formulario de envio em cima; "Minhas sugestoes" embaixo (e, para o
    admin, a caixa de entrada)."""

    CHAVE = "sugestao"

    def __init__(self, app):
        super().__init__(app)
        self.tipo = "sugestao"
        self.prints = []              # JPEG ja preparados
        self.minhas_lista = None      # None = carregando
        self.aviso = ""
        self.admin = False            # mostra a caixa de entrada
        self.enviando = False
        self.erro_lista = ""
        self._aviso_erro = False
        self._novos = set()           # codigos marcados "novo" nesta visita
        self._pedido = 0              # so a carga mais recente vale
        self._barra_fim = 0
        self._y_caixa = 0
        self._item_contador = None
        self._item_eco = None
        self._largura_eco = 100
        # a mesma letra da caixa e do texto na lista (criada uma vez so)
        self._fonte = tkfont.Font(self, family="Segoe UI")
        self.caixa_texto = tk.Text(
            self, wrap="word", relief="flat", bd=0, highlightthickness=0,
            undo=True, bg=tv.CORES["entrada"], fg=tv.CORES["entrada_texto"],
            insertbackground=tv.CORES["entrada_texto"], padx=10, pady=8)
        self.caixa_texto.bind("<<Modified>>", self._ao_digitar)
        self.caixa_texto.bind("<MouseWheel>", self._roda_na_caixa)
        self._iniciar_caixa()

    # ------------------------------------------------------------ dados
    def mostrar(self):
        self._novos = set()
        for item in self.minhas_lista or []:
            item["novidade"] = False      # ja foi visto na visita anterior
        super().mostrar()
        self.carregar()

    def _sem_internet(self):
        app = self.app
        return (not getattr(app, "usar_supabase", False)
                or getattr(app, "offline", False))

    def carregar(self):
        if self._sem_internet():
            self.minhas_lista, self.erro_lista = [], ""
            self._avisar(_AVISO_OFFLINE, erro=True)
            self._atualizar_tela()
            return
        if self.aviso == _AVISO_OFFLINE:
            self._avisar("")
        sb = self.app.supabase
        self._pedido += 1
        pedido = self._pedido

        def trabalho():
            lista = sugestoes.minhas(sb)
            # o resto nao pode esconder a lista se falhar
            admin, vistas = None, False
            try:
                admin = sugestoes.sou_admin(sb)
            except Exception as erro:
                falha("[Sugestao] conferir admin", erro)
            try:
                sugestoes.marcar_vistas(sb)
                vistas = True
            except Exception as erro:
                falha("[Sugestao] marcar vistas", erro)
            return lista, admin, vistas

        def ao_terminar(ok, resultado):
            # ja foi marcado no banco, mesmo que esta carga esteja velha
            if ok and resultado[2]:
                desligar = getattr(self.app, "_novidade_sugestao", None)
                if desligar is not None:
                    desligar(False)
            if pedido != self._pedido:
                return
            if ok:
                lista, admin, _vistas = resultado
                self._novos.update(i.get("codigo") for i in lista
                                   if i.get("novidade"))
                for item in lista:
                    item["novidade"] = item.get("codigo") in self._novos
                self.minhas_lista, self.erro_lista = lista, ""
                if admin is not None:
                    self.admin = admin
                    if not admin:
                        self._esquecer_caixa()
                self.carregar_caixa()
            else:
                self.minhas_lista = self.minhas_lista or []
                self.erro_lista = _ERRO_AO_CARREGAR
            self._atualizar_tela()

        self.app._em_segundo_plano(trabalho, ao_terminar)

    # ------------------------------------------------------------- acoes
    def escolher_tipo(self, tipo):
        if self.enviando or tipo == self.tipo:
            return
        self.tipo = tipo
        self._atualizar_tela()

    def escolher_arquivo(self):
        if self.enviando:
            return
        caminho = filedialog.askopenfilename(
            parent=self.app, title="Escolher um print",
            filetypes=[("Imagens", "*.png *.jpg *.jpeg *.bmp *.gif *.webp")])
        if caminho:
            self.anexar_arquivo(caminho)

    def anexar_arquivo(self, caminho):
        if not self._cabe_print():
            return
        try:
            with Image.open(caminho) as img:
                dados = sugestoes.preparar_print(img)
        except Exception as erro:
            falha("[Sugestao] abrir o print", erro)
            self._avisar("Não consegui abrir essa imagem.", erro=True)
        else:
            self.prints.append(dados)
            self._avisar("")
        self._atualizar_tela()

    def colar_print(self):
        if not self._cabe_print():
            return
        try:
            img = ImageGrab.grabclipboard()
            # texto, vazio ou arquivos copiados: nao e uma imagem
            dados = (sugestoes.preparar_print(img)
                     if isinstance(img, Image.Image) else None)
        except Exception as erro:
            falha("[Sugestao] colar o print", erro)
            dados = None
        if dados is None:
            self._avisar(_SEM_IMAGEM, erro=True)
        else:
            self.prints.append(dados)
            self._avisar("")
        self._atualizar_tela()

    def _cabe_print(self):
        if self.enviando:
            return False
        if len(self.prints) >= sugestoes.MAX_PRINTS:
            self._avisar("No máximo 3 prints.", erro=True)
            self._atualizar_tela()
            return False
        return True

    def tirar_print(self, i):
        if self.enviando or not 0 <= i < len(self.prints):
            return
        del self.prints[i]
        self._avisar("")
        self._atualizar_tela()

    def enviar(self):
        if self.enviando:
            return
        texto = self.caixa_texto.get("1.0", "end-1c")
        problema = (_AVISO_OFFLINE if self._sem_internet() else
                    sugestoes.validar(self.tipo, texto, self.prints))
        if problema:
            self._avisar(problema, erro=True)
            self._atualizar_tela()
            return
        sb, tipo, prints = self.app.supabase, self.tipo, list(self.prints)
        # le a tela pelo Tk: tem que ser aqui, fora da thread
        dados = sugestoes.dados_tecnicos(self.app) if tipo == "bug" else {}
        self.enviando = True
        self.caixa_texto.configure(state="disabled")
        self._avisar("")
        self._atualizar_tela()

        def trabalho():
            # o erro volta junto: _em_segundo_plano nao o repassa
            try:
                return sugestoes.enviar(sb, tipo, texto, dados, prints), None
            except Exception as erro:
                return None, erro

        self.app._em_segundo_plano(trabalho, self._ao_enviar)

    def _ao_enviar(self, ok, resultado):
        self.enviando = False
        try:
            self.caixa_texto.configure(state="normal")
        except tk.TclError:
            return                    # janela ja fechada
        resposta, erro = resultado if ok else (None, RuntimeError("envio"))
        if erro is not None:
            # texto e prints continuam no formulario
            self._avisar(sugestoes.mensagem_do_erro(erro), erro=True)
            self._atualizar_tela()
            return
        self.caixa_texto.delete("1.0", "end")
        self.caixa_texto.edit_reset()
        self.prints = []
        aviso = f"Enviado! Código #{resposta.get('codigo', '')}"
        if resposta.get("sem_espaco"):
            aviso += " (foi sem os prints: o espaço deles está cheio)"
        self._avisar(aviso)
        self._atualizar_tela()
        self.carregar()

    def _avisar(self, texto, erro=False):
        self.aviso, self._aviso_erro = texto, erro

    def _atualizar_tela(self):
        try:
            if self.visivel():
                self.redesenhar(forcar=True)
        except tk.TclError:
            pass                      # janela ja fechada

    # ------------------------------------------------------ caixa de texto
    def _ao_digitar(self, _evento=None):
        if not self.caixa_texto.edit_modified():
            return
        self.caixa_texto.edit_modified(False)
        self._atualizar_contador()

    def _atualizar_contador(self):
        if self._item_contador is None:
            return
        total = len(self.caixa_texto.get("1.0", "end-1c").strip())
        self.itemconfigure(
            self._item_contador, text=f"{total}/{sugestoes.MAX_TEXTO}",
            fill=_ERRO if total > sugestoes.MAX_TEXTO else tv.CORES["suave"])

    def _roda_na_caixa(self, evento):
        """Sem o que rolar dentro da caixa, a roda rola a pagina."""
        if evento.widget.yview() == (0.0, 1.0):
            self._rolagem.roda(evento.delta)
            return "break"
        return None

    def _fixar(self):
        super()._fixar()
        self._esconder_caixa_sob_as_guias()

    def _esconder_caixa_sob_as_guias(self):
        try:
            if not self.find_withtag("caixa"):
                return
            coberta = self._y_caixa - self.canvasy(0) < self._barra_fim
            if coberta == (self.itemcget("caixa", "state") == "hidden"):
                return                # nada mudou neste quadro da rolagem
            if coberta:
                # no lugar da caixa fica um desenho, que passa por baixo
                self.itemconfigure(self._item_eco, text=_cortar(
                    self.caixa_texto.get("1.0", "end-1c"), self._fonte,
                    self._largura_eco, 5))
            self.itemconfigure("caixa",
                               state="hidden" if coberta else "normal")
        except tk.TclError:
            pass                      # janela ja fechada

    # ------------------------------------------------------------ desenho
    def redesenhar(self, forcar=False):
        topo = self.canvasy(0)
        # pelo Tcl: focus_get() falha com o foco num menu suspenso
        focada = str(self.tk.call("focus")) == str(self.caixa_texto)
        super().redesenhar(forcar)
        # redesenhar volta ao topo: mantem onde a pessoa estava
        self._rolagem.ir_para(topo)
        if focada:
            self.caixa_texto.focus_set()

    def desenhar_conteudo(self, lay, largura, altura):
        util = min(largura - 2 * lay.f(24), lay.w(900))
        x0 = (largura - util) / 2
        self._barra_fim = lay.y(TOPO_ABAS) + lay.f(34 + 8)
        y = self._barra_fim + lay.f(24)
        self._texto(x0, y, "Sugestão", lay.f(26), "#ffffff", "bold",
                    familia="Segoe UI Black")
        self._texto(x0, y + lay.f(40),
                    "Mande uma ideia de melhoria ou um bug que você achou.",
                    lay.f(13), tv.CORES["suave"])
        y += lay.f(80)
        y = self._painel(x0, y, util, lay, "painel_mandar",
                         self._desenhar_formulario) + lay.f(18)
        y = self._painel(x0, y, util, lay, "painel_minhas",
                         self._desenhar_minhas)
        if self.admin:
            y = self._painel(x0, y + lay.f(18), util, lay, "painel_caixa",
                             self._desenhar_caixa)
        return y + lay.f(40)

    def _painel(self, x, y, largura, lay, chave, desenhar):
        """Desenha o conteudo e poe o vidro por baixo, na altura certa."""
        margem = lay.f(18)
        marca = self.create_line(0, 0, 0, 0, state="hidden")
        fim = desenhar(x + margem, y + margem, largura - 2 * margem, lay)
        fim += margem
        self._fotos[chave] = ImageTk.PhotoImage(
            _vidro(largura, fim - y, lay.f(14)))
        item = self.create_image(x, y, anchor="nw", image=self._fotos[chave])
        self.tag_lower(item, marca)
        self.delete(marca)
        return fim

    def _secao(self, x, y, texto, lay):
        self._texto(x, y, texto, lay.f(13), "#a78bfa", "bold")

    def _largura_botao(self, rotulo, lay):
        medida = tkfont.Font(family="Segoe UI", size=lay.f(13), weight="bold")
        return medida.measure(rotulo) + 2 * lay.f(18)

    def _clicavel(self, tag, comando):
        self.tag_bind(tag, "<Button-1>", lambda e: comando())
        self.tag_bind(tag, "<Enter>", lambda e: self.configure(cursor="hand2"))
        self.tag_bind(tag, "<Leave>", lambda e: self.configure(cursor=""))

    def _desenhar_formulario(self, x, y, largura, lay):
        self._secao(x, y, "MANDAR", lay)
        y += lay.f(28)

        # tipo: duas pilulas
        xt, altura = x, lay.f(34)
        for tipo, (glifo, rotulo) in _TIPOS.items():
            ativo = tipo == self.tipo
            largura_chip = self._largura_botao(rotulo, lay) + lay.f(20)
            tag = f"tipo_{tipo}"
            self._fotos[tag] = ImageTk.PhotoImage(_pilula(
                largura_chip, altura,
                ROXO + (255,) if ativo else (30, 24, 56, 230),
                None if ativo else LILAS + (110,)))
            self.create_image(xt, y, anchor="nw", image=self._fotos[tag],
                              tags=(tag,))
            self._fotos[tag + "_icone"] = ImageTk.PhotoImage(
                _icone(glifo, lay.f(16)))
            self.create_image(xt + lay.f(16), y + altura / 2, anchor="w",
                              image=self._fotos[tag + "_icone"], tags=(tag,))
            self._texto(xt + lay.f(38), y + altura / 2, rotulo, lay.f(13),
                        "#ffffff" if ativo else TEXTO_INATIVO,
                        "bold" if ativo else "normal", anchor="w", tags=(tag,))
            self._clicavel(tag, lambda t=tipo: self.escolher_tipo(t))
            xt += largura_chip + lay.f(8)
        y += altura + lay.f(12)

        # a caixa de texto e o contador
        altura_caixa = lay.f(132)
        self._fonte.configure(size=lay.f(13))
        self.caixa_texto.configure(font=self._fonte)
        self._y_caixa = y
        self._largura_eco = largura - 24
        self.create_rectangle(x, y, x + largura, y + altura_caixa,
                              fill=tv.CORES["entrada"], outline="")
        self._item_eco = self._texto(x + 10, y + 8, "", lay.f(13),
                                     tv.CORES["entrada_texto"])
        self.create_window(x, y, anchor="nw", window=self.caixa_texto,
                           width=largura, height=altura_caixa, tags=("caixa",))
        y += altura_caixa + lay.f(4)
        self._item_contador = self._texto(x + largura, y, "", lay.f(11),
                                          tv.CORES["suave"], anchor="ne")
        self._atualizar_contador()
        y += lay.f(20)

        y = self._desenhar_prints(x, y, lay) + lay.f(10)

        if self.tipo == "bug":
            d = sugestoes.dados_tecnicos(self.app)
            self._texto(x, y, f"Vai junto: versão {d['versao']}  ·  "
                        f"{d['resolucao']}  ·  {d['escala']}", lay.f(12),
                        tv.CORES["suave"])
            y += lay.f(26)

        rotulo = "Enviando..." if self.enviando else "Enviar"
        largura_botao = self._largura_botao(rotulo, lay)
        self._botao("enviar", x + largura - largura_botao, y, rotulo,
                    self.enviar, lay, cheio=not self.enviando)
        if self.aviso:
            item = self._texto(
                x, y + lay.f(18), self.aviso, lay.f(13),
                _ERRO if self._aviso_erro else _OK, "bold", anchor="w",
                width=largura - largura_botao - lay.f(16))
            return max(y + lay.f(36), self.bbox(item)[3])
        return y + lay.f(36)

    def _desenhar_prints(self, x, y, lay):
        """Miniaturas com o "✕" e os botoes de anexar."""
        lado = lay.f(_LADO_MINIATURA)
        meio = y + lado / 2
        rotulo = self._texto(x, meio, "Prints (até 3):", lay.f(13),
                             tv.CORES["suave"], anchor="w")
        x = self.bbox(rotulo)[2] + lay.f(12)
        for i, dados in enumerate(self.prints):
            with Image.open(io.BytesIO(dados)) as img:
                img.thumbnail((lado, lado))
                self._fotos[f"mini_{i}"] = ImageTk.PhotoImage(img)
            self.create_rectangle(x, y, x + lado, y + lado, fill="#14102a",
                                  outline="#4c3f7a")
            self.create_image(x + lado / 2, meio, image=self._fotos[f"mini_{i}"])
            tag, r = f"tirar_{i}", lay.f(9)
            self.create_oval(x + lado - r, y - r, x + lado + r, y + r,
                             fill="#9f3a4c", outline="", tags=(tag,))
            self._texto(x + lado, y, "✕", lay.f(10), "#ffffff", "bold",
                        anchor="center", tags=(tag,))
            self._clicavel(tag, lambda n=i: self.tirar_print(n))
            x += lado + lay.f(16)
        yb = meio - lay.f(18)
        x += self._botao("arquivo", x, yb, "+ Arquivo", self.escolher_arquivo,
                         lay) + lay.f(10)
        self._botao("colar", x, yb, "+ Colar", self.colar_print, lay)
        return y + lado

    def _desenhar_minhas(self, x, y, largura, lay):
        self._secao(x, y, "Minhas sugestões", lay)
        y += lay.f(30)
        if self.erro_lista:
            item = self._texto(x, y, self.erro_lista, lay.f(13), _ERRO,
                               width=largura)
            y = self.bbox(item)[3] + lay.f(10)
        if not self.minhas_lista:
            if self.erro_lista:
                return y
            vazio = ("Carregando..." if self.minhas_lista is None else
                     "—" if self._sem_internet() else
                     "Você ainda não mandou nada.")
            self._texto(x, y, vazio, lay.f(13), tv.CORES["suave"])
            return y + lay.f(24)
        for i, item in enumerate(self.minhas_lista):
            if i:
                self.create_line(x, y, x + largura, y, fill="#3a2f66")
                y += lay.f(12)
            y = self._desenhar_item(i, item, x, y, largura, lay) + lay.f(12)
        return y

    def _resumo(self, texto, largura, linhas=2):
        return _cortar(texto, self._fonte, largura, linhas)

    def _cabecalho_item(self, chave, item, x, meio, lay):
        """Codigo, tipo, data e status numa linha; devolve o x do fim."""
        glifo, nome_tipo = _TIPOS.get(item.get("tipo"), _TIPOS["sugestao"])

        def depois_de(desenho):
            return self.bbox(desenho)[2] + lay.f(12)

        xi = depois_de(self._texto(x, meio, f"#{item.get('codigo', '')}",
                                   lay.f(14), "#ffffff", "bold", anchor="w"))
        self._fotos[f"{chave}_icone"] = ImageTk.PhotoImage(
            _icone(glifo, lay.f(15)))
        self.create_image(xi, meio, anchor="w",
                          image=self._fotos[f"{chave}_icone"])
        xi = depois_de(self._texto(xi + lay.f(20), meio, nome_tipo, lay.f(13),
                                   TEXTO_INATIVO, anchor="w"))
        xi = depois_de(self._texto(
            xi, meio, _data_curta(item.get("criada_em")), lay.f(12),
            tv.CORES["suave"], anchor="w"))
        status = item.get("status")
        return xi + self._pilula_com_texto(
            f"{chave}_status", xi, meio,
            sugestoes.nome_do_status(status, item.get("tipo")),
            _COR_STATUS.get(status, _COR_STATUS["recebida"]), "#ffffff",
            lay) + lay.f(10)

    def _desenhar_item(self, i, item, x, y, largura, lay):
        meio = y + lay.f(12)
        xi = self._cabecalho_item(f"item_{i}", item, x, meio, lay)
        if item.get("novidade"):
            self._pilula_com_texto(f"item_novo_{i}", xi, meio, "novo",
                                   (245, 196, 81), "#241a05", lay)
        y += lay.f(30)

        texto = self._texto(x, y, self._resumo(item.get("texto"), largura),
                            lay.f(13), "#ffffff")
        y = self.bbox(texto)[3]
        if item.get("resposta"):
            resposta = self._texto(
                x + lay.f(14), y + lay.f(6), f"Resposta: {item['resposta']}",
                lay.f(13), "#c4b5fd", width=largura - lay.f(14))
            y = self.bbox(resposta)[3]
        return y

    def _pilula_com_texto(self, chave, x, meio, texto, cor, cor_texto, lay):
        medida = tkfont.Font(family="Segoe UI", size=lay.f(11), weight="bold")
        largura = medida.measure(texto) + lay.f(20)
        self._fotos[chave] = ImageTk.PhotoImage(
            _pilula(largura, lay.f(22), cor + (255,)))
        self.create_image(x, meio, anchor="w", image=self._fotos[chave])
        self._texto(x + largura / 2, meio, texto, lay.f(11), cor_texto, "bold",
                    anchor="center")
        return largura
