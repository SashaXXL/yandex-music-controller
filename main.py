import atexit
import json
import os
import re
import shutil
import sys
import threading
import time
from copy import deepcopy
from pathlib import Path

import eel
import win32com.client
import win32con
import win32gui

from hotkeys import GlobalHotkeyManager, YandexMusicController
from tray import SystemTrayIcon


SOURCE_DIR = Path(__file__).resolve().parent
RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", SOURCE_DIR)) if getattr(sys, "frozen", False) else SOURCE_DIR
PREFERRED_DATA_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else SOURCE_DIR
APP_TITLE = "Yandex Music Controller"
MAIN_PAGE = "main.html"
STARTUP_SHORTCUT_NAME = f"{APP_TITLE}.lnk"
START_IN_TRAY_ARG = "--start-in-tray"
START_IN_TRAY = START_IN_TRAY_ARG in sys.argv[1:]


def resolve_data_dir():
    candidates = [
        PREFERRED_DATA_DIR,
        Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))) / "Yandex Music Controller",
    ]

    for candidate in candidates:
        try:
            candidate.mkdir(parents=True, exist_ok=True)
            probe = candidate / ".write_probe"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink(missing_ok=True)
            return candidate
        except OSError:
            continue

    return PREFERRED_DATA_DIR


DATA_DIR = resolve_data_dir()
WEB_DIR = RESOURCE_DIR / "web"
ASSETS_DIR = WEB_DIR / "assets"
BINDS_FILE = DATA_DIR / "binds.json"
SETTINGS_FILE = DATA_DIR / "settings.json"

ACTIONS = [
    {
        "id": "toggle_window",
        "title": "Окно Яндекс Музыки",
        "description": "Открыть / свернуть / развернуть окно приложения",
        "default_bind": "Numpad*",
        "accent": "#ff8a5b",
    },
    {
        "id": "volume_up",
        "title": "Громкость +1%",
        "description": "Увеличить громкость Яндекс Музыки на 1% за 0.5 секунды",
        "default_bind": "Numpad+",
        "accent": "#f3b23e",
    },
    {
        "id": "volume_down",
        "title": "Громкость -1%",
        "description": "Уменьшить громкость Яндекс Музыки на 1% за 0.5 секунды",
        "default_bind": "Numpad-",
        "accent": "#5db7a5",
    },
    {
        "id": "next_track",
        "title": "Следующий трек",
        "description": "Переключить воспроизведение на следующий трек",
        "default_bind": "PgUp",
        "accent": "#6693ff",
    },
    {
        "id": "previous_track",
        "title": "Предыдущий трек",
        "description": "Вернуться к предыдущему треку",
        "default_bind": "PgDn",
        "accent": "#9f7df3",
    },
    {
        "id": "toggle_playback",
        "title": "Пауза / Воспроизведение",
        "description": "Переключить состояние play / pause",
        "default_bind": "End",
        "accent": "#ef6b8f",
    },
]

SETTINGS_SECTIONS = [
    {
        "id": "general",
        "title": "Основные",
        "description": "Размер окна, стартовое поведение и базовые параметры интерфейса.",
    },
    {
        "id": "appearance",
        "title": "Оформление",
        "description": "Светлая, темная или пользовательская тема с двумя главными цветами.",
    },
    {
        "id": "behavior",
        "title": "Поведение",
        "description": "Плотность интерфейса, анимации и отображение описаний.",
    },
    {
        "id": "shortcuts",
        "title": "Горячие клавиши",
        "description": "Правила захвата комбинаций, подсказки и быстрый сброс биндов.",
    },
]

THEME_OPTIONS = [
    {"id": "light", "title": "Светлая", "description": "Мягкая теплая палитра с чистыми карточками."},
    {"id": "dark", "title": "Темная", "description": "Контрастный режим для вечерней работы."},
    {"id": "custom", "title": "Пользовательская", "description": "Свои два основных цвета и живой градиент."},
]

