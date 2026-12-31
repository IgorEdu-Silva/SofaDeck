from pathlib import Path

from .. import portable
from ..gamelist import cover
from . import games, keys
from .base import Console
from .dolphin_options import KNOWN
from .options import Place, original
from .stores import IniSettings, SysconfSettings

CORE, DISPLAY, SOUND, INTERFACE = (Place("Dolphin.ini", section, "True", "False") for section in ("Core", "Display", "DSP", "Interface"))
GENERAL, ANALYTICS, UPDATE, USB = (
    Place("Dolphin.ini", section, "True", "False") for section in ("General", "Analytics", "AutoUpdate", "EmulatedUSBDevices"))
PICTURE, HARDWARE, ENHANCED, HACKS, COLOR, STEREO = (
    Place("GFX.ini", section, "True", "False")
    for section in ("Settings", "Hardware", "Enhancements", "Hacks", "ColorCorrection", "Stereoscopy"))
WII, REMOTE = Place("SYSCONF", "IPL", "1", "0"), Place("SYSCONF", "BT", "1", "0")
PORTS = {
    0: "Nenhum", 6: "Controle padrão", 12: "Adaptador de controle", 7: "Teclado", 8: "Volante", 9: "Tapete de dança", 10: "Bongôs",
    13: "Game Boy Advance", 5: "Game Boy Advance (TCP)",
}
SPEEDS = {f"{speed / 100:g}": f"{speed}%" for speed in range(10, 210, 10)}
SPEEDS = {"0": "Sem limite", **{key if "." in key else f"{key}.0": shown for key, shown in SPEEDS.items()}}
RESOLUTIONS = {0: "Automática", 1: "Nativa (640×528)", 2: "2x (720p)", 3: "3x (1080p)", 4: "4x (1440p)", 5: "5x", 6: "6x (4K)", 7: "7x", 8: "8x (5K)"}
WII_MENU = "0000000100000002"


def remote(number):
    place = Place("WiimoteNew.ini", f"Wiimote{number}")
    return place.choice(f"Wii Remote {number}", "Source", 1 if number == 1 else 0, ("Nenhum", "Emulado", "Real"))


