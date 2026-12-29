# SofaDeck

**Use o computador só com o controle, direto do sofá.**

O SofaDeck reúne jogos, emuladores, vídeos e música em uma tela grande e simples, feita para a TV. É para quem:

- tem o computador ligado à televisão;
- transmite o computador para a televisão;
- só quer jogar, assistir ou ouvir música, sem mouse nem teclado.

![Seção Apps do SofaDeck](imagens/apps.png)

## O que ele faz

- **Encontra seus jogos, emuladores, lojas e programas** e separa tudo em listas.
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

## Requisitos

- Linux com **KDE Plasma 6 no Wayland**. O SofaDeck é desenvolvido e testado no CachyOS.
- Um controle conectado por cabo ou Bluetooth.

> **Windows:** a versão para Windows está em desenvolvimento no momento.

Alguns aplicativos precisam de um programa instalado:

| Para usar | É necessário ter |
|---|---|
| YouTube | Google Chrome ou Chromium |
| Netflix e Crunchyroll | Google Chrome |
| Spotify | Programa do Spotify, com a conta aberta |
| Vídeos do computador | VLC |

## Instalação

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

Abra o **SofaDeck** pelo menu de aplicativos. Em **Configurações**, você pode fazer com que ele abra junto com o computador ou ao conectar o controle.

Os nomes dos botões abaixo são os de um controle da Nintendo. Na tela, o SofaDeck mostra os do seu controle.

| Botão | No menu |
|---|---|
| L / R | Trocar de seção |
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
