from __future__ import annotations

import ctypes
import os
import subprocess
import threading
import time
from ctypes import wintypes
from pathlib import Path


user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
ole32 = ctypes.OleDLL("ole32")

HRESULT = ctypes.c_long
ULONG_PTR = ctypes.c_size_t

WM_HOTKEY = 0x0312
WM_APPCOMMAND = 0x0319
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_APP = 0x8000
WM_APP_RELOAD = WM_APP + 1
WM_APP_STOP = WM_APP + 2

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

SW_SHOW = 5
SW_MINIMIZE = 6
SW_RESTORE = 9

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000

CLSCTX_ALL = 23
COINIT_APARTMENTTHREADED = 0x2
S_OK = 0
S_FALSE = 1
RPC_E_CHANGED_MODE = ctypes.c_long(0x80010106).value

APPCOMMAND_MEDIA_NEXTTRACK = 11
APPCOMMAND_MEDIA_PREVIOUSTRACK = 12
APPCOMMAND_MEDIA_PLAY_PAUSE = 14

VK_MEDIA_NEXT_TRACK = 0xB0
VK_MEDIA_PREV_TRACK = 0xB1
VK_MEDIA_PLAY_PAUSE = 0xB3
VK_KEY_K = 0x4B

TARGET_EXECUTABLE_NAMES = (
    "\u042f\u043d\u0434\u0435\u043a\u0441 \u041c\u0443\u0437\u044b\u043a\u0430.exe",
    "YandexMusic.exe",
)
DEFAULT_INSTALL_DIR = Path(
    os.environ.get(
        "LOCALAPPDATA",
        str(Path.home() / "AppData" / "Local"),
    )
) / "Programs" / "YandexMusic"

ACTION_IDS = {
    "toggle_window": 1,
    "volume_up": 2,
    "volume_down": 3,
    "next_track": 4,
    "previous_track": 5,
    "toggle_playback": 6,
}
ACTION_COOLDOWNS = {
    "volume_up": 0.5,
    "volume_down": 0.5,
}

MODIFIER_PREFIXES = (
    ("CTRL", MOD_CONTROL),
    ("ALT", MOD_ALT),
    ("SHIFT", MOD_SHIFT),
    ("WIN", MOD_WIN),
)

PRIMARY_KEY_MAP = {
    "PGUP": 0x21,
    "PGDN": 0x22,
    "END": 0x23,
    "HOME": 0x24,
    "ARROWLEFT": 0x25,
    "ARROWUP": 0x26,
    "ARROWRIGHT": 0x27,
    "ARROWDOWN": 0x28,
    "SPACE": 0x20,
    "TAB": 0x09,
    "ENTER": 0x0D,
    "BACKSPACE": 0x08,
    "ESC": 0x1B,
    "INSERT": 0x2D,
    "DELETE": 0x2E,
    "NUMPAD*": 0x6A,
    "NUMPAD+": 0x6B,
    "NUMPAD-": 0x6D,
    "NUMPAD/": 0x6F,
    "NUMPAD.": 0x6E,
    "`": 0xC0,
    "-": 0xBD,
    "=": 0xBB,
    "[": 0xDB,
    "]": 0xDD,
    "\\": 0xDC,
    ";": 0xBA,
    "'": 0xDE,
    ",": 0xBC,
    ".": 0xBE,
    "/": 0xBF,
}

for index in range(10):
    PRIMARY_KEY_MAP[f"NUMPAD{index}"] = 0x60 + index

for index in range(1, 25):
    PRIMARY_KEY_MAP[f"F{index}"] = 0x6F + index


class GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", wintypes.DWORD),
        ("Data2", wintypes.WORD),
        ("Data3", wintypes.WORD),
        ("Data4", ctypes.c_ubyte * 8),
    ]


