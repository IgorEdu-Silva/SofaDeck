from pathlib import Path

from .. import portable
from .base import Console
from .keys import combination
from .options import Place
from .stores import NotedIniSettings

VIDEO, SOUND, HACKS, BEHAVIOR, EMULATION, OPENGL, INPUT, FILES = (
    Place("", section) for section in ("Display", "Sound", "Hacks", "Behavior", "Emulation", "OpenGL", "Input", "Files"))
UNSET = "Unset"
WANTED = {
    "GTK_pause": "F11", "Screenshot": "Ctrl+F11", "SoftReset": "Ctrl+F12", "ToggleEmuTurbo": "Ctrl+F9", "GTK_rewind": "Ctrl+F10",
    "GTK_fullscreen": "Ctrl+F8",
}
PORTS = {"joypad": "Controle", "mouse": "Mouse", "superscope": "Super Scope", "multitap": "Multitap", "none": "Nenhum"}


class Snes9x(Console):
    key = "snes9x"
    title = "Snes9x"
    systems = {"": {".sfc", ".smc", ".fig", ".swc", ".bs", ".st", ".zip", ".gz"}}
    slots = tuple(range(1, 10))
    tools = (
        ("Durante o jogo", (("Trapaças", "Emulação → Cheats"), ("Shaders e filtros", "Opções → Preferências → Display"), ("Gravar e tocar filmes", "Menu Arquivo"),
                            ("Exportar o som (SPC)", "Arquivo → Save SPC"))),
        ("Jogar em rede", (("Netplay", "Menu Netplay"),)),
        ("Vários cartuchos", (("Abrir MultiCart ou Sufami Turbo", "Menu Arquivo"),)),
    )

    def files(self):
        return {"": (NotedIniSettings, self.folder / "snes9x.conf")}

    def options(self):
        return [
            ("Gráficos", [
                VIDEO.switch("Abrir jogos em tela cheia", "FullscreenOnOpen"),
                VIDEO.choice("Proporção da tela", "AspectRatio", 2, ("Sem correção", "Sem correção, em números inteiros", "4:3", "4:3, em números inteiros", "NTSC/PAL", "NTSC/PAL, em números inteiros")),
                VIDEO.switch("Manter a proporção", "MaintainAspectRatio", True), VIDEO.switch("Ampliar para caber na tela", "ScaleToFit", True), VIDEO.switch("Suavizar a imagem", "BilinearFilter"),
                VIDEO.choice("Motor gráfico", "HardwareAcceleration", "opengl", {"opengl": "OpenGL", "vulkan": "Vulkan", "xv": "XVideo", "none": "Nenhum"}),
                OPENGL.switch("V-Sync", "VSync", True), OPENGL.switch("Reduzir o atraso dos botões", "ReduceInputLag"), VIDEO.switch("Taxa de atualização variável", "AutoVRR"),
                VIDEO.switch("Mostrar as bordas da imagem", "ShowOverscanArea"),
                VIDEO.choice("Imagem em alta resolução", "HiresEffect", 1, ("Reduzir", "Deixar como é", "Ampliar tudo")),
                VIDEO.choice("Linhas de TV", "ScanlineFilterIntensity", 0, ("Desligadas", "12,5%", "25%", "50%", "100%")),
                VIDEO.switch("Filtros em vários núcleos", "Multithreading"), VIDEO.number("Núcleos usados nos filtros", "NumberOfThreads", 2, 1, 32),
                EMULATION.switch("Transparências", "EmulateTransparency", True),
            ]),
            ("Áudio", [
                SOUND.switch("Sem som", "MuteSound"), SOUND.switch("Sem som no modo turbo", "MuteSoundDuringTurbo"), SOUND.number("Tamanho do buffer", "BufferSize", 48, 16, 256, 8, " ms"),
                SOUND.choice("Qualidade", "PlaybackRate", 7, {number: rate for number, rate in enumerate(("8000 Hz", "11025 Hz", "16000 Hz", "22050 Hz", "32000 Hz", "44100 Hz", "48000 Hz"), 1)}),
                SOUND.switch("Ajustar o ritmo sozinho", "AutomaticInputRate", True), SOUND.switch("Controle dinâmico do ritmo", "DynamicRateControl"),
                HACKS.choice("Interpolação do som", "SoundInterpolationMethod", 2, ("Nenhuma", "Linear", "Gaussiana (original)", "Cúbica", "Sinc")),
            ]),
            ("Emulação", [
                EMULATION.choice("Controle de velocidade", "SpeedControlMethod", 0, ("Tempo certo", "Tempo certo, pulando quadros", "Seguir o som", "Sem limite")),
                BEHAVIOR.number("Memória para voltar no tempo", "RewindBufferSize", 0, 0, 1024, 32, " MB"), BEHAVIOR.number("Intervalo para voltar no tempo", "RewindGranularity", 5, 1, 60, 1, " quadros"),
                EMULATION.number("Gravar o save a cada", "SaveSRAMEveryNSeconds", 0, 0, 600, 5, " s", "0 grava só ao fechar"),
                BEHAVIOR.switch("Pausar com a janela atrás", "PauseEmulationWhenFocusLost"), BEHAVIOR.switch("Não deixar a tela apagar", "PreventScreensaver"),
                HACKS.number("Velocidade do Super FX", "SuperFXClockMultiplier", 100, 50, 400, 10, "%"), HACKS.switch("CPU mais rápida", "OverclockCPU"),
                HACKS.switch("Sem limite de objetos na tela", "RemoveSpriteLimit", detail="Tira o piscar dos personagens"), HACKS.switch("Proteger a memória de som", "EchoBufferHack"),
                EMULATION.switch("Bloquear acesso inválido à memória de vídeo", "BlockInvalidVRAMAccess", True),
            ]),
            ("Controles", [
                INPUT.choice("Entrada 1", "ControllerPort0", "joypad", PORTS), INPUT.choice("Entrada 2", "ControllerPort1", "joypad", PORTS),
                INPUT.number("Zona morta do analógico", "JoystickThreshold", 40, 1, 100, 5, "%"), EMULATION.switch("Aceitar direções opostas juntas", "AllowDPadContradictions"),
            ]),
            ("Na tela", [
                EMULATION.switch("FPS", "DisplayFrameRate"), EMULATION.switch("Botões apertados", "DisplayPressedKeys"), EMULATION.switch("Relógio", "DisplayTime"),
                EMULATION.switch("Indicadores", "DisplayIndicators"), VIDEO.number("Tamanho das mensagens", "OSDSize", 24, 8, 72, 2),
            ]),
        ]

    def own_folder_rows(self):
        return [
            FILES.folder("Saves", "SRAMDirectory"), FILES.folder("Estados salvos", "SaveStateDirectory"), FILES.folder("Trapaças", "CheatDirectory"),
            FILES.folder("Patches", "PatchDirectory"), FILES.folder("Fotos e exportações", "ExportDirectory"),
        ]

    def prepare(self, full_screen=True):
        if portable.WINDOWS:
            return
        settings = self.store("")
        slots = {f"QuickSave00{slot}": f"Shift+F{slot}" for slot in self.slots} | {f"QuickLoad00{slot}": f"F{slot}" for slot in self.slots}
        for name, wanted in {**slots, **WANTED}.items():
            if (settings.get("Shortcuts", name) or UNSET) == UNSET:
                settings.set("Shortcuts", name, f"Keyboard {wanted}")
        settings.set("Display", "FullscreenOnOpen", str(full_screen).lower())
        settings.save()

    def hotkey(self, name, default=""):
        if portable.WINDOWS:
            return combination(default)
        chosen = self.store("").get("Shortcuts", name) or ""
        return combination(chosen.removeprefix("Keyboard ")) if chosen.startswith("Keyboard ") else []

    def arguments(self, path):
        return ["-fullscreen", path] if portable.WINDOWS else [path]

    def pause_keys(self):
        return self.hotkey("GTK_pause", "Pause")

    def menu_keys(self):
        return self.hotkey("GTK_fullscreen", "Alt+Return")

    def slot_keys(self, slot, loading):
        return [self.hotkey(f"Quick{'Load' if loading else 'Save'}00{slot}", f"F{slot}" if loading else f"Shift+F{slot}")]

    def actions(self):
        return [
            ("Ligar ou desligar o turbo", [self.hotkey("ToggleEmuTurbo")]), ("Tirar foto da tela", [self.hotkey("Screenshot", "F12")]),
            ("Reiniciar o jogo", [self.hotkey("SoftReset", "Ctrl+Shift+R")]),
        ]

    def state_files(self, path):
        chosen = self.store("").get("Files", "SaveStateDirectory")
        folder = Path(chosen) if chosen else self.program.parent / "Saves" if portable.WINDOWS else None
        return self.beside(path, folder, "{stem}.00{slot}")
