"""
A "Caixa de entrada" da guia Sugestao (item 35), o lado do admin: filtrar os
relatos, abrir um, ver os prints, responder e apagar.

E um mixin da PaginaSugestao (pagina_sugestao.py): o desenho usa os helpers
de la. As funcoes do banco nunca devolvem quem mandou, e aqui so sao
desenhados os campos conhecidos.
"""

import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk
from PIL import ImageTk

import sugestoes
import tema_visual as tv
from paginas import LILAS, ROXO, TEXTO_INATIVO, _pilula, _vidro
from registro import falha

MAX_RESPOSTA = 500
_ENCERRADOS = ("resolvida", "recusada")     # o banco apaga os prints
_LADO_PRINT = 110
_VERMELHO = (185, 28, 60)
_DADOS = (("versao", "versão "), ("resolucao", ""), ("escala", ""))


class CaixaDeEntradaMixin:
    """Estado, acoes e desenho da caixa de entrada."""

    def _iniciar_caixa(self):
        self.filtro = None            # None = todas
        self.caixa_lista = None       # None = carregando
        self.aberta = None            # o relato aberto (dict)
        self.prints_abertos = []      # JPEG do relato aberto
        self.status_escolhido = "recebida"
        self.menu_status = None       # criado so para o admin
        self.salvando = False         # salvar/apagar em andamento
        self._erro_caixa = ""
        self._erro_acao = ""          # salvar/apagar de um relato ja fechado
        self._erro_prints = ""
        self._aviso_caixa, self._aviso_caixa_erro = "", False
        self._pedido_caixa = 0        # so a lista mais recente vale
        self._pedido_prints = 0
        self._visor = None
        self._item_contador_resposta = None
        self._item_eco_resposta = None
        self._y_resposta = self._y_status = 0
        self.caixa_resposta = tk.Text(
            self, wrap="word", relief="flat", bd=0, highlightthickness=0,
            undo=True, bg=tv.CORES["entrada"], fg=tv.CORES["entrada_texto"],
            insertbackground=tv.CORES["entrada_texto"], padx=10, pady=8)
        self.caixa_resposta.bind("<<Modified>>", self._ao_digitar_resposta)
        self.caixa_resposta.bind("<MouseWheel>", self._roda_na_caixa)

    # ------------------------------------------------------------ dados
    def carregar_caixa(self):
        if not self.admin:
            return
        self._pedido_caixa += 1
        pedido = self._pedido_caixa
        if self._sem_internet():
            self.caixa_lista, self._erro_caixa = [], ""
            self._atualizar_tela()
            return
        sb, filtro = self.app.supabase, self.filtro

        def ao_terminar(ok, lista):
            if pedido != self._pedido_caixa:
                return
            if ok:
                self.caixa_lista, self._erro_caixa = lista, ""
                for item in lista:
                    if self._esta_aberta(item.get("id")):
                        self.aberta.update(item)
            else:
                self.caixa_lista = self.caixa_lista or []
                self._erro_caixa = "Não deu para carregar a caixa de entrada."
            self._atualizar_tela()

        self.app._em_segundo_plano(
            lambda: sugestoes.caixa(sb, filtro), ao_terminar)

    def _carregar_prints(self):
        self._pedido_prints += 1
        pedido, sb = self._pedido_prints, self.app.supabase
        id_ = self.aberta.get("id")

        def ao_terminar(ok, lista):
            if pedido != self._pedido_prints or not self._esta_aberta(id_):
                return
            if ok and lista:
                self.prints_abertos = lista
            elif ok:
                # o banco ja apagou: a contagem do item estava velha
                self._erro_prints = "Sem prints."
                for relato in [self.aberta] + (self.caixa_lista or []):
                    if relato.get("id") == id_:
                        relato["prints"] = 0
            else:
                self._erro_prints = "Não deu para carregar os prints."
            self._atualizar_tela()

        self.app._em_segundo_plano(
            lambda: sugestoes.prints_de(sb, id_), ao_terminar)

    def _esta_aberta(self, id_):
        return self.aberta is not None and self.aberta.get("id") == id_

    def _esquecer_caixa(self):
        """A conta deixou de ser admin: nada da caixa fica guardado."""
        self.caixa_lista = None
        self._erro_acao = ""
        self._fechar()

    # ------------------------------------------------------------- acoes
    def filtrar(self, status):
        self.filtro = status
        self.caixa_lista = None
        self._erro_acao = ""
        self._fechar()
        self._atualizar_tela()
        self.carregar_caixa()

    def _fechar(self):
        self.aberta = None
        self.prints_abertos = []
        self._erro_prints = ""
        self._aviso_caixa = ""

    def _alternar(self, item):
        """Clique na linha: abre; na linha ja aberta, fecha."""
        if self._esta_aberta(item.get("id")):
            self._fechar()
            self._atualizar_tela()
        else:
            self.abrir(item)

    def abrir(self, item):
        self._fechar()
        self.aberta = dict(item)
        self.status_escolhido = item.get("status") or "recebida"
        # o banco sobrescreve a resposta: ela comeca com a que ja existe
        self.caixa_resposta.delete("1.0", "end")
        self.caixa_resposta.insert("1.0", item.get("resposta") or "")
        self.caixa_resposta.edit_reset()
        if item.get("prints") and not self._sem_internet():
            self._carregar_prints()
        self._atualizar_tela()

    def _escolher_status(self, nome):
        tipo = (self.aberta or {}).get("tipo")
        for status in sugestoes.STATUS:
            if sugestoes.nome_do_status(status, tipo) == nome:
                self.status_escolhido = status

    def _salvar_da_tela(self):
        self.salvar_resposta(self.status_escolhido,
                             self.caixa_resposta.get("1.0", "end-1c"))

    def salvar_resposta(self, status, resposta):
        if self.aberta is None or self.salvando:
            return
        if self._sem_internet():
            return self._avisar_caixa("A guia Sugestão precisa de internet.")
        if len(resposta.strip()) > MAX_RESPOSTA:
            return self._avisar_caixa(
                "A resposta pode ter até 500 caracteres.")
        item = self.aberta
        if status in _ENCERRADOS and item.get("prints"):
            nome = sugestoes.nome_do_status(status, item.get("tipo"))
            if not messagebox.askyesno(
                    "Apagar os prints?",
                    f"Ao salvar como \"{nome}\", os prints serão apagados. "
                    "Continuar?", parent=self.app):
                return
        sb, id_ = self.app.supabase, item.get("id")

        def salvo():
            mudancas = {"status": status,
                        "resposta": resposta.strip() or None}
            if status in _ENCERRADOS:
                mudancas["prints"] = 0
            for relato in self.caixa_lista or []:
                if relato.get("id") == id_:
                    relato.update(mudancas)
            if self._esta_aberta(id_):
                self.aberta.update(mudancas)
                if status in _ENCERRADOS:
                    self._pedido_prints += 1      # prints a caminho: ignorar
                    self.prints_abertos = []
                self._avisar_caixa("Salvo!", erro=False)

        self._mandar(
            lambda: sugestoes.responder(sb, id_, status, resposta), salvo,
            id_, item.get("codigo", ""), "salvar")

    def apagar_aberta(self):
        if self.aberta is None or self.salvando:
            return
        if self._sem_internet():
            return self._avisar_caixa("A guia Sugestão precisa de internet.")
        id_, codigo = self.aberta.get("id"), self.aberta.get("codigo", "")
        if not messagebox.askyesno(
                "Apagar o relato?",
                f"Apagar o relato #{codigo}? Não tem volta.",
                parent=self.app):
            return
        sb = self.app.supabase

        def apagado():
            self.caixa_lista = [i for i in self.caixa_lista or []
                                if i.get("id") != id_]
            if self._esta_aberta(id_):
                self._fechar()

        self._mandar(lambda: sugestoes.apagar(sb, id_), apagado, id_,
                     codigo, "apagar")

    def _mandar(self, chamada, deu_certo, id_, codigo, verbo):
        """Salvar/apagar em segundo plano; depois recarrega a caixa."""
        self.salvando = True
        self._aviso_caixa = self._erro_acao = ""
        self._atualizar_tela()

        def trabalho():
            # o erro volta junto: _em_segundo_plano nao o repassa
            try:
                chamada()
            except Exception as erro:
                return erro
            return None

        def ao_terminar(ok, erro):
            self.salvando = False
            if not ok:
                erro = RuntimeError("caixa")
            if erro is not None:
                mensagem = sugestoes.mensagem_do_erro(
                    erro, f"Não deu para {verbo} agora (sem internet?).")
                if self._esta_aberta(id_):
                    self._avisar_caixa(mensagem)
                else:
                    # o relato fechou: o aviso fica na caixa, com o codigo
                    self._erro_acao = f"#{codigo}: {mensagem}"
                    self._atualizar_tela()
                return
            deu_certo()
            self._atualizar_tela()
            self.carregar_caixa()

        self.app._em_segundo_plano(trabalho, ao_terminar)

    def _avisar_caixa(self, texto, erro=True):
        self._aviso_caixa, self._aviso_caixa_erro = texto, erro
        self._atualizar_tela()

    def ampliar(self, i):
        """O print numa janela a parte, cabendo na tela."""
        if not 0 <= i < len(self.prints_abertos):
            return None
        try:
            img = sugestoes.abrir_print(self.prints_abertos[i])
            img.thumbnail((int(self.winfo_screenwidth() * 0.9),
                           int(self.winfo_screenheight() * 0.85)))
            if self._visor is not None and self._visor.winfo_exists():
                self._visor.destroy()
            janela = tk.Toplevel(self.app, bg="#191334")
            janela.foto = ImageTk.PhotoImage(img, master=janela)
        except Exception as erro:
            falha("[Sugestao] ampliar o print", erro)
            return None
        janela.title(f"Print {i + 1}")
        tk.Label(janela, image=janela.foto, bd=0, bg="#191334").pack()
        janela.bind("<Escape>", lambda e: janela.destroy())
        janela.focus_set()
        self._visor = janela
        return janela

    # ------------------------------------------------------ caixa de texto
    def _ao_digitar_resposta(self, _evento=None):
        if not self.caixa_resposta.edit_modified():
            return
        self.caixa_resposta.edit_modified(False)
        self._atualizar_contador_resposta()

    def _atualizar_contador_resposta(self):
        if self._item_contador_resposta is None:
            return
        total = len(self.caixa_resposta.get("1.0", "end-1c").strip())
        self.itemconfigure(
            self._item_contador_resposta, text=f"{total}/{MAX_RESPOSTA}",
            fill="#fb7185" if total > MAX_RESPOSTA else tv.CORES["suave"])

    def _fixar(self):
        super()._fixar()
        # janelas embutidas ficam por cima: somem sob a barra de guias
        try:
            for tag, y in (("caixa_resposta", self._y_resposta),
                           ("caixa_status", self._y_status)):
                if not self.find_withtag(tag):
                    continue
                coberta = y - self.canvasy(0) < self._barra_fim
                if coberta == (self.itemcget(tag, "state") == "hidden"):
                    continue
                if coberta and tag == "caixa_resposta":
                    self.itemconfigure(
                        self._item_eco_resposta, text=self._resumo(
                            self.caixa_resposta.get("1.0", "end-1c"),
                            self._largura_eco, 4))
                self.itemconfigure(
                    tag, state="hidden" if coberta else "normal")
        except tk.TclError:
            pass                      # janela ja fechada

    def redesenhar(self, forcar=False):
        focada = str(self.tk.call("focus")) == str(self.caixa_resposta)
        super().redesenhar(forcar)
        if focada and self.aberta is not None:
            self.caixa_resposta.focus_set()

    # ------------------------------------------------------------ desenho
    def _desenhar_caixa(self, x, y, largura, lay):
        # o canvas foi limpo: os itens antigos da resposta nao existem mais
        self._item_contador_resposta = self._item_eco_resposta = None
        self._secao(x, y, "Caixa de entrada", lay)
        y = self._desenhar_filtro(x, y + lay.f(28), largura, lay) + lay.f(12)
        for erro in (self._erro_caixa, self._erro_acao):
            if erro:
                item = self._texto(x, y, erro, lay.f(13), "#fb7185",
                                   width=largura)
                y = self.bbox(item)[3] + lay.f(10)
        if not self.caixa_lista and self.aberta is None:
            vazio = ("Carregando..." if self.caixa_lista is None else
                     "Nada por aqui.")
            self._texto(x, y, vazio, lay.f(13), tv.CORES["suave"])
            return y + lay.f(24)
        achou = False
        for i, item in enumerate(self.caixa_lista or []):
            aberta = self._esta_aberta(item.get("id"))
            y = self._desenhar_linha(i, item, aberta, x, y, largura, lay)
            if aberta:
                achou = True
                y = self._desenhar_aberta(x, y + lay.f(10), largura, lay)
            y += lay.f(8)
        if self.aberta is not None and not achou:
            # saiu do filtro depois de salvar: continua na tela
            y = self._desenhar_linha("fora", self.aberta, True, x, y, largura,
                                     lay)
            y = self._desenhar_aberta(x, y + lay.f(10), largura, lay)
        return y

    def _desenhar_filtro(self, x, y, largura, lay):
        """Pilulas: Todas e os 4 status."""
        altura, xf = lay.f(30), x
        for status in (None,) + sugestoes.STATUS:
            rotulo = ("Todas" if status is None else
                      sugestoes.nome_do_status(status, "bug"))
            if status == "resolvida":
                rotulo = "Resolvida / Implementada"
            largura_chip = self._largura_botao(rotulo, lay) - lay.f(8)
            if xf > x and xf + largura_chip > x + largura:
                xf, y = x, y + altura + lay.f(8)
            ativo = status == self.filtro
            tag = f"filtro_{status or 'todas'}"
            self._fotos[tag] = ImageTk.PhotoImage(_pilula(
                largura_chip, altura,
                ROXO + (255,) if ativo else (30, 24, 56, 230),
                None if ativo else LILAS + (110,)))
            self.create_image(xf, y, anchor="nw", image=self._fotos[tag],
                              tags=(tag,))
            self._texto(xf + largura_chip / 2, y + altura / 2, rotulo,
                        lay.f(12), "#ffffff" if ativo else TEXTO_INATIVO,
                        "bold" if ativo else "normal", anchor="center",
                        tags=(tag,))
            self._clicavel(tag, lambda s=status: self.filtrar(s))
            xf += largura_chip + lay.f(8)
        return y + altura

    def _desenhar_linha(self, i, item, aberta, x, y, largura, lay):
        """Cabecalho e comeco do texto; a linha inteira e clicavel."""
        marca = self.create_line(0, 0, 0, 0, state="hidden")
        margem = lay.f(10)
        self._cabecalho_item(f"relato_{i}", item, x + margem,
                             y + margem + lay.f(12), lay)
        self._texto(x + largura - margem, y + margem + lay.f(12),
                    "⌄" if aberta else "›", lay.f(16), TEXTO_INATIVO,
                    anchor="e")
        resumo = self._texto(
            x + margem, y + margem + lay.f(30),
            self._resumo(item.get("texto"), largura - 2 * margem, 1),
            lay.f(13), "#ffffff")
        fim = self.bbox(resumo)[3] + margem
        chave = f"relato_fundo_{i}"
        self._fotos[chave] = ImageTk.PhotoImage(
            _vidro(largura, fim - y, lay.f(10), alfa=220 if aberta else 110))
        fundo = self.create_image(x, y, anchor="nw", image=self._fotos[chave])
        self.tag_lower(fundo, marca)
        tag = f"relato_{i}"
        for desenho in self.find_all():
            if desenho == fundo or desenho > marca:
                self.addtag_withtag(tag, desenho)
        self.delete(marca)
        self._clicavel(tag, lambda r=item: self._alternar(r))
        return fim

    def _desenhar_aberta(self, x, y, largura, lay):
        item = self.aberta
        texto = self._texto(x, y, item.get("texto") or "", lay.f(13),
                            "#ffffff", width=largura)
        y = self.bbox(texto)[3] + lay.f(8)

        dados = item.get("dados") or {}
        partes = [prefixo + str(dados[chave])
                  for chave, prefixo in _DADOS if dados.get(chave)]
        if partes:
            linha = self._texto(x, y, "  ·  ".join(partes), lay.f(12),
                                tv.CORES["suave"], width=largura)
            y = self.bbox(linha)[3] + lay.f(8)

        if item.get("prints") or self._erro_prints:
            y = self._desenhar_prints_do_relato(x, y, lay) + lay.f(10)

        y = self._desenhar_status(x, y, item, lay) + lay.f(10)

        rotulo = self._texto(x, y, "Resposta", lay.f(13), tv.CORES["suave"])
        y = self.bbox(rotulo)[3] + lay.f(4)
        altura_caixa = lay.f(96)
        self._fonte.configure(size=lay.f(13))
        self.caixa_resposta.configure(font=self._fonte)
        self._y_resposta = y
        self.create_rectangle(x, y, x + largura, y + altura_caixa,
                              fill=tv.CORES["entrada"], outline="")
        self._item_eco_resposta = self._texto(x + 10, y + 8, "", lay.f(13),
                                              tv.CORES["entrada_texto"])
        self.create_window(x, y, anchor="nw", window=self.caixa_resposta,
                           width=largura, height=altura_caixa,
                           tags=("caixa_resposta",))
        y += altura_caixa + lay.f(4)
        self._item_contador_resposta = self._texto(
            x + largura, y, "", lay.f(11), tv.CORES["suave"], anchor="ne")
        self._atualizar_contador_resposta()
        y += lay.f(20)

        salvar = "Aguarde..." if self.salvando else "Salvar"
        largura_salvar = self._largura_botao(salvar, lay)
        largura_apagar = self._largura_botao("Apagar", lay)
        xb = x + largura - largura_salvar
        self._botao("salvar", xb, y, salvar, self._salvar_da_tela, lay,
                    cheio=not self.salvando)
        self._botao_apagar(xb - lay.f(10) - largura_apagar, y,
                           largura_apagar, lay)
        fim = y + lay.f(36)
        if self._aviso_caixa:
            aviso = self._texto(
                x, y + lay.f(18), self._aviso_caixa, lay.f(13),
                "#fb7185" if self._aviso_caixa_erro else "#34d399", "bold",
                anchor="w",
                width=largura - largura_salvar - largura_apagar - lay.f(30))
            fim = max(fim, self.bbox(aviso)[3])
        return fim

    def _desenhar_prints_do_relato(self, x, y, lay):
        """Miniaturas; o clique amplia."""
        if not self.prints_abertos:
            self._texto(x, y, self._erro_prints or "Carregando os prints...",
                        lay.f(12), tv.CORES["suave"])
            return y + lay.f(20)
        lado = lay.f(_LADO_PRINT)
        for i, dados in enumerate(self.prints_abertos):
            tag = f"ampliar_{i}"
            xm = x + i * (lado + lay.f(12))
            self.create_rectangle(xm, y, xm + lado, y + lado, fill="#14102a",
                                  outline="#4c3f7a", tags=(tag,))
            try:
                img = sugestoes.abrir_print(dados)
                img.thumbnail((lado, lado))
                self._fotos[f"caixa_mini_{i}"] = ImageTk.PhotoImage(img)
                self.create_image(xm + lado / 2, y + lado / 2,
                                  image=self._fotos[f"caixa_mini_{i}"],
                                  tags=(tag,))
            except Exception as erro:
                falha("[Sugestao] miniatura do print", erro)
                self._texto(xm + lado / 2, y + lado / 2, "Print inválido",
                            lay.f(11), tv.CORES["suave"], anchor="center",
                            tags=(tag,))
            self._clicavel(tag, lambda n=i: self.ampliar(n))
        return y + lado

    def _desenhar_status(self, x, y, item, lay):
        """"Status" e o menu, com os nomes do tipo do relato."""
        altura, largura_menu = lay.f(32), lay.f(200)
        rotulo = self._texto(x, y + altura / 2, "Status", lay.f(13),
                             tv.CORES["suave"], anchor="w")
        x = self.bbox(rotulo)[2] + lay.f(12)
        if self.menu_status is None:
            self.menu_status = ctk.CTkOptionMenu(
                self, values=[""], command=self._escolher_status,
                fg_color=tv.CORES["botao_escuro"],
                button_color=tv.CORES["roxo"],
                button_hover_color=tv.CORES["roxo_hover"],
                bg_color=tv.CORES["botao_escuro"])
            self.menu_status.bind(
                "<MouseWheel>", lambda e: self._rolagem.roda(e.delta))
        tipo = item.get("tipo")
        self.menu_status.configure(
            values=[sugestoes.nome_do_status(s, tipo)
                    for s in sugestoes.STATUS])
        nome = sugestoes.nome_do_status(self.status_escolhido, tipo)
        self.menu_status.set(nome)
        self._y_status = y
        # o desenho por baixo aparece quando o menu some sob as guias
        self.create_rectangle(x, y, x + largura_menu, y + altura,
                              fill=tv.CORES["botao_escuro"], outline="")
        self._texto(x + lay.f(12), y + altura / 2, nome, lay.f(12),
                    anchor="w")
        self.create_window(x, y, anchor="nw", window=self.menu_status,
                           width=largura_menu, height=altura,
                           tags=("caixa_status",))
        return y + altura

    def _botao_apagar(self, x, y, largura, lay):
        altura, tag = lay.f(36), "botao_apagar"
        self._fotos[tag] = ImageTk.PhotoImage(
            _pilula(largura, altura, _VERMELHO + (255,)))
        self.create_image(x, y, anchor="nw", image=self._fotos[tag],
                          tags=(tag,))
        self._texto(x + largura / 2, y + altura / 2, "Apagar", lay.f(13),
                    "#ffffff", "bold", anchor="center", tags=(tag,))
        self._clicavel(tag, self.apagar_aberta)