class MSG(ctypes.Structure):
    _fields_ = [
        ("hwnd", wintypes.HWND),
        ("message", wintypes.UINT),
        ("wParam", wintypes.WPARAM),
        ("lParam", wintypes.LPARAM),
        ("time", wintypes.DWORD),
        ("pt", wintypes.POINT),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class INPUT_UNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [
        ("type", wintypes.DWORD),
        ("value", INPUT_UNION),
    ]


WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
user32.RegisterHotKey.restype = wintypes.BOOL
user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
user32.UnregisterHotKey.restype = wintypes.BOOL
user32.PeekMessageW.argtypes = [ctypes.POINTER(MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT, wintypes.UINT]
user32.PeekMessageW.restype = wintypes.BOOL
user32.GetMessageW.argtypes = [ctypes.POINTER(MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
user32.GetMessageW.restype = ctypes.c_int
user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.PostThreadMessageW.restype = wintypes.BOOL
user32.EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]
user32.EnumWindows.restype = wintypes.BOOL
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.GetWindowThreadProcessId.restype = wintypes.DWORD
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.IsWindowVisible.restype = wintypes.BOOL
user32.IsIconic.argtypes = [wintypes.HWND]
user32.IsIconic.restype = wintypes.BOOL
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.ShowWindow.restype = wintypes.BOOL
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.SetForegroundWindow.restype = wintypes.BOOL
user32.BringWindowToTop.argtypes = [wintypes.HWND]
user32.BringWindowToTop.restype = wintypes.BOOL
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
user32.GetWindowTextLengthW.restype = ctypes.c_int
user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.PostMessageW.restype = wintypes.BOOL
user32.MapVirtualKeyW.argtypes = [wintypes.UINT, wintypes.UINT]
user32.MapVirtualKeyW.restype = wintypes.UINT
user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
user32.SendInput.restype = wintypes.UINT

kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.QueryFullProcessImageNameW.argtypes = [
    wintypes.HANDLE,
    wintypes.DWORD,
    wintypes.LPWSTR,
    ctypes.POINTER(wintypes.DWORD),
]
kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.CloseHandle.restype = wintypes.BOOL
kernel32.GetCurrentThreadId.restype = wintypes.DWORD

ole32.CLSIDFromString.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(GUID)]
ole32.CLSIDFromString.restype = HRESULT
ole32.CoInitializeEx.argtypes = [ctypes.c_void_p, wintypes.DWORD]
ole32.CoInitializeEx.restype = HRESULT
ole32.CoUninitialize.argtypes = []
ole32.CoCreateInstance.argtypes = [
    ctypes.POINTER(GUID),
    ctypes.c_void_p,
    wintypes.DWORD,
    ctypes.POINTER(GUID),
    ctypes.POINTER(ctypes.c_void_p),
]
ole32.CoCreateInstance.restype = HRESULT


def _guid(value: str) -> GUID:
    guid = GUID()
    result = ole32.CLSIDFromString(value, ctypes.byref(guid))
    if result < 0:
        raise OSError(f"CLSIDFromString failed for {value}: 0x{result & 0xFFFFFFFF:08X}")
    return guid


CLSID_MMDEVICE_ENUMERATOR = _guid("{BCDE0395-E52F-467C-8E3D-C4579291692E}")
IID_IMMDEVICE_ENUMERATOR = _guid("{A95664D2-9614-4F35-A746-DE8DB63617E6}")
IID_IAUDIO_SESSION_MANAGER2 = _guid("{77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F}")
IID_IAUDIO_SESSION_CONTROL2 = _guid("{BFB7FF88-7239-4FC9-8FA2-07C950BE9C6D}")
IID_ISIMPLE_AUDIO_VOLUME = _guid("{87CE5498-68D6-44E5-9215-6DA47EF883D8}")


def _normalize_path(path: str | Path | None) -> str:
    if not path:
        return ""
    try:
        return os.path.normcase(os.path.abspath(os.fspath(path)))
    except OSError:
        return os.path.normcase(os.fspath(path))


def _virtual_key_from_name(key_name: str) -> int | None:
    if not isinstance(key_name, str):
        return None

    normalized = key_name.strip().upper()
    if not normalized:
        return None

    if normalized in PRIMARY_KEY_MAP:
        return PRIMARY_KEY_MAP[normalized]

    if len(normalized) == 1 and "A" <= normalized <= "Z":
        return ord(normalized)

    if len(normalized) == 1 and normalized.isdigit():
        return ord(normalized)

    return None


def parse_hotkey_binding(binding: str) -> tuple[int, int] | None:
    if not isinstance(binding, str):
        return None

    remaining = binding.strip()
    if not remaining:
        return None

    modifiers = 0
    while remaining:
        upper_remaining = remaining.upper()
        matched_prefix = None

        for prefix, flag in MODIFIER_PREFIXES:
            token = f"{prefix}+"
            if upper_remaining.startswith(token):
                modifiers |= flag
                matched_prefix = token
                break

        if not matched_prefix:
            break

        remaining = remaining[len(matched_prefix):].strip()

    virtual_key = _virtual_key_from_name(remaining)
    if virtual_key is None:
        return None

    return modifiers | MOD_NOREPEAT, virtual_key


def _check_hresult(result: int, action: str) -> None:
    if result < 0:
        raise OSError(f"{action} failed: 0x{result & 0xFFFFFFFF:08X}")


def _com_call(interface: ctypes.c_void_p, index: int, restype, argtypes, *args):
    vtable = ctypes.cast(interface, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    address = ctypes.cast(vtable[index], ctypes.c_void_p).value
    if not address:
        raise OSError(f"COM method {index} is not available")
    prototype = ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *argtypes)
    function = prototype(address)
    return function(interface, *args)


def _release(interface: ctypes.c_void_p | None) -> None:
    if interface:
        _com_call(interface, 2, wintypes.ULONG, [])


def _query_interface(interface: ctypes.c_void_p, iid: GUID) -> ctypes.c_void_p:
    target = ctypes.c_void_p()
    result = _com_call(
        interface,
        0,
        HRESULT,
        [ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p)],
        ctypes.byref(iid),
        ctypes.byref(target),
    )
    _check_hresult(result, "QueryInterface")
    return target


class _COMScope:
    def __init__(self):
        self._needs_uninitialize = False

    def __enter__(self):
        result = ole32.CoInitializeEx(None, COINIT_APARTMENTTHREADED)
        if result in (S_OK, S_FALSE):
            self._needs_uninitialize = True
            return self
        if result == RPC_E_CHANGED_MODE:
            return self
        _check_hresult(result, "CoInitializeEx")
        return self

    def __exit__(self, exc_type, exc, exc_tb):
        if self._needs_uninitialize:
            ole32.CoUninitialize()


def _process_image_path(process_id: int) -> str:
    process_handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, process_id)
    if not process_handle:
        return ""

    try:
        buffer_size = wintypes.DWORD(32768)
        buffer = ctypes.create_unicode_buffer(buffer_size.value)
        if not kernel32.QueryFullProcessImageNameW(process_handle, 0, buffer, ctypes.byref(buffer_size)):
            return ""
        return buffer.value
    finally:
        kernel32.CloseHandle(process_handle)


