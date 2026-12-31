import json
import os

from .paths import CONFIG_HOME

SORTS = ("nome", "mais_usados", "recentes")
FILTERS = ("todos", "usados", "nunca_usados")
EMULATOR_SORTS = ("agrupado", "nome", "console")
COVERS = ("sim", "nao")
OPENINGS = ("um_de_cada", "sorteio", "desligada")
PAD_SETUPS = ("sim", "nao")
BIG_PICTURES = ("sim", "nao")
HOME_PAGES = ("sim", "nao")
UPDATE_USES = ("perguntar", "sim", "nao")
GUIDE_OPENS, GUIDE_OPENS_AND_CLOSES = "abrir", "abrir_e_fechar"
GUIDE_USES = ("", GUIDE_OPENS, GUIDE_OPENS_AND_CLOSES, "nao")
PAD_LAYOUTS = ("automatico", "xbox", "playstation", "nintendo")
SIZES = {"pequeno": 0.85, "normal": 1.0, "grande": 1.12}
MODE_SHORTCUT = ["select", "start"]
CLOSE_SHORTCUT = ["select", "r1"]
PS2_MENU_SHORTCUT = ["select", "back"]
DEFAULT_PATH = CONFIG_HOME / "sofadeck" / "preferencias.json"


class Preferences:
    def __init__(self, path=DEFAULT_PATH):
        self.path = path
        data = self._load()
        self.hidden_apps = [str(item) for item in self._typed(data, "programas_ocultos", list)]
        self.hidden_tabs = [str(item) for item in self._typed(data, "listas_ocultas", list)]
        self.categories = {str(k): str(v) for k, v in self._typed(data, "listas_escolhidas", dict).items()}
        self.open_at_login = self._typed(data, "abrir_ao_iniciar", bool)
        self.open_on_connect = self._typed(data, "abrir_ao_conectar_controle", bool)
        self.shortcut = [str(item) for item in self._typed(data, "atalho_do_controle", list)]
        self.close_shortcut = [str(item) for item in self._typed({"botoes_para_fechar": CLOSE_SHORTCUT, **data}, "botoes_para_fechar", list)]
        self.mode_shortcut = [str(item) for item in self._typed(data, "botoes_para_alternar", list)] or list(MODE_SHORTCUT)
        self.ps2_menu_shortcut = [
            str(item) for item in self._typed({"botoes_do_menu_do_ps2": PS2_MENU_SHORTCUT, **data}, "botoes_do_menu_do_ps2", list)
        ]
        self.game_folders = {
            str(key): [str(folder) for folder in folders]
            for key, folders in self._typed(data, "pastas_de_jogos", dict).items() if isinstance(folders, list)
        }
        self.accepted = [str(item) for item in self._typed(data, "apps_aceitos", list)]
        self.pins = [
            {"chave": str(pin["chave"]), "nome": str(pin["nome"])}
            for pin in self._typed(data, "fixados", list)
            if isinstance(pin, dict) and {"chave", "nome"} <= pin.keys()
        ]
        self.sort = self._one_of(data, "ordem", SORTS)
        self.filter = self._one_of(data, "filtro", FILTERS)
        self.size = self._one_of(data, "tamanho", tuple(SIZES), "normal")
        self.monitor = self._typed(data, "monitor", str)
        self.sounds = data.get("sons") is not False
        self.opening = self._one_of(data, "animacao_de_abertura", OPENINGS)
        self.stick = data.get("navegar_com_analogico") is not False
        self.layout = self._one_of(data, "layout_do_controle", PAD_LAYOUTS)
        self.setup_pads = self._one_of(data, "configurar_controle_nos_emuladores", PAD_SETUPS)
        self.big_picture = self._one_of(data, "big_picture_nos_emuladores", BIG_PICTURES)
        self.guide_use = self._one_of(data, "botao_central", GUIDE_USES)
        self.home_page = self._one_of(data, "pagina_inicial", HOME_PAGES)
        quick = data.get("emuladores_no_menu_dos_jogos")
        self.quick_emulators = [str(item) for item in quick] if isinstance(quick, list) else None
        self.launcher_updates = self._one_of(data, "atualizacoes_do_sofadeck", UPDATE_USES)
        self.emulator_updates = self._one_of(data, "atualizacoes_dos_emuladores", UPDATE_USES)
        self.automatic_favorites = [str(item) for item in self._typed(data, "emuladores_favoritos_automaticos", list)]
        self.introduced = self._typed(data, "apresentacao_vista", bool)
        self.list_games = self._typed(data, "jogos_dos_emuladores_na_lista", bool)
        self.skip_setup = self._typed(data, "ir_direto_para_o_jogo", bool)
        self.direct_games = [str(item) for item in self._typed(data, "jogos_com_opcao_direta", list)]
        self.games_announced = self._typed(data, "aviso_de_jogos_visto", bool)
        self.emulator_sort = self._one_of(data, "ordem_dos_emuladores", EMULATOR_SORTS)
        self.grouping_announced = self._typed(data, "aviso_de_agrupamento_visto", bool)
        self.found_programs = [
            {"id": str(found["id"]), "arquivo": str(found["arquivo"])}
            for found in self._typed(data, "programas_encontrados", list)
            if isinstance(found, dict) and {"id", "arquivo"} <= found.keys()
        ]
        self.covers = self._one_of(data, "capas_3d", ("", *COVERS))

    def _load(self):
        try:
            data = json.loads(self.path.read_text())
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    @staticmethod
    def _typed(data, key, kind):
        value = data.get(key)
        return value if isinstance(value, kind) else kind()

    @staticmethod
    def _one_of(data, key, options, default=None):
        value = data.get(key)
        return value if value in options else default or options[0]

    @property
    def guide_opens(self):
        return self.guide_use in (GUIDE_OPENS, GUIDE_OPENS_AND_CLOSES)

    def pinned(self, key):
        return any(pin["chave"] == key for pin in self.pins)

    def pin(self, key, name, present):
        self.pins = [pin for pin in self.pins if pin["chave"] != key]
        if present:
            self.pins.append({"chave": key, "nome": name})

    def move_pin(self, key, step):
        position = next((index for index, pin in enumerate(self.pins) if pin["chave"] == key), None)
        if position is not None and 0 <= position + step < len(self.pins):
            self.pins.insert(position + step, self.pins.pop(position))

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps({
            "programas_ocultos": self.hidden_apps,
            "listas_ocultas": self.hidden_tabs,
            "listas_escolhidas": self.categories,
            "abrir_ao_iniciar": self.open_at_login,
            "abrir_ao_conectar_controle": self.open_on_connect,
            "atalho_do_controle": self.shortcut,
            "botoes_para_fechar": self.close_shortcut,
            "botoes_para_alternar": self.mode_shortcut,
            "botoes_do_menu_do_ps2": self.ps2_menu_shortcut,
            "pastas_de_jogos": self.game_folders,
            "apps_aceitos": self.accepted,
            "fixados": self.pins,
            "ordem": self.sort,
            "filtro": self.filter,
            "tamanho": self.size,
            "monitor": self.monitor,
            "sons": self.sounds,
            "animacao_de_abertura": self.opening,
            "navegar_com_analogico": self.stick,
            "layout_do_controle": self.layout,
            "configurar_controle_nos_emuladores": self.setup_pads,
            "big_picture_nos_emuladores": self.big_picture,
            "botao_central": self.guide_use,
            "pagina_inicial": self.home_page,
            "emuladores_no_menu_dos_jogos": self.quick_emulators,
            "atualizacoes_do_sofadeck": self.launcher_updates,
            "atualizacoes_dos_emuladores": self.emulator_updates,
            "emuladores_favoritos_automaticos": self.automatic_favorites,
            "apresentacao_vista": self.introduced,
            "jogos_dos_emuladores_na_lista": self.list_games,
            "ir_direto_para_o_jogo": self.skip_setup,
            "jogos_com_opcao_direta": self.direct_games,
            "aviso_de_jogos_visto": self.games_announced,
            "ordem_dos_emuladores": self.emulator_sort,
            "aviso_de_agrupamento_visto": self.grouping_announced,
            "capas_3d": self.covers,
            "programas_encontrados": self.found_programs,
        }, indent=2, ensure_ascii=False))
        os.replace(temporary, self.path)

    @staticmethod
    def toggle(items, value, present):
        if present and value not in items:
            items.append(value)
        elif not present and value in items:
            items.remove(value)