CUSTOM_THEME_MODE_OPTIONS = [
    {"id": "light", "title": "Светлая база", "description": "Пользовательские цвета на светлой основе."},
    {"id": "dark", "title": "Темная база", "description": "Пользовательские цвета на темной основе."},
]

RESOLUTION_OPTIONS = [
    {"id": "920x640", "title": "Компактное", "description": "Быстрый режим для небольшого окна.", "width": 920, "height": 640},
    {"id": "1000x700", "title": "Сбалансированное", "description": "Удобный размер по умолчанию.", "width": 1000, "height": 700},
    {"id": "1120x760", "title": "Шире", "description": "Больше пространства для таблицы и настроек.", "width": 1120, "height": 760},
    {"id": "1280x820", "title": "Просторное", "description": "Максимум воздуха и крупных блоков.", "width": 1280, "height": 820},
]

RESOLUTION_MAP = {item["id"]: (item["width"], item["height"]) for item in RESOLUTION_OPTIONS}
SECTION_IDS = {section["id"] for section in SETTINGS_SECTIONS}
THEME_IDS = {option["id"] for option in THEME_OPTIONS}
CUSTOM_THEME_MODE_IDS = {option["id"] for option in CUSTOM_THEME_MODE_OPTIONS}
HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")

DEFAULT_SETTINGS = {
    "theme": "light",
    "custom_theme_mode": "light",
    "custom_colors": {
        "primary": "#ff8a5b",
        "secondary": "#6693ff",
    },
    "resolution": "1000x700",
    "ui_scale": 100,
    "compact_mode": False,
    "show_descriptions": True,
    "animations": True,
    "highlight_duplicates": True,
    "remember_settings_section": True,
    "open_settings_on_start": False,
    "launch_on_startup": False,
    "start_in_tray": True,
    "allow_combinations": True,
    "show_bind_hints": True,
    "last_section": "general",
}

ICON_ASSETS = [
    (RESOURCE_DIR / "favicon.png", ASSETS_DIR / "favicon.png"),
    (RESOURCE_DIR / "x3581823-786340619.ico", ASSETS_DIR / "app-icon.ico"),
]
YANDEX_MUSIC_INSTALL_DIR = Path(
    os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))
) / "Programs" / "YandexMusic"
HOTKEY_MANAGER = None
TRAY_ICON = None


def write_json(path, payload):
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def default_bindings():
    return {action["id"]: action["default_bind"] for action in ACTIONS}


def normalize_bool(value, fallback):
    if isinstance(value, bool):
        return value
    if value is None:
        return fallback
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"true", "1", "yes", "on"}:
            return True
        if lowered in {"false", "0", "no", "off"}:
            return False
    return bool(value)


def clamp_int(value, minimum, maximum, fallback):
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        parsed = fallback
    return max(minimum, min(maximum, parsed))


def normalize_color(value, fallback):
    if isinstance(value, str) and HEX_COLOR_RE.fullmatch(value.strip()):
        return value.strip().upper()
    return fallback


def normalize_resolution(value):
    if isinstance(value, str) and value in RESOLUTION_MAP:
        return value
    return DEFAULT_SETTINGS["resolution"]


def normalize_settings(data):
    normalized = deepcopy(DEFAULT_SETTINGS)

    if not isinstance(data, dict):
        return normalized

    theme = data.get("theme")
    if theme in THEME_IDS:
        normalized["theme"] = theme

    custom_theme_mode = data.get("custom_theme_mode")
    if custom_theme_mode in CUSTOM_THEME_MODE_IDS:
        normalized["custom_theme_mode"] = custom_theme_mode

    custom_colors = data.get("custom_colors") if isinstance(data.get("custom_colors"), dict) else {}
    normalized["custom_colors"]["primary"] = normalize_color(
        custom_colors.get("primary"),
        DEFAULT_SETTINGS["custom_colors"]["primary"],
    )
    normalized["custom_colors"]["secondary"] = normalize_color(
        custom_colors.get("secondary"),
        DEFAULT_SETTINGS["custom_colors"]["secondary"],
    )

    normalized["resolution"] = normalize_resolution(data.get("resolution"))
    normalized["ui_scale"] = clamp_int(data.get("ui_scale"), 85, 120, DEFAULT_SETTINGS["ui_scale"])

    bool_keys = [
        "compact_mode",
        "show_descriptions",
        "animations",
        "highlight_duplicates",
        "remember_settings_section",
        "open_settings_on_start",
        "launch_on_startup",
        "start_in_tray",
        "allow_combinations",
        "show_bind_hints",
    ]
    for key in bool_keys:
        normalized[key] = normalize_bool(data.get(key), DEFAULT_SETTINGS[key])

    last_section = data.get("last_section")
    if isinstance(last_section, str) and last_section in SECTION_IDS:
        normalized["last_section"] = last_section

    return normalized


