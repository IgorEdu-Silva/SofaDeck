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
- **YouTube, Netflix e Crunchyroll** com catálogo, busca e player próprios, tudo pelo controle.
- **VLC**: filmes, séries, vídeos, imagens e áudios das suas pastas e pendrives.
- **Spotify**: suas playlists, com pausar, avançar e voltar.
- **Modo mouse e teclado**: o controle vira mouse nos programas que não funcionam com controle.
- **Botões do seu controle na tela**: as letras e os símbolos mudam conforme o controle que você está usando.

| Emuladores | Vídeos do computador |
|---|---|
| ![Lista de emuladores](imagens/emuladores.png) | ![Seção Vídeos do VLC no SofaDeck](imagens/videos.png) |

| Assistindo pelo VLC | Configurações |
|---|---|
| ![Vídeo com os botões do player](imagens/vlc.png) | ![Tela de configurações](imagens/configuracoes.png) |

## Seus jogos em um só lugar

Em **Configurações**, ligue a opção de mostrar os jogos dos emuladores na lista **Jogos**. Ela fica dividida em partes, que você troca com **LT / RT** (**L2 / R2** no PlayStation):

- **Emuladores**: jogos do DuckStation (PlayStation 1), PCSX2 (PlayStation 2), RPCS3 (PlayStation 3), ShadPS4 (PlayStation 4).
- **Lojas**: jogos das lojas instaladas no computador.
- **Outros**: os demais jogos do computador.

### Ordem dos jogos dos emuladores

Abra as opções de um jogo de emulador (**Y** no Xbox, **△** no PlayStation) e escolha **Ordenar jogos dos emuladores**:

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

## Vídeos e streaming

### Entrar na sua conta

Netflix e Crunchyroll pedem login antes de mostrar o catálogo. O YouTube também funciona sem conta.

1. Abra o aplicativo e escolha **Fazer login**. A página oficial aparece com o cursor já no campo de e-mail.
2. Siga os três passos mostrados na parte de baixo da tela: colocar o e-mail, colocar a senha e aguardar carregar por completo.
3. O SofaDeck percebe que você entrou e volta sozinho para o catálogo.

O login é feito na página oficial de cada serviço e fica guardado em um perfil separado do seu navegador, só neste computador. É preciso ter uma assinatura da Netflix ou da Crunchyroll para assistir.

### Assistindo

O player tem botões para pausar, avançar e voltar 10 segundos. Legendas, qualidade e lista de episódios aparecem quando o serviço ou o vídeo oferece. Os botões somem depois de 5 segundos e voltam quando você mexe no controle. Para sair do vídeo, o SofaDeck pede confirmação.

### Vídeos do computador

O VLC é dividido em **Início**, **Filmes**, **Séries**, **Vídeos**, **Imagens** e **Áudios**. O SofaDeck separa os arquivos assim:

- **Filmes**: pastas com um vídeo grande. O nome da pasta vira o nome do filme.
- **Séries**: pastas com vários vídeos em sequência.

Para mostrar a capa de filmes e séries, o nome da pasta é pesquisado no catálogo [Cinemeta](https://v3-cinemeta.strem.io), pela internet. Sem internet ou sem resultado, aparece uma imagem do próprio vídeo.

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

Na primeira vez, uma introdução mostra como usar o controle.

Na tela, o SofaDeck mostra sempre os botões do controle que você está usando. Se houver mais de um conectado, vale o último em que você mexeu.

| Xbox | PlayStation | No menu |
|---|---|---|
| LB / RB | L1 / R1 | Trocar de seção |
| LT / RT | L2 / R2 | Trocar de parte na lista Jogos |
| A | ✕ | Abrir |
| B | ○ | Voltar |
| Y | △ | Opções |
| X | □ | Buscar |
| Botão Xbox | Botão PS | Mostrar ou esconder o SofaDeck |

Dentro de um programa, o controle funciona de dois jeitos:

- **Modo controle**: os botões vão direto para o jogo.
- **Modo mouse e teclado**: o analógico esquerdo move o mouse, **A** (ou **✕**) clica e **Y** (ou **△**) abre o teclado na tela.

Estes atalhos já vêm prontos:

| Atalho | O que faz |
|---|---|
| **Select + Start** | Alterna entre os dois modos |
| Segurar **Select + RB** (ou **R1**) por 1 segundo | Fecha o programa aberto |

Nos controles mais novos, Select e Start têm outros nomes: View e Menu no Xbox, Create e Options no PlayStation.

A seção **Botões** explica todos os comandos e permite trocar os atalhos.

![Explicação dos botões](imagens/guia.png)

## Encontrou um erro?

Abra **Configurações → Reportar bugs**. O SofaDeck guarda os erros no computador e só envia quando você confirma. Nome de usuário, e-mails e nomes de arquivos pessoais são retirados antes.

## Licença

[MIT](LICENSE)

## Contribuições

O SofaDeck só existe graças a outros projetos, como os emuladores e os sites de onde vêm as capas. Não temos nenhum direito sobre eles. Conheça e apoie cada um em [Contribuições e créditos](CONTRIBUICOES.md).
