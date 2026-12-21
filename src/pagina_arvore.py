# -*- coding: utf-8 -*-
"""
A pagina da arvore do Despertar e da Libertacao de um personagem (como a
maquete aprovada em 20/12).

Abre ao clicar no bloco DESPERTAR · LIBERTACAO do card. Em cima, o
cabecalho (contagens, perfeitos e a nota); no meio, a arvore grande no
desenho do jogo (Despertar em cima, em zigue-zague; a Libertacao embaixo,
saindo do 2o principal, o LV1); embaixo, a lista "Nucleo principal" /
"Nucleo de apoio" como a do jogo.

Clicar num nucleo abre a edicao a mao (janela_nucleo.py). Na conta de
outra pessoa (Guilda) e so para ver: clicar nao abre nada.

As regras ficam em arvore_despertar.py; aqui so desenha.
"""

from tkinter import font as tkfont

from PIL import ImageTk

import arvore_despertar as arvore
import tema_visual as tv
from card_personagem import CORES_RARIDADE, _fracao
from dados_app import NOMES_RARIDADES
from paginas import TOPO_ABAS, PaginaBase, _vidro
from registro import falha

AMARELO = "#fcd34d"            # bolinha: status fora do ideal
VERDE = "#4ade80"
ROXO = "#8b5cf6"
APAGADO_FUNDO = "#1f1c33"
APAGADO_BORDA = "#3a3456"
APAGADO_LINHA = "#2e2946"
LINHA_ACESA = "#8f87ad"

# o Estado da Libertacao: o botao cicla nesta ordem
PROXIMO_ESTADO = {"FALSO": "VERDADEIRO", "VERDADEIRO": "INEXISTENTE",
                  "INEXISTENTE": "FALSO"}
ROTULO_ESTADO = {"FALSO": "Libertação: não feita",
                 "VERDADEIRO": "Libertação: feita",
                 "INEXISTENTE": "Libertação: não existe"}

# rotulo curto dos principais (dentro/abaixo do losango)
ROTULOS_CURTOS = {"Habilidade": "HAB"}
SAIDA_LIBERTACAO = arvore.SAIDA_LIBERTACAO   # a Libertacao sai do LV1


def estado_dos_dados(dados):
    """O Estado da Libertacao dos dados do card (vazio = FALSO)."""
    return arvore.estado((dados or {}).get("libertacao"))


def nucleos_dos_dados(dados):
    """Os 22 nucleos: a arvore anotada ou, sem ela, os contadores antigos
    (abre os N primeiros, sem dados)."""
    dados = dados or {}
    texto = dados.get("arvore") or ""
    if arvore.anotada(texto):
        return arvore.ler(texto)
    return arvore.de_contadores(dados.get("nucleo"),
                                dados.get("libertacao_nucleos"))


def rotulo_curto(indice):
    n = arvore.NUCLEOS[indice]
    if n["secao"] == "despertar":
        return ROTULOS_CURTOS.get(n["rotulo"], n["rotulo"])
    return "L" + n["rotulo"].split()[-1]


def nome_do_nucleo(indice):
    """'LV1', 'Libertação 2' ou '2º apoio depois da Habilidade'."""
    n = arvore.NUCLEOS[indice]
    if n["tipo"] == "principal":
        return n["rotulo"]
    onde = arvore._onde(indice)
    return onde[:1].upper() + onde[1:]


def _posicao_do_apoio(indice):
    """'1º apoio · HAB' / '1º apoio · L1' (o apoio e o que vem depois do principal)."""
    # o principal de que o apoio sai: o ultimo principal antes dele
    principal = max(i for i in range(indice) if arvore.NUCLEOS[i]["tipo"] == "principal")
    return f"{arvore._ordinal_apoio(indice)}º apoio · {rotulo_curto(principal)}"


