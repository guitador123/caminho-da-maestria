# Afazeres — Caminho da Maestria

Lista de melhorias saída da análise de 23/11/2026, em ordem de urgência.
Marque `[x]` ao concluir e anote o commit ao lado.

**Legenda:**
🔴 Crítica: segurança ou risco de perder dados/usuários. Fazer já.
🟠 Alta: bug ou risco real, mas sem dano imediato.
🟡 Média: manutenção que facilita todo o resto.
🟢 Baixa: funcionalidade nova ou melhoria de experiência.

---

## ✅ Concluído

- [x] Auto-update: reabrir o app no modo git depois do `git pull` (`07d0ad8`)
- [x] Auto-update: mostrar o aviso "Nova versão disponível" (`07d0ad8`)
- [x] Auto-update: abrir a versão antiga se a troca de arquivos falhar (`07d0ad8`)
- [x] Remover o `NOME_ASSET` duplicado e o `\r\r\n` do script auxiliar (`07d0ad8`)
- [x] Remover os métodos duplicados da missão rápida em `app_grandchase.py` (`07d0ad8`)
- [x] Publicar a release `v2026.11.23-07d0ad8`

---

## 🔴 Crítica

### 1. Trocar a senha da conta de teste e tirá-la do código ✅
O repositório é público, e a senha de `teste@teste.com` aparece em vários
`teste_*.py`, no `limpar_duplicados.py` e no `HANDOFF.md`.
Qualquer pessoa pode entrar no Supabase com ela.
- [x] Trocar a senha da conta de teste no Supabase e gravar a nova no `.env.teste` (23/11: senha antiga recusada, nova OK)
- [x] Ler e-mail/senha de variáveis de ambiente (`GC_TESTE_EMAIL`, `GC_TESTE_SENHA`) ou do `.env.teste` nos testes (`credenciais_teste.py`)
- [x] Remover a senha do `HANDOFF.md` e do `README.md`
- Obs.: a senha antiga continua no histórico do git; por isso a troca é obrigatória.
- **Pronto quando:** `git grep testeteste` não encontra nada e os testes rodam com as variáveis.

### 2. Versionar o schema e as políticas de RLS ✅
A chave pública está dentro do app, então o RLS é a única coisa que impede
um usuário de ler ou editar os dados de outro. Hoje as tabelas principais
e as policies não estão no repositório.
- [x] Teste `teste_rls.py`: sem login não lê nada; logado só vê e só grava o que é seu (23/11: RLS OK nas 5 tabelas)
- [x] Exportar o schema para `sql/schema.sql` (23/11)
- [x] Revisar: as 6 tabelas têm RLS ligado; insert/update/delete restritos ao dono
- [x] `sql/corrigir_permissoes.sql` aplicado (23/11): a `zerar_semanais()` (SECURITY DEFINER) estava liberada para anon e authenticated, ou seja, qualquer um podia zerar as semanais da guilda; agora só postgres/service_role. A `profiles` antiga deixou de ser legível sem login
- [x] `python teste_zerar_semanais.py --confirmar`: "PROTEGIDA" (anon e usuário comum recebem permissão negada)
- [x] Reexportado (23/11): FKs depois das tabelas, extensão `uuid-ossp` e permissões das funções; dá para recriar o banco só com `sql/schema.sql`
- **Pronto quando:** dá para recriar o banco do zero só com os arquivos de `sql/`.

### 3. Conferir a integridade das atualizações
O auto-update baixa e instala o zip da release sem checar nada. Se a conta
do GitHub for comprometida, todos os PCs da guilda rodam o código do invasor.
- [x] Assinatura Ed25519 em vez de só hash (`assinatura.py`): a chave privada fica em `~/.caminho-da-maestria/chave_release.pem` e a pública vai embutida no app
- [x] `publicar_release.py` assina o zip e sobe o `.sig` (e para antes do build se faltar a chave)
- [x] `atualizacao.py` só instala se a assinatura conferir; senão registra no log e abre a versão atual
- [x] `teste_assinatura.py`: válida instala; zip adulterado, .sig adulterado, sem .sig e chave de invasor são recusados
- [x] **Guardar uma cópia da chave privada** fora do PC (feito em 23/11)
- [x] Publicada a release `v2026.11.23-bc98408` com o `.sig` (a release real baixada do GitHub confere; o módulo está dentro do .exe)
- [ ] Ativar a verificação em duas etapas (2FA) na conta do GitHub (adiado; fazer depois)
- Obs.: o modo git (`atualizar.bat` / `git pull`) não é coberto pela assinatura; ele confia no GitHub. Aí a proteção é o 2FA.
- **Pronto quando:** um zip alterado é recusado e o app abre normalmente na versão atual.

---

## 🟠 Alta

### 4. Fixar as versões das dependências ✅
Com `>=` sem limite em `requirements.txt`, uma versão nova do `customtkinter`
ou do `supabase` pode quebrar os PCs da guilda no próximo `atualizar.bat`.
- [x] `requirements.txt` com `==` (as versões do build testado) + `constraints.txt` travando as 42 dependências, inclusive as indiretas
- [x] Instalação limpa num `.venv` novo = lock idêntico; `pip check` OK; testes de assinatura, RLS, integração e missão rápida passaram nesse `.venv`
- [x] Todas as 42 têm wheel para Python 3.11 no Windows (o mínimo do README)
- Obs.: para atualizar uma biblioteca, troque a versão no `requirements.txt` e no `constraints.txt`, rode os testes e publique uma release. Vale revisar a cada poucos meses (ex.: `certifi`, que traz os certificados).
- **Pronto quando:** `pip install -r requirements.txt` num `.venv` novo instala exatamente as mesmas versões.

### 5. Revisar a planilha `Controle Grand Chase (1).xlsx` no repositório ✅
- [x] Revisada (23/11): só os 25 nomes de personagem do jogo e valores de progresso; sem nick, e-mail, contato ou metadados pessoais. Pode ficar (é o modelo de onde saiu o `opcoes.py`)
- [x] Risco real encontrado: no modo git, "Salvar Excel" gravava POR CIMA dessa planilha versionada (os dados reais iriam para o GitHub num `git add .`). Agora o app sempre pergunta onde salvar quando o destino é a planilha-modelo

### 6. Salvamento atômico e só do que mudou ✅
Cada salvamento envia a conta inteira (25 personagens × todas as tabelas),
sem transação. Se uma tabela falhar no meio, as outras já foram gravadas.
- [x] Enviar só as linhas alteradas (`so_alteradas()` compara com `self.originals` quando vieram do banco; importado do Excel continua mandando tudo)
- [x] Gravar tudo numa função RPC no Postgres (`sql/salvar_conta.sql`, aplicado em 23/11): 1 requisição, 1 transação, `security invoker` (RLS vale), não troca dono nem personagem, recusa `id` de outra conta
- [x] Sem a função no banco, o app salva do jeito antigo e registra no log
- [x] `teste_salvar_atomico.py`: anon recusado; de 25 personagens só 1 enviado; lote com 1 linha inválida não grava nem a boa; id falso recusado; dono e personagem não mudam
- **Pronto quando:** uma falha no meio do salvamento não deixa o banco pela metade.

### 7. Parar de engolir erros (`except Exception: pass`) ✅
São cerca de 70 no projeto. Muitos escondem bugs reais (o aviso do
auto-update ficou quebrado por causa disso).
- [x] `registro.py`: `falha(contexto)` grava tipo, mensagem e traceback em `%LOCALAPPDATA%\Caminho da Maestria\gc_app.log` (uma vez por sessão; roda acima de 1 MB). Antes o log só era gravado no .exe e na pasta do programa
- [x] ~100 `except` revistos em 21 arquivos: widget já fechado (`TclError`) segue em silêncio; qualquer outro erro vai para o log. Casos esperados (coluna opcional ausente no banco, arquivo opcional inexistente) não poluem o log
- [x] Salvar, login, Excel e SQLite registram o erro além de mostrá-lo; atualização que falha mostra "Não foi possível atualizar agora" na janelinha antes de abrir a versão atual
- [x] Varredura de segredos (`gerar_instalador.py` e `auditoria_instalador.py`) não pula mais em silêncio um arquivo que não conseguiu ler: bloqueia. `zerar_semanais_semanal.py` não diz mais "zerou tudo" se não conseguiu conferir
- [x] O `robocopy /MIR` do auto-update apagava os `.log` da pasta do programa a cada atualização (justo quando o log de atualização mais importa); agora eles ficam (`/XF *.log *.log.1`)
- [x] O log já pegou um bug escondido: o `teste_acoes.py` "restaurava" a aba Semanais copiando o `id` da 1ª linha para todas, e o salvamento falhava em silêncio (corrigido)
- Obs.: `teste_edicao_supabase.py` já falhava antes (usa `.delete` num `CTkComboBox` do CustomTkinter 6); fica para o item 8
- **Pronto quando:** nenhum `except` fica sem registro.