class Dolphin(Console):
    key = "dolphin-emu"
    title = "Dolphin"
    words = ("False", "True")
    systems = {
        "GameCube": {".gcm", ".tgc"}, "Wii": {".wbfs", ".wad"},
        "": {".iso", ".rvz", ".gcz", ".wia", ".ciso", ".m3u", ".dol", ".elf"},
    }
    slots = tuple(range(1, 9))
    tools = (
        ("Jogos e saves", (
            ("Conquistas", "Ferramentas → Conquistas"), ("Trapaças e códigos", "Botão direito no jogo → Propriedades"),
            ("Mods gráficos e Riivolution", "Botão direito no jogo"), ("Pacotes de recursos", "Opções → Gerenciador de pacotes de recursos"),
            ("Importar ou exportar saves do Wii", "Menu Ferramentas"), ("Gerenciador de Memory Card", "Menu Ferramentas"),
            ("Converter jogos", "Botão direito no jogo → Converter arquivo"))),
        ("Sistema", (("Instalar WAD", "Menu Ferramentas"), ("Abrir o menu do GameCube", "Menu Ferramentas"), ("Atualizar o sistema do Wii", "Menu Ferramentas"))),
        ("Jogar em rede", (("Criar ou entrar em um NetPlay", "Menu Ferramentas"), ("Procurar salas", "Menu Ferramentas"))),
        ("Acessórios", (("Portal Skylanders e Base Infinity", "Ferramentas → USB emulado"), ("Conectar um Wii Remote de verdade", "Menu Controles"))),
        ("Desenvolvimento", (("Depurador, registros e símbolos", "Menus Exibir, JIT e Símbolos"), ("Gravar e tocar filmes", "Menu Filme"))),
    )

    def __init__(self, app):
        self.data = portable.data_folder(self.key, app)
        super().__init__(app)

    def files(self):
        nand = IniSettings(portable.pad_folder(self.key, self.app) / "Dolphin.ini", self.key).get("General", "NANDRootPath")
        return {
            "Dolphin.ini": (IniSettings, self.folder / "Dolphin.ini"), "GFX.ini": (IniSettings, self.folder / "GFX.ini"),
            "WiimoteNew.ini": (IniSettings, self.folder / "WiimoteNew.ini"),
            "SYSCONF": (SysconfSettings, (Path(nand) if nand else self.data / "Wii") / "shared2/sys/SYSCONF"),
        }

    def options(self):
        return [
            ("Geral", [
                CORE.switch("Dual Core", "CPUThread", True, "Usa dois núcleos do processador. Mais rápido"),
                CORE.switch("Trapaças", "EnableCheats"), CORE.switch("Permitir região diferente", "OverrideRegionSettings"),
                CORE.switch("Trocar de disco automaticamente", "AutoDiscChange"), CORE.switch("Carregar o jogo inteiro na memória", "LoadGameIntoMemory"),
                CORE.choice("Limite de velocidade", "EmulationSpeed", "1.0", SPEEDS),
                CORE.choice("Região padrão", "FallbackRegion", 1, {0: "NTSC-J", 1: "NTSC-U", 2: "PAL", 4: "NTSC-K"}),
                UPDATE.choice("Atualização automática", "UpdateTrack", "", {"": "Não atualizar", "beta": "Versões estáveis", "dev": "Desenvolvimento"}),
                GENERAL.switch("Contar o tempo de jogo", "EnablePlayTimeTracking", True), ANALYTICS.switch("Enviar estatísticas de uso", "Enabled"),
            ]),
            ("Gráficos", [
                "Básico",
                CORE.choice("Motor gráfico", "GFXBackend", "", {"": "Automático", "Vulkan": "Vulkan", "OGL": "OpenGL", "D3D12": "Direct3D 12", "D3D": "Direct3D 11", "Software Renderer": "Software"}),
                HARDWARE.number("Placa de vídeo", "Adapter", 0, 0, 7, detail="Número da placa. 0 é a principal"),
                PICTURE.choice("Proporção da tela", "AspectRatio", 0, {0: "Automática", 1: "Forçar 16:9", 2: "Forçar 4:3", 3: "Esticar", 4: "Personalizada", 6: "Bruta"}),
                HARDWARE.switch("V-Sync", "VSync"), DISPLAY.switch("Iniciar em tela cheia", "Fullscreen"),
                CORE.switch("Ajustar o tempo dos quadros com precisão", "PrecisionFrameTiming", True),
                PICTURE.choice("Compilação de shaders", "ShaderCompilationMode", 0, ("Especializados", "Ubershaders exclusivos", "Ubershaders híbridos", "Pular desenho")),
                PICTURE.switch("Compilar shaders antes de iniciar", "WaitForShadersBeforeStarting"),
                "Melhorias",
                PICTURE.choice("Resolução interna", "InternalResolution", 1, RESOLUTIONS, "Quanto maior, mais nítido e mais pesado"),
                PICTURE.choice("Anti-aliasing", "MSAA", 1, {1: "Nenhum", 2: "2x", 4: "4x", 8: "8x"}),
                PICTURE.switch("Usar SSAA no anti-aliasing", "SSAA", detail="Mais bonito e bem mais pesado"),
                ENHANCED.choice("Filtragem anisotrópica", "MaxAnisotropy", -1, {-1: "Padrão", 0: "1x", 1: "2x", 2: "4x", 3: "8x", 4: "16x"}),
                ENHANCED.choice("Filtragem de textura", "ForceTextureFiltering", 0, ("Padrão", "Mais próxima", "Linear")),
                ENHANCED.choice("Reamostragem da imagem", "OutputResampling", 0, ("Padrão", "Bilinear", "B-Spline", "Mitchell-Netravali", "Catmull-Rom", "Bilinear nítida", "Por área")),
                ENHANCED.text("Efeito de pós-processamento", "PostProcessingShader", "Nome do efeito. Em branco desliga"),
                HACKS.switch("Cópia EFB em escala", "EFBScaledCopy", True), PICTURE.switch("Iluminação por pixel", "EnablePixelLighting"),
                PICTURE.switch("Hack de widescreen", "wideScreenHack", detail="Mostra mais imagem em jogos feitos para 4:3"),
                PICTURE.switch("Desligar névoa", "DisableFog"), ENHANCED.switch("Forçar cor de 24 bits", "ForceTrueColor", True),
                ENHANCED.switch("Desligar filtro de cópia", "DisableCopyFilter", True),
                ENHANCED.switch("Detectar mipmaps arbitrários", "ArbitraryMipmapDetection"), ENHANCED.switch("Saída HDR", "HDROutput"),
                COLOR.switch("Corrigir o espaço de cor", "CorrectColorSpace"), COLOR.switch("Corrigir a gama", "CorrectGamma"),
                COLOR.number("Gama do jogo", "GameGamma", 2.35, 2.2, 2.8, 0.01, decimals=2),
                STEREO.choice("3D estereoscópico", "StereoMode", 0, ("Desligado", "Lado a lado", "Em cima e embaixo", "Anaglifo", "HDMI 3D", "Passivo")),
                STEREO.number("Profundidade do 3D", "StereoDepth", 20, 0, 100, unit="%"),
                "Hacks",
                HACKS.switch("Ignorar acesso EFB da CPU", "EFBAccessEnable", flipped=True),
                HACKS.switch("Guardar cópias EFB só como textura", "EFBToTextureEnable", True), HACKS.switch("Adiar cópias EFB para a RAM", "DeferEFBCopies", True),
                HACKS.switch("Ignorar mudanças de formato", "EFBEmulateFormatChanges", flipped=True),
                PICTURE.choice("Precisão do cache de texturas", "SafeTextureCacheColorSamples", 128, {0: "Segura", 512: "Média", 128: "Rápida"}),
                PICTURE.switch("Decodificar texturas na placa de vídeo", "EnableGPUTextureDecoding"),
                HACKS.switch("Guardar cópias XFB só como textura", "XFBToTextureEnable", True), HACKS.switch("Mostrar XFB na hora", "ImmediateXFBEnable"),
                HACKS.switch("Pular quadros repetidos", "SkipDuplicateXFBs", True), PICTURE.switch("Cálculo rápido de profundidade", "FastDepthCalc", True),
                HACKS.switch("Desligar bounding box", "BBoxEnable", flipped=True), HACKS.switch("Arredondar vértices", "VertexRounding"),
                HACKS.switch("Pular VBI", "VISkip"),
                "Avançado",
                PICTURE.switch("Carregar texturas personalizadas", "HiresTextures"), PICTURE.switch("Carregar texturas antes do jogo", "CacheHiresTextures"),
                PICTURE.switch("Mods gráficos", "EnableMods"), PICTURE.switch("Recortar a imagem", "Crop"),
                HACKS.switch("Varredura progressiva", "ForceProgressive", True), PICTURE.switch("Processamento em vários núcleos", "BackendMultithreading", True),
                PICTURE.switch("Tela cheia sem bordas", "BorderlessFullscreen"),
            ]),
            ("Áudio", [
                SOUND.number("Volume", "Volume", 100, 0, 100, 5, "%"), SOUND.switch("Sem som", "Muted"),
                CORE.switch("Emulação rápida do DSP (HLE)", "DSPHLE", True, "Recomendada. Desligada usa LLE"),
                SOUND.switch("Recompilador do DSP LLE", "EnableJIT", True), SOUND.switch("DSP em núcleo próprio", "DSPThread"),
                SOUND.choice("Saída de áudio", "Backend", "Cubeb", {"Cubeb": "Cubeb", "Pulse": "PulseAudio", "ALSA": "ALSA", "OpenAL": "OpenAL", "WASAPI (Exclusive Mode)": "WASAPI", "No Audio Output": "Sem áudio"}),
                CORE.switch("Dolby Pro Logic II", "DPL2Decoder"), CORE.number("Tamanho do buffer", "AudioBufferSize", 80, 16, 512, 8, " ms"),
                CORE.switch("Preencher falhas do áudio", "AudioFillGaps", True), CORE.switch("Manter o tom ao mudar a velocidade", "AudioPreservePitch"),
                SOUND.switch("Silenciar sem limite de velocidade", "MuteOnDisabledSpeedLimit"),
                CORE.switch("Som no alto-falante do Wii Remote", "WiimoteEnableSpeaker"),
            ]),
            ("Controles", [
                "GameCube", *(CORE.choice(f"Porta {port + 1}", f"SIDevice{port}", 6 if port == 0 else 0, PORTS) for port in range(4)),
                "Wii", *(remote(number) for number in range(1, 5)),
                Place("WiimoteNew.ini", "Wiimote1").choice("Extensão do Wii Remote 1", "Extension", "Nunchuk", {"Nunchuk": "Nunchuk", "Classic": "Classic Controller", "None": "Nenhuma"}),
                Place("WiimoteNew.ini", "BalanceBoard").choice("Balance Board", "Source", 0, {0: "Nenhuma", 2: "Real"}),
                REMOTE.switch("Vibração", "MOT", True), REMOTE.choice("Posição da Sensor Bar", "BAR", 0, ("Embaixo", "Em cima")),
                REMOTE.number("Sensibilidade do ponteiro", "SENS", 3, 1, 5), REMOTE.number("Volume do alto-falante", "SPKV", 88, 0, 127, 8),
                CORE.switch("Procurar Wii Remotes sem parar", "WiimoteContinuousScanning"),
                Place("Dolphin.ini", "Input", "True", "False").switch("Aceitar controle com a janela atrás", "BackgroundInput"),
                original("Botões, sensibilidade e atalhos", "Menu Controles → Portas"),
            ]),
            ("GameCube", [
                CORE.switch("Pular o menu principal", "SkipIPL", True),
                CORE.choice("Idioma do sistema", "SelectedLanguage", 0, ("Inglês", "Alemão", "Francês", "Espanhol", "Italiano", "Holandês")),
                CORE.choice("Slot A", "SlotA", 8, {255: "Nenhum", 1: "Memory Card", 8: "Pasta GCI", 4: "Microfone", 9: "Advance Game Port", 7: "USB Gecko"}),
                CORE.choice("Slot B", "SlotB", 255, {255: "Nenhum", 1: "Memory Card", 8: "Pasta GCI", 4: "Microfone", 9: "Advance Game Port", 7: "USB Gecko"}),
                CORE.choice("Porta serial (SP1)", "SerialPort1", 255, {255: "Nenhum", 5: "Adaptador de rede", 10: "Adaptador de rede (XLink)", 12: "Adaptador de rede (interno)"}),
            ]),
            ("Wii", [
                WII.switch("Imagem em 16:9", "AR", True),
                WII.choice("Idioma do sistema", "LNG", 1, ("Japonês", "Inglês", "Alemão", "Francês", "Espanhol", "Italiano", "Holandês", "Chinês simplificado", "Chinês tradicional", "Coreano")),
                WII.choice("Som", "SND", 1, ("Mono", "Estéreo", "Surround")), WII.switch("Modo PAL60", "E60", True), WII.switch("Protetor de tela", "SSV"),
                WII.switch("Varredura progressiva", "PGS", True), CORE.switch("WiiLink", "EnableWiiLink"), CORE.switch("Teclado USB", "WiiKeyboard"),
                CORE.switch("Cartão SD inserido", "WiiSDCard", True), CORE.switch("Permitir gravar no cartão SD", "WiiSDCardAllowWrites", True),
                CORE.switch("Sincronizar o cartão com uma pasta", "WiiSDCardEnableFolderSync"),
                USB.switch("Portal Skylanders", "EmulateSkylanderPortal"), USB.switch("Base Infinity", "EmulateInfinityBase"),
                USB.switch("Wii Speak", "EmulateWiiSpeak"), original("Dispositivos USB de verdade", "Configurações → Wii"),
            ]),
            ("Na tela", [
                INTERFACE.switch("Mensagens", "OnScreenDisplayMessages", True), PICTURE.switch("FPS", "ShowFPS"), PICTURE.switch("Tempo dos quadros", "ShowFTimes"),
                PICTURE.switch("VPS", "ShowVPS"), PICTURE.switch("Velocidade em %", "ShowSpeed"), PICTURE.switch("Gráficos de desempenho", "ShowGraphs"),
                PICTURE.switch("Atraso do NetPlay", "ShowNetPlayPing"), PICTURE.switch("Conversa do NetPlay", "ShowNetPlayMessages"),
                INTERFACE.switch("Perguntar antes de fechar o jogo", "ConfirmStop", True), INTERFACE.switch("Avisos de erro", "UsePanicHandlers", True),
            ]),
            ("Avançado", [
                CORE.choice("Motor da CPU", "CPUCore", 1, {1: "JIT (recomendado)", 5: "Cached Interpreter", 0: "Interpretador"}),
                CORE.switch("Emular a MMU", "MMU"), CORE.switch("Pausar em erro grave", "PauseOnPanic"), CORE.switch("Cache write-back", "AccurateCPUCache"),
                CORE.switch("Mudar a velocidade da CPU emulada", "OverclockEnable"),
                CORE.number("Velocidade da CPU emulada", "Overclock", 1, 0.05, 4, 0.05, "x", decimals=2),
                CORE.switch("Mudar a memória emulada", "RAMOverrideEnable"), CORE.switch("Relógio personalizado", "EnableCustomRTC"),
                CORE.switch("Disco rápido", "FastDiscSpeed"), CORE.switch("Sincronizar a placa de vídeo", "SyncGPU"),
            ]),
        ]

    def unlisted(self):
        for (file, section), pairs in KNOWN.items():
            for pair in pairs.split():
                key, _, value = pair.partition("=")
                yield file, section, key, value

    def usable(self, option):
        return option.file != "SYSCONF" or self.store(option.file).get(option.section, option.key) is not None

    def heading(self, file, section):
        return f"{'Gráficos' if file == 'GFX.ini' else 'Controles' if file.startswith('Wiimote') else 'Sistema'} · {section}"

    def own_folder_rows(self):
        return [
            GENERAL.switch("Procurar em subpastas", "RecursiveISOPaths"), GENERAL.folder("Memória do Wii (NAND)", "NANDRootPath"),
            GENERAL.folder("Texturas e mods", "LoadPath"), GENERAL.folder("Pacotes de recursos", "ResourcePackPath"),
            GENERAL.folder("Capturas e extrações", "DumpPath"), GENERAL.document("Arquivo do cartão SD", "WiiSDCardPath"),
            GENERAL.folder("Pasta sincronizada com o cartão SD", "WiiSDCardSyncFolder"),
        ]

    def own_folders(self):
        settings = self.store("Dolphin.ini")
        amount = settings.get("General", "ISOPaths") or "0"
        found = (settings.get("General", f"ISOPath{number}") for number in range(int(amount) if amount.isdigit() else 0))
        return [Path(folder) for folder in found if folder]

    def describe(self, path, root, system):
        found, code = games.disc(path) if path.suffix.lower() not in (".wad", ".dol", ".elf", ".m3u", ".gcz") else ("", "")
        picture = games.picture_for(path) or (cover(portable.cache_folder(self.key, self.app) / "GameCovers", code) if code else "")
        return games.entry(path, root, found or system, code, picture=picture)

    def arguments(self, path):
        return ["-b", "-C", "Dolphin.Analytics.PermissionAsked=True", "-C", "Dolphin.Display.Fullscreen=True",
                "-C", "Dolphin.Interface.ConfirmStop=False", *(["-n", WII_MENU] if path == WII_MENU else ["-e", path])]

    def windowed_arguments(self, path):
        return ["-n", WII_MENU] if path == WII_MENU else ["-e", path]

    def state_arguments(self, _slot, file):
        return ["-s", str(file)]

    def system_actions(self):
        menu = self.store("SYSCONF").path.parents[2] / "title/00000001/00000002/content"
        return [("Abrir o Menu do Wii", WII_MENU)] if menu.is_dir() else []

    def hotkey(self, name, default):
        chosen = IniSettings(self.folder / "Hotkeys.ini", self.key)
        return keys.dolphin(chosen.get("Hotkeys", name) or default) if chosen.lines else keys.combination(default)

    def pause_keys(self):
        return self.hotkey("General/Toggle Pause", "F10")

    def slot_keys(self, slot, loading):
        name = f"Load State/Load State Slot {slot}" if loading else f"Save State/Save State Slot {slot}"
        return [self.hotkey(name, f"F{slot}" if loading else f"Shift+F{slot}")]

    def actions(self):
        return [
            ("Desfazer o último carregamento", [self.hotkey("Other State Hotkeys/Undo Load State", "F12")]),
            ("Desfazer o último salvamento", [self.hotkey("Other State Hotkeys/Undo Save State", "Shift+F12")]),
            ("Limite de velocidade", [self.hotkey("Emulation Speed/Disable Emulation Speed Limit", "Tab")]),
            ("Reiniciar o jogo", [self.hotkey("General/Reset", "")]),
            ("Tirar foto da tela", [self.hotkey("General/Take Screenshot", "F9")]),
        ]

    def state_files(self, path):
        code = games.disc(Path(path))[1]
        folder = self.data / "StateSaves"
        return {slot: folder / f"{code or f'ID-{Path(path).stem}'}.s{slot:02}" for slot in self.slots}
