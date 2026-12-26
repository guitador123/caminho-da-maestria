# Caminho da Maestria

Aplicativo gratuito para Windows que organiza a sua conta do **Grand Chase**:
os 25 personagens, equipamentos do Void, Despertar e Libertação, dungeons
semanais e a evolução da sua guilda, tudo em um só lugar.

### [⬇️ Baixar o instalador](https://github.com/guitador123/caminho-da-maestria/releases/latest/download/Caminho-da-Maestria-Instalador.zip)

![Passeio pelas guias Maestria, Guilda, Ranking e Evolução](docs/imagens/tour.gif)

> As imagens usam uma conta e uma guilda de exemplo, com nomes e números inventados.

**Nesta página:** [Como instalar](#como-instalar) ·
[Primeiros passos](#primeiros-passos) ·
[Funcionalidades](#funcionalidades) ·
[Problemas comuns](#problemas-comuns) ·
[Privacidade](#privacidade)

---

## Como instalar

Você precisa de Windows e internet. Não precisa instalar Python nem ter senha
de administrador.

1. **[Baixe o instalador](https://github.com/guitador123/caminho-da-maestria/releases/latest/download/Caminho-da-Maestria-Instalador.zip)** (cerca de 75 MB).
2. Clique com o botão direito no arquivo baixado e escolha **Extrair Tudo**.
   Extraia a pasta inteira: ele não funciona de dentro do `.zip`.
3. Abra a pasta extraída e dê dois cliques em **`Instalar.cmd`**.
4. Digite **S** e aperte **Enter**.

O app abre sozinho no final e cria atalhos na Área de Trabalho e no Menu
Iniciar.

**Atualizar:** o app procura versão nova sempre que abre e se atualiza sozinho.
Para procurar na hora, clique no botão **Versão**, no topo da tela.

**Desinstalar:** Menu Iniciar > Caminho da Maestria > Desinstalar.

---

## Primeiros passos

<img src="docs/imagens/login.png" alt="Tela de entrada, com as opções Entrar, Criar conta e Recuperar" width="640">

1. Em **Criar conta**, escolha um nome de usuário, seu e-mail e uma senha.
2. Clique no seu perfil, no topo, para abrir **Minha conta**: escolha a foto e
   o nick.
3. Tem o código de convite da sua guilda? Digite em **Minha conta > Guilda**.
   Sem guilda, o resto do app funciona igual.
4. Clique no card de um personagem e preencha os dados dele.

Para não digitar a senha toda vez, marque **Entrar direto neste computador**.
Use só em um PC que é seu.

---

## Funcionalidades

| Quero... | Onde fica |
|---|---|
| Ver a conta inteira | [Maestria](#maestria-a-sua-conta-inteira) |
| Preencher um personagem | [Editar personagem](#editar-um-personagem) |
| Marcar as dungeons da semana | [Missão Rápida](#missão-rápida-e-filtros) |
| Saber o que falta no Despertar | [Árvore](#despertar-e-libertação) |
| Usar durante o jogo | [Sobreposição](#sobreposição-no-jogo) |
| Me comparar com a guilda | [Guilda e Ranking](#guilda-comparação-e-ranking) |
| Ver o quanto evoluí | [Evolução](#evolução-semanal) |
| Anotar a coleção de visuais | [Visual Chase](#visual-chase) |

### Maestria: a sua conta inteira

![Tela principal com o perfil, os totais da conta e os botões](docs/imagens/maestria.png)

- Nível do Chaser, coleção de cartas e Ataque Total médio da conta.
- Quantos personagens já fizeram cada dungeon e completaram o Despertar e a
  Libertação.
- Um card para cada um dos 25 personagens, com status, pet, títulos, Void,
  acessórios e dungeons da semana.
- **Exportar Excel** salva tudo em uma planilha.

### Editar um personagem

![Edição de um personagem, das pedras, das cartas e das propriedades do Void](docs/imagens/editar.gif)

- Clique no **card** para editar status, títulos, pet, progresso e
  equipamentos.
- Clique em uma **peça do Void** para abrir só ela: pedra (+0 a +18), as 4
  cartas e as 5 propriedades. As setas passam para a próxima peça.
- A raridade de cada propriedade sai do valor que você digita, e o app marca
  quais são as recomendadas.
- Quando o Void Unificado ou o Apocalipse chega a 40, o número vira um botão que
  desconta 40, com alguns segundos para desfazer.

### Missão Rápida e filtros

A Missão Rápida marca as 7 dungeons semanais sem abrir a edição do personagem.
São dois modos, e você troca na opção **Modo**, logo abaixo do botão **Missão
Rápida: Alternar**.

**Modo "clicar no card"**

![Marcando as dungeons com um clique direto no card do personagem](docs/imagens/missao-card.gif)

- Clique no nome da dungeon, direto no card: vermelho é o que falta, verde é o que
  já foi feito. Clique de novo para desmarcar.
- Cada clique é salvo na hora.
- Enquanto este modo está ligado, clicar no card não abre a edição. Para editar o
  personagem, desligue a Missão Rápida.

**Modo "painel (janela)"**

![Marcando dungeons no painel da Missão Rápida e filtrando quem ainda falta](docs/imagens/missao.gif)

- Busque o personagem, marque as dungeons com o mouse ou pelas teclas **1 a 7** e
  clique em **Salvar**.

**Nos dois modos**

- Ao marcar o Void, escolha o andar (1F, 2F ou 3F) e o app soma no contador.
- As marcações zeram sozinhas toda **quarta-feira às 3h** (horário de Brasília).

**Filtros:** mostram quem ainda não fez uma dungeon, quem não completou o
Despertar, a Libertação ou a Torre 30/30, quem tem núcleo com status errado ou
abaixo de Épico+, e ordenam os personagens pelo Void.

### Despertar e Libertação

![Árvore do Despertar com a nota, o próximo passo e a edição de um núcleo](docs/imagens/arvore.gif)

- Os 22 núcleos em uma árvore, com a **nota** do personagem e o **próximo passo**.
- Clique em um núcleo para anotar status, valor e raridade. O app avisa se o
  status é o ideal para aquela posição.

### Sobreposição no jogo

<img src="docs/imagens/sobreposicao.gif" alt="Painel da sobreposição marcando dungeons e trocando de personagem" align="right" width="260">

Um painel pequeno que fica por cima do Grand Chase:

- marque as dungeons sem sair do jogo;
- reconhece com qual personagem você está jogando;
- lê da tela os status, a árvore, o Level Chaser e a coleção, e pergunta antes
  de salvar;
- arraste para onde quiser, fixe a posição ou recolha.

Funciona com o jogo em **janela** ou **janela sem borda**. Para ligar, abra
**Minha conta > Sobreposição no jogo**.

Por padrão, o painel não aparece em prints, gravações e lives. Para mostrar,
ligue **Minha conta > Mostrar o painel em prints, gravações e lives** e
transmita a **tela inteira**, não só a janela do jogo.

A leitura do Visual Chase pela tela ainda está em teste: confira os números
antes de salvar.

<br clear="right">

### Guilda, comparação e ranking

![Abrindo a conta de um membro, comparando personagens e vendo os rankings](docs/imagens/guilda.gif)

- **Guilda:** os membros em ordem de Level Chaser. Clique em um perfil para ver
  a conta, sem poder alterar nada.
- **Comparar com o meu:** o seu personagem e o da outra pessoa lado a lado, com
  a diferença em cada item.
- **Ranking:** pódios de personagens mais fortes, Level Chaser, coleção,
  dungeons e Ataque médio, além do campeão de cada personagem.
- **Cada guilda criada no app tem o seu próprio ranking**, só com os membros dela.
- **Ranking no Discord:** exclusivo da guilda **Akkatsuki**.

### Evolução semanal

Toda semana o app guarda uma foto do seu progresso. A guia **Evolução** mostra
os gráficos, a variação e quem mais evoluiu. Dá para copiar ou salvar a imagem e
mandar para os amigos.

### Visual Chase

![Janela do Visual Chase com o nível da coleção e os 12 status](docs/imagens/visual-chase.png)

Anote o nível da coleção e os 12 status. O que já está no máximo fica amarelo, e
a insígnia muda com o nível.

### E também

- **Discord (exclusivo da guilda Akkatsuki):** vincule a conta em **Minha conta** e
  use `/status` no servidor da Akkatsuki para atualizar um personagem com um print.
- **Sem internet:** com **Memorizar conta** marcado, o app abre com a cópia deste
  computador e envia as mudanças quando a conexão volta. Guilda e Ranking
  precisam de internet.
- **Sugestão:** mande ideias e avise sobre erros pelo próprio app, com até 3
  prints. Você acompanha a resposta na mesma tela.

<img src="docs/imagens/sugestao.png" alt="Guia Sugestão, com o formulário e as respostas" width="640">

---

## Problemas comuns

**O app não abre e mostra "Unhandled exception in script", ou não se atualiza.**
As versões 2.8.0 a 2.11.1 têm um erro na atualização automática. Feche o app e
[instale a versão atual](#como-instalar) por cima, só uma vez. Seus dados e
preferências continuam salvos.

**O antivírus acusou o arquivo.**
Não clique em "Permitir". Confira se você baixou por esta página e avise a
guilda, com um print do alerta.

**"Erro ao copiar os arquivos" na instalação.**
Feche todas as janelas do app e rode o `Instalar.cmd` de novo.

**A sobreposição não aparece.**
Deixe o jogo em janela ou janela sem borda. Em tela cheia ela não funciona.

**A sobreposição aparece no jogo, mas não no print ou na live.**
Ligue **Minha conta > Mostrar o painel em prints, gravações e lives**.

**Esqueci a senha.**
Na tela de entrada, use **Esqueci minha senha** para receber um link por e-mail.

---

## Privacidade

- Os membros da sua guilda podem **ver** o seu perfil e os seus personagens, mas
  não o seu e-mail, e não podem alterar nada.
- **O ranking no Discord é exclusivo da guilda Akkatsuki.** Só os nicks e os
  resultados dos membros dela aparecem no canal. As outras guildas têm
  o próprio ranking dentro do app, e nada delas é publicado lá.
- A tela de quem responde às sugestões não mostra quem enviou. O sistema guarda a
  ligação com a sua conta para você ver a resposta.
- A sobreposição lê a tela do jogo no seu PC. Só quando ela não consegue ler a
  lista do Despertar, pode enviar o recorte dessa lista (sem o seu nick) para o
  Google Gemini.
- O app não pede a senha do Grand Chase. Use uma senha diferente da do jogo.

---

## Apoiar

O app é gratuito. Se quiser ajudar, use o botão **Apoiar** na tela principal.

Somente o criador do app altera o programa e publica versões. Tem uma ideia ou
achou um erro? Mande pela guia **Sugestão**.

Projeto de fã, sem vínculo com a KOG. Grand Chase e suas imagens pertencem aos
seus donos; artes dos personagens via Grand Chase Wiki.
