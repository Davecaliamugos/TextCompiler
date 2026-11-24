"""Safe window restoration, including disconnected and negative-position monitors."""

import os


def work_area(root, saved=None):
    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes
            class MonitorInfo(ctypes.Structure):
                _fields_ = [("cbSize", wintypes.DWORD), ("monitor", wintypes.RECT), ("work", wintypes.RECT), ("flags", wintypes.DWORD)]
            user = ctypes.windll.user32
            user.MonitorFromRect.restype = wintypes.HANDLE
            user.MonitorFromRect.argtypes = [ctypes.POINTER(wintypes.RECT), wintypes.DWORD]
            user.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.POINTER(MonitorInfo)]
            saved = saved or {}
            x, y = saved.get("x", 0), saved.get("y", 0)
            rect = wintypes.RECT(x, y, x + saved.get("width", 100), y + saved.get("height", 100))
            handle = user.MonitorFromRect(ctypes.byref(rect), 2)
            info = MonitorInfo()
            info.cbSize = ctypes.sizeof(info)
            if user.GetMonitorInfoW(handle, ctypes.byref(info)):
                return info.work.left, info.work.top, info.work.right, info.work.bottom
        except (OSError, AttributeError):
            pass
    return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight() - 40


def clamp_geometry(saved, area):
    left, top, right, bottom = area
    max_width, max_height = max(320, right - left - 32), max(240, bottom - top - 56)
    min_width, min_height = min(920, max_width), min(700, max_height)
    width = max(min_width, min(saved.get("width", min(1100, max_width)), max_width))
    height = max(min_height, min(saved.get("height", min(760, max_height)), max_height))
    x = max(left + 8, min(saved.get("x", left + (right - left - width) // 2), right - width - 8))
    y = max(top + 8, min(saved.get("y", top + 8), bottom - height - 40))
    return {"width": width, "height": height, "x": x, "y": y, "maximized": saved.get("maximized", False)}, (min_width, min_height)


def configure_window(root, preferences):
    saved = preferences.get("window", {}) if preferences.get("remember_window", True) else {}
    geometry, minimum = clamp_geometry(saved, work_area(root, saved))
    root.geometry(f"{geometry['width']}x{geometry['height']}+{max(0, geometry['x'])}+{max(0, geometry['y'])}")
    root.minsize(*minimum)
    return geometry


def restore_position(root, geometry):
    if root.state() == "withdrawn":
        return
    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes
            user = ctypes.windll.user32
            user.GetParent.restype = wintypes.HWND
            user.GetParent.argtypes = [wintypes.HWND]
            user.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT]
            handle = user.GetParent(root.winfo_id())
            user.SetWindowPos(handle, None, geometry["x"], geometry["y"], 0, 0, 0x0010 | 0x0004 | 0x0001)
        except (AttributeError, OSError):
            pass
    if geometry.get("maximized"):
        try:
            root.state("zoomed")
        except Exception:
            pass
