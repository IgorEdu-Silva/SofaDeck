import re
from pathlib import Path

from .. import portable
from . import games, keys
from .base import Console
from .options import Place
from .stores import QtSettings

SOUND, CORE, LAYOUT, DRAWING, SYSTEM, UI, TEXTURES, MORE, STORAGE = (
    Place("", section) for section in ("Audio", "Core", "Layout", "Renderer", "System", "UI", "Utility", "Miscellaneous", "Data%20Storage"))
FOLDER = re.compile(r"^Paths\\gamedirs\\\d+\\path$")
SPECIAL = {"INSTALLED", "SYSTEM"}
DEFAULT_KEYS = {
    "Continue\\Pause%20Emulation": "F4", "Restart%20Emulation": "F6", "Swap%20Screens": "F9", "Toggle%20Screen%20Layout": "F10", "Capture%20Screenshot": "Ctrl+P",
    "Save%20to%20Oldest%20Non-Quicksave%20Slot": "Ctrl+C", "Load%20from%20Newest%20Non-Quicksave%20Slot": "Ctrl+V", "Toggle%20Per-Application%20Speed": "Ctrl+Z",
    "Rotate%20Screens%20Upright": "F8", "Fullscreen": "F11", "Load%20Amiibo": "F2", "Remove%20Amiibo": "F3", "Toggle%203D": "Ctrl+3",
}


