"""TV button "Unload all models": frees the memory every loaded Ollama model is using, on every AI machine."""
import os, sys
sys.path.insert(0, os.path.join(os.environ.get("HUB_BASE", "/srv/roku-ai-hub"), "bin"))
from hubutil import set_state, now_text
import ollama

done = ollama.unload_all()
msg = ("Unloaded " + ", ".join(done)) if done else "No models were loaded"
print(msg)
set_state("last_action", f"{msg} ({now_text()})"[:200])
