import hashlib
from pathlib import Path

from .. import portable
from . import games
from .base import Console
from .keys import combination
from .options import Place
from .stores import MupenSettings

GUI = "Rosalie's Mupen GUI"
WINDOW, CORE_CHOICE, OVERLAY, SOUND, KEYS, BROWSER, DISK, PIF = (
    Place("", section, "True", "False")
    for section in (GUI, f"{GUI} Core", f"{GUI} Core Overlay", f"{GUI} - Audio Plugin", f"{GUI} KeyBindings", f"{GUI} RomBrowser", f"{GUI} Core 64DD", f"{GUI} Core PIF"))
CORE, VIDEO, PICTURE = (Place("", section, "True", "False") for section in ("Core", "Video-GLideN64", "Video-General"))
BIG, BYTE_SWAPPED, LITTLE = b"\x80\x37\x12\x40", b"\x37\x80\x40\x12", b"\x40\x12\x37\x80"
LARGEST = 1 << 27


def digest_of(path):
    try:
        if path.stat().st_size > LARGEST:
            return ""
        content = bytearray(path.read_bytes())
    except OSError:
        return ""
    if content[:4] == BYTE_SWAPPED:
        content[0::2], content[1::2] = content[1::2], content[0::2]
    elif content[:4] == LITTLE:
        content[0::4], content[1::4], content[2::4], content[3::4] = content[3::4], content[2::4], content[1::4], content[0::4]
    return hashlib.md5(content).hexdigest().upper()


