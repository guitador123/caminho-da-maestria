"""
Propriedades das pecas do Void (item 23).

    python teste_propriedades_void.py [email] [senha]

Valida (Supabase real, restaura no fim):
  1. as 12 colunas existem (sql/propriedades_void.sql)
  2. clicar na seta › do painel troca para a vista Propriedades (sem abrir
     a edicao do personagem) e o card nao muda de altura
  3. clicar na linha da Arma abre a edicao rapida (e so ela)
  4. propriedade sem valor: erro e NAO troca de peca nem fecha
  5. completa: o card mostra os quadradinhos na hora
  6. fechar salva no banco; recarregar mostra o mesmo
  7. a seta ‹ volta para Cartas e pedras
"""

import _raiz  # noqa: F401  (coloca src/ no sys.path)
import sys
import time

import auth
import supabase_db as db
from app_grandchase import GrandChaseApp
from credenciais_teste import conta_teste
from dados_app import PECAS_COM_PROPRIEDADES

import tkinter.messagebox as mb
mb.showinfo = lambda *a, **k: None
mb.showwarning = lambda *a, **k: None
mb.askyesno = lambda *a, **k: True

ESPERADO = "ataque:545|dano_critico:29.4|critico:2.1|mp:7.5|defesa:140"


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


def _no_banco(sb, user_id, nome):
    pers = db.carregar_personagens(sb, user_id)
    pecas = db.carregar_pecas_void(sb, pers)
    linha = next(p for p in pecas if p.get("Nome") == nome)
    return linha.get("prop_arma") or ""


def _card(app, nome):
    return next(c for c in app.cards_personagem if c.dados.get("nome") == nome)


def _janelas(app, classe):
    return [w for w in app.winfo_children()
            if isinstance(w, classe) and w.winfo_exists()]


