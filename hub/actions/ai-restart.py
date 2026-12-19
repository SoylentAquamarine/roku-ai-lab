"""TV button "Restart Ollama": restarts the Ollama service on the hub itself (Linux, systemd; the hub's user needs
passwordless sudo for it). Other AI machines aren't restarted from here yet."""
import os, subprocess, sys
sys.path.insert(0, os.path.join(os.environ.get("HUB_BASE", "/srv/roku-ai-hub"), "bin"))
from hubutil import set_state, now_text

r = subprocess.run(["sudo", "-n", "systemctl", "restart", "ollama"], capture_output=True, text=True, timeout=60)
msg = f"Ollama restarted ({now_text()})" if r.returncode == 0 else f"Couldn't restart Ollama: {(r.stderr or r.stdout).strip()[:120]}"
print(msg)
set_state("last_action", msg)
sys.exit(r.returncode)