def texto_do_valor(indice, pos):
    """'Dano Crítico 26,83%' / 'Ataque Especial 800' de um apoio anotado."""
    info = arvore._info(arvore.NUCLEOS[indice]["lista"], pos["status"])
    numero = arvore._formatar_valor(pos["valor"]).replace(".", ",")
    if info is None:              # (ler() ja descarta status de outra lista)
        return f"{arvore.nome_status(pos['status'])} {numero}"
    return f"{info[1]} {numero}{'%' if info[4] else ''}"


class PaginaArvore(PaginaBase):

    CHAVE = "maestria"
    LARGURA = 1100

    def __init__(self, app):
        super().__init__(app)
        self.nome = ""
        self.dados = {}
        self.abas = None
        self.somente_ver = False
        self.estado = "FALSO"
        self.nucleos = [None] * arvore.TOTAL_NUCLEOS
        self.anotada = False

    # ------------------------------------------------------------ dados --
    def definir(self, nome, dados, somente_ver=False, abas=None):
        self.nome = str(nome)
        self.abas = abas
        self.somente_ver = bool(somente_ver)
        # a guia acesa: a Guilda (conta de outra pessoa) ou a Maestria
        self.CHAVE = "guilda" if self.somente_ver else "maestria"
        self._ler(dados)
        if self.visivel():
            self.redesenhar(forcar=True)

    def _ler(self, dados):
        self.dados = dict(dados or {})
        self.estado = estado_dos_dados(self.dados)
        self.anotada = arvore.anotada(self.dados.get("arvore") or "")
        self.nucleos = nucleos_dos_dados(self.dados)

    def recarregar(self):
        """Os dados mudaram (edicao): le de novo e redesenha no mesmo lugar."""
        try:
            self._ler(self.app._dados_personagem(self.nome, self.abas))
            if not self.visivel():
                return
            topo = self.yview()[0]
            self.redesenhar(forcar=True)
            self.yview_moveto(topo)
            self._fixar()
        except Exception as erro:
            falha("[Arvore] recarregar a pagina", erro)

    def vista(self):
        """O que aparece aceso: sem a Libertacao feita, a parte de baixo
        fica trancada (os dados continuam guardados)."""
        if self.estado == "VERDADEIRO":
            return list(self.nucleos)
        return self.nucleos[:arvore.TOTAL_DESPERTAR] + [None] * (
            arvore.TOTAL_NUCLEOS - arvore.TOTAL_DESPERTAR)

    # ------------------------------------------------------------ acoes --
    def voltar(self):
        if self.somente_ver:
            self.app.voltar_para_conta()
        else:
            self.app.ir_para("maestria")

    def clicar_nucleo(self, indice):
        """Abre a edicao a mao do nucleo (nada na conta de outra pessoa)."""
        if self.somente_ver:
            return None
        try:
            from janela_nucleo import JanelaNucleo
            atual = getattr(self.app, "_janela_nucleo", None)
            if atual is not None and atual.winfo_exists():
                if atual.valido():
                    atual.mostrar(self.nome, indice)
                atual.lift()
                return atual
            self.app._janela_nucleo = JanelaNucleo(self.app, self.nome, indice)
            return self.app._janela_nucleo
        except Exception as erro:
            falha("[Arvore] abrir a edicao do nucleo", erro)
            return None

    def trocar_estado(self):
        """FALSO -> VERDADEIRO -> INEXISTENTE -> FALSO (vale na hora e salva)."""
        if self.somente_ver:
            return
        from config_app import ABA_GERAL
        from dados_app import _coluna_no_df
        df = self.app.dfs.get(ABA_GERAL)
        if df is None or _coluna_no_df(df, "libertacao") is None:
            self.app.status("Não deu para gravar o estado da Libertação "
                            "nesta conta.")
            return
        novo = PROXIMO_ESTADO.get(self.estado, "FALSO")
        # sem arvore anotada, so o Estado muda (nao inventa a arvore a
        # partir dos contadores)
        mudou = self.app.gravar_arvore(
            self.nome, self.nucleos if self.anotada else None, estado=novo)
        # (gravar_arvore ja redesenhou esta pagina)
        if mudou and getattr(self.app, "usar_supabase", False):
            self.app.salvar_supabase()

    # ------------------------------------------------------------ textos --
    def dica(self, indice):
        """O texto do balao ao passar o mouse num nucleo."""
        n = arvore.NUCLEOS[indice]
        pos = self.vista()[indice]
        titulo = nome_do_nucleo(indice)
        if n["tipo"] == "principal":
            return f"{titulo} · {'bloqueado' if pos is None else n['valor']}"
        ideal = arvore.perfeito(self.nome, indice)
        if pos is None:
            linhas = [f"{titulo} · bloqueado"]
        elif not pos.get("status"):
            linhas = [f"{titulo} · desbloqueado, sem dados"]
        else:
            cor = NOMES_RARIDADES.get(pos.get("cor"), "sem cor")
            linhas = [titulo, f"{texto_do_valor(indice, pos)} · {cor}"]
            if pos["status"] == ideal:
                linhas.append("Status perfeito")
                return "\n".join(linhas)
        linhas.append(f"o ideal aqui é {arvore.nome_status(ideal)}")
        return "\n".join(linhas)

    def _contagens(self, inicio, fim):
        vista = self.vista()
        abertos = sum(1 for i in range(inicio, fim) if vista[i] is not None)
        apoios = [i for i in range(inicio, fim)
                  if arvore.NUCLEOS[i]["tipo"] == "apoio"]
        epicos = sum(1 for i in apoios if vista[i] is not None
                     and vista[i].get("cor") in arvore.EPICOS_OU_MAIS)
        perfeitos = sum(1 for i in apoios if vista[i] is not None
                        and vista[i].get("status")
                        and vista[i]["status"] == arvore.perfeito(self.nome, i))
        return abertos, fim - inicio, epicos, perfeitos, len(apoios)

    def _epicos(self, inicio, fim, calculado):
        """Epicos+ da secao: o salvo enquanto nenhum apoio dela tem cor
        (arvore ainda sem as cores); depois, o calculado."""
        if any(p is not None and p.get("apoio") and p.get("cor")
               for p in self.nucleos[inicio:fim]):
            return calculado
        if inicio == 0:
            return _fracao(self.dados.get("nucleos_epicos"))[0]
        salvo = arvore._numero(self.dados.get("libertacao_epicos"))
        return int(salvo) if salvo is not None else calculado

    # --------------------------------------------------------- desenho
    def desenhar_conteudo(self, lay, largura, altura):
        util = min(largura - 2 * lay.f(24), lay.w(self.LARGURA))
        x0 = (largura - util) / 2
        y = lay.y(TOPO_ABAS) + lay.f(34 + 8) + lay.f(20)
        rotulo = "‹  Voltar"
        self._botao("voltar", x0, y, rotulo, self.voltar, lay, cheio=True)
        if self.somente_ver:
            self._texto(x0 + util, y + lay.f(18), "somente leitura", lay.f(13),
                        "#f59e0b", "bold", anchor="e")
        y += lay.f(36) + lay.f(16)
        y = self._cabecalho(x0, y, util, lay) + lay.f(16)
        y = self._arvore(x0, y, util, lay) + lay.f(16)
        y = self._lista(x0, y, util, lay)
        return y + lay.f(40)

    def _cabecalho(self, x0, y, util, lay):
        alto = lay.f(172)
        self._fotos["cab"] = ImageTk.PhotoImage(_vidro(util, alto, lay.f(14), 205))
        self.create_image(x0, y, anchor="nw", image=self._fotos["cab"])
        xe = x0 + lay.f(22)
        self._texto(xe, y + lay.f(16), f"{self.nome} · Despertar e Libertação",
                    lay.f(20), "#ffffff", "bold")
        # contagens por secao
        a, t, e, p, n = self._contagens(0, arvore.TOTAL_DESPERTAR)
        e = self._epicos(0, arvore.TOTAL_DESPERTAR, e)
        self._texto(xe, y + lay.f(54), f"Despertar {a}/{t} · Épicos+ {e}/9 · "
                    f"perfeitos {p}/{n}", lay.f(13), tv.CORES["texto"], "bold")
        if self.estado == "INEXISTENTE":
            linha = "Este personagem não tem Libertação"
        elif self.estado != "VERDADEIRO":
            linha = "Libertação ainda não feita"
        else:
            a, t, e, p, n = self._contagens(arvore.TOTAL_DESPERTAR,
                                            arvore.TOTAL_NUCLEOS)
            e = self._epicos(arvore.TOTAL_DESPERTAR, arvore.TOTAL_NUCLEOS, e)
            linha = (f"Libertação {a}/{t} · Épicos+ {e}/4 · "
                     f"perfeitos {p}/{n}")
        self._texto(xe, y + lay.f(78), linha, lay.f(13), tv.CORES["suave"], "bold")
        # proximo passo
        if self.anotada:
            passo = arvore.proximo_passo(self.nucleos, self.nome, self.estado)
        else:
            passo = "Anote a árvore para ver o diagnóstico (clique num núcleo)"
        self._texto(xe, y + lay.f(108), passo, lay.f(13),
                    VERDE if passo == "Árvore perfeita" else "#c4b5fd", "bold",
                    tags=("passo",))
        # nota e perfeitos no total (a direita)
        xd = x0 + util - lay.f(22)
        if self.anotada:
            nota = arvore.nota(self.nucleos, self.nome, self.estado)
            self._texto(xd, y + lay.f(16), f"{nota}%", lay.f(34),
                        VERDE if nota >= 100 else "#ffffff", "bold", anchor="ne",
                        tags=("nota",))
        else:
            self._texto(xd, y + lay.f(16), "—", lay.f(34), tv.CORES["suave"],
                        "bold", anchor="ne", tags=("nota",))
        self._texto(xd, y + lay.f(66), "nota da árvore", lay.f(12),
                    tv.CORES["suave"], anchor="ne")
        fim = (arvore.TOTAL_DESPERTAR if self.estado == "INEXISTENTE"
               else arvore.TOTAL_NUCLEOS)
        _a, _t, _e, perf, total = self._contagens(0, fim)
        self._texto(xd, y + lay.f(86), f"perfeitos {perf}/{total}", lay.f(13),
                    tv.CORES["texto"], "bold", anchor="ne")
        # o Estado da Libertacao
        rotulo = ROTULO_ESTADO.get(self.estado, ROTULO_ESTADO["FALSO"])
        if self.somente_ver:
            self._texto(xd, y + alto - lay.f(16), rotulo, lay.f(13),
                        tv.CORES["suave"], "bold", anchor="se")
        else:
            medida = tkfont.Font(family="Segoe UI", size=lay.f(13), weight="bold")
            largura_b = medida.measure(rotulo) + 2 * lay.f(18)
            self._botao("estado", xd - largura_b, y + alto - lay.f(36) - lay.f(10),
                        rotulo, self.trocar_estado, lay)
        return y + alto

    # ------------------------------------------------------------ arvore --
    def _posicoes(self, x0, y, util, lay):
        """Centro de cada nucleo: o desenho do jogo
        (arvore.posicoes_na_caixa) encaixado no painel."""
        lado = lay.f(40)
        return dict(enumerate(arvore.posicoes_na_caixa(
            x0 + lado, y + lay.f(40), util - 2 * lado, lay.f(330),
            margem=lay.f(26))))

    def _arvore(self, x0, y, util, lay):
        alto = lay.f(40) + lay.f(330) + lay.f(34)   # + os rotulos de baixo
        self._fotos["arvore"] = ImageTk.PhotoImage(_vidro(util, alto, lay.f(14), 190))
        self.create_image(x0, y, anchor="nw", image=self._fotos["arvore"])
        pontos = self._posicoes(x0, y, util, lay)
        self._texto(x0 + lay.f(22), y + lay.f(16), "DESPERTAR", lay.f(12),
                    "#a78bfa", "bold")
        # a Libertacao desce para a direita: o canto de baixo a esquerda
        # fica livre para o titulo e o aviso
        y_lib = pontos[arvore.TOTAL_DESPERTAR + 1][1]
        self._texto(x0 + lay.f(22), y_lib, "LIBERTAÇÃO", lay.f(12),
                    "#a78bfa", "bold", anchor="w")
        vista = self.vista()
        ligacoes = [(i, i + 1) for i in range(arvore.TOTAL_NUCLEOS - 1)
                    if i != arvore.TOTAL_DESPERTAR - 1]
        ligacoes.append((SAIDA_LIBERTACAO, arvore.TOTAL_DESPERTAR))
        for de, para in ligacoes:
            aceso = vista[de] is not None and vista[para] is not None
            self.create_line(*pontos[de], *pontos[para],
                             fill=LINHA_ACESA if aceso else APAGADO_LINHA,
                             width=max(2, lay.f(3)))
        for i in range(arvore.TOTAL_NUCLEOS):
            self._nucleo(i, *pontos[i], vista[i], lay)
        if self.estado != "VERDADEIRO":
            aviso = ("Este personagem não tem Libertação"
                     if self.estado == "INEXISTENTE"
                     else "Libertação ainda não feita")
            self._texto(x0 + lay.f(22), y_lib + lay.f(26), aviso, lay.f(13),
                        "#f59e0b", "bold", anchor="w", tags=("aviso_libertacao",))
        return y + alto

    def _nucleo(self, indice, cx, cy, pos, lay):
        n = arvore.NUCLEOS[indice]
        tag = f"nucleo_{indice}"
        principal = n["tipo"] == "principal"
        r = lay.f(24) if principal else lay.f(16)
        losango = [cx, cy - r, cx + r, cy, cx, cy + r, cx - r, cy]
        espessura = max(2, lay.f(3))
        if pos is None:
            self.create_polygon(losango, fill=APAGADO_FUNDO, outline=APAGADO_BORDA,
                                width=espessura, tags=(tag,))
            self._cadeado(cx, cy, r * 0.42, tag)
        elif principal:
            self.create_polygon(losango, fill=ROXO, outline="#c4b5fd",
                                width=espessura, tags=(tag,))
        else:
            cor = CORES_RARIDADE.get(pos.get("cor"))
            if cor:
                miolo = [cx, cy - r * 0.55, cx + r * 0.55, cy, cx, cy + r * 0.55,
                         cx - r * 0.55, cy]
                self.create_polygon(losango, fill="#1b1930", outline=cor,
                                    width=espessura, tags=(tag,))
                self.create_polygon(miolo, fill=cor, outline="", tags=(tag,))
            else:
                self.create_polygon(losango, fill="#2a2640", outline="#8f87ad",
                                    width=espessura, tags=(tag,))
            if pos.get("status"):
                ideal = pos["status"] == arvore.perfeito(self.nome, indice)
                rd = max(3, lay.f(5))
                self.create_oval(cx - rd, cy - rd, cx + rd, cy + rd,
                                 fill="#ffffff" if ideal else AMARELO,
                                 outline="#141221", width=1, tags=(tag,))
        if principal:
            self._texto(cx, cy + r + lay.f(6), rotulo_curto(indice), lay.f(11),
                        "#ffffff" if pos is not None else tv.CORES["suave"],
                        "bold", anchor="n", tags=(tag,))
        self.tag_bind(tag, "<Enter>", lambda e, i=indice: self._mostrar_dica(i))
        self.tag_bind(tag, "<Leave>", lambda e: self._esconder_dica())
        self.tag_bind(tag, "<Button-1>", lambda e, i=indice: self.clicar_nucleo(i))

    def _cadeado(self, cx, cy, tamanho, tag):
        cor = "#6f688f"
        w = max(1, round(tamanho / 3))
        self.create_arc(cx - tamanho * 0.6, cy - tamanho * 1.3,
                        cx + tamanho * 0.6, cy + tamanho * 0.1, start=0,
                        extent=180, style="arc", outline=cor, width=w, tags=(tag,))
        self.create_rectangle(cx - tamanho, cy - tamanho * 0.45, cx + tamanho,
                              cy + tamanho, fill=cor, outline="", tags=(tag,))

    def _mostrar_dica(self, indice):
        self._esconder_dica()
        if not self.somente_ver:
            self.configure(cursor="hand2")
        try:
            caixa = self.bbox(f"nucleo_{indice}")
            if not caixa:
                return
            lay = tv.Layout(*self._tamanho)
            x = (caixa[0] + caixa[2]) / 2
            texto = self._texto(x, caixa[1] - lay.f(8), self.dica(indice),
                                lay.f(12), "#ffffff", "bold", anchor="s",
                                justify="center", tags=("dica",))
            x1, y1, x2, y2 = self.bbox(texto)
            folga = lay.f(8)
            fundo = self.create_rectangle(x1 - folga, y1 - folga, x2 + folga,
                                          y2 + folga, fill="#141221",
                                          outline="#8b5cf6", tags=("dica",))
            self.tag_lower(fundo, texto)
            self.barra.elevar()
        except Exception as erro:
            falha("[Arvore] mostrar a dica", erro)

    def _esconder_dica(self):
        self.delete("dica")
        self.configure(cursor="")

    # ------------------------------------------------------------- lista --
    def _linhas_da_lista(self, inicio, fim):
        """[(texto, cor)] da lista do jogo: principais e apoios."""
        vista = self.vista()
        principais, apoios = [], []
        for i in range(inicio, fim):
            n, pos = arvore.NUCLEOS[i], vista[i]
            if n["tipo"] == "principal":
                if pos is None:
                    principais.append((f"{rotulo_curto(i)} – bloqueado",
                                       tv.CORES["suave"]))
                else:
                    principais.append((f"{rotulo_curto(i)} · {n['valor']}", "#ffffff"))
            elif pos is None:
                apoios.append((f"{_posicao_do_apoio(i)} – bloqueado",
                               tv.CORES["suave"]))
            elif not pos.get("status"):
                apoios.append(("desbloqueado, sem dados", "#c4b5fd"))
            else:
                apoios.append((texto_do_valor(i, pos),
                               CORES_RARIDADE.get(pos.get("cor"), "#ffffff")))
        return principais, apoios

    def _lista(self, x0, y, util, lay):
        passo = lay.f(24)
        colunas = [("DESPERTAR", 0, arvore.TOTAL_DESPERTAR)]
        if self.estado != "INEXISTENTE":
            colunas.append(("LIBERTAÇÃO", arvore.TOTAL_DESPERTAR, arvore.TOTAL_NUCLEOS))
        dados = [(t, *self._linhas_da_lista(a, b)) for t, a, b in colunas]
        maior = max(len(p) + len(a) for _t, p, a in dados)
        alto = lay.f(16) + lay.f(26) + 2 * lay.f(30) + maior * passo + lay.f(16)
        self._fotos["lista"] = ImageTk.PhotoImage(_vidro(util, alto, lay.f(14), 205))
        self.create_image(x0, y, anchor="nw", image=self._fotos["lista"])
        largura_coluna = util / 2
        for k, (titulo, principais, apoios) in enumerate(dados):
            xc = x0 + lay.f(22) + k * largura_coluna
            yy = y + lay.f(16)
            self._texto(xc, yy, titulo, lay.f(12), "#a78bfa", "bold")
            yy += lay.f(26)
            for subtitulo, linhas in (("Núcleo principal", principais),
                                      ("Núcleo de apoio", apoios)):
                self._texto(xc, yy, subtitulo, lay.f(13), "#ffffff", "bold")
                yy += lay.f(30)
                for texto, cor in linhas:
                    self._texto(xc + lay.f(12), yy, texto, lay.f(12), cor, "bold")
                    yy += passo
        return y + alto