def _clicar(app, tag):
    """Clique de verdade (evento do Tk) no meio do 1o item da tag."""
    itens = app.canvas.find_withtag(tag)
    x1, y1, x2, y2 = app.canvas.bbox(itens[0])
    altura = app.canvas.winfo_height()
    app.canvas.yview_moveto(max(0, y1 - altura / 3) /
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

    print("1) colunas no banco")
    faltam = [p for p in PECAS_COM_PROPRIEDADES
              if f"prop_{p}" not in db._extras(sb, "pecas_void")]
    if faltam:
        print(f"   FALHOU: faltam {faltam} (rode sql/propriedades_void.sql)")
        return 1
    print("   OK: as 12")

    app = GrandChaseApp(user=user, supabase=sb)
    _esperar(app, 1.5)
    nome = app.cards_personagem[0].dados["nome"]
    original = _no_banco(sb, user.id, nome)
    print(f"   personagem: {nome} | prop_arma original: {original!r}")
    falhas = []
    from janela_personagem import JanelaPersonagem
    from janela_propriedades import JanelaPropriedades

    try:
        print("2) seta › troca a vista")
        card = _card(app, nome)
        altura = card.altura
        _clicar(app, f"{card.tag}_vista_1")
        card = _card(app, nome)
        if card.vista_void != "propriedades":
            falhas.append("a seta nao trocou a vista")
        elif not app.canvas.find_withtag(f"{card.tag}_prop_diadema"):
            falhas.append("a vista Propriedades nao desenhou os quadradinhos")
        else:
            print("   OK")
        if card.altura != altura:
            falhas.append(f"o card mudou de altura: {altura} -> {card.altura}")
        if _janelas(app, JanelaPersonagem):
            falhas.append("a seta abriu a edicao do personagem")
            for j in _janelas(app, JanelaPersonagem):
                j.destroy()

        print("3) clicar na linha da Arma")
        _clicar(app, f"{card.tag}_prop_arma")
        abertas = _janelas(app, JanelaPropriedades)
        if not abertas:
            falhas.append("o clique na linha nao abriu a edicao")
            janela = app._abrir_propriedades(nome, "arma")
            _esperar(app, 0.6)
        else:
            janela = abertas[-1]
            print(f"   OK: {janela.titulo.cget('text')}")
        if _janelas(app, JanelaPersonagem):
            falhas.append("o clique abriu TAMBEM a edicao do personagem")
            for j in _janelas(app, JanelaPersonagem):
                j.destroy()

        print("4) sem valor nao troca de peca nem fecha")
        textos = ["● Ataque", "● Dano Crítico", "● Acerto Crítico",
                  "● Recuperação de MP/AP", "Defesa"]
        for (_m, menu, campo, _r), texto in zip(janela.slots, textos):
            menu.set(texto)
            campo.delete(0, "end")
        janela._aplicar()
        janela._andar(1)
        janela.fechar()
        _esperar(app, 0.3)
        if not janela.winfo_exists():
            falhas.append("fechou com propriedade sem valor")
            janela = app._abrir_propriedades(nome, "arma")
            _esperar(app, 0.6)
        elif janela.peca != "arma":
            falhas.append("trocou de peca com propriedade sem valor")
        else:
            print(f"   OK: {janela.erro.cget('text')}")
            if "92%+" not in janela.avisos.cget("text"):
                falhas.append("faltou o aviso do MP")

        print("5) completa: card na hora")
        for (_m, _menu, campo, _r), valor in zip(
                janela.slots, ["545", "29,40", "2,1", "7.5", "140"]):
            campo.delete(0, "end")
            campo.insert(0, valor)
        janela._aplicar()
        _esperar(app, 0.3)
        card = _card(app, nome)
        ovais = [i for i in app.canvas.find_withtag(f"{card.tag}_prop_arma")
                 if app.canvas.type(i) == "oval"]
        if len(ovais) != 4:
            falhas.append(f"bolinhas na Arma: {len(ovais)} (esperado 4)")
        else:
            print("   OK: 5 quadradinhos, 4 bolinhas")

        print("6) fechar salva; recarregar mostra o mesmo")
        janela.fechar()
        _esperar(app, 0.3)
        if janela.winfo_exists():
            falhas.append("nao fechou com tudo completo")
        if not _esperar_salvamento(app):
            falhas.append("o salvamento nao terminou")
        gravado = _no_banco(sb, user.id, nome)
        print(f"   no banco: {gravado!r}")
        if gravado != ESPERADO:
            falhas.append(f"banco = {gravado!r}")
        app.carregar_do_supabase()
        _esperar(app, 1.0)
        card = _card(app, nome)
        ovais = [i for i in app.canvas.find_withtag(f"{card.tag}_prop_arma")
                 if app.canvas.type(i) == "oval"]
        if card.vista_void != "propriedades" or len(ovais) != 4:
            falhas.append("depois de recarregar o card nao ficou igual")
        else:
            print("   OK")

        print("7) seta ‹ volta para Cartas e pedras")
        _clicar(app, f"{card.tag}_vista_0")
        card = _card(app, nome)
        if (card.vista_void != "cartas"
                or not app.canvas.find_withtag(f"{card.tag}_pedra_arma")):
            falhas.append("a seta ‹ nao voltou para Cartas e pedras")
        else:
            print("   OK")

        print("7b) clicar na etiqueta troca a vista (ida e volta)")
        _clicar(app, f"{card.tag}_etiqueta")
        card = _card(app, nome)
        ida = card.vista_void
        _clicar(app, f"{card.tag}_etiqueta")
        card = _card(app, nome)
        if ida != "propriedades" or card.vista_void != "cartas":
            falhas.append(f"etiqueta: {ida} -> {card.vista_void}")
        elif _janelas(app, JanelaPersonagem):
            falhas.append("a etiqueta abriu a edicao do personagem")
        else:
            print("   OK")
    finally:
        for j in (_janelas(app, JanelaPropriedades)
                  + _janelas(app, JanelaPersonagem)):
            j.destroy()
        from config_app import ABA_PECAS
        df = app.dfs[ABA_PECAS]
        coluna = next(c for c in df.columns
                      if db.normalizar(c) in ("proparma",
                                              "propriedadesarma"))
        if df[coluna].dtype != object:
            df[coluna] = df[coluna].astype(object)
        df.loc[df["Nome"].astype(str) == str(nome), coluna] = original
        app._marcar_modificado()
        app.salvar_supabase()
        _esperar_salvamento(app)
        volta = _no_banco(sb, user.id, nome)
        print(f"8) restaurado: {volta!r}")
        if volta != original:
            falhas.append("nao restaurou o original")
        app.destroy()

    if falhas:
        print("\nFALHOU:")
        for f in falhas:
            print("  -", f)
        return 1
    print("\nPROPRIEDADES OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
