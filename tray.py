from __future__ import annotations

import threading
from pathlib import Path

import win32api
import win32con
import win32gui


class SystemTrayIcon:
    WM_TRAYICON = win32con.WM_APP + 1
    ID_OPEN = 1001
    ID_AUTOSTART = 1002
    ID_EXIT = 1003

    def __init__(self, app_name: str, icon_path: str | Path, on_open, on_exit, on_toggle_autostart):
        self.app_name = app_name
        self.icon_path = str(icon_path)
        self.on_open = on_open
        self.on_exit = on_exit
        self.on_toggle_autostart = on_toggle_autostart
        self._autostart_enabled = False
        self._thread = None
        self._hwnd = None
        self._hicon = None
        self._class_name = f"{app_name}TrayWindow"

    def start(self, autostart_enabled: bool = False) -> None:
        self._autostart_enabled = bool(autostart_enabled)
        if self._thread and self._thread.is_alive():
            return

        self._thread = threading.Thread(target=self._run, name="YandexMusicTray", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._hwnd:
            try:
                win32gui.PostMessage(self._hwnd, win32con.WM_CLOSE, 0, 0)
            except Exception:
                pass

        if self._thread and self._thread.is_alive() and threading.current_thread() is not self._thread:
            self._thread.join(timeout=2.0)

        self._thread = None
        self._hwnd = None

    def set_autostart_enabled(self, enabled: bool) -> None:
        self._autostart_enabled = bool(enabled)

    def _run(self) -> None:
        message_map = {
            win32con.WM_COMMAND: self._on_command,
            win32con.WM_CLOSE: self._on_close,
            win32con.WM_DESTROY: self._on_destroy,
            self.WM_TRAYICON: self._on_trayicon,
        }

        window_class = win32gui.WNDCLASS()
        window_class.hInstance = win32api.GetModuleHandle(None)
        window_class.lpszClassName = self._class_name
        window_class.lpfnWndProc = message_map

        try:
            class_atom = win32gui.RegisterClass(window_class)
        except win32gui.error:
            class_atom = self._class_name

        self._hwnd = win32gui.CreateWindow(
            class_atom,
            self.app_name,
            0,
            0,
            0,
            win32con.CW_USEDEFAULT,
            win32con.CW_USEDEFAULT,
            0,
            0,
            window_class.hInstance,
            None,
        )

        self._install_icon()
        win32gui.PumpMessages()

    def _install_icon(self) -> None:
        icon_flags = win32con.LR_LOADFROMFILE | win32con.LR_DEFAULTSIZE
        try:
            self._hicon = win32gui.LoadImage(
                0,
                self.icon_path,
                win32con.IMAGE_ICON,
                0,
                0,
                icon_flags,
            )
        except Exception:
            self._hicon = None

        if not self._hicon:
            self._hicon = win32gui.LoadIcon(0, win32con.IDI_APPLICATION)

        notify_id = (
            self._hwnd,
            0,
            win32gui.NIF_ICON | win32gui.NIF_MESSAGE | win32gui.NIF_TIP,
            self.WM_TRAYICON,
            self._hicon,
            self.app_name,
        )
        win32gui.Shell_NotifyIcon(win32gui.NIM_ADD, notify_id)

    def _remove_icon(self) -> None:
        if self._hwnd:
            try:
                win32gui.Shell_NotifyIcon(win32gui.NIM_DELETE, (self._hwnd, 0))
            except Exception:
                pass

    def _show_menu(self) -> None:
        if not self._hwnd:
            return

        menu = win32gui.CreatePopupMenu()
        win32gui.AppendMenu(menu, win32con.MF_STRING, self.ID_OPEN, "Открыть окно")

        autostart_flags = win32con.MF_STRING
        if self._autostart_enabled:
            autostart_flags |= win32con.MF_CHECKED
        win32gui.AppendMenu(menu, autostart_flags, self.ID_AUTOSTART, "Автозапуск Windows")

        win32gui.AppendMenu(menu, win32con.MF_SEPARATOR, 0, "")
        win32gui.AppendMenu(menu, win32con.MF_STRING, self.ID_EXIT, "Выход")

        x, y = win32gui.GetCursorPos()
        win32gui.SetForegroundWindow(self._hwnd)
        win32gui.TrackPopupMenu(
            menu,
            win32con.TPM_LEFTALIGN | win32con.TPM_BOTTOMALIGN | win32con.TPM_RIGHTBUTTON,
            x,
            y,
            0,
            self._hwnd,
            None,
        )
        win32gui.PostMessage(self._hwnd, win32con.WM_NULL, 0, 0)

    def _on_command(self, hwnd, msg, wparam, lparam):
        command_id = win32api.LOWORD(wparam)
        try:
            if command_id == self.ID_OPEN:
                self.on_open()
            elif command_id == self.ID_AUTOSTART:
                self.on_toggle_autostart(not self._autostart_enabled)
            elif command_id == self.ID_EXIT:
                self.on_exit()
        except Exception:
            pass
        return 0

    def _on_trayicon(self, hwnd, msg, wparam, lparam):
        if lparam in (win32con.WM_LBUTTONUP, win32con.WM_LBUTTONDBLCLK):
            try:
                self.on_open()
            except Exception:
                pass
        elif lparam in (win32con.WM_RBUTTONUP, win32con.WM_CONTEXTMENU):
            self._show_menu()
        return 0

    def _on_close(self, hwnd, msg, wparam, lparam):
        win32gui.DestroyWindow(hwnd)
        return 0

    def _on_destroy(self, hwnd, msg, wparam, lparam):
        self._remove_icon()
        win32gui.PostQuitMessage(0)
        return 0
