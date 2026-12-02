"""Live test: find (and optionally click) the Riot Play button."""

from __future__ import annotations

import argparse
import threading
import traceback

import uiautomation as auto

from riot_login.riot import click_play_button, find_play_button


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--click", action="store_true", help="Actually click Play")
    args = parser.parse_args()

    logs: list[str] = []
    errors: list[str] = []

    def worker() -> None:
        try:
            with auto.UIAutomationInitializerInThread():
                ready = find_play_button(status=logs.append)
                if ready is None:
                    raise RuntimeError("Play button not found")
                hwnd, button = ready
                logs.append(
                    f"found hwnd={hwnd} name={button.Name!r} class={button.ClassName!r}"
                )
                if args.click:
                    click_play_button(status=logs.append)
        except Exception:  # noqa: BLE001
            errors.append(traceback.format_exc())

    thread = threading.Thread(target=worker)
    thread.start()
    thread.join(30)

    print("LOGS:")
    for line in logs:
        print(f"  {line}")
    if errors:
        print(errors[0])
        raise SystemExit(1)
    print("PASS")


if __name__ == "__main__":
    main()