class Rmg(Console):
    key = "rmg"
    title = "RMG"
    words = ("False", "True")
    systems = {"": {".z64", ".n64", ".v64", ".zip", ".7z"}, "64DD": {".ndd", ".d64"}}
    slots = tuple(range(0, 10))
    tools = (
        ("Durante o jogo", (("Trapaças", "Sistema → Cheats"), ("Controller Pak, Rumble e Transfer Pak", "Configurações → Input"), ("Botão GS", "Sistema → GS Button"),
                            ("Salvar estado em um arquivo", "Sistema → Save As"))),
        ("Jogos", (("Ajustes só de um jogo", "Botão direito no jogo → Edit game settings"), ("Capas da biblioteca", "Botão direito no jogo → Set cover image"), ("Disco do 64DD com cartucho", "Sistema → Start combo"))),
        ("Jogar em rede", (("Criar ou entrar em uma sala", "Menu Netplay"),)),
    )

    def files(self):
        return {"": (MupenSettings, self.folder / "mupen64plus.cfg")}

    def options(self):
        return [
            ("Gráficos", [
                VIDEO.number("Resolução interna", "UseNativeResolutionFactor", 0, 0, 16, unit="x", detail="Vezes a do Nintendo 64. 0 usa a da tela"),
                VIDEO.choice("Proporção da tela", "AspectRatio", 1, ("Esticar", "4:3", "16:9", "4:3 ajustada", "16:9 ajustada (widescreen)")),
                VIDEO.choice("Anti-aliasing", "MultiSampling", 0, {0: "Desligado", 2: "2x", 4: "4x", 8: "8x", 16: "16x"}), VIDEO.switch("FXAA", "FXAA"),
                VIDEO.number("Filtragem anisotrópica", "anisotropy", 0, 0, 16, 2, "x"), VIDEO.choice("Suavização das texturas", "bilinearMode", 1, ("Do Nintendo 64", "Comum")),
                PICTURE.switch("V-Sync", "VerticalSync"), VIDEO.switch("Compilar shaders sem travar", "AsyncShaderCompilation"),
                VIDEO.switch("Tirar halos das texturas", "enableHalosRemoval"), VIDEO.switch("Iluminação por pixel", "EnableHWLighting"),
                VIDEO.switch("Texturas em alta resolução", "txHiresEnable"), VIDEO.choice("Melhorar texturas", "txEnhancementMode", 0, ("Não", "Guardar como são", "2x", "2xSAI", "HQ2x", "HQ2xS", "LQ2x", "LQ2xS", "HQ4x", "2xBRZ", "3xBRZ", "4xBRZ", "5xBRZ", "6xBRZ")),
                VIDEO.choice("Filtro de texturas", "txFilterMode", 0, ("Nenhum", "Suave 1", "Suave 2", "Suave 3", "Suave 4", "Nítido 1", "Nítido 2")),
                VIDEO.switch("Efeitos com o quadro inteiro", "EnableFBEmulation", True, "Alguns jogos precisam dele"), VIDEO.switch("Ajuste próprio de cada jogo", "EnableCustomSettings", True),
                VIDEO.switch("Cortar as bordas", "EnableOverscan"), VIDEO.switch("Forçar correção de gama", "ForceGammaCorrection"),
            ]),
            ("Áudio", [
                SOUND.number("Volume", "Volume", 100, 0, 100, 5, "%"), SOUND.switch("Sem som", "Muted"), SOUND.switch("Trocar os lados do som", "SwapChannels"),
                SOUND.choice("Reamostragem", "Resampler", "trivial", {"trivial": "Simples", "src-linear": "Linear", "src-sinc-fastest": "Sinc rápida", "src-sinc-medium-quality": "Sinc média", "src-sinc-best-quality": "Sinc melhor"}),
                SOUND.switch("Seguir o ritmo do som", "Synchronize", True), SOUND.number("Tamanho do buffer", "PrimaryBufferSize", 16384, 2048, 65536, 1024),
            ]),
            ("Emulação", [
                OVERLAY.choice("Motor da CPU", "CPU_Emulator", 2, ("Interpretador puro", "Interpretador com cache", "Recompilador dinâmico")), OVERLAY.switch("Desligar a memória extra (Expansion Pak)", "DisableExtraMem"),
                OVERLAY.switch("Sortear o tempo das interrupções", "RandomizeInterrupt", True), OVERLAY.number("Ciclos por instrução", "CountPerOp", 0, 0, 5, detail="0 usa o de cada jogo"),
                OVERLAY.number("Velocidade extra da CPU", "CountPerOpDenomPot", 0, 0, 11), CORE_CHOICE.switch("Ignorar os ajustes de cada jogo", "OverrideGameSpecificSettings"),
                CORE.switch("Passar para o próximo espaço ao salvar", "AutoStateSlotIncrement"),
                OVERLAY.choice("Nome dos arquivos de save", "SaveFilenameFormat", 1, ("Nome interno do jogo", "Automático")), PIF.switch("Usar a PIF ROM", "PIF_Use"),
            ]),
            ("Janela", [
                WINDOW.switch("Abrir jogos em tela cheia", "AutomaticFullscreen"), WINDOW.switch("Pausar com a janela atrás", "PauseEmulationOnFocusLoss", True), WINDOW.switch("Continuar ao voltar", "ResumeEmulationOnFocus", True),
                WINDOW.switch("Esconder o cursor em tela cheia", "HideCursorInFullscreenEmulation", True), WINDOW.switch("Perguntar antes de fechar o jogo", "ConfirmExitWhileInGame", True), WINDOW.switch("Procurar atualizações", "CheckForUpdates", True),
            ]),
            ("Na tela", [
                WINDOW.switch("Mensagens", "OnScreenDisplayEnabled", True), WINDOW.choice("Lugar das mensagens", "OnScreenDisplayLocation", 0, ("Embaixo, à esquerda", "Em cima, à esquerda", "Em cima, à direita", "Embaixo, à direita")),
                WINDOW.number("Duração das mensagens", "OnScreenDisplayDuration", 3, 1, 30, unit=" s"), VIDEO.switch("FPS", "ShowFPS"), VIDEO.switch("VI/s", "ShowVIS"),
                VIDEO.switch("Velocidade em %", "ShowPercent"), VIDEO.switch("Resolução interna", "ShowInternalResolution"),
            ]),
        ]

    def own_folder_rows(self):
        return [
            BROWSER.folder("Pasta de jogos do RMG", "Directory"), BROWSER.switch("Procurar em subpastas", "Recursive", True), CORE.folder("Saves", "SaveSRAMPath"), CORE.folder("Estados salvos", "SaveStatePath"),
            CORE.folder("Fotos da tela", "ScreenshotPath"), VIDEO.folder("Texturas em alta resolução", "txPath"),
            DISK.document("IPL japonesa do 64DD", "64DD_JapaneseIPL"), DISK.document("IPL americana do 64DD", "64DD_AmericanIPL"), PIF.document("PIF NTSC", "PIF_NTSC"), PIF.document("PIF PAL", "PIF_PAL"),
        ]

    def own_folders(self):
        chosen = self.store("").get(BROWSER.section, "Directory")
        return [Path(chosen)] if chosen else []

    def arguments(self, path):
        return ["--fullscreen", "--nogui", "--quit-after-emulation", *(["--disk"] if path.lower().endswith((".ndd", ".d64")) else []), path]

    def state_arguments(self, slot, _file):
        return ["--load-state-slot", str(slot)]

    def hotkey(self, name, default):
        chosen = self.store("").get(KEYS.section, name)
        return combination(default if chosen is None else chosen)

    def pause_keys(self):
        return self.hotkey("Resume", "F2")

    def slot_keys(self, slot, loading):
        select = self.hotkey(f"SaveStateSlot{slot}", f"Ctrl+{slot}")
        run = self.hotkey("LoadState", "F7") if loading else self.hotkey("SaveState", "F5")
        return [select, run] if select and run else []

    def actions(self):
        return [
            ("Limite de velocidade", [self.hotkey("LimitFPS", "F4")]), ("Velocidade normal", [self.hotkey("SpeedFactor100", "Alt+3")]),
            ("Velocidade em dobro", [self.hotkey("SpeedFactor200", "Alt+7")]), ("Metade da velocidade", [self.hotkey("SpeedFactor50", "Alt+1")]),
            ("Tirar foto da tela", [self.hotkey("Screenshot", "F3")]), ("Reiniciar o jogo", [self.hotkey("SoftReset", "F1")]), ("Desligar e ligar o console", [self.hotkey("HardReset", "Shift+F1")]),
        ]

    def state_files(self, path):
        chosen = self.store("").get("Core", "SaveStatePath")
        folder = Path(chosen) if chosen else portable.data_folder(self.key, self.app) / "Save/State"
        path = Path(path)
        marks = [mark for mark in (digest_of(path)[:8], games.read_at(path, 0x20, 20).decode("latin-1").strip(" \0")) if mark]
        try:
            listed = sorted(folder.iterdir())
        except OSError:
            return {}
        return {
            int(file.suffix[3:]): file for file in listed
            if file.suffix[:3] == ".st" and file.suffix[3:].isdigit() and any(mark in file.name for mark in marks)
        }