---

## 🟡 Média

### 8. Migrar os testes para pytest e rodar no GitHub Actions ✅
Hoje são 42 scripts soltos que precisam de janela e de Supabase.
- [x] `tests/` com 87 testes de lógica pura: `opcoes`, `_limpar`/`_bool`, `so_alteradas` e `salvar_conta` (cliente Supabase falso: só o que mudou, fallback, erro não grava pela metade), `_sha_da_release`, feed de releases, script de troca do auto-update, `limpar_sobras`, assinatura (chave de teste), `registro`, Pix, helpers dos cards e do nível. Os filtros ficam para o item 10 (estão presos dentro da classe da janela)
- [x] `tests/test_integracao.py` roda 17 scripts `teste_*.py` (Supabase/janela) com o marcador `integracao`, fora do padrão: `python -m pytest -m integracao`
- [x] `.github/workflows/testes.yml`: Windows, Python 3.11 e 3.14, só leitura, a cada push e PR
- [x] `teste_edicao_supabase.py` consertado (alguns contadores viraram `CTkComboBox`)
- **Pronto quando:** `pytest` passa localmente e o check aparece verde no GitHub.

### 9. Organizar a raiz do projeto ✅
- [x] `src/` (18 módulos do app), `scripts/` (build, release, instalador, zerar semanal), `tools/` (prévias, esboços, `debug_app`, `limpar_duplicados`), `tests/integracao/` (os 45 `teste_*.py` + `credenciais_teste.py`). Os geradores de ícone/QR continuam em `assets/` (junto do que geram)
- [x] `app_grandchase.py` da raiz virou um **atalho** para `src/` (os `.bat` e o auto-update dos PCs em modo git continuam abrindo o mesmo arquivo; os `.bat` não mudaram)
- [x] `caminhos.app_dir()` e `atualizacao._app_dir()` continuam na raiz no modo fonte (`login_prefs.json`, planilha, `.git`); teste novo garante isso
- [x] `.spec` aponta para `src/`; o `.exe` montado abre normalmente; `publicar_release.py` chama os scripts em `scripts/`
- Para rodar um script de `tools/` ou `tests/integracao/` direto: `python tools/debug_app.py`, `python tests/integracao/teste_perfil.py` (o `_raiz.py` de cada pasta põe o `src/` no caminho)

### 10. Quebrar o `app_grandchase.py` (cerca de 2.700 linhas) ✅
- [x] Extrair filtros, missão rápida, salvamento e importação/exportação de Excel em módulos próprios: `app_filtros.py`, `app_missao.py`, `app_salvamento.py` (Supabase, nível, preferências), `app_arquivos.py` (Excel, SQLite, tabela), `app_cartoes.py` (cartões do topo), `config_app.py` (constantes) e `dados_app.py` (funções puras). O `app_grandchase.py` caiu de 2.759 para ~1.100 linhas (tela, cards, perfil, widgets)
- [x] Os métodos foram movidos sem mudar o código (o `GrandChaseApp` herda das partes; conferido por AST: os mesmos 106 métodos). Única mudança: `MOSTRAR_TABELA` virou `self.mostrar_tabela` (lido na criação)
- [x] `tests/test_dados_app.py`: testes puros das funções de colunas/valores
- [x] Fazer depois do item 8, para ter testes protegendo a refatoração (88 → 107 testes puros + 17 de integração passando)

---

## 🟢 Baixa (funcionalidades novas)

### 11. Botão "Verificar atualização" e versão visível ✅
- [x] Versão no estilo `1.0.0` (`src/versao_app.py`); o botão "Instalar aplicativo" (que só dizia "em breve") virou **"Versão 1.0.0"**
- [x] Clicar procura atualização na hora, em segundo plano (a tela não trava): "já está na mais recente", "sem internet", ou "Versão X disponível — atualizar agora?". Com alteração não salva, avisa e não atualiza
- [x] A release ganha o número no **título** ("Caminho da Maestria 1.1.0"); o nome técnico (`v<data>-<commit>`) não mudou, para os `.exe` antigos continuarem se atualizando. `publicar_release.py` recusa publicar um número repetido
- [x] Testes: `tests/test_atualizacao.py` (título → número, só verificar não instala nada) e `tests/integracao/teste_versao.py` (os 7 cenários do botão, com a instalação simulada)

### 12. Visão da guilda ✅
- [x] Ranking ou painel com o progresso semanal de todos (concluído em 30/11, por decisão do usuário: a guia Guilda, a guia Ranking e o ranking no Discord atendem; a leitura entre contas é por funções do banco que só leem, e as tabelas continuam fechadas)
- [x] **Ranking no Discord, atualizando sozinho** ✅ (no ar desde 27/11; configurado seguindo `supabase/functions/ranking-discord/LEIA-ME.md`): mensagem com 2 embeds (os 5 pódios e o campeão de cada personagem), as mesmas regras do app (conferido: campeões e pódios iguais); arquivos `sql/discord.sql`, `supabase/functions/ranking-discord/index.ts` e `sql/discord_agendar.sql`. Plano original:
  - Uma mensagem FIXA no canal, editada a cada atualização (nunca uma mensagem nova): ranking em embed, por exemplo "🥇 Ai · 1.203.651 · 7/7 dungeons"
  - Via webhook do canal (Editar canal → Integrações → Webhooks); o ID da mensagem fica guardado para editar sempre a mesma
  - **Roda no servidor, nunca no app:** uma Edge Function do Supabase monta o ranking do banco e edita a mensagem. A URL do webhook fica como segredo no Supabase (se fosse no `.exe`, qualquer um poderia tirar e mandar spam no canal)
  - Disparo recomendado: pg_cron a cada 2 a 5 minutos (simples e nunca passa do limite do Discord). Alternativa: na hora em que alguém salva (instantâneo, mas precisa juntar edições seguidas para não esbarrar no limite)
  - Depois, se quiserem comandos (`/ranking`, `/quem-falta`, `/perfil Ai`) ou o ranking como imagem (no estilo da página Evolução): um bot em Python (discord.py) hospedado 24h (Railway, Fly.io ou um PC ligado)
- [x] **HUB da guilda** ✅ (`sql/guilda.sql` aplicado em 27/11): a guia Guilda mostra o perfil de **todas as contas do app** (sem opção de ficar de fora) numa grade de mini-perfis (opção A: foto, Lv., nick, coleção, Ataque médio, barra de EXP, distintivo), em ordem de **Level Chaser**; empate: **Ataque Total médio**. Top 3 com borda e selo de ouro, prata e bronze; a sua conta com o selo "VOCÊ"
- [x] Clicar num perfil abre a conta da pessoa **só para ver** (`PaginaConta`): faixa "Vendo a conta de X · somente leitura" + "Voltar para a Guilda", o perfil e os cards de verdade (balões funcionam; nada abre edição nem salva). Clicar no seu perfil leva para a Maestria
- [x] Segurança: as tabelas continuam fechadas (cada um vê e grava só o seu). A leitura entre contas passa por 2 funções do banco que só leem (`perfis_da_guilda`, `conta_da_guilda`), precisam de login e não devolvem username/e-mail
- [x] Testes: `tests/test_guilda.py` e `tests/integracao/teste_guilda.py`
- [x] **Bug (visto na 1.5.0): abrir perfis na Guilda FECHAVA o app.** Cada imagem do Tk ocupa um bitmap do Windows (limite ~10.000 por programa); a Maestria sozinha usava ~3.400 e cada conta aberta somava ~3.500 sem soltar a anterior: no 3º perfil o Tk fechava o app ("Fail to allocate bitmap", sem mensagem). Agora as imagens iguais dos cards são **compartilhadas** (`foto_compartilhada`: a Maestria caiu para ~350) e a conta anterior é liberada (10 perfis seguidos ficam em ~570). No caminho: o gc desligado durante o trabalho em segundo plano virou uma **contagem** (`src/segundo_plano.py`): antes, com duas buscas juntas (a lista da Guilda e a conta), a primeira a terminar religava o gc com a outra rodando, o que também podia derrubar o app. Testes: `tests/test_segundo_plano.py` e `tests/integracao/teste_perfis_seguidos.py` (derruba o app no código antigo) (ordem, anon recusado, gravar na conta de outra pessoa não muda nada, tela)
- [x] **Navegação no topo:** feita (item 18). A guia "Guilda" já existe, por enquanto com o "Em breve"
- Decidir antes (valem para o app e para o Discord): quem é "da guilda" (todas as contas ou só com código de convite: com o Discord público, o código evita estranhos na lista); o que aparece (Ataque Total, soma, dungeons, Level Chaser, coleção...); se dá para ficar de fora; a ordem e o desempate

