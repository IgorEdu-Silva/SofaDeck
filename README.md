# SofaDeck

**Use o computador só com o controle, direto do sofá.**

O SofaDeck reúne jogos, emuladores, vídeos e música em uma tela grande e simples, feita para a TV. É para quem:

- tem o computador ligado à televisão;
- transmite o computador para a televisão;
- só quer jogar, assistir ou ouvir música, sem mouse nem teclado.

> **O SofaDeck não disponibiliza nenhum jogo ou programa.** Ele apenas lista e agrupa de forma facilitada o que você já possue.

![Seção Apps do SofaDeck](imagens/apps.png)

## O que ele faz

- **Encontra seus jogos, emuladores, lojas e programas** e separa tudo em listas.
- **Jogos dos emuladores e recompiladores** na mesma tela, com capa, abrindo direto no jogo.
- **YouTube, Netflix e Crunchyroll** com catálogo para navegar pelo controle.
- **Spotify**: suas playlists, com pausar, avançar e voltar.
- **VLC**: vídeos das suas pastas e pendrives, tocados em sequência.
- **Modo mouse e teclado**: o controle vira mouse nos programas que não funcionam com controle.

| Emuladores | Vídeos do computador |
|---|---|
| ![Lista de emuladores](imagens/emuladores.png) | ![Pasta de vídeos aberta no SofaDeck](imagens/videos.png) |

| Assistindo pelo VLC | Configurações |
|---|---|
| ![Vídeo com a barra de comandos](imagens/vlc.png) | ![Tela de configurações](imagens/configuracoes.png) |

## Seus jogos em um só lugar

Em **Configurações**, ligue a opção de mostrar os jogos dos emuladores na lista **Jogos**. Ela fica dividida em partes, que você troca com **ZL / ZR**:

- **Emuladores**: jogos do DuckStation (PlayStation 1), PCSX2 (PlayStation 2), RPCS3 (PlayStation 3), ShadPS4 (PlayStation 4).
- **Lojas**: jogos das lojas instaladas no computador.
- **Outros**: os demais jogos do computador.

### Ordem dos jogos dos emuladores

Aperte **X** em um jogo de emulador e escolha **Ordenar jogos dos emuladores**:

| Opção | Como fica |
|---|---|
| **Agrupar por console** (padrão) | Um console por vez. Para cima e para baixo trocam de console |
| **Por nome, A–Z** | Todos os jogos juntos, em ordem alfabética |
| **Por console, A–Z** | Todos na mesma lista: PlayStation 1, 2, 3 e 4, cada um em ordem alfabética |

![Jogos dos emuladores agrupados por console](imagens/agrupamento.png)

### Capas dos jogos

Se faltar a capa de algum jogo de emulador, o SofaDeck mostra uma prévia e pergunta se você quer baixar. Os jogos de PlayStation ganham capa 3D.

Você pode mudar a resposta em **Configurações → Baixar capas 3D dos jogos**.

