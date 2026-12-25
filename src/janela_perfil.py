# -*- coding: utf-8 -*-
"""
Janela "MINHA CONTA" (o perfil).

Permite:
  - trocar a **foto** (qualquer imagem do computador) e grava no Supabase;
  - alterar o **Nick**;
  - ver a **guilda** e entrar em uma com o codigo de convite;
  - **trocar o e-mail**;
  - **trocar a senha**;
  - **sair (logout)**.

A foto e guardada em base64 na coluna `user_profiles.avatar` (redimensionada
para 128x128 para nao pesar no banco). Se a coluna nao existir, a foto vale
so nesta sessao (o app avisa).
"""

import base64
import os
import tempfile
import tkinter as tk

import customtkinter as ctk

from janelas import centralizar_no_app

import caminhos
import supabase_db as db
import tema_visual as tv
from registro import falha

CORES = {
    "fundo": "#141221",
    "painel": "#1e1a30",
    "painel_borda": "#332d4d",
    "texto": "#f2f0fa",
    "suave": "#a49dc4",
    "roxo": "#8b5cf6",
    "verde": "#22c55e",
    "erro": "#fb7185",
    "laranja": "#f5c451",
}

TAMANHO_FOTO = 128


def _para_base64(caminho, lado=TAMANHO_FOTO):
    """Redimensiona a imagem e devolve o base64 (PNG)."""
    from PIL import Image
    with Image.open(caminho) as original:
        foto = original.convert("RGBA")
        m = min(foto.width, foto.height)
        foto = foto.crop(((foto.width - m) // 2, (foto.height - m) // 2,
                          (foto.width - m) // 2 + m, (foto.height - m) // 2 + m))
        foto = foto.resize((lado, lado), Image.LANCZOS)
        temporario = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        temporario.close()
        try:
            foto.save(temporario.name, format="PNG")
            with open(temporario.name, "rb") as arquivo:
                return base64.b64encode(arquivo.read()).decode("ascii")
        finally:
            try:
                os.unlink(temporario.name)
            except OSError:
                falha("apagar o temporario do avatar")


def _de_base64(dados):
    """Base64 -> arquivo temporario (para o PIL)."""
    if not dados:
        return None
    try:
        bruto = base64.b64decode(dados)
    except Exception:
        falha("decodificar o avatar")
        return None
    temporario = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    temporario.write(bruto)
    temporario.close()
    return temporario.name


class JanelaPerfil(ctk.CTkToplevel):
    """Edicao do perfil do usuario."""

    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title("Minha conta")
        caminhos.aplicar_icone(self)
        self.geometry("620x900")
        self.resizable(False, False)
        self.configure(fg_color=CORES["fundo"])
        self.transient(app)
        centralizar_no_app(self, app)   # no monitor do app (item 25)

        self.status_var = tk.StringVar(value="")
        self.erro_var = tk.StringVar(value="")
        self.nick_var = tk.StringVar(value=getattr(app, "perfil_nick", "") or "")
        self.email_var = tk.StringVar(value="")

        self._montar()
        self.after(80, self._focar)

    # ------------------------------------------------------------- UI ------
    def _montar(self):
        topo = ctk.CTkFrame(self, fg_color="transparent")
        topo.pack(fill="x", padx=22, pady=(18, 4))
        ctk.CTkLabel(topo, text="MINHA CONTA", font=ctk.CTkFont(size=22, weight="bold"),
                     text_color=CORES["texto"]).pack(side="left")
        ctk.CTkLabel(topo, text="perfil da conta", font=ctk.CTkFont(size=12),
                     text_color=CORES["suave"]).pack(side="left", padx=10, pady=(8, 0))

        rolagem = ctk.CTkScrollableFrame(self, fg_color="transparent",
                                         scrollbar_button_color="#3a3358")
        rolagem.pack(fill="both", expand=True, padx=18, pady=(6, 4))

        # --- a foto -------------------------------------------------------
        ctk.CTkLabel(rolagem, text="FOTO", font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=CORES["roxo"]).pack(anchor="w", padx=4, pady=(10, 4))
        self.foto_preview = ctk.CTkLabel(rolagem, text="", width=128, height=128,
                                         corner_radius=64, fg_color=CORES["painel"],
                                         text_color=CORES["suave"],
                                         font=ctk.CTkFont(size=42, weight="bold"))
        self.foto_preview.pack(anchor="w", padx=4)
        ctk.CTkLabel(rolagem, text="Escolha a foto (um dos 25 personagens)",
                     font=ctk.CTkFont(size=11),
                     text_color=CORES["suave"]).pack(anchor="w", padx=4, pady=(2, 4))
        # altura para as 5 linhas de 5: os 25 icones cabem sem rolar
        grade = ctk.CTkScrollableFrame(rolagem, fg_color=CORES["painel"],
                                       corner_radius=10, height=336,
                                       scrollbar_button_color="#3a3358")
        grade.pack(fill="x", padx=4, pady=(2, 4))
        self._grade_fotos = grade
        self._botoes_foto = {}
        # as 5 colunas ficam com o tamanho fixo (sem se espalhar): assim os
        # 25 icones cabem todos, sem cortar a 5a coluna
        for coluna in range(5):
            grade.grid_columnconfigure(coluna, weight=0, minsize=62)
        self._montar_grade_fotos()

        # --- o nick -------------------------------------------------------
        ctk.CTkLabel(rolagem, text="NICK", font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=CORES["roxo"]).pack(anchor="w", padx=4, pady=(12, 4))
        linha_nick = ctk.CTkFrame(rolagem, fg_color="transparent")
        linha_nick.pack(fill="x", padx=4)
        self.entrada_nick = ctk.CTkEntry(linha_nick, height=38, corner_radius=8,
                                         fg_color=CORES["painel"],
                                         border_color=CORES["painel_borda"],
                                         text_color=CORES["texto"],
                                         font=ctk.CTkFont(size=15),
                                         textvariable=self.nick_var)
        self.entrada_nick.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(linha_nick, text="Salvar", width=90, height=38,
                      corner_radius=8, fg_color=CORES["verde"],
                      hover_color="#16a34a", text_color="#08130d",
                      font=ctk.CTkFont(size=13, weight="bold"),
                      command=self._salvar_nick).pack(side="left", padx=(8, 0))

        # --- guilda (item 34) ---------------------------------------------
        self._secao(rolagem, "GUILDA")
        self.guilda_var = tk.StringVar(value="Conferindo…")
        ctk.CTkLabel(rolagem, textvariable=self.guilda_var, justify="left",
                     wraplength=520, font=ctk.CTkFont(size=13),
                     text_color=CORES["texto"]).pack(anchor="w", padx=4)
        linha_guilda = ctk.CTkFrame(rolagem, fg_color="transparent")
        linha_guilda.pack(fill="x", padx=4, pady=(6, 0))
        self.entrada_guilda = ctk.CTkEntry(
            linha_guilda, height=38, corner_radius=8, fg_color=CORES["painel"],
            border_color=CORES["painel_borda"], text_color=CORES["texto"],
            font=ctk.CTkFont(size=14),
            placeholder_text="Código de convite da guilda")
        self.entrada_guilda.pack(side="left", fill="x", expand=True)
        self.botao_guilda = ctk.CTkButton(
            linha_guilda, text="Entrar", width=100, height=38,
            corner_radius=8, fg_color="#2a2440", hover_color="#372f52",
            text_color=CORES["texto"], font=ctk.CTkFont(size=13),
            command=self._entrar_na_guilda)
        self.botao_guilda.pack(side="left", padx=(8, 0))
        self.after(120, self._mostrar_guilda)

        # --- senha atual (para trocar o e-mail ou a senha) ----------------
        # com a entrada direta, quem abre o app nao digitou a senha
        self._secao(rolagem, "SENHA ATUAL (para trocar o e-mail ou a senha)")
        self.entrada_atual = ctk.CTkEntry(
            rolagem, height=38, corner_radius=8, fg_color=CORES["painel"],
            border_color=CORES["painel_borda"], text_color=CORES["texto"],
            show="*", font=ctk.CTkFont(size=14))
        self.entrada_atual.pack(fill="x", padx=4)

        # --- e-mail -------------------------------------------------------
        self._secao(rolagem, "E-MAIL")
        linha_email = ctk.CTkFrame(rolagem, fg_color="transparent")
        linha_email.pack(fill="x", padx=4)
        self.entrada_email = ctk.CTkEntry(linha_email, height=38, corner_radius=8,
                                          fg_color=CORES["painel"],
                                          border_color=CORES["painel_borda"],
                                          text_color=CORES["texto"],
                                          font=ctk.CTkFont(size=14),
                                          textvariable=self.email_var)
        self.entrada_email.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(linha_email, text="Trocar", width=100, height=38,
                      corner_radius=8, fg_color="#2a2440", hover_color="#372f52",
                      text_color=CORES["texto"], font=ctk.CTkFont(size=13),
                      command=self._trocar_email).pack(side="left", padx=(8, 0))

        # --- senha --------------------------------------------------------
        self._secao(rolagem, "NOVA SENHA")
        linha_senha = ctk.CTkFrame(rolagem, fg_color="transparent")
        linha_senha.pack(fill="x", padx=4)
        self.entrada_senha = ctk.CTkEntry(linha_senha, height=38, corner_radius=8,
                                          fg_color=CORES["painel"],
                                          border_color=CORES["painel_borda"],
                                          text_color=CORES["texto"],
                                          show="*", font=ctk.CTkFont(size=14))
        self.entrada_senha.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(linha_senha, text="Trocar", width=100, height=38,
                      corner_radius=8, fg_color="#2a2440", hover_color="#372f52",
                      text_color=CORES["texto"], font=ctk.CTkFont(size=13),
                      command=self._trocar_senha).pack(side="left", padx=(8, 0))

        # --- Discord (item 26) --------------------------------------------
        # so aparece para a guilda do Discord (a Akkatsuki): fica escondida
        # ate o banco confirmar, em _mostrar_discord
        self._linha_senha = linha_senha
        self.quadro_discord = ctk.CTkFrame(rolagem, fg_color="transparent")
        self._secao(self.quadro_discord, "DISCORD")
        self.discord_var = tk.StringVar(value="")
        ctk.CTkLabel(self.quadro_discord, textvariable=self.discord_var, justify="left",
                     wraplength=520, font=ctk.CTkFont(size=13),
                     text_color=CORES["texto"]).pack(anchor="w", padx=4)
        self.codigo_var = tk.StringVar(value="")
        self.rotulo_codigo = ctk.CTkLabel(
            self.quadro_discord, textvariable=self.codigo_var,
            font=ctk.CTkFont(family="Consolas", size=24, weight="bold"),
            text_color="#c4b5fd")         # aparece so com o codigo gerado
        linha_discord = ctk.CTkFrame(self.quadro_discord, fg_color="transparent")
        linha_discord.pack(fill="x", padx=4, pady=(6, 0))
        self._linha_discord = linha_discord
        self.botao_discord = ctk.CTkButton(
            linha_discord, text="Vincular Discord", width=170, height=38,
            corner_radius=8, fg_color="#5865f2", hover_color="#4752c4",
            text_color="#ffffff", font=ctk.CTkFont(size=13, weight="bold"),
            command=self._vincular_discord)
        self.botao_discord.pack(side="left")
        self.botao_desvincular = ctk.CTkButton(
            linha_discord, text="Desvincular", width=110, height=38,
            corner_radius=8, fg_color="#2a2440", hover_color="#372f52",
            text_color=CORES["texto"], font=ctk.CTkFont(size=13),
            command=self._desvincular_discord)
        self.after(120, self._mostrar_discord)

        # --- sobreposicao no jogo (preferencia deste PC) -------------------
        self._secao(rolagem, "SOBREPOSIÇÃO NO JOGO")
        import sobreposicao
        self.sobreposicao_var = tk.BooleanVar(value=sobreposicao.ligada())
        ctk.CTkSwitch(rolagem, text="Mostrar o painel por cima do Grand Chase",
                      variable=self.sobreposicao_var, onvalue=True, offvalue=False,
                      progress_color=CORES["roxo"], text_color=CORES["texto"],
                      font=ctk.CTkFont(size=13),
                      command=self._alternar_sobreposicao).pack(anchor="w", padx=4)
        linha_inicio = ctk.CTkFrame(rolagem, fg_color="transparent")
        linha_inicio.pack(anchor="w", fill="x", padx=4, pady=(6, 0))
        self.inicio_var = tk.StringVar(value=sobreposicao.onde_comeca())
        ctk.CTkLabel(linha_inicio, textvariable=self.inicio_var, justify="left",
                     text_color=CORES["texto"], font=ctk.CTkFont(size=13)
                     ).pack(side="left")
        ctk.CTkButton(
            linha_inicio, text="Soltar a posição fixada", width=170, height=30,
            corner_radius=8, fg_color="#2a2440", hover_color="#372f52",
            text_color=CORES["texto"], font=ctk.CTkFont(size=12),
            command=self._soltar_posicao_fixa).pack(side="left", padx=(10, 0))
        self.ler_status_var = tk.BooleanVar(
            value=bool(sobreposicao.ler_prefs().get("ler_status", True)))
        ctk.CTkSwitch(rolagem, text="Ler o status na tela (janela Status aberta; resolução 16:9)",
                      variable=self.ler_status_var, onvalue=True, offvalue=False,
                      progress_color=CORES["roxo"], text_color=CORES["texto"],
                      font=ctk.CTkFont(size=13),
                      command=self._alternar_ler_status).pack(anchor="w", padx=4, pady=(6, 0))
        self.captura_var = tk.BooleanVar(
            value=bool(sobreposicao.ler_prefs().get("aparecer_captura", False)))
        ctk.CTkSwitch(rolagem, text="Mostrar o painel em prints, gravações e lives",
                      variable=self.captura_var, onvalue=True, offvalue=False,
                      progress_color=CORES["roxo"], text_color=CORES["texto"],
                      font=ctk.CTkFont(size=13),
                      command=self._alternar_captura).pack(anchor="w", padx=4, pady=(6, 0))
        ctk.CTkLabel(rolagem, justify="left", wraplength=520,
                     text=("Personagem, semanais (clique para marcar) e status. "
                           "Aparece só com o jogo na frente, em janela ou janela "
                           "sem borda. Leitura do status e do personagem: "
                           "resoluções 16:9 (1128x634 a 2560x1440). "
                           "Desligado, não gasta nada do PC.\n"
                           "Para o painel aparecer numa live, transmita a tela "
                           "inteira, e não só a janela do jogo."),
                     font=ctk.CTkFont(size=12),
                     text_color=CORES["suave"]).pack(anchor="w", padx=4, pady=(4, 0))

        # --- sair ---------------------------------------------------------
        ctk.CTkButton(rolagem, text="SAIR DA CONTA (LOGOUT)", height=42,
                      corner_radius=8, fg_color="#4a1028", hover_color="#6b1739",
                      text_color="#ff9ab5", font=ctk.CTkFont(size=14, weight="bold"),
                      command=self._sair).pack(fill="x", padx=4, pady=(20, 8))

        ctk.CTkLabel(rolagem, textvariable=self.erro_var,
                     font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=CORES["erro"]).pack(anchor="w", padx=4, pady=(4, 8))
        ctk.CTkLabel(rolagem, textvariable=self.status_var,
                     font=ctk.CTkFont(size=12),
                     text_color=CORES["suave"]).pack(anchor="w", padx=4, pady=(2, 12))

        self._atualizar_preview()

    def _secao(self, pai, titulo):
        ctk.CTkLabel(pai, text=titulo, font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=CORES["roxo"]).pack(anchor="w", padx=4, pady=(14, 4))

    def _focar(self):
        try:
            self.focus_set()
        except tk.TclError:
            pass                      # janela ja fechada
        except Exception:
            falha("focar a janela de perfil")

    # --------------------------------------------------------- acoes ------
    def _atualizar_preview(self):
        """Mostra a foto escolhida (ou a inicial do nick)."""
        caminho = getattr(self.app, "perfil_avatar_temp", None)
        if not caminho:
            try:
                caminho = self.app._foto_do_perfil()
            except Exception:
                caminho = None
        if caminho:
            try:
                from PIL import Image, ImageDraw
                foto = tv.recorte_quadrado(Image.open(caminho).convert("RGBA"))
                foto = foto.resize((128, 128), Image.LANCZOS)
                mascara = Image.new("L", (128, 128), 0)
                ImageDraw.Draw(mascara).ellipse((0, 0, 127, 127), fill=255)
                foto.putalpha(mascara)
                # o CTk precisa de CTkImage (para escalar em telas HiDPI)
                self._preview_ctk = ctk.CTkImage(light_image=foto, dark_image=foto,
                                                 size=(128, 128))
                self.foto_preview.configure(image=self._preview_ctk, text="")
                return
            except Exception:
                falha("mostrar a previa da foto")
        inicial = (self.nick_var.get() or "?")[:1].upper()
        self.foto_preview.configure(image=None, text=inicial)

    def _montar_grade_fotos(self):
        """Grade com as 25 fotos de perfil (uma por personagem)."""
        from opcoes import PERSONAGENS
        pasta = os.path.join(caminhos.assets_dir(), "assets", tv.PASTA_PERFIL)
        for botao in self._botoes_foto.values():
            try:
                botao.destroy()
            except tk.TclError:
                pass                      # janela ja fechada
            except Exception:
                falha("limpar a grade de fotos")
        self._botoes_foto = {}
        grade = self._grade_fotos
        colunas = 5
        for indice, nome in enumerate(PERSONAGENS):
            caminho = os.path.join(pasta, f"{nome.lower()}_icon.png")
            if not os.path.exists(caminho):
                caminho = os.path.join(pasta, f"{nome}_icon.png")
            selecionado = (str(self.app.perfil_personagem or "").lower()
                           == nome.lower())
            if os.path.exists(caminho):
                try:
                    from PIL import Image, ImageDraw
                    foto = tv.recorte_quadrado(
                        Image.open(caminho).convert("RGBA"))
                    foto = foto.resize((48, 48), Image.LANCZOS)
                    mascara = Image.new("L", (48, 48), 0)
                    ImageDraw.Draw(mascara).ellipse((0, 0, 47, 47), fill=255)
                    foto.putalpha(mascara)
                    self._fotos_tk = getattr(self, "_fotos_tk", {})
                    self._fotos_tk[nome] = ctk.CTkImage(light_image=foto,
                                                        dark_image=foto,
                                                        size=(48, 48))
                    botao = ctk.CTkButton(
                        grade, text="", width=52, height=52, corner_radius=26,
                        image=self._fotos_tk[nome],
                        fg_color=CORES["roxo"] if selecionado else "transparent",
                        hover_color="#2f2949", border_width=0,
                        command=lambda n=nome: self._escolher_foto(n))
                except Exception:
                    botao = ctk.CTkButton(
                        grade, text=nome[:2].upper(), width=52, height=52,
                        corner_radius=26, fg_color="transparent",
                        hover_color="#2f2949", border_width=1,
                        border_color=CORES["roxo"] if selecionado
                        else CORES["painel_borda"],
                        text_color=CORES["suave"], font=ctk.CTkFont(size=12),
                        command=lambda n=nome: self._escolher_foto(n))
            else:
                # ainda sem a imagem: mostra so o nome
                botao = ctk.CTkButton(
                    grade, text=nome[:2].upper(), width=52, height=52,
                    corner_radius=26, fg_color="transparent",
                    hover_color="#2f2949", border_width=1,
                    border_color=CORES["roxo"] if selecionado
                    else CORES["painel_borda"],
                    text_color=CORES["suave"], font=ctk.CTkFont(size=12),
                    command=lambda n=nome: self._escolher_foto(n))
            botao.grid(row=indice // colunas, column=indice % colunas,
                       padx=4, pady=4)
            self._botoes_foto[nome] = botao

    def _escolher_foto(self, nome):
        """Usa a foto do personagem escolhido (o que existe na pasta)."""
        self.app.perfil_personagem = nome
        self.app.perfil_avatar = ""
        self.app.perfil_avatar_temp = None
        self._montar_grade_fotos()
        self._atualizar_preview()
        # o hero muda na hora
        self.app._desenhar_perfil()
        gravado = self.app._salvar_perfil()
        if gravado:
            self.status_var.set(f"Foto: {nome} (guardada no Supabase).")
        else:
            self.status_var.set(f"Foto: {nome} (so nesta sessao: a coluna "
                                f"avatar do banco ainda nao existe).")

    def _escolher_arquivo(self):
        from tkinter import filedialog
        caminho = filedialog.askopenfilename(
            title="Escolher a foto do perfil",
            filetypes=[("Imagens", "*.png *.jpg *.jpeg *.webp *.bmp *.gif"),
                       ("Todos", "*.*")])
        if not caminho:
            return
        try:
            dados = _para_base64(caminho)
        except Exception as erro:
            self.erro_var.set(f"Erro ao ler a imagem: {erro}")
            return
        self.app.perfil_avatar = dados
        self.app.perfil_avatar_temp = _de_base64(dados)
        self._atualizar_preview()
        self.app._desenhar_perfil()
        gravado = self.app._salvar_perfil()
        if gravado:
            self.status_var.set("Foto atualizada e guardada no Supabase.")
        else:
            self.status_var.set("Foto atualizada (so nesta sessao: a coluna "
                                "avatar do banco ainda nao existe).")

    def _salvar_nick(self):
        nick = (self.nick_var.get() or "").strip()
        self.app.perfil_nick = nick
        self.app._desenhar_perfil()
        gravado = self.app._salvar_perfil()
        if gravado:
            self.status_var.set("Nick salvo.")
        else:
            self.status_var.set("Nick alterado (so nesta sessao: a coluna "
                                "nick do banco ainda nao existe).")

    # ------------------------------------------------------- guilda (34) --
    def _mostrar_guilda(self):
        """Le do banco (em segundo plano) a guilda da conta."""
        if (not getattr(self.app, "usar_supabase", False)
                or getattr(self.app, "offline", False)):
            self.guilda_var.set("Precisa de internet para ver a guilda.")
            self.botao_guilda.configure(state="disabled")
            return

        def ao_terminar(ok, nome):
            if self.winfo_exists():
                self._texto_da_guilda(nome if ok else None)
        self.app._em_segundo_plano(
            lambda: db.minha_guilda(self.app.supabase), ao_terminar)

    def _texto_da_guilda(self, nome):
        if nome is None:
            self.guilda_var.set("Não deu para ver a guilda agora.")
        elif nome:
            self.guilda_var.set(f"✓ {nome}. Só os membros dela veem a sua "
                                "conta e aparecem no seu ranking.")
        else:
            self.guilda_var.set("Você ainda não está em uma guilda. Peça o "
                                "código de convite ao líder.")

    def _entrar_na_guilda(self):
        codigo = (self.entrada_guilda.get() or "").strip()
        if not codigo:
            self.erro_var.set("Digite o código de convite da guilda.")
            return
        self.botao_guilda.configure(state="disabled")

        def ao_terminar(ok, nome):
            if ok and nome:
                self.app.guilda_mudou()
            if not self.winfo_exists():
                return
            self.botao_guilda.configure(state="normal")
            if not ok:
                self.erro_var.set("Não deu para entrar na guilda agora. "
                                  "Tente de novo.")
            elif not nome:
                self.erro_var.set("Código de guilda não encontrado.")
            else:
                self.erro_var.set("")
                self.entrada_guilda.delete(0, "end")
                self._texto_da_guilda(nome)
                self.status_var.set(f"Você entrou na guilda {nome}.")
                self._mostrar_discord()       # e so da guilda do Discord
        self.app._em_segundo_plano(
            lambda: db.entrar_na_guilda(self.app.supabase, codigo),
            ao_terminar)

    def _senha_atual_ok(self):
        """Confere a senha atual com o Supabase; a mensagem vai na janela."""
        atual = self.entrada_atual.get()
        if not atual:
            self.erro_var.set("Digite a senha atual para fazer essa troca.")
            self.entrada_atual.focus_set()
            return False
        import auth
        import cache_local
        from login import mensagem_erro
        try:
            auth.conferir_senha(self.app.email_usuario, atual)
        except Exception as erro:
            falha("conferir a senha atual", erro)
            texto = ("Sem internet: tente de novo depois."
                     if cache_local.eh_erro_de_rede(erro) else mensagem_erro(erro))
            self.erro_var.set("A senha atual não confere."
                              if texto == "E-mail ou senha incorretos." else texto)
            return False
        return True

    def _trocar_email(self):
        email = (self.email_var.get() or "").strip()
        if "@" not in email:
            self.erro_var.set("Informe um e-mail valido.")
            return
        if not self._senha_atual_ok():
            return
        erro = db.trocar_email(self.app.supabase, email)
        if erro:
            self.erro_var.set(f"Erro ao trocar o e-mail: {erro}")
            return
        self.entrada_atual.delete(0, "end")
        self.erro_var.set("")
        self.status_var.set("E-mail alterado. Confirme o novo e-mail.")

    def _trocar_senha(self):
        senha = self.entrada_senha.get()
        if len(senha) < 6:
            self.erro_var.set("A senha precisa ter pelo menos 6 caracteres.")
            return
        if not self._senha_atual_ok():
            return
        erro = db.trocar_senha(self.app.supabase, senha)
        if erro:
            self.erro_var.set(f"Erro ao trocar a senha: {erro}")
            return
        import cache_local
        cache_local.nova_senha(self.app.user_id, senha)
        self.entrada_senha.delete(0, "end")
        self.entrada_atual.delete(0, "end")
        self.erro_var.set("")
        self.status_var.set("Senha alterada.")

    def _alternar_sobreposicao(self):
        import sobreposicao
        if self.sobreposicao_var.get():
            sobreposicao.ligar(self.app)
            self.status_var.set("Sobreposição ligada: abra o Grand Chase.")
        else:
            sobreposicao.desligar(self.app)
            self.status_var.set("Sobreposição desligada.")

    def _soltar_posicao_fixa(self):
        import sobreposicao
        sobreposicao.soltar_posicao_fixa(self.app)
        self.inicio_var.set(sobreposicao.onde_comeca())
        self.status_var.set("Posição solta: o painel abre onde ficar por último.")

    def _alternar_ler_status(self):
        import sobreposicao
        prefs = sobreposicao.ler_prefs()
        prefs["ler_status"] = bool(self.ler_status_var.get())
        sobreposicao.salvar_prefs(prefs)
        painel = getattr(self.app, "_sobreposicao", None)
        if painel is not None:
            painel.prefs["ler_status"] = prefs["ler_status"]

    def _alternar_captura(self):
        import sobreposicao
        aparecer = bool(self.captura_var.get())
        sobreposicao.aparecer_na_captura(self.app, aparecer)
        self.status_var.set("O painel aparece em prints e lives." if aparecer
                            else "O painel não aparece em prints e lives.")

    # ------------------------------------------------------ Discord (26) --
    def _mostrar_discord(self):
        """Mostra a secao so para a guilda do Discord (em segundo plano).

        Outra guilda, sem guilda, sem internet ou erro: fica escondida. O
        banco tambem recusa o codigo (sql/discord_da_guilda.sql)."""
        if (not getattr(self.app, "usar_supabase", False)
                or getattr(self.app, "offline", False)):
            self.quadro_discord.pack_forget()
            return

        def ler():
            if not db.discord_liberado(self.app.supabase):
                return False, None
            return True, db.discord_vinculado(self.app.supabase,
                                              self.app.user_id)

        def ao_terminar(ok, lido):
            if not self.winfo_exists():
                return
            liberado, nome = lido if ok else (False, None)
            if not liberado:
                self.quadro_discord.pack_forget()
                return
            self._texto_do_discord(nome)
            self.quadro_discord.pack(fill="x", after=self._linha_senha)
        self.app._em_segundo_plano(ler, ao_terminar)

    def _texto_do_discord(self, nome):
        """O texto e os botoes conforme o vinculo (None = nao deu para ler)."""
        self.botao_desvincular.pack_forget()
        self.botao_discord.configure(state="normal")
        if nome is None:
            self.discord_var.set("Bot do Discord ainda não disponível.")
            self.botao_discord.configure(state="disabled")
        elif nome:
            self.discord_var.set(f"✓ Vinculado a {nome}. No Discord, mande "
                                 "/status <personagem> com o print da tela de "
                                 "Status.")
            self.botao_discord.configure(text="Gerar novo código")
            self.botao_desvincular.pack(side="left", padx=(8, 0))
        else:
            self.discord_var.set("Atualize os personagens mandando o print da "
                                 "tela de Status para o bot no Discord.")
            self.botao_discord.configure(text="Vincular Discord")

    def _vincular_discord(self):
        try:
            codigo = db.gerar_codigo_discord(self.app.supabase)
        except Exception as erro:
            falha("gerar o codigo do Discord", erro)
            self.erro_var.set("Não foi possível gerar o código agora.")
            return
        self.erro_var.set("")
        self.codigo_var.set(f"/vincular {codigo[:3]} {codigo[3:]}")
        self.rotulo_codigo.pack(anchor="w", padx=4, pady=(4, 0),
                                before=self._linha_discord)
        self.discord_var.set("Mande no Discord (vale 10 minutos):")
        self.status_var.set("Depois de vincular, reabra esta janela para conferir.")

    def _desvincular_discord(self):
        erro = db.desvincular_discord(self.app.supabase, self.app.user_id)
        if erro:
            self.erro_var.set(f"Erro ao desvincular: {erro}")
            return
        self.codigo_var.set("")
        self.rotulo_codigo.pack_forget()
        self.status_var.set("Discord desvinculado.")
        self._mostrar_discord()

    def _sair(self):
        self.app.fazer_logout()
        self.destroy()
