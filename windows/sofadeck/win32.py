import ctypes
import os
from ctypes import wintypes as w
from pathlib import PureWindowsPath

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32")
dwmapi = ctypes.WinDLL("dwmapi")

EnumCallback = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)

GWL_STYLE = -16
GWL_EXSTYLE = -20
GW_OWNER = 4
GA_ROOTOWNER = 3
WS_CAPTION = 0x00C00000
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_APPWINDOW = 0x00040000
DWMWA_CLOAKED = 14
SW_MAXIMIZE = 3
SW_SHOWNOACTIVATE = 4
SW_SHOWMINNOACTIVE = 7
SW_RESTORE = 9
WM_CLOSE = 0x0010
WM_QUERYENDSESSION = 0x0011
WM_ENDSESSION = 0x0016
SMTO_ABORTIFHUNG = 0x0002
END_LIMIT = 4000
SW_HIDE = 0
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SWP_ASYNCWINDOWPOS = 0x4000
MONITOR_NEAREST = 2
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
SNAPSHOT_PROCESSES = 0x2
INVALID_HANDLE = ctypes.c_void_p(-1).value
ALREADY_EXISTS = 183
INPUT_MOUSE = 0
INPUT_KEYBOARD = 1


class MonitorInfo(ctypes.Structure):
    _fields_ = [("size", w.DWORD), ("area", w.RECT), ("work", w.RECT), ("flags", w.DWORD)]


class ProcessEntry(ctypes.Structure):
    _fields_ = [
        ("size", w.DWORD), ("usage", w.DWORD), ("pid", w.DWORD), ("heap", ctypes.c_size_t), ("module", w.DWORD),
        ("threads", w.DWORD), ("parent", w.DWORD), ("priority", w.LONG), ("flags", w.DWORD), ("name", w.WCHAR * 260),
    ]


class MouseInput(ctypes.Structure):
    _fields_ = [
        ("x", w.LONG), ("y", w.LONG), ("data", w.DWORD), ("flags", w.DWORD), ("time", w.DWORD), ("extra", ctypes.c_size_t),
    ]


class KeyboardInput(ctypes.Structure):
    _fields_ = [("key", w.WORD), ("scan", w.WORD), ("flags", w.DWORD), ("time", w.DWORD), ("extra", ctypes.c_size_t)]


class InputContent(ctypes.Union):
    _fields_ = [("mouse", MouseInput), ("keyboard", KeyboardInput)]


class Input(ctypes.Structure):
    _fields_ = [("kind", w.DWORD), ("content", InputContent)]


def declare(function, result, *arguments):
    function.restype = result
    function.argtypes = arguments


