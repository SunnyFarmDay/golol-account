import psutil

from riot_login.single_instance import _is_launcher_process

killed: list[str] = []
for proc in psutil.process_iter(["pid", "name"]):
    try:
        if not _is_launcher_process(proc):
            continue
        pid = proc.pid
        name = proc.name()
        proc.kill()
        killed.append(f"{pid} {name}")
    except Exception as exc:  # noqa: BLE001
        killed.append(f"fail: {exc}")

print("killed:" if killed else "none running")
for line in killed:
    print(" ", line)
