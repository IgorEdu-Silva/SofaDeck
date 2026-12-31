import re
import xml.etree.ElementTree as ElementTree
from pathlib import Path

from .. import portable
from . import games
from .base import Console
from .keys import combination
from .options import Place, original
from .stores import XmlSettings

ROOT, PICTURE, OVERLAY, NOTICE, SOUND, ACCOUNT, USB, DEBUG = (
    Place("", section) for section in ("", "Graphic", "Graphic/Overlay", "Graphic/Notification", "Audio", "Account", "EmulatedUsbDevices", "Debug"))
CORNERS = ("Desligado", "Em cima, à esquerda", "Em cima, no meio", "Em cima, à direita", "Embaixo, à esquerda", "Embaixo, no meio", "Embaixo, à direita")
FILTERS = ("Bilinear", "Bicúbico", "Hermite", "Mais próximo")
CHANNELS = ("Mono", "Estéreo", "Surround")
PROGRAM_FOLDER = "code"


def described(folder):
    try:
        root = ElementTree.fromstring((folder / "meta/meta.xml").read_bytes())
    except (OSError, ElementTree.ParseError):
        return "", ""
    text = {node.tag: (node.text or "").strip() for node in root}
    name = text.get("longname_pt") or text.get("longname_en") or next((value for key, value in text.items() if key.startswith("longname_") and value), "")
    product = text.get("product_code", "").rpartition("-")[2]
    return " ".join(name.split()), f"{product}{text.get('company_code', '')[-2:]}" if product else ""


