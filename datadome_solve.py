"""DataDome slider solver for SeleniumBase CDP harvest.

SeleniumBase's built-in solve_captcha() measures coords on a captcha tab, switches
back to the parent page, then drags with PyAutoGUI. On Linux Wayland that often
fails: PyAutoGUI talks to XWayland while Chrome may be native Wayland, so the
cursor does not move and the slider never receives events.

This module drags on the captcha tab itself (coords match the visible slider) and
tries CDP synthetic drag first, then PyAutoGUI as a fallback.
"""
from __future__ import annotations

import os
import time

import platform_util

DATADOME_IFRAME = 'body > iframe[src*="/geo.captcha-delivery.com/captcha/"]'
CAPTCHA_TAB_WAIT = 1.5
DRAG_STEPS = 50
PYAUTOGUI_DRAG_S = 0.85


def sb_chromium_arg() -> str | None:
    """Force X11 so PyAutoGUI pointer events reach Chrome on Wayland desktops."""
    if not platform_util.is_linux():
        return None
    if os.environ.get("WAYLAND_DISPLAY") or os.environ.get("XDG_SESSION_TYPE") == "wayland":
        return "--ozone-platform=x11"
    return None


def datadome_iframe_visible(cdp) -> bool:
    try:
        return bool(cdp.is_element_visible(DATADOME_IFRAME))
    except Exception:
        return False


def _cdp_drag_on_captcha_tab(cdp) -> bool:
    src = cdp.get_attribute(DATADOME_IFRAME, "src")
    if not src:
        return False
    main_tab = cdp.get_active_tab()
    opened = False
    try:
        cdp.open_new_tab(url=src)
        opened = True
        time.sleep(CAPTCHA_TAB_WAIT)
        cdp.bring_active_window_to_front()
        time.sleep(0.2)
        slider = cdp.select("div.slider", timeout=8)
        target = cdp.select("div.sliderTarget", timeout=8)
        if not slider or not target:
            return False
        cdp.loop.run_until_complete(
            slider.mouse_drag_async(target, steps=DRAG_STEPS),
        )
        time.sleep(0.4)
        return True
    except Exception:
        return False
    finally:
        if opened:
            try:
                cdp.switch_to_tab(main_tab)
            except Exception:
                pass


def _pyautogui_drag_on_captcha_tab(cdp) -> bool:
    src = cdp.get_attribute(DATADOME_IFRAME, "src")
    if not src:
        return False
    main_tab = cdp.get_active_tab()
    opened = False
    try:
        import pyautogui

        pyautogui.FAILSAFE = False
        cdp.open_new_tab(url=src)
        opened = True
        time.sleep(CAPTCHA_TAB_WAIT)
        cdp.bring_active_window_to_front()
        time.sleep(0.3)
        x1, y1 = cdp.get_gui_element_center("div.slider")
        x2, y2 = cdp.get_gui_element_center("div.sliderTarget")
        cdp.gui_drag_drop_points(x1, y1, x2, y2, timeframe=PYAUTOGUI_DRAG_S)
        time.sleep(0.4)
        return True
    except Exception:
        return False
    finally:
        if opened:
            try:
                cdp.switch_to_tab(main_tab)
            except Exception:
                pass


def solve_datadome_slider(cdp, *, attempt: int = 1) -> str:
    """Try to drag the DataDome slider. Returns method used or ''."""
    if not datadome_iframe_visible(cdp):
        return ""
    cdp.bring_active_window_to_front()
    time.sleep(0.15)
    # Alternate methods — CDP works without a visible cursor; PyAutoGUI needs X11 Chrome.
    if attempt % 2 == 1:
        if _cdp_drag_on_captcha_tab(cdp):
            return "cdp"
        if _pyautogui_drag_on_captcha_tab(cdp):
            return "pyautogui"
    else:
        if _pyautogui_drag_on_captcha_tab(cdp):
            return "pyautogui"
        if _cdp_drag_on_captcha_tab(cdp):
            return "cdp"
    return ""