### 15. Mais informações no card do personagem ✅
Ideias de 24/11. Opções escolhidas: **A em todos** (maquetes mostradas na conversa).

**15.1 Status do personagem** ✅ (`sql/status_personagem.sql` aplicado em 24/11)
- [x] 5 status novos por personagem: Ataque, Ataque Especial, % de acerto crítico, % de dano crítico e Dano nas costas (colunas opcionais em `user_characters`: sem o SQL o app funciona, só não grava)
- [x] Soma Ataque + Ataque Especial "no milhar", **cortando, sem arredondar**: 20.000 + 20.000 = 40.000 → **4.0**; 45.990 → 4.5; 123.000 → 12.3
- [x] Os % aceitam **até 2 casas decimais**, cortando (35,259 → 35,25); vírgula ou ponto
- [x] Card (opção A): a soma num chip roxo ao lado do ⚡ Ataque Total (só com ataque preenchido); os 5 status numa faixa logo abaixo do cabeçalho (ATQ, ESP, CRIT, D.CRIT, COSTAS; ataques abreviados "20k", "25,9k"). O card ficou 64 px mais alto
- [x] Janela do personagem: seção "Status" com os 5 campos e a soma ao vivo
- [x] No caminho: "20.000" (ponto de milhar) virava 20 ao gravar um campo inteiro; o badge do nome crescia demais em telas grandes (largura escalada duas vezes) e cobria a soma
- [x] Testes: `tests/test_status.py` e `tests/integracao/teste_status_personagem.py` (janela → card ao vivo → banco → recarregar → restaura)

**15.2 Vários títulos por personagem** ✅
- [x] Cada personagem pode ter vários títulos, guardados na coluna `titulo` que já existe ("Origem do Caos | Renak | ..."), sem SQL novo. Uma versão antiga do app continua lendo o primeiro
- [x] Sempre do mais forte ao mais fraco (a ordem do dropdown), sem repetidos; "Outro" **não** conta como título. Título fora da lista (dado antigo) vai para o fim
- [x] Janela do personagem: uma caixa por título, em duas colunas lidas de cima para baixo
- [x] Card (opção A): chip dourado do mais forte + "+N"; passar o mouse em qualquer um dos dois abre um balão com todos (o mais forte em dourado)
- [x] Testes: `tests/test_titulos.py` e `tests/integracao/teste_titulos.py` (janela → card → balão → banco → recarregar → restaura)

**15.3 Cartas nos equipamentos do Void** ✅ (`sql/cartas_void.sql` aplicado em 24/11)
- [x] 4 slots em cada um dos **7 equipamentos** (Arma, Luvas, Cota, Botas, Capa, Calça, Elmo); os 5 acessórios do Void não têm. Cada slot aceita qualquer carta da lista da peça (pode repetir)
- [x] Listas (do usuário, 24/11), do mais forte ao mais fraco, "Outra" por último: Arma e Luvas = Dano Crítico +31,5%/Ataque Especial +530, Dano Crítico +31,5%/Ataque Especial +265, Dano Crítico +31,5%, Dano Crítico +28,75%; Cota e Capa = Ataque +555, +530, +515, +507; Calça e Botas = Ataque Especial +835, +785, +774, +772 (o +835 entrou no lugar do +765 em 27/11; uma carta +765 já salva continua aparecendo e verde); Elmo = Ataque +100 (só 2 opções)
- [x] Banco: uma coluna de texto por equipamento em `user_pecas_void` (`cartas_cota` = "Ataque +555|Outra||Ataque +507", a posição de cada slot conta). Colunas opcionais
- [x] Card (opção A): 4 quadradinhos por equipamento: **verde** = carta que dá status, **vermelho** = "Outra", vazado = slot vazio. Clicar na linha da peça abre a edição rápida (e não a do personagem)
- [x] Edição rápida (`src/janela_cartas.py`): os 4 slots da peça com a cor ao lado, setas ‹ › para a peça anterior/seguinte sem fechar; cada escolha vale na hora no card; fechar salva. Também abre pelo botão "Cartas dos equipamentos" na janela do personagem
- [x] Testes: `tests/test_cartas_void.py` e `tests/integracao/teste_cartas_void.py`

**15.4 Nível da coleção de cartas** ✅ (`sql/colecao_cartas.sql` aplicado em 24/11)
- [x] Inteiro de 0 a 2500, um valor por conta (como o Level Chaser): `user_characters.colecao_cartas`, gravado em todas as linhas. Coluna opcional: sem o SQL o app funciona, só não grava
- [x] Painel do perfil: bloco "COLEÇÃO DE CARTAS · 1.840 · de 2.500" no vão entre a barra de EXP e o distintivo (embaixo da barra não cabe: o painel faz parte da arte de fundo). Clicar abre a edição (não o perfil)
- [x] Janela de edição: a do Level Chaser virou uma janela genérica de "valor da conta" (`JanelaValorDaConta`), usada pelas duas; o erro aparece dentro dela
- [x] Foto semanal: `registrar_semana` grava a coleção (`user_historico_semanal.colecao_cartas`). O app lê o histórico mesmo sem essa coluna
- [x] Evolução: 5º número de destaque ("Coleção de cartas", com a variação) e gráfico de linha (azul) lado a lado com o do Level Chaser
- [x] No caminho: o eixo dos gráficos mostrava "2 mil" em todas as marcas entre 1.500 e 2.499; abaixo de 10 mil agora mostra o número inteiro ("1.800")
- [x] Testes: `tests/test_historico.py`, `tests/test_helpers.py`, `tests/test_supabase_db.py` e `tests/integracao/teste_colecao_cartas.py`

**15.5 Colar nos acessórios** ✅ (`sql/colar.sql` aplicado em 24/11)
- [x] Coluna `colar` em `user_acessorios_titulo` (opcional: sem o SQL o app funciona, só não grava)
- [x] Dropdown "Colar" na janela do personagem: "Colar do Julgamento Radiante ( Fogo Infernal )" e "Outro"
- [x] Card: o Colar entra por último nos acessórios, com a borda da cor da regra: Julgamento Radiante = **azul**, Outro = **cinza** (cor nova)
- [x] No caminho: nome de acessório que não cabia em 2 linhas perdia o resto sem aviso; agora termina em "…". O último acessório não encosta mais na borda do painel
- [x] Testes: `tests/test_colar.py` e `tests/integracao/teste_colar.py`
- [x] **Bug (visto na 1.3.1):** depois de escolher um acessório (ex.: o Colar) o card era redesenhado com a altura ANTIGA e o rodapé (Libertação e a seta) ficava fora do fundo do card. Agora `atualizar()` recalcula a altura e a grade se reposiciona; teste em `tests/test_cartas_void.py` (falha no código antigo)

### 16. Pedra dos equipamentos do Void ✅ (`sql/pedras_void.sql` aplicado em 24/11)
Ideia de 24/11 (entra na 1.3.0, junto com o item 15). Escolhida a opção A.
- [x] Cada um dos 7 equipamentos (Arma, Luvas, Cota, Botas, Capa, Calça, Elmo) tem uma pedra de **+0 a +18** com um status; **toda pedra tem status** (inclusive a +0):
  - Elmo e Capa: Ataque +300 ou Ataque +600
  - Cota e Botas: Ataque Especial +400 ou Ataque Especial +800
  - Calça: Recuperação de MP 7% ou 10%
  - Luvas: 15% ou 20% Dano no fatal
  - Arma: 7% ou 10% Dano Crítico