declare(user32.EnumWindows, w.BOOL, EnumCallback, w.LPARAM)
declare(user32.EnumChildWindows, w.BOOL, w.HWND, EnumCallback, w.LPARAM)
declare(user32.IsWindowVisible, w.BOOL, w.HWND)
declare(user32.IsIconic, w.BOOL, w.HWND)
declare(user32.IsZoomed, w.BOOL, w.HWND)
declare(user32.GetWindow, w.HWND, w.HWND, w.UINT)
declare(user32.GetAncestor, w.HWND, w.HWND, w.UINT)
declare(user32.GetWindowLongW, w.LONG, w.HWND, ctypes.c_int)
declare(user32.GetWindowTextW, ctypes.c_int, w.HWND, w.LPWSTR, ctypes.c_int)
declare(user32.GetClassNameW, ctypes.c_int, w.HWND, w.LPWSTR, ctypes.c_int)
declare(user32.GetWindowRect, w.BOOL, w.HWND, ctypes.POINTER(w.RECT))
declare(user32.GetWindowThreadProcessId, w.DWORD, w.HWND, ctypes.POINTER(w.DWORD))
declare(user32.GetForegroundWindow, w.HWND)
declare(user32.SetForegroundWindow, w.BOOL, w.HWND)
declare(user32.IsHungAppWindow, w.BOOL, w.HWND)
declare(user32.AttachThreadInput, w.BOOL, w.DWORD, w.DWORD, w.BOOL)
declare(kernel32.GetCurrentThreadId, w.DWORD)
declare(user32.ShowWindowAsync, w.BOOL, w.HWND, ctypes.c_int)
declare(user32.PostMessageW, w.BOOL, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
declare(
    user32.SendMessageTimeoutW, w.LPARAM, w.HWND, w.UINT, w.WPARAM, w.LPARAM, w.UINT, w.UINT, ctypes.POINTER(ctypes.c_size_t))
declare(user32.SetWindowPos, w.BOOL, w.HWND, w.HWND, *[ctypes.c_int] * 4, w.UINT)
declare(user32.MonitorFromWindow, w.HMONITOR, w.HWND, w.DWORD)
declare(user32.MonitorFromPoint, w.HMONITOR, w.POINT, w.DWORD)
declare(user32.GetMonitorInfoW, w.BOOL, w.HMONITOR, ctypes.POINTER(MonitorInfo))
declare(user32.GetCursorPos, w.BOOL, ctypes.POINTER(w.POINT))
declare(user32.SetCursorPos, w.BOOL, ctypes.c_int, ctypes.c_int)
declare(user32.SendInput, w.UINT, w.UINT, ctypes.POINTER(Input), ctypes.c_int)
declare(user32.MapVirtualKeyW, w.UINT, w.UINT, w.UINT)
declare(user32.DestroyIcon, w.BOOL, w.HICON)
declare(
    user32.PrivateExtractIconsW, w.UINT, w.LPCWSTR, *[ctypes.c_int] * 3, ctypes.POINTER(w.HICON), ctypes.POINTER(w.UINT),
    w.UINT, w.UINT)
declare(gdi32.DeleteObject, w.BOOL, w.HGDIOBJ)
declare(kernel32.OpenProcess, w.HANDLE, w.DWORD, w.BOOL, w.DWORD)
declare(kernel32.CloseHandle, w.BOOL, w.HANDLE)
declare(kernel32.QueryFullProcessImageNameW, w.BOOL, w.HANDLE, w.DWORD, w.LPWSTR, ctypes.POINTER(w.DWORD))
declare(kernel32.CreateMutexW, w.HANDLE, w.LPVOID, w.BOOL, w.LPCWSTR)
declare(kernel32.CreateToolhelp32Snapshot, w.HANDLE, w.DWORD, w.DWORD)
declare(kernel32.Process32FirstW, w.BOOL, w.HANDLE, ctypes.POINTER(ProcessEntry))
declare(kernel32.Process32NextW, w.BOOL, w.HANDLE, ctypes.POINTER(ProcessEntry))
declare(kernel32.SetDllDirectoryW, w.BOOL, w.LPCWSTR)
declare(dwmapi.DwmGetWindowAttribute, ctypes.c_long, w.HWND, w.DWORD, w.LPVOID, w.DWORD)

application_id = getattr(kernel32, "GetApplicationUserModelId", None)
if application_id:
    declare(application_id, w.LONG, w.HANDLE, ctypes.POINTER(w.UINT), w.LPWSTR)


def collect(enumerate_windows):
    found = []

    def add(handle, _):
        found.append(handle)
        return True

    enumerate_windows(EnumCallback(add), 0)
    return found


def top_level_windows():
    return collect(user32.EnumWindows)


def child_windows(handle):
    return collect(lambda callback, value: user32.EnumChildWindows(handle, callback, value))


def text_of(function, handle, size=512):
    content = ctypes.create_unicode_buffer(size)
    function(handle, content, size)
    return content.value


def title_of(handle):
    return text_of(user32.GetWindowTextW, handle)


def class_of(handle):
    return text_of(user32.GetClassNameW, handle)


def process_of(handle):
    pid = w.DWORD()
    user32.GetWindowThreadProcessId(handle, ctypes.byref(pid))
    return pid.value


def area_of(handle):
    area = w.RECT()
    user32.GetWindowRect(handle, ctypes.byref(area))
    return area


def monitor_area(monitor):
    info = MonitorInfo(size=ctypes.sizeof(MonitorInfo))
    user32.GetMonitorInfoW(monitor, ctypes.byref(info))
    return info.area


def cloaked(handle):
    value = w.DWORD()
    failed = dwmapi.DwmGetWindowAttribute(handle, DWMWA_CLOAKED, ctypes.byref(value), ctypes.sizeof(value))
    return not failed and value.value != 0


def program_of(pid):
    process = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not process:
        return "", ""
    try:
        path = ctypes.create_unicode_buffer(32768)
        size = w.DWORD(len(path))
        found = kernel32.QueryFullProcessImageNameW(process, 0, path, ctypes.byref(size))
        package = ctypes.create_unicode_buffer(1024)
        length = w.UINT(len(package))
        packaged = application_id and application_id(process, ctypes.byref(length), package) == 0
        return path.value if found else "", package.value if packaged else ""
    finally:
        kernel32.CloseHandle(process)


def processes():
    snapshot = kernel32.CreateToolhelp32Snapshot(SNAPSHOT_PROCESSES, 0)
    if snapshot == INVALID_HANDLE:
        return
    try:
        entry = ProcessEntry(size=ctypes.sizeof(ProcessEntry))
        more = kernel32.Process32FirstW(snapshot, ctypes.byref(entry))
        while more:
            yield entry.pid, entry.name
            more = kernel32.Process32NextW(snapshot, ctypes.byref(entry))
    finally:
        kernel32.CloseHandle(snapshot)


def is_running(name):
    return any(found.lower() == name for _, found in processes())


def send(*inputs):
    user32.SendInput(len(inputs), (Input * len(inputs))(*inputs), ctypes.sizeof(Input))


def mouse_input(flags=0, data=0):
    return Input(INPUT_MOUSE, InputContent(mouse=MouseInput(data=data & 0xFFFFFFFF, flags=flags)))


def key_input(key, flags):
    scan = user32.MapVirtualKeyW(key, 0)
    return Input(INPUT_KEYBOARD, InputContent(keyboard=KeyboardInput(key=key, scan=scan, flags=flags)))


def bring_forward(handle):
    if user32.IsIconic(handle):
        user32.ShowWindowAsync(handle, SW_RESTORE)
    send(mouse_input())
    return bool(user32.SetForegroundWindow(handle)) or _bring_forward_together(handle)


def _bring_forward_together(handle):
    front = user32.GetForegroundWindow()
    if not front or user32.IsHungAppWindow(front):
        return False
    own, other = kernel32.GetCurrentThreadId(), user32.GetWindowThreadProcessId(front, None)
    if not user32.AttachThreadInput(own, other, True):
        return False
    try:
        return bool(user32.SetForegroundWindow(handle))
    finally:
        user32.AttachThreadInput(own, other, False)


def end_session(pid):
    window = next((handle for handle in top_level_windows() if process_of(handle) == pid and user32.IsWindowVisible(handle)), None)
    if not window:
        return False
    answer = ctypes.c_size_t()
    for message, value in ((WM_QUERYENDSESSION, 0), (WM_ENDSESSION, 1)):
        user32.SendMessageTimeoutW(window, message, value, 0, SMTO_ABORTIFHUNG, END_LIMIT, ctypes.byref(answer))
    return True


def stem(path):
    return PureWindowsPath(path).stem.lower()


def forget_library_folder():
    kernel32.SetDllDirectoryW(None)
    for name in list(os.environ):
        if name.startswith(("QT_", "QML", "_PYI", "PYSIDE")):
            del os.environ[name]
