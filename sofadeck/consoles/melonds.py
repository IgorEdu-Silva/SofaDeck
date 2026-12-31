from pathlib import Path

from . import games
from .base import Console
from .keys import combination
from .options import Place
from .stores import TomlSettings

ROOT, DRAWING, OPENGL, SOFTWARE, SCREEN, EMULATION, JIT, SOUND, DS, DSI = (
    Place("", section) for section in ("", "3D", "3D.GL", "3D.Soft", "Screen", "Emu", "JIT", "Audio", "DS", "DSi"))
WINDOW, FIRMWARE, OWN_SOUND, PLAYER, CARD, MICROPHONE = (
    Place("", section) for section in ("Instance0.Window0", "Instance0.Firmware", "Instance0.Audio", "Instance0", "DLDI", "Mic"))
ASPECTS = {0: "4:3 (original)", 4: "5:3 (3DS)", 1: "16:9", 2: "21:9", 3: "Esticar"}
CONTROL = 0x04000000
FUNCTION_KEY = 0x01000030
WANTED = {
    "HK_Pause": (FUNCTION_KEY + 9, "F10"), "HK_FullscreenToggle": (FUNCTION_KEY + 10, "F11"), "HK_Reset": (CONTROL | ord("R"), "Ctrl+R"),
    "HK_FastForwardToggle": (CONTROL | ord("T"), "Ctrl+T"), "HK_SwapScreens": (CONTROL | ord("Y"), "Ctrl+Y"),
    "HK_SwapScreenEmphasis": (CONTROL | ord("U"), "Ctrl+U"), "HK_Lid": (CONTROL | ord("L"), "Ctrl+L"), "HK_Mic": (CONTROL | ord("K"), "Ctrl+K"),
}
SHOWN = {number: shown for number, shown in WANTED.values()}


