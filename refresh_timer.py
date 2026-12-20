"""Install a local five-minute user timer for this collection, without touching any source."""
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parent
units = Path.home() / ".config/systemd/user"
name = "genetic-networks-refresh"


def install():
    if not (root / "catalog.py").is_file() or not (root / "current/merged.jsonl").is_file():
        raise RuntimeError("Build and verify the initial collection first")
    if any(c in str(root) for c in ('"', '\n', '%', '$', '\\')):
        raise ValueError("Unsupported characters in installation directory")
    service = f"""[Unit]
Description=Refresh the portable genetic networks from local commits

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 -B -E -s "{root}/catalog.py"
Environment=GIT_TERMINAL_PROMPT=0 GIT_NO_LAZY_FETCH=1
Nice=15
UMask=0077
NoNewPrivileges=yes
TimeoutStartSec=90s
"""
    timer = """[Unit]
Description=Check committed genetic networks every five minutes

[Timer]
OnStartupSec=60s
OnUnitInactiveSec=5min
AccuracySec=15s

[Install]
WantedBy=timers.target
"""
    units.mkdir(parents=True, exist_ok=True)
    files = {units / (name + ".service"): service, units / (name + ".timer"): timer}
    for path, body in files.items():
        if path.is_symlink() or (path.exists() and path.read_text() != body):
            raise FileExistsError(path)
    for path, body in files.items():
        if not path.exists():
            with path.open("x") as stream:
                stream.write(body)
    for action in (["daemon-reload"], ["start", name + ".service"],
                   ["enable", "--now", name + ".timer"]):
        subprocess.run(["systemctl", "--user", *action], check=True)


if __name__ == "__main__":
    install()