class Cemu(Console):
    key = "cemu"
    title = "Cemu"
    ignored = re.compile(r"_position|_size|GameList|Recent|GameCache|GraphicPack|GamePaths|PersistentId", re.IGNORECASE)
    systems = {"": {".wud", ".wux", ".wua", ".wuhb", ".rpx"}}
    tools = (
        ("Jogos", (("Pacotes gráficos e melhorias", "Opções → Graphic packs"), ("Instalar atualizações e DLC", "Arquivo → Install game title"), ("Gerenciar títulos e saves", "Ferramentas → Title Manager"),
                   ("Perfil só de um jogo", "Botão direito no jogo → Edit game profile"))),
        ("Acessórios", (("Amiibo", "NFC → Scan NFC tag from file"), ("Portal Skylanders, Infinity e Dimensions", "Ferramentas → Emulated USB Devices"), ("Tela do GamePad em outra janela", "Opções → Separate GamePad view"))),
        ("Conta", (("Contas e jogo on-line", "Opções → General settings → Account"), ("Baixar jogos da conta", "Ferramentas → Download Manager"))),
    )

    def __init__(self, app):
        self.data = portable.data_folder(self.key, app)
        super().__init__(app)

    def files(self):
        return {"": (XmlSettings, self.folder / "settings.xml")}

    def options(self):
        return [
            ("Geral", [
                ROOT.switch("Abrir jogos em tela cheia", "fullscreen"), ROOT.switch("Procurar atualizações ao abrir", "check_update"), ROOT.switch("Mostrar o jogo no Discord", "use_discord_presence", True),
                ROOT.choice("Idioma do console", "console_language", 1, ("Japonês", "Inglês", "Francês", "Alemão", "Italiano", "Espanhol", "Chinês", "Coreano", "Holandês", "Português", "Russo", "Taiwanês")),
                ROOT.switch("Salvar fotos da tela em arquivo", "save_screenshot", True), ROOT.switch("Não deixar a tela apagar", "disable_screensaver", True),
            ]),
            ("Gráficos", [
                PICTURE.choice("Motor gráfico", "api", 1, ("OpenGL", "Vulkan")), PICTURE.choice("V-Sync", "VSync", 0, ("Desligado", "Buffer duplo", "Buffer triplo")),
                PICTURE.switch("Compilar shaders sem travar", "AsyncCompile", True), PICTURE.switch("Sincronizar o fim do desenho (OpenGL)", "GX2DrawdoneSync", True), PICTURE.switch("Barreiras precisas (Vulkan)", "vkAccurateBarriers", True),
                PICTURE.choice("Filtro ao ampliar", "UpscaleFilter", 1, FILTERS), PICTURE.choice("Filtro ao reduzir", "DownscaleFilter", 0, FILTERS), PICTURE.choice("Proporção em tela cheia", "FullscreenScaling", 0, ("Manter", "Esticar")),
                original("Resolução e melhorias por jogo", "Opções → Graphic packs"),
            ]),
            ("Áudio", [
                SOUND.number("Volume da TV", "TVVolume", 50, 0, 100, 5, "%"), SOUND.number("Volume do GamePad", "PadVolume", 0, 0, 100, 5, "%"), SOUND.number("Volume do microfone", "InputVolume", 50, 0, 100, 5, "%"),
                SOUND.choice("Canais da TV", "TVChannels", 1, CHANNELS), SOUND.number("Atraso do som", "delay", 2, 1, 23, 1, " blocos"), SOUND.text("Aparelho da TV", "TVDevice", "Em branco fica sem som. \"default\" usa o do sistema"), SOUND.text("Aparelho do GamePad", "PadDevice"),
            ]),
            ("Na tela", [
                OVERLAY.choice("Lugar dos números", "Position", 0, CORNERS), OVERLAY.switch("FPS", "FPS", True), OVERLAY.switch("Uso da CPU", "CPUUsage"), OVERLAY.switch("Uso de cada núcleo", "CPUPerCoreUsage"),
                OVERLAY.switch("Uso da memória", "RAMUsage"), OVERLAY.switch("Uso da memória de vídeo", "VRAMUsage"), OVERLAY.number("Tamanho dos números", "TextScale", 100, 50, 300, 25, "%"),
                NOTICE.choice("Lugar dos avisos", "Position", 1, CORNERS), NOTICE.switch("Avisar o controle usado", "ControllerProfiles", True), NOTICE.switch("Avisar bateria fraca", "ControllerBattery"),
                NOTICE.switch("Avisar shaders compilando", "ShaderCompiling", True), NOTICE.switch("Avisar amigos on-line", "FriendService", True),
            ]),
            ("Acessórios", [
                USB.switch("Portal Skylanders", "EmulateSkylanderPortal"), USB.switch("Base Infinity", "EmulateInfinityBase"), USB.switch("Base Lego Dimensions", "EmulateDimensionsToypad"), original("Botões e controles", "Opções → Input settings"),
            ]),
        ]

    def own_folder_rows(self):
        return [ROOT.folder("Memória do Wii U (MLC)", "mlc_path", "Em branco usa a padrão")]

    def own_folders(self):
        return [Path(node.text) for node in self.store("").root.findall("GamePaths/Entry") if node.text]

    def describe(self, path, root, system):
        if path.suffix.lower() != ".rpx":
            return games.entry(path, root, system)
        if path.parent.name != PROGRAM_FOLDER:
            return games.entry(path, root, system)
        folder = path.parent.parent
        if "[Update]" in folder.name or "[DLC]" in folder.name:
            return None
        name, code = described(folder)
        return games.entry(path, root, system, code, name or folder.name)

    def installed(self):
        chosen = self.store("").get("", "mlc_path")
        memory = Path(chosen) if chosen else next((place / "mlc01" for place in (self.folder, self.data) if (place / "mlc01").is_dir()), None)
        if not memory:
            return []
        return [entry for path in memory.glob("usr/title/00050000/*/code/*.rpx") if (entry := self.describe(path, memory, ""))]

    def prepare(self, _full_screen=True):
        settings = self.store("")
        if not (self.folder / "settings.xml").exists():
            settings.set("", "fullscreen", "false")
            settings.save()

    def arguments(self, path):
        return ["-f", "-g", path]

    def windowed_arguments(self, path):
        return ["-g", path]

    def menu_keys(self):
        return combination("F11")

    def actions(self):
        return [("Tirar foto da tela", [combination("F12")])]