- [x] Banco: `pedra_<peca>` em `user_pecas_void` ("18|10% Dano Crítico"; vazio = não informada). Colunas opcionais
- [x] Card (opção A): chip do nível antes do nome da peça, na cor do **nível** (regra de 24/11, depois da 1.3.0): **+18 vermelho**, **+17 dourado**, **+11 a +16 verde**, **+0 a +10 cinza**; vazado "–" = não informada. A edição rápida mostra a mesma cor ao lado do nível. Com o status **mais forte** da peça (+600, +800, MP 10%, 20% fatal, 10% crítico), um **pontinho branco** no canto de cima do chip, sem mudar a cor; o balão diz "● status mais forte".
- [x] **Bug (visto na 1.3.2):** ao filtrar ou reordenar, o card é MOVIDO sem redesenhar e só o 1º ponto de cada item andava; o pontinho (um oval de 2 cantos) esticava e virava arcos brancos gigantes atravessando a tela. Agora `mover_para()` usa `canvas.move` (todos os pontos). Teste em `tests/test_cartas_void.py` (falha no código antigo) e conferido no app com os filtros Passar o mouse mostra "PEDRA · ARMA / +18 · 10% Dano Crítico"; clicar abre a edição rápida
- [x] Edição rápida (a mesma das cartas, agora "Pedra e cartas"): nível e status no topo. **O status é obrigatório junto do nível**: com só um dos dois, aparece o aviso e a janela não troca de peça nem fecha (ou completa, ou volta os dois para "–")
- [x] Testes: `tests/test_cartas_void.py` e `tests/integracao/teste_cartas_void.py`

### 17. Void na Missão Rápida: quantos andares (1F, 2F, 3F) ✅ (`sql/void_andares.sql` aplicado em 26/11)
Ideia de 26/11. Escolhido: **A (janelinha de confirmação) + 1 (desmarcar desfaz)**; no painel a soma só entra no "Salvar".
- [x] Marcar "Void (1, 2 e 3)" ou "Void 4" na Missão Rápida abre a pergunta (`src/janela_andares.py`): 1F/2F/3F com quanto soma, e o antes → depois ao passar o mouse ("Void Unificado: 20 → 30"). Teclas 1, 2, 3; Esc cancela (não marca nada)
- [x] Soma no contador do personagem: Void (1, 2 e 3) → Void Unificado e Void 4 → Void Apocalipse: 1F +4 · 2F +8 · 3F +10
- [x] **Modo card:** marca, soma e salva na hora. **Modo painel:** o botão mostra "✓ Void 4 · 2F +8" e a soma só entra ao apertar "Salvar"
- [x] **Desmarcar desfaz** a soma desta semana. O andar fica guardado com a semana (`void123_andar` = "3F|2026-11-25" em `user_semanais`): marca de semana passada é ignorada, por isso a função do reset de quarta não precisou mudar. O contador nunca fica negativo
- [x] Testes: `tests/test_void_andares.py` (regra e a lógica do app) e `tests/integracao/teste_void_andares.py` (os dois modos, Esc, desfazer, banco)
- [x] No caminho: os testes de canvas usam UMA janela Tk para a suíte inteira (`conftest.py`); com várias, o Tk do Anaconda às vezes falhava e o teste era pulado

### 18. Guias no topo: Maestria, Guilda e Evolução ✅
Ideia de 27/11; escolhida a opção C (pílula de vidro).
- [x] Barra centralizada no topo (`src/paginas.py`, `BarraAbas`): trilho de vidro escuro e a guia ativa preenchida de roxo (como o botão "Apoiar"); passar o mouse clareia a guia. Fica **fixa no topo** enquanto a página rola e sempre por cima dos cards
- [x] Guias: **Maestria** (a tela principal, que antes não tinha nome de guia), **Guilda** e **Evolução**. A lista `ABAS` cresce com mais guias
- [x] Guilda e Evolução são páginas por cima da Maestria, com a mesma arte de fundo (`PaginaGuilda`, `PaginaEvolucao`). Voltar para a Maestria (guia ou **Esc**) mantém a rolagem e os filtros como estavam
- [x] **Evolução virou guia:** o 9º cartão ("EVOLUÇÃO SEMANAL") saiu da grade (agora são 8) e a janela separada (`janela_evolucao.py`) foi removida. A guia abre na hora com o histórico que já tem e atualiza do banco em segundo plano; "Copiar imagem" e "Salvar PNG" estão no topo da página; no 1º login depois do reset ela abre sozinha
- [x] Guilda: começou com um "Em breve"; virou o HUB da guilda (item 12)
- [x] Testes: `tests/test_paginas.py`, `tests/integracao/teste_guias.py` (cliques de verdade, Esc, rolagem, 2 resoluções) e `tests/integracao/teste_evolucao.py` reescrito para a guia

### 19. Guia "Ranking" ✅ (`sql/ranking.sql` aplicado em 27/11)
Ideia de 27/11. Escolhidos: pódio grande que troca de categoria (A) com a lista de TODAS as contas embaixo, e o seletor de personagens com placar (B).
- [x] Nova guia "Ranking" na barra do topo (Maestria · Guilda · Ranking · Evolução)
- [x] **Pódios** (`PaginaRanking`): 5 categorias em botões; o pódio tem degraus de ouro, prata e bronze que **sobem animados** ao trocar, a foto de cada um (com anel da medalha) e uma coroa no 1º. Embaixo, a **lista de todas as contas** naquela categoria, com barras; a sua linha destacada. Categorias:
  - Mais personagens fortes = de quantos personagens a conta é a 1ª no Ataque Total
  - Level Chaser · Coleção de cartas · Dungeons (**sempre a semana atual**) · Ataque Total médio
  - Empate nos pódios: Ataque Total médio
- [x] **Personagens:** os 25 retratos (o escolhido em roxo; borda dourada onde o campeão é você) e o placar completo do escolhido: arte grande, campeão, e cada conta com Ataque Total (barra), Soma, Ataque, Ataque Especial, % Crítico e % Dano Crítico. Empate no Ataque Total: a Soma
- [x] Banco: a função `ranking_da_guilda` só lê (como as da Guilda), exige login e não devolve username/e-mail
- [x] Testes: `tests/test_ranking.py` e `tests/integracao/teste_ranking.py`

### 20. Pet de Sistema de Recompensa no card ✅ (`sql/pet_recompensa.sql` aplicado em 01/12)
Ideia de 01/12. Escolhida a **opção B** (faixa própria).
- [x] Cada personagem tem ou não um pet do Sistema de Recompensa; quem tem diz a **temporada** (1 a 11, lista) e o **nome** (texto livre, até 30 letras). Os dois são obrigatórios com "Tem" marcado
- [x] Banco: `user_characters.pet_recompensa` = "11|Bolinha" (vazio = não tem). Coluna opcional: sem o SQL o app funciona, só não grava. A Guilda já mostra o pet das outras contas (a `conta_da_guilda` devolve a linha inteira)
- [x] Card (opção B): faixa entre os status e o progresso, com patinha verde-água, "PET DE RECOMPENSA", o nome e o chip "Temp. 11"; sem pet, a faixa apagada com "Não tem". Nome comprido termina em "…". O card ficou 56 px mais alto
- [x] Edição rápida (`src/janela_pet.py`): clicar na faixa abre Tem/Não tem, a temporada e o nome; setas ‹ › trocam de personagem sem fechar; vale na hora no card; incompleto avisa e não fecha; fechar salva
- [x] Janela do personagem: seção "Pet de Recompensa" com os mesmos campos (incompleto não deixa salvar)
- [x] Testes: `tests/test_pet.py` e `tests/integracao/teste_pet.py` (precisa do SQL)
- [x] `sql/pet_recompensa.sql` aplicado (01/12) e `teste_pet.py` passando no banco de verdade (grava, mostra na janela do personagem, "Não tem" grava vazio, restaura)

### 21. Aba "Guia"
Ideia de 01/12.
- [ ] Nova aba "Guia" na barra do topo, ao lado de "Evolução", para ajudar a pessoa a evoluir: uma coleção de passo a passo
- [ ] Cada etapa tem a confirmação de já feita ou não
- [ ] Cada etapa tem um guia de como fazer

