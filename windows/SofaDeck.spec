from pathlib import Path

from PyInstaller.utils.hooks import collect_dynamic_libs

HERE = Path(SPECPATH)
CODE = HERE / "build" / "codigo"
FILES = [
    (str(path), str(path.parent.relative_to(CODE)))
    for path in (CODE / "sofadeck").rglob("*") if path.is_file() and path.suffix not in (".py", ".pyc")
]
UNUSED_LIBRARIES = ("opengl32sw", "Qt6Pdf", "Qt6VirtualKeyboard", "Qt6Quick3D", "Qt6Designer")

analysis = Analysis(
    [str(HERE / "iniciar.py")],
    pathex=[str(CODE)],
    binaries=collect_dynamic_libs("sdl2dll"),
    datas=FILES,
    hiddenimports=["winrt.windows.foundation", "winrt.windows.foundation.collections", "winrt.windows.storage.streams"],
    excludes=["tkinter", "unittest", "pydoc"],
)
analysis.binaries = [entry for entry in analysis.binaries if not Path(entry[0]).name.startswith(UNUSED_LIBRARIES)]
analysis.datas = [entry for entry in analysis.datas if "translations" not in Path(entry[0]).parts]

executable = EXE(
    PYZ(analysis.pure),
    analysis.scripts,
    [("X utf8", None, "OPTION")],
    exclude_binaries=True,
    name="SofaDeck",
    icon=str(CODE / "sofadeck.ico"),
    console=False,
    upx=False,
)
COLLECT(executable, analysis.binaries, analysis.datas, name="SofaDeck", upx=False)
