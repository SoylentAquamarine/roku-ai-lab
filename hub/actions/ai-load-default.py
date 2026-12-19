"""TV button "Load <model>": loads config "ai_default_model" on the first AI machine and keeps it ready 30 minutes.
Loading can take a minute, so it runs in the background; the Local AI page shows it once it's in memory."""
import os, subprocess, sys
sys.path.insert(0, os.path.join(os.environ.get("HUB_BASE", "/srv/roku-ai-hub"), "bin"))
from hubutil import set_state, now_text
import ollama

model = ollama.config().get("ai_default_model")
if not model:
    print("No ai_default_model in config.json"); sys.exit(1)
if "--now" in sys.argv:
    try:
        set_state("last_action", ollama.load(model) + f" ({now_text()})")
    except Exception as e:
        set_state("last_action", f"Loading {model} failed: {e}"[:200])
else:
    subprocess.Popen([sys.executable, os.path.abspath(__file__), "--now"], start_new_session=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    set_state("last_action", f"Loading {model}... (can take a minute)")
    print(f"loading {model}")