def load_bindings():
    defaults = default_bindings()

    if not BINDS_FILE.exists():
        write_json(BINDS_FILE, defaults)
        return defaults

    try:
        raw_text = BINDS_FILE.read_text(encoding="utf-8").strip()
        data = json.loads(raw_text) if raw_text else {}
    except (OSError, json.JSONDecodeError):
        data = {}

    if isinstance(data, dict) and isinstance(data.get("bindings"), dict):
        data = data["bindings"]

    normalized = {}
    changed = False

    for action_id, default_bind in defaults.items():
        value = data.get(action_id, default_bind) if isinstance(data, dict) else default_bind
        if not isinstance(value, str) or not value.strip():
            value = default_bind
            changed = True

        normalized[action_id] = value.strip()
        if not isinstance(data, dict) or data.get(action_id) != normalized[action_id]:
            changed = True

    if changed or set(normalized.keys()) != set(defaults.keys()):
        write_json(BINDS_FILE, normalized)

    return normalized


def load_settings():
    defaults = deepcopy(DEFAULT_SETTINGS)

    if not SETTINGS_FILE.exists():
        write_json(SETTINGS_FILE, defaults)
        return defaults

    try:
        raw_text = SETTINGS_FILE.read_text(encoding="utf-8").strip()
        data = json.loads(raw_text) if raw_text else {}
    except (OSError, json.JSONDecodeError):
        data = {}

    normalized = normalize_settings(data)
    if normalized != data:
        write_json(SETTINGS_FILE, normalized)

    return normalized


def build_bindings_payload():
    bindings = load_bindings()
    return {
        "actions": [
            {
                "index": index,
                "id": action["id"],
                "title": action["title"],
                "description": action["description"],
                "bind": bindings[action["id"]],
                "default_bind": action["default_bind"],
                "accent": action["accent"],
            }
            for index, action in enumerate(ACTIONS, start=1)
        ]
    }


def build_settings_payload():
    return {
        "settings": load_settings(),
        "sections": SETTINGS_SECTIONS,
        "theme_options": THEME_OPTIONS,
        "custom_theme_mode_options": CUSTOM_THEME_MODE_OPTIONS,
        "resolution_options": RESOLUTION_OPTIONS,
    }