class Melonds(Console):
    key = "melonds"
    title = "melonDS"
    systems = {"Nintendo DS": {".nds", ".srl", ".ids"}, "Nintendo DSi": {".dsi"}, "": {".zip", ".7z"}}
    slots = tuple(range(1, 9))
    tools = (
        ("Durante o jogo", (("Trapaças", "Sistema → Setup cheat codes"), ("Cartucho de Game Boy Advance", "Arquivo → Insert GBA slot"), ("Data e hora do aparelho", "Sistema → Date and time"),
                            ("Bateria e energia", "Sistema → Power management"))),
        ("Vários jogadores", (("Abrir outro DS neste computador", "Sistema → Multiplayer"), ("Jogar em rede local", "Sistema → Multiplayer"), ("Wi-Fi", "Config → Wifi settings"))),
        ("Sistema", (("Abrir o menu do DS", "Arquivo → Boot firmware"), ("Títulos do DSiWare", "Sistema → Manage DSi titles"), ("Câmeras do DSi", "Config → Camera settings"), ("Importar saves", "Arquivo → Import savefile"))),
    )

    def files(self):
        return {"": (TomlSettings, self.folder / "melonDS.toml")}

    def options(self):
        return [
            ("Geral", [
                EMULATION.choice("Aparelho", "ConsoleType", 0, ("Nintendo DS", "Nintendo DSi (experimental)")), EMULATION.switch("Ir direto para o jogo", "DirectBoot", True),
                PLAYER.switch("Trapaças", "EnableCheats"), ROOT.switch("Pausar com a janela atrás", "PauseLostFocus"), ROOT.switch("Limitar a velocidade", "LimitFPS", True),
                ROOT.number("Velocidade do avanço rápido", "FastForwardFPS", 1000, 60, 1000, 60, " FPS", decimals=1), ROOT.number("Velocidade da câmera lenta", "SlowmoFPS", 30, 5, 60, 5, " FPS", decimals=1),
                ROOT.number("Velocidade normal", "TargetFPS", 60, 30, 240, 5, " FPS", decimals=1),
            ]),
            ("Telas", [
                WINDOW.choice("Posição das telas", "ScreenLayout", 0, ("Natural", "Uma em cima da outra", "Lado a lado", "Híbrida")),
                WINDOW.choice("Tamanho das telas", "ScreenSizing", 0, ("Iguais", "Destacar a de cima", "Destacar a de baixo", "Automático", "Só a de cima", "Só a de baixo")),
                WINDOW.choice("Girar", "ScreenRotation", 0, ("Não girar", "90°", "180°", "270°")), WINDOW.switch("Trocar as telas de lugar", "ScreenSwap"),
                WINDOW.choice("Espaço entre as telas", "ScreenGap", 0, {gap: f"{gap} px" for gap in (0, 1, 8, 64, 90, 128)}),
                WINDOW.switch("Ampliar só em números inteiros", "IntegerScaling"), WINDOW.choice("Proporção da tela de cima", "ScreenAspectTop", 0, ASPECTS),
                WINDOW.choice("Proporção da tela de baixo", "ScreenAspectBot", 0, ASPECTS), SCREEN.switch("Suavizar a imagem", "Filter", True), WINDOW.switch("Mensagens na tela", "ShowOSD", True),
            ]),
            ("Gráficos", [
                DRAWING.choice("Motor gráfico", "Renderer", 0, ("Software", "OpenGL", "OpenGL com compute shader")), OPENGL.number("Resolução interna", "ScaleFactor", 1, 1, 16, unit="x"),
                OPENGL.switch("Polígonos mais certos", "BetterPolygons"), OPENGL.switch("Coordenadas em alta resolução", "HiresCoordinates", True), SOFTWARE.switch("Software em núcleo próprio", "Threaded", True),
                SCREEN.switch("Mostrar a imagem com OpenGL", "UseGL"), SCREEN.switch("V-Sync", "VSync"), SCREEN.number("Intervalo do V-Sync", "VSyncInterval", 1, 1, 20),
            ]),
            ("Áudio", [
                OWN_SOUND.number("Volume", "Volume", 256, 0, 256, 16), SOUND.choice("Interpolação", "Interpolation", 0, ("Nenhuma", "Linear", "Cosseno", "Cúbica", "Gaussiana")),
                SOUND.choice("Profundidade", "BitDepth", 0, ("Automática", "10 bits", "16 bits")), ROOT.switch("Seguir o ritmo do som", "AudioSync"),
                OWN_SOUND.switch("Usar o volume do DSi", "DSiVolumeSync"), MICROPHONE.choice("Microfone", "InputType", 1, ("Silêncio", "Microfone de verdade", "Ruído", "Arquivo de som")),
            ]),
            ("Aparelho", [
                FIRMWARE.text("Nome do jogador", "Username"), FIRMWARE.choice("Idioma", "Language", 1, ("Japonês", "Inglês", "Francês", "Alemão", "Italiano", "Espanhol")),
                FIRMWARE.number("Mês do aniversário", "BirthdayMonth", 1, 1, 12), FIRMWARE.number("Dia do aniversário", "BirthdayDay", 1, 1, 31),
                FIRMWARE.number("Cor preferida", "FavouriteColour", 0, 0, 15), FIRMWARE.text("Mensagem", "Message"), FIRMWARE.switch("Usar estes dados no lugar dos da firmware", "OverrideSettings"),
                EMULATION.switch("Usar BIOS e firmware próprias", "ExternalBIOSEnable"),
            ]),
            ("Avançado", [
                JIT.switch("Recompilador JIT", "Enable"), JIT.number("Tamanho dos blocos", "MaxBlockSize", 32, 1, 32), JIT.switch("Otimizar desvios", "BranchOptimisations", True),
                JIT.switch("Otimizar constantes", "LiteralOptimisations", True), JIT.switch("Memória rápida", "FastMemory", True), CARD.switch("Cartão SD para homebrew", "Enable"),
                Place("", "DSi.DSP").switch("Som do DSi em alto nível", "HLE", True),
            ]),
        ]

    def own_folder_rows(self):
        return [
            PLAYER.folder("Saves", "SaveFilePath", "Em branco usa a pasta do jogo"), PLAYER.folder("Estados salvos", "SavestatePath", "Em branco usa a pasta do jogo"),
            PLAYER.folder("Trapaças", "CheatFilePath"), DS.document("BIOS do ARM9", "BIOS9Path"), DS.document("BIOS do ARM7", "BIOS7Path"), DS.document("Firmware do DS", "FirmwarePath"),
            DSI.document("BIOS do ARM9 (DSi)", "BIOS9Path"), DSI.document("BIOS do ARM7 (DSi)", "BIOS7Path"), DSI.document("Firmware do DSi", "FirmwarePath"), DSI.document("NAND do DSi", "NANDPath"),
        ]

    def describe(self, path, root, system):
        packed = path.suffix.lower() in (".zip", ".7z")
        return games.entry(path, root, system, "" if packed else games.ds_code(path))

    def prepare(self, _full_screen=True):
        settings = self.store("")
        for name, (number, _) in WANTED.items():
            if (settings.get("Instance0.Keyboard", name) or "-1") == "-1":
                settings.set("Instance0.Keyboard", name, str(number))
        settings.save()

    def hotkey(self, name):
        chosen = self.store("").get("Instance0.Keyboard", name) or "-1"
        return combination(SHOWN.get(int(chosen), "")) if chosen.isdigit() else []

    def arguments(self, path):
        return ["-f", path]

    def pause_keys(self):
        return self.hotkey("HK_Pause")

    def menu_keys(self):
        return self.hotkey("HK_FullscreenToggle")

    def slot_keys(self, slot, loading):
        return [combination(f"F{slot}" if loading else f"Shift+F{slot}")]

    def actions(self):
        return [
            ("Desfazer o último carregamento", [combination("F12")]), ("Trocar as telas de lugar", [self.hotkey("HK_SwapScreens")]),
            ("Trocar a tela em destaque", [self.hotkey("HK_SwapScreenEmphasis")]), ("Ligar ou desligar o avanço rápido", [self.hotkey("HK_FastForwardToggle")]),
            ("Fechar ou abrir a tampa", [self.hotkey("HK_Lid")]), ("Reiniciar o jogo", [self.hotkey("HK_Reset")]),
        ]

    def state_files(self, path):
        chosen = self.store("").get("Instance0", "SavestatePath")
        return self.beside(path, Path(chosen) if chosen else None, "{stem}.ml{slot}")
