import ctypes
import uuid
from ctypes import wintypes as w
from dataclasses import dataclass

from PySide6.QtGui import QImage

from .win32 import declare, gdi32, user32

ole32 = ctypes.WinDLL("ole32")
shell32 = ctypes.WinDLL("shell32")

SHELL_LINK = "{00021401-0000-0000-C000-000000000046}"
SHELL_LINK_W = "{000214F9-0000-0000-C000-000000000046}"
PERSIST_FILE = "{0000010B-0000-0000-C000-000000000046}"
SHELL_ITEM = "{43826D1E-E718-42EE-BC55-A1E261C37BFE}"
IMAGE_FACTORY = "{BCC18B79-BA16-442F-80C4-8A59C30C463B}"
ENUM_ITEMS = "{70629033-E363-4A28-A567-0DB78006E6D7}"
HANDLER_ENUM = "{94F60519-2850-4924-AA5A-D15E84868039}"
APPS_FOLDER = "shell:AppsFolder"
IN_PROCESS = 1
NAME_NORMAL = 0
NAME_PARSING = 0x80018001
RELEASE = 2
PATH_SIZE = 4096
ICON_LIMIT = 256


class Guid(ctypes.Structure):
    _fields_ = [("content", ctypes.c_ubyte * 16)]


def guid(text):
    return Guid.from_buffer_copy(uuid.UUID(text).bytes_le)


declare(ole32.CoInitializeEx, ctypes.c_long, ctypes.c_void_p, w.DWORD)
declare(
    ole32.CoCreateInstance, ctypes.c_long, ctypes.POINTER(Guid), ctypes.c_void_p, w.DWORD, ctypes.POINTER(Guid),
    ctypes.POINTER(ctypes.c_void_p))
declare(ole32.CoTaskMemFree, None, ctypes.c_void_p)
declare(
    shell32.SHCreateItemFromParsingName, ctypes.c_long, w.LPCWSTR, ctypes.c_void_p, ctypes.POINTER(Guid),
    ctypes.POINTER(ctypes.c_void_p))
declare(shell32.CommandLineToArgvW, ctypes.POINTER(w.LPWSTR), w.LPCWSTR, ctypes.POINTER(ctypes.c_int))


class Interface:
    def __init__(self, pointer):
        self.pointer = pointer

    def call(self, position, kinds, *arguments):
        table = ctypes.cast(self.pointer, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
        method = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *kinds)(table[position])
        return method(self.pointer, *arguments)

    def query(self, identifier):
        found = ctypes.c_void_p()
        kinds = (ctypes.POINTER(Guid), ctypes.POINTER(ctypes.c_void_p))
        if self.call(0, kinds, ctypes.byref(guid(identifier)), ctypes.byref(found)) < 0 or not found:
            return None
        return Interface(found)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.call(RELEASE, ())


class BitmapHeader(ctypes.Structure):
    _fields_ = [
        ("size", w.DWORD), ("width", w.LONG), ("height", w.LONG), ("planes", w.WORD), ("depth", w.WORD),
        ("compression", w.DWORD), ("bytes", w.DWORD), ("across", w.LONG), ("down", w.LONG), ("used", w.DWORD),
        ("important", w.DWORD), ("masks", w.DWORD * 4),
    ]


declare(user32.GetDC, w.HDC, w.HWND)
declare(user32.ReleaseDC, ctypes.c_int, w.HWND, w.HDC)
declare(
    gdi32.GetDIBits, ctypes.c_int, w.HDC, w.HBITMAP, w.UINT, w.UINT, ctypes.c_void_p, ctypes.POINTER(BitmapHeader), w.UINT)


@dataclass(frozen=True)
class Shortcut:
    target: str
    arguments: str
    directory: str
    icon: str


def start_com():
    ole32.CoInitializeEx(None, 2)


def _text(link, position, *extra):
    content = ctypes.create_unicode_buffer(PATH_SIZE)
    kinds = (w.LPWSTR, ctypes.c_int, *(kind for kind, _ in extra))
    link.call(position, kinds, content, PATH_SIZE, *(value for _, value in extra))
    return content.value


