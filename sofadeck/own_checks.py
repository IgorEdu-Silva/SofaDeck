from . import duckstation, rpcs3, update_record
from .pad_files import line_end, read_text, replace_value, section_values, with_setting, write_text

TURNED_OFF = "verificacoes_desligadas"


def places():
    return {
        "org.duckstation.DuckStation": ("duckstation", duckstation.CONFIG, "AutoUpdater", "CheckAtStartup", False),
        "rpcs3": ("rpcs3", rpcs3.HOME / "GuiConfigs" / "CurrentSettings.ini", "Meta", "checkUpdateStart", True),
    }


def turn_off(key):
    if key not in places():
        return
    owner, path, section, name, creates = places()[key]
    if not path.is_file() and not (creates and path.parent.parent.is_dir()):
        return
    text = read_text(path)
    lines = text.splitlines()
    changed = with_setting(lines, section, name, "false", ("true", "1"))
    if changed != lines:
        write_text(path, line_end(text).join(changed) + line_end(text), owner)
        update_record.remember(TURNED_OFF, **{key: True})


def restore():
    for key, turned_off in update_record.entry(TURNED_OFF).items():
        if not turned_off or key not in places():
            continue
        owner, path, section, name, _ = places()[key]
        text = read_text(path)
        lines = text.splitlines()
        if dict(section_values(lines, section)).get(name) == "false":
            write_text(path, line_end(text).join(replace_value(lines, section, name, "true")) + line_end(text), owner)
        update_record.remember(TURNED_OFF, **{key: False})