As imagens vêm de [psx-covers](https://github.com/xlenore/psx-covers), [ps2-covers](https://github.com/xlenore/ps2-covers) e [GameTDB](https://www.gametdb.com).

### Direto para o jogo

Alguns jogos abrem uma tela de configurações antes de começar. Ligue **Configurações → Pular configurações e ir direto para o jogo** para não passar por ela, quando o jogo permitir.

## Animação de abertura

![Um controle caindo no sofá e formando o símbolo do SofaDeck](imagens/abertura.gif)

Quando o SofaDeck inicia, um controle cai no sofá, seguido do que você tem instalado no computador. São no máximo cinco ícones, contando o controle. Qualquer botão pula a animação.

Escolha como ela funciona em **Configurações → Animação de abertura**:

| Opção | O que cai no sofá |
|---|---|
| **Um de cada** (padrão) | Um jogo, um emulador, uma loja e um aplicativo |
| **Sortear** | Uma combinação diferente a cada vez: só jogos, só emuladores ou tudo misturado |
| **Desligada** | O SofaDeck abre direto no menu |

## Requisitos

- Um controle conectado por cabo ou Bluetooth.
- Um destes sistemas:
  - **Linux** com KDE Plasma 6 no Wayland. O SofaDeck é desenvolvido e testado no CachyOS.
  - **Windows 10** (versão 1809 ou mais recente) ou **Windows 11**, de 64 bits.


Alguns aplicativos precisam de um programa instalado:

| Para usar | No Linux | No Windows |
|---|---|---|
| YouTube | Google Chrome ou Chromium | Microsoft Edge (já vem no Windows) ou Google Chrome |
| Netflix e Crunchyroll | Google Chrome | Microsoft Edge (já vem no Windows) ou Google Chrome |
| Spotify | Programa do Spotify, com a conta aberta | Programa do Spotify, com a conta aberta |
| Vídeos do computador | VLC | VLC |

## Instalação

### Windows

1. Baixe o **SofaDeck-Instalador.exe** na [página de versões](https://github.com/IgorEdu-Silva/SofaDeck/releases/latest).
2. Abra o arquivo e siga os passos. Não é preciso ser administrador.
3. Se o Windows mostrar "O Windows protegeu o computador", clique em **Mais informações → Executar assim mesmo**. O aviso aparece porque o instalador não tem assinatura digital paga.

O SofaDeck encontra os jogos das lojas instaladas e os programas do Menu Iniciar. Para um emulador sem instalador aparecer, crie um atalho dele na Área de Trabalho.

Se o botão Xbox do controle abrir a Game Bar, desligue essa opção em **Configurações do Windows → Jogos → Game Bar**.

### Linux

No CachyOS ou no Arch Linux, instale as dependências (o `steam-devices` fica no repositório `multilib` e permite que o SofaDeck use o controle como mouse):

```
sudo pacman -S --needed git pyside6 qt6-multimedia qt6-svg python-evdev layer-shell-qt libkscreen wl-clipboard ffmpegthumbnailer steam-devices
```

Depois, baixe e instale o SofaDeck:

```
git clone https://github.com/IgorEdu-Silva/SofaDeck.git
cd SofaDeck
./instalar.sh
```

Mantenha a pasta `SofaDeck` onde ela está, porque o programa roda a partir dela. Se acabou de instalar o `steam-devices`, reinicie o computador.

## Como usar

Abra o **SofaDeck** pelo menu de aplicativos ou pelo Menu Iniciar. Em **Configurações**, você pode fazer com que ele abra junto com o computador ou ao conectar o controle.

Os nomes dos botões mudam de um controle para outro. Na tabela abaixo, A é o botão da direita, B o de baixo, X o de cima e Y o da esquerda. Na tela, o SofaDeck mostra os do seu controle.

| Botão | No menu |
|---|---|
| L / R | Trocar de seção |
| ZL / ZR | Trocar de parte na lista Jogos|
| A | Abrir |
| B | Voltar |
| X | Opções |
| Y | Buscar |
| Home | Mostrar ou esconder o SofaDeck |

Dentro de um programa, **− e +** juntos alternam entre dois modos:

- **Modo controle**: os botões vão direto para o jogo.
- **Modo mouse e teclado**: o analógico move o mouse, A clica e X abre o teclado na tela.

A seção **Botões** explica todos os comandos e permite trocar os atalhos.

![Explicação dos botões](imagens/guia.png)

## Encontrou um erro?

Abra **Configurações → Reportar bugs**. O SofaDeck guarda os erros no computador e só envia quando você confirma. Nome de usuário, e-mails e nomes de arquivos pessoais são retirados antes.

## Licença

[MIT](LICENSE)

## Contribuições

O SofaDeck só existe graças a outros projetos, como os emuladores e os sites de onde vêm as capas. Não temos nenhum direito sobre eles. Conheça e apoie cada um em [Contribuições e créditos](CONTRIBUICOES.md).