def _send_virtual_key(virtual_key: int) -> bool:
    inputs = (INPUT * 2)()
    inputs[0].type = INPUT_KEYBOARD
    inputs[0].value.ki = KEYBDINPUT(wVk=virtual_key, wScan=0, dwFlags=0, time=0, dwExtraInfo=0)
    inputs[1].type = INPUT_KEYBOARD
    inputs[1].value.ki = KEYBDINPUT(
        wVk=virtual_key,
        wScan=0,
        dwFlags=KEYEVENTF_KEYUP,
        time=0,
        dwExtraInfo=0,
    )
    return user32.SendInput(2, inputs, ctypes.sizeof(INPUT)) == 2


def _wait_until(predicate, timeout: float = 5.0, step: float = 0.1):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(step)
    return predicate()


class YandexMusicController:
    def __init__(self, install_dir: str | Path | None = None, executable_hint: str | Path | None = None):
        self.install_dir = Path(install_dir) if install_dir else DEFAULT_INSTALL_DIR
        self.executable_hint = Path(executable_hint) if executable_hint else None
        self._candidate_names = {name.casefold() for name in TARGET_EXECUTABLE_NAMES}
        self._normalized_install_dir = _normalize_path(self.install_dir)
        self.executable_path = self._resolve_executable_path()
        self._normalized_executable_path = _normalize_path(self.executable_path)

    def execute(self, action_id: str) -> bool:
        try:
            if action_id == "toggle_window":
                return self.toggle_window()
            if action_id == "volume_up":
                return self.adjust_volume(0.01)
            if action_id == "volume_down":
                return self.adjust_volume(-0.01)
            if action_id == "next_track":
                return self.send_media_command(APPCOMMAND_MEDIA_NEXTTRACK, VK_MEDIA_NEXT_TRACK)
            if action_id == "previous_track":
                return self.send_media_command(APPCOMMAND_MEDIA_PREVIOUSTRACK, VK_MEDIA_PREV_TRACK)
            if action_id == "toggle_playback":
                return self.toggle_playback()
        except Exception as error:
            print(f"[hotkeys] {action_id}: {error}")
        return False

    def _resolve_executable_path(self) -> Path:
        explicit_hint = self.executable_hint
        if explicit_hint:
            if explicit_hint.is_file():
                return explicit_hint
            if explicit_hint.is_dir():
                candidate = self._find_executable_in_directory(explicit_hint)
                if candidate:
                    self.install_dir = explicit_hint
                    self._normalized_install_dir = _normalize_path(explicit_hint)
                    return candidate

        candidate = self._find_executable_in_directory(self.install_dir)
        if candidate:
            return candidate

        candidate = self._find_executable_in_directory(DEFAULT_INSTALL_DIR)
        if candidate:
            self.install_dir = DEFAULT_INSTALL_DIR
            self._normalized_install_dir = _normalize_path(DEFAULT_INSTALL_DIR)
            return candidate

        return self.install_dir / TARGET_EXECUTABLE_NAMES[0]

    def _find_executable_in_directory(self, directory: Path) -> Path | None:
        try:
            if not directory.exists() or not directory.is_dir():
                return None
        except OSError:
            return None

        for executable_name in TARGET_EXECUTABLE_NAMES:
            candidate = directory / executable_name
            try:
                if candidate.exists():
                    return candidate
            except OSError:
                continue

        try:
            for candidate in directory.glob("*.exe"):
                if candidate.name.casefold().startswith("uninstall"):
                    continue
                return candidate
        except OSError:
            return None

        return None

    def launch(self) -> bool:
        executable_path = self._resolve_executable_path()
        try:
            exists = executable_path.exists()
        except OSError:
            exists = False

        if not exists:
            return False

        subprocess.Popen([str(executable_path)], cwd=str(executable_path.parent))
        self.executable_path = executable_path
        self._normalized_executable_path = _normalize_path(executable_path)
        return True

    def ensure_window(self, timeout: float = 5.0) -> int | None:
        window_handle = self.find_window()
        if window_handle:
            return window_handle

        if not self.launch():
            return None

        return _wait_until(self.find_window, timeout=timeout, step=0.1)

    def toggle_window(self) -> bool:
        window_handle = self.find_window()
        if not window_handle:
            return self.launch()

        if user32.IsIconic(window_handle):
            return self._restore_window(window_handle)

        foreground_window = user32.GetForegroundWindow()
        if foreground_window == window_handle:
            return bool(user32.ShowWindow(window_handle, SW_MINIMIZE))

        return self._restore_window(window_handle)

    def _restore_window(self, window_handle: int) -> bool:
        user32.ShowWindow(window_handle, SW_RESTORE)
        user32.ShowWindow(window_handle, SW_SHOW)
        user32.BringWindowToTop(window_handle)
        return bool(user32.SetForegroundWindow(window_handle))

    def find_window(self) -> int | None:
        matches = []

        @WNDENUMPROC
        def callback(window_handle, _):
            process_id = wintypes.DWORD()
            user32.GetWindowThreadProcessId(window_handle, ctypes.byref(process_id))
            if not process_id.value or not self._matches_process_id(process_id.value):
                return True

            visible = bool(user32.IsWindowVisible(window_handle))
            minimized = bool(user32.IsIconic(window_handle))
            title_length = user32.GetWindowTextLengthW(window_handle)
            score = (100 if visible else 0) + (10 if title_length else 0) + (1 if minimized else 0)
            matches.append((score, int(window_handle)))
            return True

        user32.EnumWindows(callback, 0)

        if not matches:
            return None

        matches.sort(key=lambda item: item[0], reverse=True)
        return matches[0][1]

    def _matches_process_id(self, process_id: int) -> bool:
        image_path = _process_image_path(process_id)
        if not image_path:
            return False
        return self._matches_image_path(image_path)

    def _matches_image_path(self, image_path: str | Path) -> bool:
        normalized_path = _normalize_path(image_path)
        if normalized_path and normalized_path == self._normalized_executable_path:
            return True

        try:
            candidate_path = Path(image_path)
        except TypeError:
            return False

        if candidate_path.name.casefold() in self._candidate_names:
            return True

        return _normalize_path(candidate_path.parent) == self._normalized_install_dir

    def send_media_command(self, command_id: int, fallback_virtual_key: int) -> bool:
        window_handle = self.ensure_window(timeout=3.0)
        if window_handle and user32.PostMessageW(window_handle, WM_APPCOMMAND, window_handle, command_id << 16):
            return True
        return _send_virtual_key(fallback_virtual_key)

    def send_shortcut_key(self, virtual_key: int) -> bool:
        window_handle = self.ensure_window()
        if not window_handle:
            return False

        scan_code = user32.MapVirtualKeyW(virtual_key, 0)
        keydown_lparam = 1 | (scan_code << 16)
        keyup_lparam = 1 | (scan_code << 16) | (1 << 30) | (1 << 31)

        sent_down = bool(user32.PostMessageW(window_handle, WM_KEYDOWN, virtual_key, keydown_lparam))
        sent_up = bool(user32.PostMessageW(window_handle, WM_KEYUP, virtual_key, keyup_lparam))
        return sent_down and sent_up

    def toggle_playback(self) -> bool:
        return self.send_shortcut_key(VK_KEY_K)

    def adjust_volume(self, delta: float) -> bool:
        changed = self._adjust_volume_once(delta)
        if changed:
            return True

        if not self.ensure_window(timeout=3.0):
            return False

        deadline = time.monotonic() + 3.0
        while time.monotonic() < deadline:
            time.sleep(0.25)
            changed = self._adjust_volume_once(delta)
            if changed:
                return True

        return False

    def _adjust_volume_once(self, delta: float) -> bool:
        self.executable_path = self._resolve_executable_path()
        self._normalized_executable_path = _normalize_path(self.executable_path)
        changed = False

        with _COMScope():
            device_enumerator = ctypes.c_void_p()
            device = ctypes.c_void_p()
            session_manager = ctypes.c_void_p()
            session_enumerator = ctypes.c_void_p()

            try:
                result = ole32.CoCreateInstance(
                    ctypes.byref(CLSID_MMDEVICE_ENUMERATOR),
                    None,
                    CLSCTX_ALL,
                    ctypes.byref(IID_IMMDEVICE_ENUMERATOR),
                    ctypes.byref(device_enumerator),
                )
                _check_hresult(result, "CoCreateInstance")

                result = _com_call(
                    device_enumerator,
                    4,
                    HRESULT,
                    [ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)],
                    0,
                    1,
                    ctypes.byref(device),
                )
                _check_hresult(result, "IMMDeviceEnumerator.GetDefaultAudioEndpoint")

                result = _com_call(
                    device,
                    3,
                    HRESULT,
                    [ctypes.POINTER(GUID), wintypes.DWORD, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)],
                    ctypes.byref(IID_IAUDIO_SESSION_MANAGER2),
                    CLSCTX_ALL,
                    None,
                    ctypes.byref(session_manager),
                )
                _check_hresult(result, "IMMDevice.Activate")

                result = _com_call(
                    session_manager,
                    5,
                    HRESULT,
                    [ctypes.POINTER(ctypes.c_void_p)],
                    ctypes.byref(session_enumerator),
                )
                _check_hresult(result, "IAudioSessionManager2.GetSessionEnumerator")

                session_count = ctypes.c_int()
                result = _com_call(
                    session_enumerator,
                    3,
                    HRESULT,
                    [ctypes.POINTER(ctypes.c_int)],
                    ctypes.byref(session_count),
                )
                _check_hresult(result, "IAudioSessionEnumerator.GetCount")

                path_cache = {}
                for index in range(session_count.value):
                    session_control = ctypes.c_void_p()
                    session_control2 = ctypes.c_void_p()
                    simple_volume = ctypes.c_void_p()

                    try:
                        result = _com_call(
                            session_enumerator,
                            4,
                            HRESULT,
                            [ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)],
                            index,
                            ctypes.byref(session_control),
                        )
                        _check_hresult(result, "IAudioSessionEnumerator.GetSession")

                        session_control2 = _query_interface(session_control, IID_IAUDIO_SESSION_CONTROL2)

                        process_id = wintypes.DWORD()
                        result = _com_call(
                            session_control2,
                            14,
                            HRESULT,
                            [ctypes.POINTER(wintypes.DWORD)],
                            ctypes.byref(process_id),
                        )
                        _check_hresult(result, "IAudioSessionControl2.GetProcessId")

                        if not process_id.value:
                            continue

                        if process_id.value not in path_cache:
                            path_cache[process_id.value] = self._matches_process_id(process_id.value)

                        if not path_cache[process_id.value]:
                            continue

                        simple_volume = _query_interface(session_control, IID_ISIMPLE_AUDIO_VOLUME)

                        current_level = ctypes.c_float()
                        result = _com_call(
                            simple_volume,
                            4,
                            HRESULT,
                            [ctypes.POINTER(ctypes.c_float)],
                            ctypes.byref(current_level),
                        )
                        _check_hresult(result, "ISimpleAudioVolume.GetMasterVolume")

                        next_level = max(0.0, min(1.0, current_level.value + delta))
                        result = _com_call(
                            simple_volume,
                            3,
                            HRESULT,
                            [ctypes.c_float, ctypes.c_void_p],
                            ctypes.c_float(next_level),
                            None,
                        )
                        _check_hresult(result, "ISimpleAudioVolume.SetMasterVolume")
                        changed = True
                    finally:
                        _release(simple_volume)
                        _release(session_control2)
                        _release(session_control)
            finally:
                _release(session_enumerator)
                _release(session_manager)
                _release(device)
                _release(device_enumerator)

        return changed


