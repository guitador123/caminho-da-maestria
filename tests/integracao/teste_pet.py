"""
Pet do Sistema de Recompensa (item 20).

    python teste_pet.py [email] [senha]

Valida (Supabase real, restaura no fim):
  1. a coluna existe (sql/pet_recompensa.sql)
  2. clicar na faixa do pet abre a edicao rapida (e nao a do personagem)
  3. "Tem" + temporada + nome aparecem no card na hora
  4. incompleto (tem, mas sem temporada): avisa e NAO fecha
  5. fechar salva no banco ("11|<nome>")
  6. a janela do personagem mostra o mesmo pet; "Nao tem" + Salvar grava ""
  7. recarregar mostra "Nao tem" no card
"""

import _raiz  # noqa: F401  (coloca src/ no sys.path)
import sys
import time

import auth
import supabase_db as db
from app_grandchase import GrandChaseApp
from credenciais_teste import conta_teste

import tkinter.messagebox as mb
mb.showinfo = lambda *a, **k: None
mb.showwarning = lambda *a, **k: None
mb.askyesno = lambda *a, **k: True

NOME_PET = "Pet do Teste"


def _esperar(app, segundos):
    fim = time.time() + segundos
    while time.time() < fim:
        app.update()
        time.sleep(0.02)


def _esperar_salvamento(app, limite=15):
    fim = time.time() + limite
    while time.time() < fim:
        app.update()
        time.sleep(0.05)
        if not app._salvando:
            _esperar(app, 0.6)
            return True
    return False


def _pet_no_banco(sb, user_id, nome):
    linhas = db.carregar_personagens(sb, user_id)
    return next(p for p in linhas if p.get("Nome") == nome).get(
        "pet_recompensa") or ""


def _card(app, nome):
    return next(c for c in app.cards_personagem if c.dados.get("nome") == nome)


def _textos_do_card(app, nome):
    card = _card(app, nome)
    return " ".join(str(app.canvas.itemcget(i, "text")) for i in card._itens
                    if app.canvas.type(i) == "text")


def _clicar_no_pet(app, nome):
    """Clique de verdade (evento do Tk) no meio da faixa do pet."""
    card = _card(app, nome)
    itens = app.canvas.find_withtag(f"{card.tag}_pet")
    x1, y1, x2, y2 = app.canvas.bbox(itens[0])
    app.canvas.yview_moveto(0)
    _esperar(app, 0.2)
    topo = app.canvas.canvasy(0)
    if not (topo <= y1 and y2 <= topo + app.canvas.winfo_height()):
        app.canvas.yview_moveto(max(0, (y1 - 100)) /
                                float(app.canvas.bbox("all")[3]))
        _esperar(app, 0.3)
    x = (x1 + x2) / 2 - app.canvas.canvasx(0)
    y = (y1 + y2) / 2 - app.canvas.canvasy(0)
    app.canvas.event_generate("<Button-1>", x=int(x), y=int(y))
    app.canvas.event_generate("<ButtonRelease-1>", x=int(x), y=int(y))
    _esperar(app, 0.8)


