"""Dump Riot Client UIA tree to find login field identifiers."""

from __future__ import annotations

import psutil
import uiautomation as auto

from riot_login.riot import _find_riot_window, _is_riot_process


def dump(control: auto.Control, depth: int = 0, max_depth: int = 12) -> None:
    if depth > max_depth:
        return
    try:
        indent = "  " * depth
        name = (control.Name or "")[:80]
        print(
            f"{indent}{control.ControlTypeName}"
            f" name={name!r}"
            f" id={control.AutomationId!r}"
            f" class={control.ClassName!r}"
            f" pwd={control.IsPassword}"
        )
        if depth >= max_depth:
            return
        for child in control.GetChildren():
            dump(child, depth + 1, max_depth)
    except Exception as exc:  # noqa: BLE001
        print(f"{'  ' * depth}<error {exc}>")


def main() -> None:
    with auto.UIAutomationInitializerInThread():
        window = _find_riot_window()
        if window is None:
            print("No Riot window via helper; scanning all windows...")
            for candidate in auto.GetRootControl().GetChildren():
                try:
                    if candidate.ControlTypeName != "WindowControl":
                        continue
                    proc = psutil.Process(candidate.ProcessId).name()
                except Exception:
                    continue
                if _is_riot_process(proc) or "Riot" in (candidate.Name or ""):
                    window = candidate
                    print(f"Found fallback window proc={proc!r} title={candidate.Name!r}")
                    break
        if window is None:
            raise SystemExit("Riot window not found")

        print(
            f"WINDOW title={window.Name!r} class={window.ClassName!r} "
            f"pid={window.ProcessId} proc={psutil.Process(window.ProcessId).name()!r}"
        )
        dump(window, max_depth=14)


if __name__ == "__main__":
    main()
