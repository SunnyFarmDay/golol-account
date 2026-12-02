"""Find the Riot Client Play button identifiers."""

from __future__ import annotations

import uiautomation as auto

from riot_login.riot import _enum_hwnds_for_pids, _force_accessibility, riot_main_pids


def walk(control: auto.Control, depth: int = 0, max_depth: int = 20) -> None:
    if depth > max_depth:
        return
    try:
        name = (control.Name or "")[:80]
        aid = control.AutomationId or ""
        ctype = control.ControlTypeName
        interesting = (
            "play" in name.lower()
            or "play" in aid.lower()
            or ctype in {"ButtonControl", "HyperlinkControl"}
            and name
        )
        if interesting or depth < 4:
            if interesting:
                print(
                    f"{'  ' * depth}{ctype} name={name!r} id={aid!r} class={control.ClassName!r}"
                )
        for child in control.GetChildren():
            walk(child, depth + 1, max_depth)
    except Exception as exc:  # noqa: BLE001
        print(f"{'  ' * depth}<error {exc}>")


def main() -> None:
    with auto.UIAutomationInitializerInThread():
        pids = riot_main_pids()
        hwnds = _enum_hwnds_for_pids(pids)
        print(f"pids={pids} hwnds={hwnds}")
        for hwnd in hwnds:
            _force_accessibility(hwnd)
            window = auto.ControlFromHandle(hwnd)
            print(f"window={window.Name!r}")
            walk(window, max_depth=25)


if __name__ == "__main__":
    main()
