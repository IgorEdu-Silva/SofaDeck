from .base import Console
from .keys import combination
from .options import Place
from .stores import CompactIniSettings

PORT = Place("", "ports.qt", "1", "0")
SPEEDS = {"-1": "Sem limite", **{str(speed): f"{speed}x" for speed in range(2, 11)}}


class Mgba(Console):
    key = "mgba"
    title = "mGBA"
    words = ("0", "1")
    systems = {"Game Boy Advance": {".gba", ".agb"}, "Game Boy": {".gb", ".gbc", ".sgb"}, "": {".zip", ".7z"}}
    slots = tuple(range(1, 10))
    tools = (
        ("Durante o jogo", (("Trapaças", "Ferramentas → Trapaças"), ("Substituições por jogo", "Ferramentas → Game overrides"), ("Gravar vídeo ou GIF", "Áudio/Vídeo → Record"),
                            ("Scripts", "Ferramentas → Scripting"), ("Sensores e câmera", "Ferramentas → Game Pak sensors"))),
        ("Ligar aparelhos", (("Vários jogadores (Link Cable)", "Arquivo → New multiplayer window"), ("e-Reader e Game Boy Printer", "Menus Arquivo e Emulação"),
                             ("Conectar ao Dolphin", "Arquivo → Connect to Dolphin"))),
        ("Arquivos", (("Importar ou converter saves", "Menu Arquivo"), ("Informações do jogo", "Arquivo → ROM info"), ("Visualizadores de memória e gráficos", "Ferramentas → Game state views"))),
    )

    def files(self):
        return {"": (CompactIniSettings, self.folder / "config.ini")}

    def options(self):
        return [
            ("Geral", [
                PORT.switch("Pular a abertura da BIOS", "skipBios"), PORT.switch("Usar o arquivo da BIOS se houver", "useBios", True),
                PORT.switch("Carregar o último estado ao abrir", "autoload", True), PORT.switch("Salvar o estado ao fechar", "autosave"),
                PORT.switch("Pausar com a janela atrás", "pauseOnFocusLost"), PORT.switch("Pausar ao minimizar", "pauseOnMinimize"),
                PORT.switch("Não deixar a tela apagar", "suspendScreensaver", True), PORT.switch("Mostrar o jogo no Discord", "useDiscordPresence"),
                PORT.switch("Procurar atualizações", "updateAutoCheck"), PORT.switch("Carregar o jogo inteiro na memória", "preload", True),
            ]),
            ("Gráficos", [
                PORT.switch("Manter a proporção da tela", "lockAspectRatio", True), PORT.switch("Ampliar só em números inteiros", "lockIntegerScaling"),
                PORT.switch("Suavizar a imagem", "resampleVideo"), PORT.switch("Misturar quadros seguidos", "interframeBlending", detail="Imita a tela lenta do aparelho"),
                PORT.switch("Desenhar com a placa de vídeo", "hwaccelVideo"), PORT.number("Resolução interna", "videoScale", 1, 1, 13, unit="x"),
                PORT.number("Pular quadros", "frameskip", 0, 0, 10), PORT.switch("Sincronizar com o vídeo", "videoSync"),
                PORT.number("Quadros por segundo", "fpsTarget", 59.7275, 10, 240, 1, decimals=4), PORT.switch("Bordas do Super Game Boy", "sgb.borders", True),
                PORT.choice("Cores do Game Boy", "gb.colors", 1, {0: "Desligadas", 1: "Do Game Boy Color", 2: "Do Super Game Boy", 3: "As melhores disponíveis"}),
            ]),
            ("Áudio", [
                PORT.number("Volume", "volume", 256, 0, 256, 16), PORT.switch("Sem som", "mute"), PORT.number("Volume no avanço rápido", "fastForwardVolume", 256, 0, 256, 16),
                PORT.switch("Sem som no avanço rápido", "fastForwardMute"), PORT.switch("Sincronizar com o áudio", "audioSync", True),
                PORT.number("Tamanho do buffer", "audioBuffers", 1536, 512, 8192, 256), PORT.choice("Qualidade", "sampleRate", 44100, {22050: "22050 Hz", 32000: "32000 Hz", 44100: "44100 Hz", 48000: "48000 Hz"}),
                PORT.switch("Sem som com a janela atrás", "muteOnFocusLost"), PORT.switch("Sem som ao minimizar", "muteOnMinimize"),
            ]),
            ("Velocidade", [
                PORT.choice("Velocidade do avanço rápido", "fastForwardRatio", -1, SPEEDS), PORT.choice("Avanço rápido ao segurar", "fastForwardHeldRatio", -1, SPEEDS),
                PORT.switch("Voltar no tempo", "rewindEnable"), PORT.number("Memória para voltar no tempo", "rewindBufferCapacity", 300, 10, 3600, 10, " quadros"),
                PORT.number("Intervalo para voltar no tempo", "rewindBufferInterval", 1, 1, 60),
            ]),
            ("Controles", [PORT.switch("Aceitar direções opostas juntas", "allowOpposingDirections"), PORT.number("Intervalo do disparo automático", "autofireThreshold", 1, 1, 60)]),
            ("Na tela", [
                PORT.switch("Mensagens", "showOSD", True), PORT.switch("FPS no título", "showFps", True), PORT.switch("Contador de quadros", "showFrameCounter"),
                PORT.switch("Avisos ao reiniciar", "showResetInfo"), PORT.switch("Nome do arquivo no título", "showFilename"),
            ]),
            ("Avançado", [
                PORT.choice("Laços ociosos", "idleOptimization", "ignore", {"ignore": "Rodar tudo", "remove": "Remover os conhecidos", "detect": "Detectar e remover"}),
                PORT.switch("Forçar o modo Game Boy Player", "gba.forceGbp"), PORT.switch("Compatível com jogos feitos para o VBA", "vbaBugCompat", True),
                PORT.switch("Carregar trapaças sozinho", "cheatAutoload", True), PORT.switch("Salvar trapaças sozinho", "cheatAutosave", True),
                PORT.switch("Registrar em arquivo", "logToFile"), PORT.switch("Registrar no terminal", "logToStdout"),
            ]),
        ]

    def own_folder_rows(self):
        return [
            PORT.folder("Saves", "savegamePath", "Em branco usa a pasta do jogo"), PORT.folder("Estados salvos", "savestatePath", "Em branco usa a pasta do jogo"),
            PORT.folder("Fotos da tela", "screenshotPath"), PORT.folder("Patches", "patchPath"), PORT.folder("Trapaças", "cheatsPath"),
            PORT.document("BIOS do Game Boy Advance", "gba.bios"), PORT.document("BIOS do Game Boy", "gb.bios"), PORT.document("BIOS do Game Boy Color", "gbc.bios"),
            PORT.document("BIOS do Super Game Boy", "sgb.bios"),
        ]

    def arguments(self, path):
        return ["-f", path]

    def state_arguments(self, _slot, file):
        return ["-t", str(file)]

    def pause_keys(self):
        return combination("Ctrl+P")

    def menu_keys(self):
        return combination("Ctrl+F")

    def slot_keys(self, slot, loading):
        return [combination(f"F{slot}" if loading else f"Shift+F{slot}")]

    def actions(self):
        return [
            ("Desfazer o último carregamento", [combination("F11")]), ("Desfazer o último salvamento", [combination("Shift+F11")]),
            ("Ligar ou desligar o avanço rápido", [combination("Shift+Tab")]), ("Voltar alguns segundos", [combination("Ctrl+B")]),
            ("Tirar foto da tela", [combination("F12")]), ("Reiniciar o jogo", [combination("Ctrl+R")]),
        ]

    def state_files(self, path):
        return self.beside(path, self.store("").get("ports.qt", "savestatePath"), "{stem}.ss{slot}")
