"""
Tecla Tab nas telas de Login, Criar conta e Recuperar (item 24).

    python teste_login_tab.py

Bug: no "Criar conta", o Tab ia de Nome de usuario direto para Senha,
pulando o E-mail (o Tab seguia a ordem em que os campos foram CRIADOS,
nao a da tela). Aperta Tab de verdade e confere que o foco passa pelos
campos de cima para baixo e volta ao primeiro; Shift+Tab faz o caminho
contrario. Nao usa o Supabase.
"""

import _raiz  # noqa: F401  (coloca src/ no sys.path)
import sys
import time

from login import LoginApp

ESPERADO = {
    "Entrar": ["ent_email", "ent_senha"],
    "Criar conta": ["ent_nome", "ent_email2", "ent_senha2", "ent_confirma"],
    "Recuperar": ["ent_email3"],
}


def _esperar(app, segundos=0.15):
    fim = time.time() + segundos
    while time.time() < fim:
        app.update()
        time.sleep(0.01)


def _foco(app):
    # "-lastfor" responde mesmo se o Windows der o foco a outra janela
    return app.nametowidget(app.tk.call("focus", "-lastfor", "."))


def _nome_do_foco(app):
    foco = _foco(app)
    for nome in ESPERADO["Criar conta"] + ["ent_email", "ent_senha",
                                           "ent_email3", "ent_senha3"]:
        if foco is getattr(app, nome)._entry:
            return nome
    return str(foco)


def _percorrer(app, tecla, vezes):
    vistos = [_nome_do_foco(app)]
    for _ in range(vezes):
        _foco(app).event_generate(tecla)
        _esperar(app)
        vistos.append(_nome_do_foco(app))
    return vistos


def main(argv):
    app = LoginApp({})
    app.focus_force()
    _esperar(app, 0.5)
    falhas = []
    try:
        # passa pelos modos na ordem em que a pessoa usaria, ida e volta
        for modo in ("Entrar", "Criar conta", "Recuperar", "Criar conta",
                     "Entrar"):
            app.mostrar_modo(modo)
            _esperar(app, 0.3)
            ordem = ESPERADO[modo]
            if _nome_do_foco(app) != ordem[0]:
                falhas.append(f"{modo}: abriu com o foco em "
                              f"{_nome_do_foco(app)} (esperado {ordem[0]})")
            getattr(app, ordem[0])._entry.focus_force()
            _esperar(app)
            ida = _percorrer(app, "<Tab>", len(ordem))
            esperado = ordem + [ordem[0]]
            if ida != esperado:
                falhas.append(f"{modo} Tab: {ida} (esperado {esperado})")
            volta = _percorrer(app, "<Shift-Tab>", len(ordem))
            esperado = [ordem[0]] + list(reversed(ordem))
            if volta != esperado:
                falhas.append(f"{modo} Shift+Tab: {volta} "
                              f"(esperado {esperado})")
            print(f"{modo}: {' -> '.join(ida)}")
    finally:
        app.destroy()

    if falhas:
        print("\nFALHOU:")
        for f in falhas:
            print("  -", f)
        return 1
    print("\nTAB OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