def read_shortcut(path):
    start_com()
    pointer = ctypes.c_void_p()
    failed = ole32.CoCreateInstance(
        ctypes.byref(guid(SHELL_LINK)), None, IN_PROCESS, ctypes.byref(guid(SHELL_LINK_W)), ctypes.byref(pointer))
    if failed < 0:
        return None
    with Interface(pointer) as link:
        file = link.query(PERSIST_FILE)
        if not file:
            return None
        with file:
            if file.call(5, (w.LPCWSTR, w.DWORD), str(path), 0) < 0:
                return None
        index = ctypes.c_int()
        target = _text(link, 3, (ctypes.c_void_p, None), (w.DWORD, 0))
        icon = _text(link, 16, (ctypes.POINTER(ctypes.c_int), ctypes.byref(index)))
        return Shortcut(target, _text(link, 10), _text(link, 8), f"{icon},{index.value}" if icon else "")


def split_arguments(line):
    if not line.strip():
        return []
    count = ctypes.c_int()
    parts = shell32.CommandLineToArgvW(f"programa {line}", ctypes.byref(count))
    return [parts[position] for position in range(1, count.value)]


def shell_item(name, identifier=SHELL_ITEM):
    start_com()
    pointer = ctypes.c_void_p()
    failed = shell32.SHCreateItemFromParsingName(name, None, ctypes.byref(guid(identifier)), ctypes.byref(pointer))
    return Interface(pointer) if failed >= 0 and pointer else None


def _name(item, kind):
    content = ctypes.c_void_p()
    if item.call(5, (w.DWORD, ctypes.POINTER(ctypes.c_void_p)), kind, ctypes.byref(content)) < 0 or not content:
        return ""
    try:
        return ctypes.wstring_at(content.value)
    finally:
        ole32.CoTaskMemFree(content)


def packaged_apps():
    folder = shell_item(APPS_FOLDER)
    if not folder:
        return []
    found = []
    with folder:
        items = ctypes.c_void_p()
        kinds = (ctypes.c_void_p, ctypes.POINTER(Guid), ctypes.POINTER(Guid), ctypes.POINTER(ctypes.c_void_p))
        failed = folder.call(
            3, kinds, None, ctypes.byref(guid(HANDLER_ENUM)), ctypes.byref(guid(ENUM_ITEMS)), ctypes.byref(items))
        if failed < 0 or not items:
            return []
        with Interface(items) as listing:
            while True:
                item, count = ctypes.c_void_p(), w.ULONG()
                kinds = (w.ULONG, ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(w.ULONG))
                if listing.call(3, kinds, 1, ctypes.byref(item), ctypes.byref(count)) != 0 or not count.value:
                    return found
                with Interface(item) as app:
                    identifier = _name(app, NAME_PARSING)
                    if "!" in identifier:
                        found.append((identifier, _name(app, NAME_NORMAL)))


def bitmap_image(bitmap):
    header = BitmapHeader(size=40)
    screen = user32.GetDC(None)
    try:
        gdi32.GetDIBits(screen, bitmap, 0, 0, None, ctypes.byref(header), 0)
        width, height = header.width, abs(header.height)
        if width <= 1 or height <= 1:
            return QImage()
        has_alpha = header.depth == 32
        header = BitmapHeader(size=40, width=width, height=-height, planes=1, depth=32)
        content = ctypes.create_string_buffer(width * height * 4)
        gdi32.GetDIBits(screen, bitmap, 0, height, content, ctypes.byref(header), 0)
    finally:
        user32.ReleaseDC(None, screen)
    transparent = has_alpha and any(content.raw[3::4])
    kind = QImage.Format.Format_ARGB32_Premultiplied if transparent else QImage.Format.Format_RGB32
    return QImage(content.raw, width, height, width * 4, kind).copy()


def item_image(name, size):
    item = shell_item(name, IMAGE_FACTORY)
    if not item:
        return QImage()
    with item:
        bitmap = w.HBITMAP()
        area = w.SIZE(size.width(), size.height())
        if item.call(3, (w.SIZE, ctypes.c_int, ctypes.POINTER(w.HBITMAP)), area, 0, ctypes.byref(bitmap)) < 0 or not bitmap:
            return QImage()
        try:
            return bitmap_image(bitmap)
        finally:
            gdi32.DeleteObject(bitmap)


def program_icon(path, index, size):
    icon, number = w.HICON(), w.UINT()
    side = min(ICON_LIMIT, max(size.width(), size.height()))
    found = user32.PrivateExtractIconsW(path, index, side, side, ctypes.byref(icon), ctypes.byref(number), 1, 0)
    if found in (0, 0xFFFFFFFF) or not icon:
        return QImage()
    try:
        return QImage.fromHICON(icon.value)
    finally:
        user32.DestroyIcon(icon)
