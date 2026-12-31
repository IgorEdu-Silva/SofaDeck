import winreg

from . import rivals

KEY = r"Software\Microsoft\GameBar"
SETTING = "UseNexusForGameBarEnabled"


def current():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY) as opened:
            return winreg.QueryValueEx(opened, SETTING)[0]
    except FileNotFoundError:
        return None


def change(value):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, KEY) as opened:
        if value is not None:
            winreg.SetValueEx(opened, SETTING, 0, winreg.REG_DWORD, value)
            return
        try:
            winreg.DeleteValue(opened, SETTING)
        except FileNotFoundError:
            pass


def sync(wanted):
    record, value = rivals.read_record(), current()
    if wanted and value != 0:
        rivals.write_record({**record, SETTING: record.get(SETTING, value)})
        change(0)
    elif not wanted and SETTING in record:
        if value == 0:
            change(record[SETTING])
        rivals.write_record({key: kept for key, kept in record.items() if key != SETTING})
    return True