def main(argv):
    email, senha = conta_teste(argv)
    sb, resp = auth.login(email, senha)
    user = getattr(resp, "user", None)
    if user is None:
        print("FALHA NO LOGIN")
        return 1

    print("1) coluna no banco")
    if "pet_recompensa" not in db._extras(sb, "personagens"):
        print("   FALHOU: falta user_characters.pet_recompensa "
              "(rode sql/pet_recompensa.sql)")
        return 1
    print("   OK")

    app = GrandChaseApp(user=user, supabase=sb)
    _esperar(app, 1.5)
    nome = app.cards_personagem[0].dados["nome"]
    original = _pet_no_banco(sb, user.id, nome)
    print(f"   personagem: {nome} | pet original: {original!r}")
    falhas = []
    from janela_pet import JanelaPet
    from janela_personagem import JanelaPersonagem

    def janelas(tipo):
        return [w for w in app.winfo_children()
                if isinstance(w, tipo) and w.winfo_exists()]

    try:
        print("2) clicar na faixa do pet")
        _clicar_no_pet(app, nome)
        abertas = janelas(JanelaPet)
        if not abertas:
            falhas.append("o clique na faixa nao abriu a edicao do pet")
            janela = app._abrir_pet(nome)
            _esperar(app, 0.6)
        else:
            janela = abertas[-1]
            print("   OK: abriu a edicao rapida")
        if janelas(JanelaPersonagem):
            falhas.append("o clique no pet abriu TAMBEM a edicao do personagem")
            for j in janelas(JanelaPersonagem):
                j.destroy()

        print("3) Tem + Temporada 11 + nome -> card na hora")
        janela.escolha.set("Tem")
        janela._mudou_algo()
        janela.menu_temporada.set("Temporada 11")
        janela._mudou_algo()
        janela.entrada_nome.delete(0, "end")
        janela.entrada_nome.insert(0, NOME_PET)
        janela._mudou_algo()
        _esperar(app, 0.3)
        textos = _textos_do_card(app, nome)
        if NOME_PET not in textos or "Temp. 11" not in textos:
            falhas.append(f"o card nao mostrou o pet: {textos[:200]!r}")
        else:
            print("   OK")

        print("4) incompleto nao fecha")
        janela.menu_temporada.set("–")
        janela.fechar()
        _esperar(app, 0.3)
        if not janela.winfo_exists():
            falhas.append("fechou com o pet sem temporada")
            janela = app._abrir_pet(nome)
            _esperar(app, 0.6)
        elif "temporada" not in janela.erro.cget("text").lower():
            falhas.append(f"aviso errado: {janela.erro.cget('text')!r}")
        else:
            print(f"   OK: {janela.erro.cget('text')}")
        janela.menu_temporada.set("Temporada 11")

        print("5) fechar salva no banco")
        janela.fechar()
        _esperar(app, 0.3)
        if janela.winfo_exists():
            falhas.append("nao fechou com o pet completo")
        if not _esperar_salvamento(app):
            falhas.append("o salvamento nao terminou")
        gravado = _pet_no_banco(sb, user.id, nome)
        print(f"   no banco: {gravado!r}")
        if gravado != f"11|{NOME_PET}":
            falhas.append(f"banco = {gravado!r}")

        print("6) janela do personagem")
        app._abrir_personagem({"nome": nome})
        _esperar(app, 1.0)
        edicao = janelas(JanelaPersonagem)[-1]
        pet = edicao._pet
        tem, temporada, nome_pet = pet.escolhido()
        print(f"   mostra: {tem}, {temporada!r}, {nome_pet!r}")
        if (tem, temporada, nome_pet) != (True, "11", NOME_PET):
            falhas.append("a janela do personagem nao mostrou o pet salvo")
        pet.escolha.set("Não tem")
        edicao._salvar()
        _esperar(app, 0.3)
        if not _esperar_salvamento(app):
            falhas.append("o salvamento (janela do personagem) nao terminou")
        gravado = _pet_no_banco(sb, user.id, nome)
        print(f"   no banco: {gravado!r}")
        if gravado != "":
            falhas.append(f"'Nao tem' gravou {gravado!r}")

        print("7) recarregar")
        app.carregar_do_supabase()
        _esperar(app, 1.0)
        textos = _textos_do_card(app, nome)
        if "Não tem" not in textos or NOME_PET in textos:
            falhas.append("depois de recarregar, o card nao mostra 'Nao tem'")
        else:
            print("   OK: o card voltou igual")
    finally:
        for j in janelas(JanelaPet) + janelas(JanelaPersonagem):
            j.destroy()
        df = app.dfs["Geral"]
        coluna = next(c for c in df.columns
                      if db.normalizar(c) in ("petrecompensa",
                                              "petderecompensa"))
        if df[coluna].dtype != object:
            df[coluna] = df[coluna].astype(object)
        df.loc[df["Nome"].astype(str) == str(nome), coluna] = original
        app._marcar_modificado()
        app.salvar_supabase()
        _esperar_salvamento(app)
        volta = _pet_no_banco(sb, user.id, nome)
        print(f"8) restaurado: {volta!r}")
        if volta != original:
            falhas.append("nao restaurou o pet original")
        app.destroy()

    if falhas:
        print("\nFALHOU:")
        for f in falhas:
            print("  -", f)
        return 1
    print("\nPET OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
