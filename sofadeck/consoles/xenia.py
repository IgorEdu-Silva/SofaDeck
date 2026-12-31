import re

from . import games
from .base import Console
from .keys import combination
from .options import Place
from .stores import TomlSettings

SOUND, DRAWING, SCREEN, GENERAL, INPUT, KERNEL, STORAGE, CONTENT, CPU = (Place("", section) for section in ("APU", "GPU", "Display", "General", "HID", "Kernel", "Storage", "Content", "CPU"))
PACKAGES = (b"LIVE", b"PIRS", b"CON ")
MAIN_FILE = "default.xex"


class Xenia(Console):
    key = "xenia"
    title = "Xenia"
    ignored = re.compile(r"recent|^Profiles", re.IGNORECASE)
    systems = {"": {".iso", ".xex", ".zar", ""}}
    tools = (
        ("Jogos", (("Instalar conteúdo e atualizações", "File → Install Content"), ("Gerenciar conteúdo", "Menu File"), ("Patches de jogos", "Pasta patches do Xenia"))),
        ("Conta", (("Perfis e gamertag", "Menu Profile"),)),
        ("Desenvolvimento", (("Medidores e depuração", "Menus CPU e GPU"),)),
    )

    def files(self):
        name = next((name for name in ("xenia-canary.config.toml", "xenia.config.toml") if (self.folder / name).is_file()), "xenia-canary.config.toml")
        return {"": (TomlSettings, self.folder / name)}

    def options(self):
        return [
            ("Gráficos", [
                DRAWING.number("Resolução interna", "draw_resolution_scale_x", 1, 1, 8, unit="x", detail="Quanto maior, mais nítido e mais pesado"), DRAWING.number("Resolução interna na vertical", "draw_resolution_scale_y", 1, 1, 8, unit="x", detail="Deixe igual à de cima"),
                DRAWING.choice("Motor gráfico", "gpu", "any", {"any": "Automático", "vulkan": "Vulkan", "d3d12": "Direct3D 12", "null": "Nenhum"}), DRAWING.switch("V-Sync", "vsync", True), DRAWING.number("Limite de quadros", "framerate_limit", 0, 0, 360, 10, " FPS", "0 tira o limite"),
                SCREEN.choice("Anti-aliasing", "postprocess_antialiasing", "", {"": "Nenhum", "fxaa": "FXAA", "fxaa_extreme": "FXAA extremo"}), SCREEN.choice("Ampliação da imagem", "postprocess_scaling_and_sharpening", "", {"": "Bilinear", "cas": "FidelityFX CAS", "fsr": "FidelityFX FSR"}),
                SCREEN.switch("Suavizar degradês", "postprocess_dither", True), SCREEN.switch("Manter a proporção", "present_letterbox", True), DRAWING.choice("Filtragem anisotrópica", "anisotropic_override", -1, {-1: "Do jogo", 0: "Desligada", 1: "1x", 2: "2x", 3: "4x", 4: "8x", 5: "16x"}),
                DRAWING.choice("Leitura da imagem pela CPU", "readback_resolve", "none", {"none": "Não", "fast": "Rápida", "full": "Completa"}, "Alguns jogos precisam dela"), DRAWING.switch("Atualizar as páginas de memória", "clear_memory_page_state"),
                SCREEN.switch("Abrir em tela cheia", "fullscreen"),
            ]),
            ("Áudio", [SOUND.switch("Sem som", "mute"), SOUND.choice("Decodificador", "xma_decoder", "new", {"new": "Novo", "old": "Antigo", "master": "Original", "fake": "Nenhum"}), SOUND.switch("Som em núcleo próprio", "use_dedicated_xma_thread", True), SOUND.switch("Músicas do sistema", "enable_xmp", True)]),
            ("Controles", [
                INPUT.switch("Vibração", "vibration", True), INPUT.number("Zona morta do analógico esquerdo", "left_stick_deadzone_percentage", 0, 0, 1, 0.05, decimals=2), INPUT.number("Zona morta do analógico direito", "right_stick_deadzone_percentage", 0, 0, 1, 0.05, decimals=2),
                INPUT.switch("Mandar o botão do centro para o jogo", "guide_button"), GENERAL.switch("Atalhos do Xenia no controle", "controller_hotkeys"),
            ]),
            ("Geral", [
                CONTENT.choice("Licença dos jogos", "license_mask", 0, {0: "Demonstração", 1: "Completa", -1: "Todas as licenças"}, "Completa destrava jogos digitais"), GENERAL.switch("Aplicar patches", "apply_patches", True), GENERAL.switch("Plugins", "allow_plugins"), GENERAL.switch("Mostrar o jogo no Discord", "discord", True),
            ]),
            ("Avançado", [STORAGE.switch("Memória de cache", "mount_cache", True), STORAGE.switch("Memória temporária", "mount_scratch"), STORAGE.switch("Memory Unit", "mount_memory_unit")]),
        ]

    def own_folder_rows(self):
        return [STORAGE.folder("Dados do Xenia", "storage_root"), STORAGE.folder("Saves e conteúdo", "content_root")]

    def describe(self, path, root, system):
        ending = path.suffix.lower()
        if not ending:
            return games.entry(path, root, system) if games.read_at(path, 0, 4) in PACKAGES else None
        if ending == ".xex":
            return games.entry(path, root, system, name=path.parent.name) if path.name.lower() == MAIN_FILE else None
        return games.entry(path, root, system)

    def arguments(self, path):
        return ["--fullscreen=true", path]

    def menu_keys(self):
        return combination("F11")

    def actions(self):
        return [("Tirar foto da tela", [combination("F12")]), ("Ajustes de imagem do Xenia", [combination("F6")])]