def startup_shortcut_path():
    startup_dir = Path(os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming")))
    startup_dir = startup_dir / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
    return startup_dir / STARTUP_SHORTCUT_NAME


def current_launch_profile(start_in_tray=False):
    if getattr(sys, "frozen", False):
        target = Path(sys.executable).resolve()
        arguments = START_IN_TRAY_ARG if start_in_tray else ""
        working_directory = target.parent
        icon_location = str(target)
    else:
        python_executable = Path(sys.executable).resolve()
        pythonw_executable = python_executable.with_name("pythonw.exe")
        target = pythonw_executable if pythonw_executable.exists() else python_executable
        script_path = SOURCE_DIR / "main.py"
        arguments = f'"{script_path}"'
        if start_in_tray:
            arguments = f'{arguments} {START_IN_TRAY_ARG}'
        working_directory = SOURCE_DIR
        icon_location = str(RESOURCE_DIR / "x3581823-786340619.ico")

    return {
        "target": str(target),
        "arguments": arguments,
        "working_directory": str(working_directory),
        "icon_location": icon_location,
    }


def create_windows_shortcut(shortcut_path, *, target, arguments="", working_directory="", icon_location="", description=""):
    shortcut_path = Path(shortcut_path)
    shortcut_path.parent.mkdir(parents=True, exist_ok=True)

    shell = win32com.client.Dispatch("WScript.Shell")
    shortcut = shell.CreateShortCut(str(shortcut_path))
    shortcut.Targetpath = target
    shortcut.Arguments = arguments
    shortcut.WorkingDirectory = working_directory
    if icon_location:
        shortcut.IconLocation = icon_location
    if description:
        shortcut.Description = description
    shortcut.Save()


def sync_windows_startup(enabled, *, start_in_tray=False):
    shortcut_path = startup_shortcut_path()

    if not enabled:
        shortcut_path.unlink(missing_ok=True)
        return

    profile = current_launch_profile(start_in_tray=start_in_tray)
    create_windows_shortcut(
        shortcut_path,
        target=profile["target"],
        arguments=profile["arguments"],
        working_directory=profile["working_directory"],
        icon_location=profile["icon_location"],
        description=APP_TITLE,
    )


def apply_runtime_settings(settings):
    launch_on_startup = settings.get("launch_on_startup", DEFAULT_SETTINGS["launch_on_startup"])
    start_in_tray = settings.get("start_in_tray", DEFAULT_SETTINGS["start_in_tray"])
    sync_windows_startup(launch_on_startup, start_in_tray=start_in_tray)

    if TRAY_ICON is not None:
        TRAY_ICON.set_autostart_enabled(launch_on_startup)


def find_main_window():
    matches = []

    def callback(window_handle, _):
        try:
            title = win32gui.GetWindowText(window_handle).strip()
        except win32gui.error:
            return True

        if title == APP_TITLE:
            matches.append(window_handle)
        return True

    win32gui.EnumWindows(callback, None)
    return matches[0] if matches else None


def restore_main_window():
    window_handle = find_main_window()
    if not window_handle:
        return False

    try:
        win32gui.ShowWindow(window_handle, win32con.SW_RESTORE)
        win32gui.ShowWindow(window_handle, win32con.SW_SHOW)
        win32gui.BringWindowToTop(window_handle)
        win32gui.SetForegroundWindow(window_handle)
    except win32gui.error:
        return False

    return True


def hide_main_window():
    window_handle = find_main_window()
    if not window_handle:
        return False

    try:
        win32gui.ShowWindow(window_handle, win32con.SW_HIDE)
    except win32gui.error:
        return False

    return True


def hide_window_after_launch():
    for _ in range(60):
        if hide_main_window():
            return
        time.sleep(0.2)


def open_main_window():
    if restore_main_window():
        return True

    eel.show(MAIN_PAGE)
    return True


def handle_eel_window_close(page, sockets):
    if page == MAIN_PAGE and not sockets:
        # Close-to-tray behavior: keep the backend and global hotkeys alive.
        return


def toggle_autostart_from_tray(enabled):
    settings = load_settings()
    settings["launch_on_startup"] = bool(enabled)
    normalized = normalize_settings(settings)
    write_json(SETTINGS_FILE, normalized)
    apply_runtime_settings(normalized)


def shutdown_application():
    global HOTKEY_MANAGER, TRAY_ICON

    try:
        if HOTKEY_MANAGER is not None:
            HOTKEY_MANAGER.stop()
    except Exception:
        pass

    try:
        if TRAY_ICON is not None:
            TRAY_ICON.stop()
    except Exception:
        pass

    os._exit(0)


def sync_static_assets():
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    for source, target in ICON_ASSETS:
        if not source.exists():
            continue

        try:
            should_copy = (
                not target.exists()
                or source.stat().st_mtime > target.stat().st_mtime
                or source.stat().st_size != target.stat().st_size
            )
        except OSError:
            should_copy = True

        if should_copy:
            try:
                shutil.copy2(source, target)
            except OSError:
                pass


def current_window_size():
    resolution_id = load_settings().get("resolution", DEFAULT_SETTINGS["resolution"])
    return RESOLUTION_MAP.get(resolution_id, RESOLUTION_MAP[DEFAULT_SETTINGS["resolution"]])


def sync_hotkeys(bindings):
    if HOTKEY_MANAGER is not None:
        HOTKEY_MANAGER.update_bindings(bindings)


def get_runtime_status_payload():
    snapshot = HOTKEY_MANAGER.snapshot() if HOTKEY_MANAGER is not None else {"active": {}, "errors": {}}
    settings = load_settings()
    startup_path = startup_shortcut_path()
    return {
        "hotkeys": snapshot,
        "paths": {
            "data_dir": str(DATA_DIR),
            "binds_file": str(BINDS_FILE),
            "settings_file": str(SETTINGS_FILE),
            "yandex_music_dir": str(YANDEX_MUSIC_INSTALL_DIR),
            "startup_shortcut": str(startup_path),
        },
        "startup": {
            "enabled": settings.get("launch_on_startup", False),
            "start_in_tray": settings.get("start_in_tray", True),
            "shortcut_exists": startup_path.exists(),
        },
    }


@eel.expose
def get_bindings():
    return build_bindings_payload()


@eel.expose
def save_bindings(bindings):
    defaults = default_bindings()
    safe_bindings = {}

    for action_id, default_bind in defaults.items():
        value = bindings.get(action_id, default_bind) if isinstance(bindings, dict) else default_bind
        safe_bindings[action_id] = value.strip() if isinstance(value, str) and value.strip() else default_bind

    write_json(BINDS_FILE, safe_bindings)
    sync_hotkeys(safe_bindings)
    return build_bindings_payload()


@eel.expose
def reset_bindings():
    defaults = default_bindings()
    write_json(BINDS_FILE, defaults)
    sync_hotkeys(defaults)
    return build_bindings_payload()


@eel.expose
def get_settings():
    return build_settings_payload()


@eel.expose
def get_runtime_status():
    return get_runtime_status_payload()


@eel.expose
def save_settings(settings):
    normalized = normalize_settings(settings if isinstance(settings, dict) else {})
    write_json(SETTINGS_FILE, normalized)
    apply_runtime_settings(normalized)
    return build_settings_payload()


def main():
    global HOTKEY_MANAGER, TRAY_ICON

    sync_static_assets()
    bindings = load_bindings()
    settings = load_settings()
    apply_runtime_settings(settings)
    window_width, window_height = RESOLUTION_MAP.get(
        settings.get("resolution", DEFAULT_SETTINGS["resolution"]),
        RESOLUTION_MAP[DEFAULT_SETTINGS["resolution"]],
    )
    HOTKEY_MANAGER = GlobalHotkeyManager(YandexMusicController(install_dir=YANDEX_MUSIC_INSTALL_DIR))
    HOTKEY_MANAGER.start(bindings)
    atexit.register(HOTKEY_MANAGER.stop)
    TRAY_ICON = SystemTrayIcon(
        APP_TITLE,
        RESOURCE_DIR / "x3581823-786340619.ico",
        on_open=open_main_window,
        on_exit=shutdown_application,
        on_toggle_autostart=toggle_autostart_from_tray,
    )
    TRAY_ICON.start(autostart_enabled=settings.get("launch_on_startup", False))
    atexit.register(TRAY_ICON.stop)

    eel.init(str(WEB_DIR))
    if START_IN_TRAY:
        threading.Thread(target=hide_window_after_launch, name="StartInTray", daemon=True).start()

    try:
        eel.start(
            MAIN_PAGE,
            size=(window_width, window_height),
            position=(80, 50),
            close_callback=handle_eel_window_close,
        )
    finally:
        if TRAY_ICON is not None:
            TRAY_ICON.stop()
        if HOTKEY_MANAGER is not None:
            HOTKEY_MANAGER.stop()


if __name__ == "__main__":
    if getattr(sys, "frozen", False):
        try:
            import multiprocessing

            multiprocessing.freeze_support()
        except Exception:
            pass
    main()
