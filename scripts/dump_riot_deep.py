"""Force Chromium accessibility and dump login controls."""

from __future__ import annotations

import ctypes
import time

import uiautomation as auto

WM_GETOBJECT = 0x003D
OBJID_CLIENT = 0xFFFFFFFC


def force_chromium_accessibility(hwnd: int) -> None:
    ctypes.windll.user32.SendMessageW(hwnd, WM_GETOBJECT, 0, OBJID_CLIENT)


def walk(control: auto.Control, depth: int = 0, max_depth: int = 30) -> None:
    if depth > max_depth:
        return
    try:
        ctype = control.ControlTypeName
        name = (control.Name or "")[:100]
        aid = control.AutomationId or ""
        interesting = ctype in {
            "EditControl",
            "ButtonControl",
            "DocumentControl",
            "GroupControl",
            "TextControl",
            "CheckBoxControl",
        } or bool(aid) or "user" in name.lower() or "pass" in name.lower()
        if interesting or depth <= 8:
            print(
                f"{'  ' * depth}{ctype} name={name!r} id={aid!r} "
                f"pwd={control.IsPassword} class={control.ClassName!r}"
            )
        for child in control.GetChildren():
            walk(child, depth + 1, max_depth)
    except Exception as exc:  # noqa: BLE001
        print(f"{'  ' * depth}<error {exc}>")


def main() -> None:
    with auto.UIAutomationInitializerInThread():
        window = auto.WindowControl(searchDepth=1, Name="Riot Client")
        if not window.Exists(0, 0):
            raise SystemExit("Riot Client window missing")

        hwnd = window.NativeWindowHandle
        print(f"hwnd={hwnd}")
        window.SetActive(waitTime=0.3)
        force_chromium_accessibility(hwnd)

        # Also poke the render widget if present.
        legacy = window.PaneControl(Name="Chrome Legacy Window", searchDepth=20)
        if legacy.Exists(0, 0):
            force_chromium_accessibility(legacy.NativeWindowHandle)
            print(f"legacy hwnd={legacy.NativeWindowHandle}")

        time.sleep(0.5)
        root = window.Control(AutomationId="RootWebArea", searchDepth=20)
        if root.Exists(0, 0):
            print("RootWebArea found; dumping...")
            walk(root, max_depth=25)
        else:
            print("RootWebArea missing; dumping whole window...")
            walk(window, max_depth=20)

        print("--- edit search ---")
        edits = []

        def collect(ctrl: auto.Control, depth: int = 0) -> None:
            if depth > 40:
                return
            try:
                if ctrl.ControlTypeName == "EditControl":
                    edits.append(ctrl)
                for child in ctrl.GetChildren():
                    collect(child, depth + 1)
            except Exception:
                return

        collect(window)
        print(f"edit_count={len(edits)}")
        for edit in edits:
            print(
                f"EDIT name={edit.Name!r} id={edit.AutomationId!r} "
                f"pwd={edit.IsPassword} value={edit.GetValuePattern().Value!r}"
            )


if __name__ == "__main__":
    main()