### 22. Transmissão de tela no app
Ideia de 03/12. Para análise de conta e para ajudar os membros da Guilda, ao vivo, sem sair do app.
- [ ] Teste pequeno antes: transmitir a janela do Grand Chase entre 2 PCs (redes diferentes) e medir o processador, a qualidade e o atraso. Conferir se o jogo não bloqueia a captura
- [ ] Captura só da janela do jogo (`dxcam`/`mss`), 720p a 30 fps
- [ ] Vídeo em tempo real pelo LiveKit Cloud (plano gratuito, SDK de Python), que repassa para vários espectadores; o Supabase Realtime avisa quem está ao vivo
- [ ] Guilda: selo "AO VIVO" na conta de quem está transmitindo e um botão "Assistir"
- [ ] Janela de quem assiste: o vídeo, quem mais está assistindo e um chat curto
- [ ] Quem transmite: começar/parar, pausar a imagem (para esconder algo), qualidade (720p/480p) e ver quem está assistindo
- [ ] Só membros da mesma guilda podem assistir
- [ ] Peso estimado: +50 a 100 MB no instalador, 10 a 25% do processador transmitindo em 720p, 2 a 4 Mbps de upload

### 23. Propriedades das peças do Void ✅ (`sql/propriedades_void.sql` aplicado em 05/12)
Ideia de 05/12. Implementado em 05/12.
- [x] Cada peça do Void tem **5 propriedades**, escolhidas numa lista de **15**:
  - **Recomendadas (6):** Ataque (361 ~ 560), Recuperação de MP/AP (4,02% ~ 8,00%), Ataque Especial (602 ~ 1000), Acerto Crítico (1,61% ~ 3,60%), Dano Crítico (16,08% ~ 32,00%), Dano de Ataque pelas Costas (1,02% ~ 5,00%; nos acessórios 0,51% ~ 2,50%)
  - **Outras (9):** Defesa (131 ~ 330), Vitalidade (131 ~ 330), Recuperação de HP (10,05% ~ 20,00%), Ganho de GP (0,19% ~ 2,18%), Defesa Especial (202 ~ 600), Resistência a Contaminação (1,10% ~ 3,09%), Ganho de EXP (0,10% ~ 2,09%), Chance de Lança Infernal (0,02% ~ 4,00%), Lança Infernal, dano (15 ~ 3000)
- [x] Vale para os **equipamentos e os acessórios** do Void
- [x] O objetivo é deixar as 5 propriedades entre as 6 recomendadas (uma das 6 fica de fora)
- [x] Aviso **sempre** que **Recuperação de MP/AP** for escolhida (sem perguntar nada ao usuário): "só é boa em personagem AP, ou em personagem MP que já tenha 92%+ de Dano de Ataque pelas Costas"
- [x] Cada propriedade tem uma **raridade** pela posição do valor dentro do intervalo dela (0% = mínimo, 100% = máximo):

  | Raridade | Faixa do intervalo | Cor |
  |---|---|---|
  | Comum (Normal) | 0% a 25% | branco/cinza |
  | Raro | 25% a 65% | azul |
  | Épico | 65% a 85% | amarelo/dourado |
  | Lendário | 85% a 95% | roxo |
  | Ancestral | 95% a 100% | vermelho |

  Valor cravado na divisa fica na raridade de **cima** (ex.: 25% exato = Raro). Ex.: Ataque 361 ~ 560 → Ancestral a partir de 550,05; Lendário de 530,15 até antes de 550,05; Épico de 490,35 até antes de 530,15
- [x] **Corrigido (06/12):** o Ancestral são os **5% mais altos** (era 10%). No jogo, Ataque Especial 978 é Lendário: o Ancestral do Ataque Especial (602 ~ 1000) são as 20 melhores opções, 981 a 1000; no Dano Crítico (16,08% ~ 32,00%), 31,21% a 32,00%
- [x] **Faixas revistas (06/12, 1.8.3):** Comum 0–25%, Raro 25–65%, Épico 65–85%, Lendário 85–95%, Ancestral 95–100%
- [x] Card, painel "Equipamentos Void": setinhas ‹ › no título para trocar a vista entre **Cartas e pedras** (a atual) e **Propriedades**
- [x] Vista Propriedades: 5 quadradinhos por peça na cor da raridade, com a bolinha branca (como na pedra épica) quando a propriedade é recomendada; passar o mouse mostra a lista
- [x] Edição rápida ao clicar na linha da peça (como a das cartas): as 5 propriedades (lista das 15 + valor) e as setas para a peça seguinte
- [x] Decidido (05/12): nos acessórios as outras 14 propriedades usam os mesmos intervalos dos equipamentos; só o Dano de Ataque pelas Costas muda (0,51% ~ 2,50%)
- [x] Banco: `prop_<peca>` em `user_pecas_void` (12 colunas, "ataque:470|dano_critico:29.4||..."; vazio = não informada). Colunas opcionais: sem o SQL o app funciona, só não grava
- [x] Edição rápida (`src/janela_propriedades.py`): a raridade e o quadradinho mudam enquanto digita; vírgula ou ponto; fora do intervalo, propriedade sem valor ou valor sem propriedade mostram o erro e a janela não troca de peça nem fecha. Avisos amarelos (não impedem): MP/AP, não recomendada (sugere as que faltam) e repetida
- [x] Card: o contador do painel mostra "x/12" (peças) na vista Cartas e pedras e "x/60" (recomendadas) na vista Propriedades. A vista fica guardada por personagem enquanto o app está aberto; vale também nos cards da Guilda (só ver)
- [x] Testes: `tests/test_propriedades_void.py` e `tests/integracao/teste_propriedades_void.py` (passando no banco de verdade: setas, clique na linha, slot incompleto trava, grava, recarrega, restaura)

### 24. Tela de Login / Tela de registro: a tecla Tab pula um campo ✅
- [x] Consertado (06/12): o Tab segue a ordem em que os campos foram **criados**, não a da tela. No "Criar conta" o E-mail foi criado depois das senhas, então o Tab ia de Nome de usuário direto para Senha e só chegava ao E-mail no fim. Agora cada modo sobe os campos na ordem da tela (`entrada.lift()` em `login.py`): Tab de cima para baixo e Shift+Tab ao contrário, nos 3 modos
- [x] Teste: `tests/integracao/teste_login_tab.py` (aperta Tab e Shift+Tab de verdade nos 3 modos, ida e volta; falha no código antigo). Não usa o Supabase

### 25. Telas adicionais abrindo em outro monitor ✅
- [x] Consertado (07/12): as janelas extras só diziam o tamanho, e o Windows abria todas no monitor principal (em cascata a partir do canto). Agora `src/janelas.py` (`centralizar_no_app`) abre cada uma **no meio do app**, sem sair da área útil (sem a barra de tarefas) do monitor **dele**; janela mais alta que o app (ex.: Perfil 620x900) encosta no topo do monitor em vez de vazar
- [x] Vale para: Personagem, Cartas/Pedra, Propriedades, Pet, Perfil, Level Chaser, Coleção de cartas, Missão rápida (painel), Andares do Void, Reconectar (senha offline) e a edição da tabela. O painel de doação já abria colado no app
- [x] Testes: `tests/test_janelas.py` (conta com 2 monitores, monitor à esquerda com coordenada negativa, janela maior que o app) e `tests/integracao/teste_janelas_monitor.py` (põe o app no último monitor e abre as 9 janelas de verdade; no código antigo as 9 abriam no monitor principal)

