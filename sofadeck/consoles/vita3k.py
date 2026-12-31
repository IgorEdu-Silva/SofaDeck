import re
from pathlib import Path

from .. import portable
from ..gamelist import image
from . import games
from .base import Console
from .keys import combination
from .options import Place
from .stores import YamlSettings

ALL = Place()
CORNERS = ("Em cima, à esquerda", "Em cima, no meio", "Em cima, à direita", "Embaixo, à esquerda", "Embaixo, no meio", "Embaixo, à direita")
LANGUAGES = (
    "Japonês", "Inglês (EUA)", "Francês", "Espanhol", "Alemão", "Italiano", "Holandês", "Português (Portugal)", "Russo", "Coreano", "Chinês tradicional",
    "Chinês simplificado", "Finlandês", "Sueco", "Dinamarquês", "Norueguês", "Polonês", "Português (Brasil)", "Inglês (Reino Unido)", "Turco",
)


class Vita3k(Console):
    key = "vita3k"
    title = "Vita3K"
    ignored = re.compile(r"/(keyboard|controller|user-id|psn|current-ime|initial-setup|skipped)", re.IGNORECASE)
    systems = {"Para instalar": {".vpk"}}
    tools = (
        ("Jogos", (("Instalar PKG, ZIP ou licença", "Menu File"), ("Ajustes só de um jogo", "Botão direito no jogo → Custom config"), ("Troféus", "Menu View"), ("Trapaças e patches", "Botão direito no jogo"),
                   ("Apagar jogo, save ou atualização", "Botão direito no jogo → Delete"))),
        ("Sistema", (("Instalar a firmware", "File → Install firmware"), ("Usuários", "Menu Users"), ("Botões do controle", "Configuration → Controls"))),
    )

    def files(self):
        return {"": (YamlSettings, self.folder / "config.yml")}

    def options(self):
        return [
            ("Geral", [
                ALL.choice("Idioma do sistema", "sys-lang", 1, LANGUAGES), ALL.choice("Botão de confirmar", "sys-button", 1, ("Círculo", "Xis")), ALL.choice("Data", "sys-date-format", 2, ("Ano/mês/dia", "Dia/mês/ano", "Mês/dia/ano")),
                ALL.choice("Relógio", "sys-time-format", 0, ("12 horas", "24 horas")), ALL.switch("Modo PS TV", "pstv-mode"), ALL.switch("Trapaças", "enable-cheats", True), ALL.switch("Pausar com a janela atrás", "pause-on-focus-loss"),
                ALL.switch("Abrir aplicativos em tela cheia", "boot-apps-full-screen"), ALL.switch("Mostrar a LiveArea", "show-live-area-screen"), ALL.switch("Mostrar o jogo no Discord", "discord-rich-presence", True),
                ALL.choice("Atualizações do Vita3K", "check-for-updates-mode", 1, ("Não procurar", "Perguntar", "Baixar sozinho", "Automática")), ALL.switch("Avisar se faltar a firmware", "warn-missing-firmware", True),
            ]),
            ("Gráficos", [
                ALL.choice("Motor gráfico", "backend-renderer", "Vulkan", {"Vulkan": "Vulkan", "OpenGL": "OpenGL"}), ALL.number("Resolução interna", "resolution-multiplier", 1, 1, 8, 0.5, "x", "Quanto maior, mais nítido e mais pesado", 1),
                ALL.choice("Filtro da tela", "screen-filter", "Bilinear", {name: name for name in ("Nearest", "Bilinear", "Bicubic", "FXAA", "SMAA", "FSR")}), ALL.choice("Filtragem anisotrópica", "anisotropic-filtering", 1, {size: f"{size}x" for size in (1, 2, 4, 8, 16)}),
                ALL.switch("V-Sync", "v-sync", True), ALL.switch("Alta precisão", "high-accuracy"), ALL.switch("Não sincronizar superfícies", "disable-surface-sync", True, "Mais rápido. Alguns jogos precisam desligado"),
                ALL.switch("Compilar shaders sem travar", "async-pipeline-compilation", True), ALL.switch("Avisar shaders compilando", "show-compile-shaders", True), ALL.switch("Guardar shaders", "shader-cache", True), ALL.switch("Guardar texturas", "texture-cache", True),
                ALL.switch("Esticar a imagem", "stretch_the_display_area"), ALL.switch("Tela cheia sem misturar pixels", "fullscreen_hd_res_pixel_perfect"), ALL.switch("Texturas personalizadas", "import-textures"), ALL.switch("Extrair texturas", "export-textures"),
                ALL.choice("Acesso à memória da placa", "memory-mapping", "double-buffer", {"disabled": "Desligado", "double-buffer": "Buffer duplo", "external-host": "Memória externa", "page-table": "Tabela de páginas", "native-buffer": "Buffer nativo"}),
            ]),
            ("Áudio", [ALL.number("Volume", "audio-volume", 100, 0, 100, 5, "%"), ALL.choice("Saída de áudio", "audio-backend", "SDL", {"SDL": "SDL", "Cubeb": "Cubeb"}), ALL.switch("Som dos jogos (NGS)", "ngs-enable", True)]),
            ("Controles", [ALL.switch("Desligar o sensor de movimento", "disable-motion"), ALL.switch("Inverter o sensor de movimento", "invert-motion"), ALL.switch("Analógico como toque na tela", "stick-touch-pointer")]),
            ("Na tela", [
                ALL.switch("Números de desempenho", "performance-overlay"), ALL.choice("Quantidade de números", "performance-overlay-detail", 0, ("Mínima", "Pouca", "Média", "Máxima")), ALL.choice("Lugar dos números", "performance-overlay-position", 0, CORNERS),
                ALL.choice("Formato das fotos", "screenshot-format", 1, ("Nenhum", "JPEG", "PNG")),
            ]),
            ("Avançado", [
                ALL.switch("CPU otimizada", "cpu-opt", True), ALL.choice("Módulos do sistema", "modules-mode", 0, ("Automáticos", "Automáticos e escolhidos", "Só os escolhidos")), ALL.switch("Acesso à internet nos jogos", "http-enable", True),
                ALL.choice("Registro", "log-level", 0, ("Tudo", "Depuração", "Informações", "Avisos", "Erros", "Erros graves", "Desligado")),
            ]),
        ]

    def heading(self, file, section):
        return "Outras"

    def own_folder_rows(self):
        return [ALL.folder("Memória do PS Vita", "pref-path", "Onde ficam os jogos instalados e os saves")]

    def memory(self):
        data = portable.data_folder(self.key, self.app)
        return data / "fs" if (data / "fs").is_dir() else data

    def installed(self):
        chosen = self.store("").get("", "pref-path") or self.memory()
        found = []
        for path in Path(chosen).glob("ux0/app/*/sce_sys/param.sfo"):
            values = games.sfo_values(path)
            folder = path.parent.parent
            found.append({"name": " ".join(values.get("TITLE", folder.name).split()), "path": folder.name, "system": "Instalados", "code": "", "cover": image(path.parent / "icon0.png")})
        return found

    def arguments(self, path):
        return ["-F", path] if path.lower().endswith(".vpk") else ["-F", "-r", path]

    def windowed_arguments(self, path):
        return self.arguments(path)[1:]

    def menu_keys(self):
        return combination("F11")

    def actions(self):
        return [("Botão PS do aparelho", [combination("P")])]