class Azahar(Console):
    key = "azahar"
    title = "Azahar"
    ignored = re.compile(r"geometry|header.?state|recent|UILayout|Shortcuts|gamedirs|^Controls|Calibration|^WebService/network_token", re.IGNORECASE)
    systems = {"": {".3ds", ".cci", ".cxi", ".3dsx", ".zcci", ".zcxi", ".z3dsx"}}
    tools = (
        ("Jogos", (("Instalar CIA, atualizações e DLC", "Arquivo → Install CIA"), ("Trapaças", "Emulação → Cheats"), ("Ajustes só de um jogo", "Botão direito no jogo → Properties"),
                   ("Salvar em um espaço escolhido", "Emulação → Save state"), ("Texturas e mods", "Botão direito no jogo"))),
        ("Amiibo e filmes", (("Carregar ou remover um Amiibo", "Emulação → Amiibo"), ("Gravar vídeo ou filme", "Ferramentas"))),
        ("Jogar em rede", (("Salas públicas, criar ou entrar", "Menu Multiplayer"),)),
        ("Sistema", (("Arquivos do sistema", "Emulação → Configure → System"), ("Artic Base (3DS de verdade)", "Arquivo → Connect to Artic Base"))),
    )

    def files(self):
        return {"": (QtSettings, self.folder / "qt-config.ini")}

    def options(self):
        return [
            ("Geral", [
                DRAWING.number("Limite de velocidade", "frame_limit", 100, 0, 990, 10, "%", "0 tira o limite"), DRAWING.number("Velocidade do turbo", "turbo_limit", 200, 0, 990, 10, "%"),
                UI.switch("Abrir jogos em tela cheia", "fullscreen"), UI.switch("Perguntar antes de fechar o jogo", "confirmClose", True), UI.switch("Pausar com a janela atrás", "pauseWhenInBackground"),
                UI.switch("Sem som com a janela atrás", "muteWhenInBackground"), MORE.switch("Procurar atualizações ao abrir", "check_for_update_on_start", True), UI.switch("Mostrar o jogo no Discord", "enable_discord_presence", True),
            ]),
            ("Telas", [
                LAYOUT.choice("Posição das telas", "layout_option", 0, ("Uma em cima da outra", "Uma tela só", "Uma grande e uma pequena", "Lado a lado", "Janelas separadas", "Híbrida", "Personalizada")),
                LAYOUT.switch("Trocar as telas de lugar", "swap_screen"), LAYOUT.switch("Virar as telas em pé", "upright_screen"),
                LAYOUT.choice("Lugar da tela pequena", "small_screen_position", 2, ("Em cima, à direita", "No meio, à direita", "Embaixo, à direita", "Em cima, à esquerda", "No meio, à esquerda", "Embaixo, à esquerda", "Acima da grande", "Abaixo da grande")),
                LAYOUT.number("Tamanho da tela grande", "large_screen_proportion", 4, 1, 16, 1, "x"), LAYOUT.number("Espaço entre as telas", "screen_gap", 0, 0, 300, 5, " px"),
                LAYOUT.switch("Esticar a tela de cima", "screen_top_stretch"), LAYOUT.switch("Esticar a tela de baixo", "screen_bottom_stretch"),
                LAYOUT.choice("3D estereoscópico", "render_3d", 0, ("Desligado", "Lado a lado", "Lado a lado inteiro", "Anaglifo", "Entrelaçado", "Entrelaçado invertido", "Cardboard")), LAYOUT.number("Profundidade do 3D", "factor_3d", 0, 0, 100, 5, "%"),
            ]),
            ("Gráficos", [
                DRAWING.choice("Motor gráfico", "graphics_api", 2, ("Software", "OpenGL", "Vulkan")),
                DRAWING.choice("Resolução interna", "resolution_factor", 1, {0: "Automática (a da tela)", 1: "Nativa (400×240)", **{size: f"{size}x" for size in range(2, 11)}}, "Quanto maior, mais nítido e mais pesado"),
                DRAWING.choice("Anti-aliasing", "antialiasing", 0, ("Nenhum", "2x", "4x", "8x", "16x")), DRAWING.choice("Filtro de texturas", "texture_filter", 0, ("Nenhum", "Anime4K", "Bicúbico", "ScaleForce", "xBRZ", "MMPX")),
                DRAWING.choice("Amostragem das texturas", "texture_sampling", 0, ("Escolha do jogo", "Mais próxima", "Linear")), LAYOUT.switch("Suavizar a imagem", "filter_mode", True),
                DRAWING.switch("V-Sync", "use_vsync", True), DRAWING.switch("Ampliar só em números inteiros", "use_integer_scaling"), DRAWING.switch("Compilar shaders sem travar", "async_shader_compilation"),
                DRAWING.switch("Shaders na placa de vídeo", "use_hw_shader", True), DRAWING.switch("Multiplicação precisa nos shaders", "shaders_accurate_mul", True), DRAWING.switch("Guardar shaders no disco", "use_disk_shader_cache", True),
                DRAWING.switch("Desligar a imagem do olho direito", "disable_right_eye_render", detail="Mais rápido em alguns jogos"), DRAWING.switch("Pular quadros repetidos", "use_skip_duplicate_frames"),
                TEXTURES.switch("Texturas personalizadas", "custom_textures"), TEXTURES.switch("Carregar texturas antes do jogo", "preload_textures"),
            ]),
            ("Áudio", [
                SOUND.number("Volume", "volume", 1, 0, 1, 0.05, decimals=2), SOUND.choice("Emulação do som", "audio_emulation", 0, ("HLE (rápida)", "LLE", "LLE em vários núcleos")),
                SOUND.switch("Esticar o som quando ficar lento", "enable_audio_stretching", True), SOUND.switch("Som em tempo real", "enable_realtime_audio"), SOUND.switch("Fingir fones de ouvido", "simulate_headphones_plugged"),
            ]),
            ("Sistema", [
                SYSTEM.switch("New Nintendo 3DS", "is_new_3ds", True), SYSTEM.choice("Região", "region_value", -1, {-1: "Automática", 0: "Japão", 1: "Estados Unidos", 2: "Europa", 3: "Austrália", 4: "China", 5: "Coreia", 6: "Taiwan"}),
                CORE.number("Velocidade da CPU", "cpu_clock_percentage", 100, 5, 400, 5, "%"), CORE.switch("Recompilador JIT", "use_cpu_jit", True), SYSTEM.switch("Aplicativos do sistema originais", "lle_applets"),
                SYSTEM.switch("Plugins 3GX", "plugin_loader"), SYSTEM.switch("Deixar o jogo ligar os plugins", "allow_plugin_loader", True), SYSTEM.switch("Rodar jogos de outra região", "apply_region_free_patch", True),
                STORAGE.switch("Usar cartão SD virtual", "use_virtual_sd", True), MORE.switch("GameMode do sistema", "enable_gamemode", True),
            ]),
        ]

    def heading(self, file, section):
        return self.store(file).shown_section(section)

    def own_folder_rows(self):
        return [
            STORAGE.switch("Usar pastas próprias", "use_custom_storage"), STORAGE.folder("Memória interna (NAND)", "nand_directory"), STORAGE.folder("Cartão SD", "sdmc_directory"), UI.folder("Fotos da tela", "Paths\\screenshotPath"),
        ]

    def own_folders(self):
        return [Path(value) for section, key, value, _ in self.store("").entries() if section == "UI" and FOLDER.match(key) and value not in SPECIAL]

    def describe(self, path, root, system):
        if path.suffix.lower() not in (".3ds", ".cci", ".cxi"):
            return games.entry(path, root, system)
        code, title = games.portable_title(path)
        return games.entry(path, root, system, code, title)

    def installed(self):
        custom = self.store("").get("Data%20Storage", "sdmc_directory") if self.store("").get("Data%20Storage", "use_custom_storage") == "true" else ""
        card = Path(custom) if custom else portable.data_folder(self.key, self.app) / "sdmc"
        found = []
        for path in card.glob("Nintendo 3DS/*/*/title/00040000/*/content/*.app"):
            code, title = games.portable_title(path)
            if title:
                found.append(games.entry(path, path.parent, "", code, title))
        return found

    def prepare(self, _full_screen=True):
        settings = self.store("")
        if settings.get("UI", "confirmClose") is None:
            settings.set("UI", "confirmClose", "false")
            settings.save()

    def arguments(self, path):
        return ["-f", path]

    def hotkey(self, name):
        settings = self.store("")
        chosen = next((value for section, key, value, _ in settings.entries() if section == "UI" and key == f"Shortcuts\\Main%20Window\\{name}\\KeySeq"), None)
        return keys.combination(DEFAULT_KEYS[name] if chosen is None else chosen)

    def pause_keys(self):
        return self.hotkey("Continue\\Pause%20Emulation")

    def menu_keys(self):
        return self.hotkey("Fullscreen")

    def actions(self):
        return [
            ("Salvar estado", [self.hotkey("Save%20to%20Oldest%20Non-Quicksave%20Slot")]), ("Carregar o último estado", [self.hotkey("Load%20from%20Newest%20Non-Quicksave%20Slot")]),
            ("Trocar as telas de lugar", [self.hotkey("Swap%20Screens")]), ("Mudar a posição das telas", [self.hotkey("Toggle%20Screen%20Layout")]), ("Virar as telas em pé", [self.hotkey("Rotate%20Screens%20Upright")]),
            ("Ligar ou desligar o 3D", [self.hotkey("Toggle%203D")]), ("Trocar a velocidade", [self.hotkey("Toggle%20Per-Application%20Speed")]), ("Tirar foto da tela", [self.hotkey("Capture%20Screenshot")]),
            ("Reiniciar o jogo", [self.hotkey("Restart%20Emulation")]),
        ]