### 26. Bot no Discord para atualizar os personagens
- [ ] Pegar os dados dos personagens por um bot no Discord, enviar para o programa e salvar no banco de dados, sem precisar digitar os dados direto no aplicativo
- [x] Implementado (07/12), falta configurar e testar no Discord de verdade (`supabase/functions/bot-discord/LEIA-ME.md`): `/vincular <código>` (o código sai no app: Minha conta → Discord, vale 10 min) e `/status uno` + print da tela Status (1 subcomando por personagem; o Discord aceita até 25). O bot lê Ataque Total, Ataque, Ataque Especial, Crítico, Dano Crítico e Costas (cortado no print = mantém o do app), mostra só para a pessoa com a diferença para o valor atual e **Salvar / Corrigir / Cancelar**; nada é gravado sem o Salvar
- [x] **Leitura gratuita (07/12):** sem IA nem serviço pago. A própria função compara cada dígito com modelos tirados de 2 prints (Zero: tela inteira em JPG e recorte em PNG). Aceita o print 1920x1080 ou o recorte do painel Status. Conferido no print do Uno, que não entrou na calibração. Recalibrar: `tools/calibrar_bot_discord.py`
- [x] Banco: `sql/discord_bot.sql` (vínculos, códigos, leituras; RLS ligado, o app só vê e apaga o próprio vínculo). Edge Function `bot-discord` (confere a assinatura do Discord; lê o print sozinha). Comandos: `scripts/registrar_comandos_discord.py`
- [x] Testes: `tests/test_bot_discord.py` (leitura dos 3 prints, tamanho errado, números, conferência, Corrigir, os 25 subcomandos, calibração em dia, app)
- [x] **App ao vivo (07/12):** ao apertar Salvar no Discord, o bot marca a hora em `discord_vinculos.ultima_gravacao`; o app aberto confere a cada 10 s (em segundo plano) e atualiza só o card daquele personagem, sem mexer em edições não salvas (`src/app_discord.py`; testes em `tests/test_bot_discord.py` e `tests/integracao/teste_discord_ao_vivo.py`). Precisa rodar de novo o `sql/discord_bot.sql` e publicar a função de novo
- [x] **Bugs vistos no uso (07/12):** (1) o recorte do Win + Shift + S dava "O print precisa ser PNG ou JPG": o formato agora vem dos primeiros bytes do arquivo (e, se não for PNG/JPG, o Discord converte para PNG); (2) o crítico **verde** não era lido no print inteiro em JPG: a lâmpada amarela ao lado subia o limiar e o JPG borra o verde. Agora o limiar é medido só no número, o verde tem corte mais baixo, dígitos partidos em 2 são juntados, o "%" sai pela posição e a vírgula dos percentuais vem da regra das 2 casas. Testes com o print do Ereb (PNG e JPG qualidade 90, a do jogo)
- [ ] Level Chaser e Coleção pelo bot (`/conta`): falta o print da tela onde aparecem

### 27. Edição rápida do Despertar e da Libertação no card ✅
Ideia de 11/12. Escolhida a **opção A** (janela rápida, como a do Pet).
- [x] Clicar no bloco DESPERTAR ou LIBERTAÇÃO do card abre `src/janela_despertar.py` (e não a edição do personagem): − / + nos 4 contadores (Núcleos 0–13 e Épicos+ 0–9 do Despertar; Núcleos 0–9 e Épicos+ 0–4 da Libertação), o **Estado** (FALSO / VERDADEIRO / INEXISTENTE) e **Completar tudo** (tudo no máximo; o Estado vira VERDADEIRO, menos se for INEXISTENTE)
- [x] Setas ‹ › trocam de personagem sem fechar; cada clique vale na hora no card; fechar salva. Mesmo formato da janela do personagem (Despertar "13 / 13", Libertação só o número)
- [x] Testes: `tests/test_despertar.py` e `tests/integracao/teste_despertar.py` (clique de verdade no bloco, −/+, completar, setas; não grava no banco)

### 28. Sobreposição no jogo
Ideia de 11/12. Escolhido o painel **A** (lateral discreto). Fases: 1) painel + semanais; 2) salvar o status quando a janela Status aparecer; 3) identificar o personagem sozinho.
- [x] **Fase 1 (11/12):** `src/sobreposicao.py`. Painel transparente (72%, 96% com o mouse em cima) no canto direito do Grand Chase: retrato, nome, Ataque Total, as 7 semanais (**clique marca/desmarca e salva**, o Void pergunta os andares) e o status. Setas ‹ › trocam de personagem (começa no último usado); arrastar pelo topo muda o lugar; "–" recolhe
- [x] Só lê a **posição** da janela do jogo (título "GrandChase ..."): sem print, sem ler memória, sem mexer no processo. Clicar no painel não tira o foco do jogo. Aparece só com o jogo na frente (em janela ou janela sem borda); com o app ou outro programa na frente, some. Busca do jogo: ~0,5 ms a cada 2 s
- [x] Liga/desliga em **Minha conta → Sobreposição no jogo** (preferência deste PC, em `%LOCALAPPDATA%\Caminho da Maestria\sobreposicao.json`); desligada não roda nada
- [x] Testes: `tests/test_sobreposicao.py` e `tests/integracao/teste_sobreposicao.py` (o "jogo" simulado é a janela do app)
- [ ] Conferir com o Grand Chase de verdade (em janela/janela sem borda; tela cheia exclusiva esconde o painel)
- [x] **Fase 2 (11/12): salvar o status pela sobreposição.** Com a janela Status aberta (jogo em 1920x1080), o painel tira um print **só da área do Status** a cada ~1,6 s e lê os números com `src/leitor_status.py`, o **mesmo leitor do bot** (mesmos modelos: `src/modelos_digitos.json`, gerados junto pelo `tools/calibrar_bot_discord.py`; um teste confere que os dois leem igual). A leitura completa só roda quando a linha laranja do Ataque Total aparece e a imagem mudou (~35 ms). Mostra "STATUS NA TELA → <personagem do painel>" com a diferença e **Salvar / Ignorar**; só aparece quando a leitura se repete e algo mudou. Desliga em Minha conta ("Ler o status na tela"). Testes: `tests/test_leitor_status.py`, `tests/test_sobreposicao.py`, `tests/integracao/teste_sobreposicao.py`
- [ ] Conferir a Fase 2 com o jogo de verdade (a janela Status precisa estar no lugar de sempre; o personagem é o escolhido no painel)
- [x] **Fase 3 (11/12): o painel reconhece o personagem** pelo ícone do canto inferior esquerdo do jogo (`src/identificar_personagem.py`) e troca sozinho quando ele muda ("● detectado"); as setas continuam livres. Os ícones do **perfil** do app não servem (tratados: sem fundo, clareados, recortados; no teste o Iris ficou mais perto do Zero que o próprio Zero). Compara com ícones tirados de prints reais: `assets/hud/<nome>.png` (vêm com o app; hoje só o **Zero**) e os ensinados no PC ("Estou jogando com X" quando não reconhece; `%LOCALAPPDATA%\Caminho da Maestria\icones_hud`). Só o miolo do círculo (sem o selo e a bolinha de aviso); print de 40x40 a cada 2 s. `tools/extrair_icone_hud.py` tira o ícone de um print 1920x1080. Testes: `tests/test_identificar_personagem.py`, `tests/test_sobreposicao.py`, `tests/integracao/teste_sobreposicao.py`
- [x] **Resoluções 16:9 (11/12):** o status e o ícone ficam no mesmo lugar na proporção; a sobreposição pega a área escalada e leva para a escala de 1920x1080 (`leitor_status.escalar_caixa` / `para_1080`). Vale para as recomendadas do jogo (1128x634, 1280x720, 1366x768, 1600x900, 1760x990, 1920x1080, 2560x1440); 4:3 e 16:10 ficam de fora. Na 1128x634 os dígitos laranja ficam com ~9 px: calibração extra (Zero e Ereb simulados nessa escala) e uma regra nova nos dois leitores (pedaço baixo a até 3 px do resto vira o mesmo dígito: o traço fino do 4 sumia). Simulado (print de 1920x1080 reduzido): 21/21 leituras certas e o ícone reconhecido nas 7 (o Uno, fora da calibração, também). Testes: `tests/test_resolucoes.py`
- [x] **Void com andar no painel (12/12):** Void 4 e Void (1, 2 e 3) mostram uma etiqueta com o andar (começa sempre em 3F). **Botão direito** troca o andar (3F → 1F → 2F) com a prévia do contador; **esquerdo** marca já com ele, sem a janela 1F/2F/3F. Já marcado, o direito troca o andar e corrige a soma (2F → 3F = +2). App: `andar_marcado`, `marcar_void_com_andar`, `trocar_andar_void` (`app_missao.py`). Testes em `tests/test_void_andares.py` e `tests/test_sobreposicao.py`
- [x] **Level Chaser no painel (12/12):** o número dourado entre parênteses ao lado do ícone ("Lv.90(460)Nick") é lido junto com o ícone (a cada 2 s; `leitor_status.ler_nivel_chaser`, área `AREA_DO_NIVEL`, só os pixels dourados, acima da barra de EXP). O topo do painel mostra "Lv. Chaser" do app; quando o do jogo é diferente (e se repete), aparece "LEVEL CHASER NO JOGO" com **Salvar** (`definir_nivel_chaser`) / **Ignorar**. Fonte própria (~13 px): modelos em `src/modelos_fontes.json` (`tools/calibrar_fontes.py`, recortes em `tests/dados/nivel/` só com o dourado: o nick não vai para o repositório). 448 e 460 certos nas 7 resoluções. Com uma janela aberta o jogo escurece o fundo: o nível só é lido sem janela aberta
- [x] **Coleção de cartas no painel (12/12):** lida do selo do botão "Recompensas de Coleção" (janela Coleção; branco ~10 px) ou do "Nível de Coleção Total" (janela Recompensa de Coleção; branco ~23 px). Cada fonte confere o fundo da tela certa (dourado / azul) e pede 3 ou 4 dígitos (no inventário, o mesmo lugar tem outros textos). Painel: "Lv. Chaser · Coleção" na seção Status e o bloco "COLEÇÃO NO JOGO" com Salvar (`definir_colecao_cartas`) / Ignorar. 1501 certo nas 7 resoluções nas duas fontes; o leitor virou um leitor de "fontes" (`leitor_status.FONTES`, `ler_numero`). Testes em `tests/test_leitor_status.py` e `tests/test_sobreposicao.py`
- [ ] Mais números da coleção (só 0, 1 e 5 vistos nessas fontes)
- [ ] Prints do "(nível)" com os dígitos 1, 2, 3, 5, 7 e 9 (até agora só 0, 4, 6 e 8 foram vistos nessa fonte)
- [ ] Conferir com prints reais em outra resolução (a simulação reduz um print de 1080; o jogo desenha direto no tamanho menor)
- [ ] O bot do Discord ainda só aceita print inteiro em 1920x1080 (ou o recorte)
- [x] **Print só do ícone (11/12):** `tools/extrair_icone_hud.py` aceita a tela inteira (qualquer 16:9) **ou o ícone recortado** em qualquer tamanho: acha o anel claro do círculo (claro no anel, escuro logo por fora; por dentro não dá, o cabelo do Zero é claro), ajusta a escala e encaixa a área. **Uno** adicionado (`assets/hud/uno.png`): Uno × Zero = 95,6 de diferença; reconhecido nas 7 resoluções (≤ 7,4). Testes com os recortes em `tests/dados/hud/`
- [x] **Os 25 ícones no app (11/12):** todos os personagens (`assets/hud/`; os recortes em `tests/dados/hud/`). 175/175 reconhecimentos certos (25 × 7 resoluções); os mais parecidos entre dois personagens são Arme × Ronan (36,1) e Dio × Sieghart (37,5) e o pior de um para ele mesmo é 9,4 (limite 28)

