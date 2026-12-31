import re
from pathlib import Path

from .base import Console
from .keys import combination
from .options import Place
from .stores import JsonSettings

PICTURE, SOUND, EMULATION, CHOICES = (Place("", section) for section in ("Video", "Audio", "Emulation", "Preferences"))
NES, SNES = Place("", "Nes"), Place("", "Snes")
FILTERS = {"None": "Nenhum", "NtscBlargg": "TV NTSC (Blargg)", "NtscBisqwit": "TV NTSC (Bisqwit)", "LcdGrid": "Grade de LCD"}
FILTERS |= {f"xBRZ{size}x": f"xBRZ {size}x" for size in range(2, 7)} | {f"HQ{size}x": f"HQ {size}x" for size in range(2, 5)} | {f"Scale{size}x": f"Scale {size}x" for size in range(2, 5)}
FILTERS |= {"_2xSai": "2xSai", "Super2xSai": "Super 2xSai", "SuperEagle": "SuperEagle"} | {f"Prescale{size}x": f"Ampliar {size}x" for size in (2, 3, 4, 6, 8, 10)}


class Mesen(Console):
    key = "mesen"
    title = "Mesen"
    ignored = re.compile(r"Mapping\d|Debug|Window|ConfigUpgrade|RecentFiles|Palette|Font|Associate|ShortcutKeys", re.IGNORECASE)
    systems = {
        "Nintendo": {".nes", ".fds", ".unf", ".unif", ".nsf", ".nsfe"}, "Super Nintendo": {".sfc", ".smc", ".fig", ".swc", ".bs", ".spc"}, "Game Boy": {".gb", ".gbc", ".gbx", ".gbs", ".gba"},
        "PC Engine": {".pce", ".sgx", ".hes", ".cue"}, "Master System": {".sms", ".gg", ".sg"}, "Outros": {".col", ".ws", ".wsc"}, "": {".zip", ".7z"},
    }
    slots = tuple(range(1, 8))
    tools = (
        ("Durante o jogo", (("Trapaças", "Ferramentas → Cheats"), ("Gravar vídeo, som ou filme", "Menu Ferramentas"), ("Atalhos e botões", "Configurações → Input"), ("Consoles do Super Game Boy e FDS", "Configurações de cada console"))),
        ("Jogar em rede", (("Criar ou entrar em um netplay", "Ferramentas → Netplay"),)),
        ("Desenvolvimento", (("Depurador e editores", "Menu Debug"), ("Scripts em Lua", "Debug → Script window"), ("Pacotes HD", "Ferramentas → HD packs"))),
    )

    class Store(JsonSettings):
        first_content = {"ConfigUpgrade": 1}

    def files(self):
        return {"": (self.Store, self.folder / "settings.json")}

    def options(self):
        return [
            ("Gráficos", [
                PICTURE.choice("Proporção da tela", "AspectRatio", "NoStretching", {"NoStretching": "Pixels quadrados", "Auto": "Automática", "NTSC": "NTSC", "PAL": "PAL", "Standard": "4:3", "Widescreen": "16:9", "Custom": "Personalizada"}),
                PICTURE.choice("Filtro de imagem", "VideoFilter", "None", FILTERS), PICTURE.switch("Suavizar a imagem", "UseBilinearInterpolation"), PICTURE.switch("V-Sync", "VerticalSync"), PICTURE.switch("Ajustar para 50 ou 60 FPS exatos", "IntegerFpsMode"),
                PICTURE.switch("Números inteiros em tela cheia", "FullscreenForceIntegerScale"), PICTURE.choice("Girar a tela", "ScreenRotation", "None", {"None": "Não girar", "_90Degrees": "90°", "_180Degrees": "180°", "_270Degrees": "270°"}),
                PICTURE.number("Brilho", "Brightness", 0, -100, 100, 5), PICTURE.number("Contraste", "Contrast", 0, -100, 100, 5), PICTURE.number("Tom", "Hue", 0, -100, 100, 5), PICTURE.number("Saturação", "Saturation", 0, -100, 100, 5), PICTURE.number("Linhas de TV", "ScanlineIntensity", 0, 0, 100, 5, "%"),
                PICTURE.switch("Desenhar sem a placa de vídeo", "UseSoftwareRenderer"),
            ]),
            ("Áudio", [
                SOUND.switch("Som", "EnableAudio", True), SOUND.number("Volume", "MasterVolume", 100, 0, 100, 5, "%"), SOUND.choice("Qualidade", "SampleRate", "_48000", {"_11025": "11025 Hz", "_22050": "22050 Hz", "_44100": "44100 Hz", "_48000": "48000 Hz", "_96000": "96000 Hz"}),
                SOUND.number("Atraso", "AudioLatency", 60, 15, 300, 5, " ms"), SOUND.switch("Baixar o som no avanço rápido", "ReduceSoundInFastForward"), SOUND.switch("Baixar o som com a janela atrás", "ReduceSoundInBackground", True), SOUND.switch("Sem som com a janela atrás", "MuteSoundInBackground"),
                SOUND.switch("Eco", "ReverbEnabled"), SOUND.switch("Misturar os lados (fones)", "CrossFeedEnabled"), SOUND.switch("Equalizador", "EnableEqualizer"),
            ]),
            ("Emulação", [
                EMULATION.number("Velocidade", "EmulationSpeed", 100, 0, 5000, 25, "%", "0 tira o limite"), EMULATION.number("Velocidade do avanço rápido", "TurboSpeed", 300, 0, 5000, 25, "%"), EMULATION.number("Velocidade ao voltar no tempo", "RewindSpeed", 100, 0, 5000, 25, "%"),
                EMULATION.number("Quadros adiantados (menos atraso)", "RunAheadFrames", 0, 0, 10), CHOICES.switch("Voltar no tempo", "EnableRewind", True), CHOICES.number("Memória para voltar no tempo", "RewindBufferSize", 300, 0, 4000, 50, " MB"),
            ]),
            ("Geral", [
                CHOICES.switch("Salvar o estado sozinho", "EnableAutoSaveState", True), CHOICES.number("Intervalo do salvamento", "AutoSaveStateDelay", 5, 1, 60, 1, " min"),
                CHOICES.choice("Ao escolher um jogo recente", "GameSelectionScreenMode", "ResumeState", {"ResumeState": "Continuar de onde parou", "PowerOn": "Começar do zero", "Disabled": "Não mostrar recentes"}), CHOICES.switch("Aplicar patches sozinho", "AutoLoadPatches", True),
                CHOICES.switch("Pausar com a janela atrás", "PauseWhenInBackground"), CHOICES.switch("Procurar atualizações", "AutomaticallyCheckForUpdates", True), CHOICES.choice("Aparência", "Theme", "Light", {"Light": "Clara", "Dark": "Escura"}),
            ]),
            ("Na tela", [CHOICES.switch("FPS", "ShowFps"), CHOICES.switch("Contador de quadros", "ShowFrameCounter"), CHOICES.switch("Tempo de jogo", "ShowGameTimer"), CHOICES.switch("Informações de depuração", "ShowDebugInfo"), CHOICES.switch("Esconder as mensagens", "DisableOsd")]),
        ]

    def own_folder_rows(self):
        rows = (("Jogos", "Game"), ("Saves", "SaveData"), ("Estados salvos", "SaveState"), ("Fotos da tela", "Screenshot"), ("Vídeos", "Avi"), ("Filmes", "Movie"), ("Sons", "Wave"))
        return [row for name, key in rows for row in (CHOICES.switch(f"{name}: usar pasta própria", f"Override{key}Folder"), CHOICES.folder(f"{name}: pasta", f"{key}Folder"))]

    def own_folders(self):
        settings = self.store("")
        chosen = settings.get("Preferences", "GameFolder")
        return [Path(chosen)] if chosen and settings.get("Preferences", "OverrideGameFolder") == "true" else []

    def arguments(self, path):
        return ["--fullscreen", path]

    def pause_keys(self):
        return combination("Esc")

    def menu_keys(self):
        return combination("F11")

    def slot_keys(self, slot, loading):
        return [combination(f"F{slot}" if loading else f"Shift+F{slot}")]

    def actions(self):
        return [
            ("Velocidade máxima", [combination("F9")]), ("Mais rápido", [combination("=")]), ("Mais devagar", [combination("-")]), ("Tirar foto da tela", [combination("F12")]), ("Reiniciar o jogo", [combination("Ctrl+R")]), ("Desligar e ligar o console", [combination("Ctrl+T")]),
        ]

    def state_files(self, path):
        settings = self.store("")
        chosen = settings.get("Preferences", "SaveStateFolder") if settings.get("Preferences", "OverrideSaveStateFolder") == "true" else ""
        return self.beside(path, chosen or self.folder / "SaveStates", "{stem}_{slot}.mss")