class GlobalHotkeyManager:
    def __init__(self, controller: YandexMusicController):
        self.controller = controller
        self._thread = None
        self._thread_id = 0
        self._ready = threading.Event()
        self._lock = threading.RLock()
        self._pending_bindings = {}
        self._registered_actions = {}
        self._registration_errors = {}
        self._last_trigger_at = {}

    def start(self, bindings: dict[str, str]) -> None:
        with self._lock:
            self._pending_bindings = dict(bindings or {})
            if self._thread and self._thread.is_alive():
                self._post_message(WM_APP_RELOAD)
                return

            self._thread_id = 0
            self._ready.clear()
            self._thread = threading.Thread(target=self._message_loop, name="YandexMusicHotkeys", daemon=True)
            self._thread.start()

        self._ready.wait(3)

    def update_bindings(self, bindings: dict[str, str]) -> None:
        with self._lock:
            self._pending_bindings = dict(bindings or {})
        self._post_message(WM_APP_RELOAD)

    def stop(self) -> None:
        self._post_message(WM_APP_STOP)
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.5)
        self._thread = None
        self._thread_id = 0
        self._ready.clear()

    def snapshot(self) -> dict[str, dict[str, str]]:
        with self._lock:
            return {
                "active": dict(self._registered_actions),
                "errors": dict(self._registration_errors),
            }

    def _post_message(self, message: int) -> None:
        if not self._ready.wait(1):
            return
        if self._thread_id:
            user32.PostThreadMessageW(self._thread_id, message, 0, 0)

    def _message_loop(self) -> None:
        self._thread_id = kernel32.GetCurrentThreadId()
        message = MSG()
        user32.PeekMessageW(ctypes.byref(message), None, 0, 0, 0)
        self._ready.set()
        self._reload_registrations()

        while True:
            result = user32.GetMessageW(ctypes.byref(message), None, 0, 0)
            if result <= 0:
                break

            if message.message == WM_HOTKEY:
                action_id = self._registered_actions.get(int(message.wParam))
                if action_id:
                    self._dispatch(action_id)
            elif message.message == WM_APP_RELOAD:
                self._reload_registrations()
            elif message.message == WM_APP_STOP:
                break

        self._unregister_all()
        self._thread_id = 0
        self._ready.clear()

    def _reload_registrations(self) -> None:
        self._unregister_all()

        with self._lock:
            bindings = dict(self._pending_bindings)
            self._registration_errors = {}

        for action_id, binding in bindings.items():
            hotkey_id = ACTION_IDS.get(action_id)
            if not hotkey_id:
                continue

            parsed = parse_hotkey_binding(binding)
            if not parsed:
                self._registration_errors[action_id] = "unsupported"
                continue

            modifiers, virtual_key = parsed
            if action_id in {"volume_up", "volume_down"}:
                modifiers &= ~MOD_NOREPEAT
            if not user32.RegisterHotKey(None, hotkey_id, modifiers, virtual_key):
                error_code = ctypes.get_last_error()
                self._registration_errors[action_id] = f"win32:{error_code}"
                continue

            self._registered_actions[hotkey_id] = action_id

    def _unregister_all(self) -> None:
        for hotkey_id in list(self._registered_actions):
            user32.UnregisterHotKey(None, hotkey_id)
        self._registered_actions.clear()

    def _dispatch(self, action_id: str) -> None:
        cooldown = ACTION_COOLDOWNS.get(action_id, 0.0)
        now = time.monotonic()
        last_trigger = self._last_trigger_at.get(action_id, 0.0)
        if cooldown and now - last_trigger < cooldown:
            return

        self._last_trigger_at[action_id] = now
        self.controller.execute(action_id)