### 29. Escala do Windows (125%, 150%) ✅
Visto num print de um membro (11/12): no Login, os campos e o botão saíam para baixo/direita do que o canvas desenhou (o CustomTkinter multiplica posição e tamanho pela escala do Windows; o canvas fica em pixels).
- [x] `janelas.posicionar_widget` divide pela escala antes de entregar ao CustomTkinter (Login e tela principal); a janela do Login também compensa o tamanho (fica igual à de 100%)
- [x] Janela alta demais para o monitor com a escala (ex.: Minha conta, 900 → 1125 px em 125%) encolhe para a área útil
- [x] Os testes com o app de verdade não abrem a sobreposição deste PC (`CAMINHO_SEM_SOBREPOSICAO`)
- [x] Testes: `tests/test_janelas.py` e `tests/integracao/teste_login_escala.py` (100/125/150%; no código antigo o campo da senha ia de (80, 429) para (100, 536) em 125%)

### 30. Void Unificado e Apocalipse no 40 ✅
Pedido (12/12): ao chegar em 40, destacar; com 40 ou mais, virar um botão que tira 40.
- [x] Modelo B: o próprio número vira o botão (moldura dourada com brilho; o mouse mostra "−40"); o card não muda de altura
- [x] O clique tira 40 e salva (`usar_void40`); por 10 s a moldura fica roxa e o mouse mostra "Desfazer" (devolve os 40)
- [x] Na Guilda (card de outra conta) só fica dourado, sem clique
- [x] Sobreposição: linha "Unificado / Apocalipse" no Status com o mesmo botão
- [x] Testes: `tests/test_void40.py` e `tests/test_sobreposicao.py`

### 31. Guilda: comparar o card de um membro com o seu
Ideia de 14/12.
- [ ] Na aba Guilda, ao ver o card de um membro, poder comparar com o **seu próprio personagem**
- [ ] Só o mesmo personagem (ex.: o Uno da pessoa × o seu Uno); se você não tem esse personagem, a comparação não aparece
- [ ] Qualquer membro pode comparar com qualquer outro da guilda, desde que **os dois** tenham alguma informação nesse personagem (status, equipamentos, progresso...); se um dos dois estiver vazio, a comparação não aparece

### 32. Aba "Runas"
Ideia de 14/12.
- [ ] Nova aba "Runas" na barra do topo, para as runas de **Status** e de **Habilidades**
- [ ] Tutorial de como selecionar as runas
- [ ] Marcar quais runas cada personagem tem equipadas

### 33. Aba "Build"
Ideia de 14/12.
- [ ] Nova aba "Build" na barra do topo
- [ ] Quais habilidades usar em algumas ocasiões
- [ ] As passivas usáveis
- [ ] Como seguir a árvore de talentos de cada personagem

### 34. Separação por guilda
Ideia de 14/12.
- [ ] Ranking separado por guilda (cada guilda com o seu)
- [ ] Espaço no perfil para colocar a guilda a que a pessoa pertence
- [ ] Uma guilda não pode ver outra guilda (aba Guilda, Ranking e dados no Supabase/RLS)

### 35. Aba "Sugestão" (anônima)
Ideia de 14/12.
- [ ] Nova aba "Sugestão" na barra do topo
- [ ] Cada player pode mandar uma **sugestão de melhoria** ou um **reporte de bug**
- [ ] **Anônimo**: a mensagem não guarda quem mandou (sem user_id, sem nick)
- [ ] Ideias para fazer (ver a conversa de 14/12):
  - tabela `sugestoes` sem coluna de autor; o envio passa por uma função no Supabase que só insere
  - limite de envios por dia com um hash do usuário que não dá para voltar ao nick (contra spam)
  - código de acompanhamento (ex.: `#A7F3`) para a pessoa ver o status sem se identificar
  - no bug, anexar sozinho só dados técnicos: versão do app, resolução, escala do Windows
  - print opcional, com aviso de que o nick pode aparecer
  - aviso no Discord quando chegar uma nova (pelo bot que já existe)

### 13. Histórico de evolução ✅
- [x] **Banco** (`sql/historico_semanal.sql`): o reset de quarta 03h tira uma "foto" de cada personagem ANTES de zerar (Ataque Total, as 12 peças do Void e os 7 desafios da semana) em `user_historico_semanal`. Só o dono lê (RLS); só a função do reset grava. Se a foto falhar, o reset continua
- [x] **1ª foto conferida (25/11):** o reset de quarta 03h gravou a semana 2026-11-25 com `nivel_chaser` e `colecao_cartas` (a função atualizada pelo `sql/colecao_cartas.sql` está valendo); a Evolução abriu sozinha no 1º login
- [x] `sql/historico_semanal.sql` aplicado (23/11): tabela com RLS (só o dono lê; usuário e anon não gravam nem chamam `registrar_semana`/`zerar_semanais`), coluna `resumo_visto` criada. A 1ª foto sai no reset de quarta, 25/11, 3h
- [x] **Página "Evolução semanal"**: Ataque Total médio da conta por semana (linha), por personagem (ranking com mini-linha e variação), peças do Void separadas em equipamentos (Elmo, Cota, Calça, Luva, Bota, Capa, Arma) e acessórios (Diadema, Máscara, Asas, Facas, Escudo), desafios semanais feitos (total, por semana e por desafio). Números e gráficos, no visual do app
- [x] Acesso pelo 9º cartão da grade ("EVOLUÇÃO SEMANAL", mostra a variação do ataque médio); abre **sozinha no 1º login após o reset** destacando a semana que acabou (uma vez por conta: `user_profiles.resumo_visto`)
- [x] Exportar: "Copiar imagem" (Ctrl+V no Discord) e "Salvar PNG": a página inteira é uma imagem, o que se vê é o que se compartilha
- [x] Testes: `tests/test_historico.py` (cálculos, reset de quarta em UTC×Brasília, abre 1 vez) e `tests/integracao/teste_evolucao.py` (cartão, abrir sozinha, copiar, salvar, sem a tabela)
- [x] **Destaque da semana (1.7.0):** abaixo dos 5 números, dois painéis com o retrato do personagem que **mais** evoluiu (verde) e do que **menos** evoluiu (vermelho) no Ataque Total, com a variação e o %. Só conta quem tem a semana anterior; com menos de 2 assim, não aparece. Empate: o mais forte fica com "mais", o mais fraco com "menos" (`historico.destaques_da_semana`)
- [x] No caminho: as legendas "characters complete" (Despertar/Libertação) viraram "personagens concluídos"

### Pendência vista no caminho
- [x] A barra de EXP saía do painel em 900 px: a ALTURA dela passava pela conversão de coordenada (somava o deslocamento vertical da tela). Agora é escalada como tamanho; `teste_perfil.py` confere 820 e 900 px
- [x] Level Chaser vai de 0 a **999** (o máximo do jogo): a janela recusa acima disso e o app trata valores maiores como 999
- [x] A barra mostra o **% até o próximo distintivo** (1-99, 100-199...): nível 5 = 5% (faltam 95 para o 100), 385 = 85%. A partir do 900 (o último distintivo) aparece "Distintivo máximo alcançado" e a barra sobe de 0% (900) a 100% (999, "100% · MÁX"). O % fica **dentro** da barra, em branco com contorno escuro; embaixo, "Próximo distintivo: Lv. 400 · faltam 15"

### 14. Funcionar offline ✅
- [x] **Cópia local** (`src/cache_local.py`): cada carga e cada salvamento gravam a conta em `%LOCALAPPDATA%\Caminho da Maestria\offline\<user_id>.json` (o que está na tela + o que está no banco + perfil + "pendente"). Antes de enviar, o app já guarda no PC: se a internet cair ou o app fechar no meio, nada se perde
- [x] **Entrar sem internet**: só a conta com "Memorizar conta" marcado. Fica um hash PBKDF2 da senha (nunca a senha) e o token da sessão, em `contas.bin` protegido pelo Windows (DPAPI). Desmarcar apaga a conta do arquivo
- [x] **Usar offline**: salvar vira pendência no PC (sair não pergunta "alterações não salvas"); a Evolução mostra só a semana atual
- [x] **Sincronizar quando a conexão voltar**: a cada 20 s tenta reabrir a sessão com o token guardado; se ele expirou, pede a senha uma vez. Vai só o que mudou offline, personagem por personagem (os não mexidos ficam como estão no banco). Uma pendência de uma sessão anterior é enviada antes da carga normal
- [x] Testes: `tests/test_cache_local.py`, `tests/test_login_offline.py` e `tests/integracao/teste_offline.py` (abrir offline, editar, reconectar, pendência antiga, queda no meio do uso)
- Limite: nick e foto do perfil só mudam com internet

---

## 🔧 Pendências que apareceram no caminho

### Filtros dos cards (Ataque Total, Caminho Abissal, Torre) ✅
- [x] **Bug:** depois de editar um personagem, marcar uma dungeon ou zerar as dungeons, os cards eram redesenhados mas a lista NÃO era refeita: mudar o Ataque Total não trocava a ordem, e com o filtro "não fez Caminho Abissal/Torre" ligado o card marcado continuava aparecendo até mexer em algum filtro. Agora `_reordenar_cards()` refaz filtro + ordem na hora (mantendo a rolagem)
- [x] **Bug:** o card mostra o Ataque Total com ponto de milhar ("618.002"), mas o campo de edição lia "618.002" como 618. Agora aceita o ponto de milhar
- [x] A lógica foi para `src/filtros.py` (funções puras) com 20 testes em `tests/test_filtros.py`, incluindo a Torre das Ilusões, que tem o mesmo nome nas duas abas (Geral = andar do mês; Semanais = fez esta semana; o filtro usa a da semana)
- [x] `tests/integracao/teste_filtro_ao_vivo.py` reproduz os dois casos na tela (falha no código antigo, passa no novo)
- [x] **Bug:** clicar no filtro (Caminho Abissal, Torre...) fazia a tela saltar para cima e deixava a arte de fundo deslocada. Causas: a rolagem era guardada como FRAÇÃO da página (que encolhe quando o filtro esconde cards), a página podia ficar menor que a janela, e o cenário "fixo" não era reposicionado. Agora a rolagem é guardada em pixels, a tela fica parada (só sobe o necessário quando sobraria espaço vazio, nunca acima da barra de filtros) e o fundo acompanha. `tests/integracao/teste_filtro_rolagem.py` reproduz (no código antigo: 840 → 200 px e 1560 → 360 px, com o fundo fora do lugar)

### Rolagem da página ✅
- [x] Antes, cada clique da roda andava **40 px secos** (147 a 230 cliques até o último card). Agora (`src/rolagem.py`): o passo é ~1/5 da altura da tela (igual em qualquer resolução), a tela **desliza** até o destino (~250 ms, animação por tempo, não por quadro) e cliques rápidos **aceleram** até 3×. Até o fim: 26–60 cliques devagar, 11–23 girando rápido. A janela da Evolução usa a mesma rolagem
- [x] Testes: `tests/test_rolagem.py` (desaceleração, aceleração, limites) e `tests/integracao/teste_rolagem_suave.py` (4 resoluções, fundo parado em todos os quadros)

### Pix (`monta_payload`) ✅
- [x] O payload gerado pelo código não era um Pix válido: tinha um campo `01` = `26` inexistente e faltava o `0014` (GUI) dentro do campo 26. Agora segue o manual do BR Code e reproduz **caractere por caractere** o exemplo oficial do Banco Central (teste em `tests/test_helpers.py`); a chave vai normalizada e o `gerar_qr.py` confere estrutura e CRC antes de gravar
- [x] `pix_pagamento.campos_do_payload()` lê e valida um payload (recusa CRC errado e campo cortado)
- [x] Chave Pix trocada (24/11): `gerar_qr.py --forcar` gerou o copia e cola e o QR. Agora ele grava os TRÊS arquivos (`pix_payload.txt`, `qr_pix.png` e o `assets/qrcode-pix.png` que o painel mostra) a partir do mesmo payload, com a chave normalizada, a margem branca de 4 módulos e no tamanho exato do painel (245 px, sem esticar). Conferido: as duas imagens decodificam igual ao copia e cola

### Painel de doação ✅
- [x] Uma coluna só (480 px), tudo na mesma margem: valores em 3 colunas iguais, QR centralizado numa moldura branca com "Para: <nome>", copia e cola legível e botão "Copiar código Pix" com o aviso logo abaixo
- [x] Cabe inteiro numa janela de 900 px; em janelas menores o conteúdo rola (a barra some quando tudo cabe). Esc fecha
- [x] Bugs: o aviso de erro quebrava (faltava a cor `erro`); o rodapé citava "Cartão" (não existe); textos sem acento; o "Fechar" duplicava o X
- [x] Copiar usa o `clip.exe` sem abrir janela (o conteúdo fica na área de transferência mesmo depois que o app fecha)

### Limpeza de código ✅
- [x] Imports sem uso removidos (`login.py`, `tema_visual.py`, `janela_doacao.py`, `publicar_release.py`, `previa_cenario.py`); os reexportados pelo `app_grandchase.py` agora estão declarados em `__all__`
- [x] Variáveis nunca usadas, um f-string sem variável e o `_crc16` duplicado do `gerar_qr.py` removidos: o pyflakes fica limpo (só os `import _raiz`, que são de propósito)

## Ordem sugerida
1 → 2 → 3 → 4 → 5 → 7 → 6 → 8 → 9 → 10 → 11 → 12 → 13 → 14
