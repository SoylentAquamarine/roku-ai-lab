#!/usr/bin/env python3
"""roku-ai-hub: website previews for the Roku (which has no web browser).

  preview.py <site>      screenshot https://<site>/ now (headless Firefox), cut into 1920x1080 pages
  preview.py --active    re-capture every site someone viewed on a TV in the last 30 minutes (timer, every minute)

Needs Firefox and ImageMagick (`magick`). Output: <HUB_BASE>/www/preview/<site>/page-N.jpg and index.json.
For clicking around a site, use the remote browser instead (browser/browser_service.py).
"""
import glob, json, os, shutil, subprocess, sys, time

BASE = os.environ.get("HUB_BASE", "/srv/roku-ai-hub")
CFG = json.load(open(os.path.join(BASE, "config.json"), encoding="utf-8"))
OUT = os.path.join(BASE, "www", "preview")
STATE = os.path.join(BASE, "state")
PROFILE = os.path.join(STATE, "firefox-preview-profile")
ACTIVE_MINUTES = 30


class Lock:
    """One Firefox at a time (flock on Linux, msvcrt on Windows)."""
    def __enter__(self):
        self.f = open(os.path.join(STATE, "preview.lock"), "w")
        try:
            import fcntl
            fcntl.flock(self.f, fcntl.LOCK_EX)
        except ImportError:
            import msvcrt
            msvcrt.locking(self.f.fileno(), msvcrt.LK_LOCK, 1)
        return self

    def __exit__(self, *a):
        self.f.close()


def capture(site):
    if site not in CFG.get("sites", []):
        raise SystemExit(f"not a configured site: {site}")
    firefox = shutil.which("firefox") or r"C:\Program Files\Mozilla Firefox\firefox.exe"
    os.makedirs(PROFILE, exist_ok=True)
    with Lock():
        work = os.path.join(STATE, f"preview-work-{site}")
        shutil.rmtree(work, ignore_errors=True)
        os.makedirs(work)
        shot = os.path.join(work, "full.png")
        try:
            subprocess.run([firefox, "--headless", "--no-remote", "--profile", PROFILE, "--window-size=1920",
                            "--screenshot", shot, f"https://{site}/"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60, check=False)
        except subprocess.TimeoutExpired:
            pass
        if not os.path.exists(shot):
            raise SystemExit(f"screenshot failed for {site}")
        subprocess.run(["magick", shot, "-crop", "1920x1080", "+repage", "-background", "white",
                        "-gravity", "north", "-extent", "1920x1080", "-quality", "85",
                        os.path.join(work, "page-%d.jpg")], check=True)
        os.remove(shot)
        pages = len(glob.glob(os.path.join(work, "page-*.jpg")))
        version = int(time.time())
        json.dump({"site": site, "pages": pages, "version": version,
                   "updated": time.strftime("%I:%M:%S %p").lstrip("0")},
                  open(os.path.join(work, "index.json"), "w"))
        dest = os.path.join(OUT, site)
        old = dest + ".old"
        shutil.rmtree(old, ignore_errors=True)
        if os.path.exists(dest):
            os.rename(dest, old)
        os.makedirs(OUT, exist_ok=True)
        os.rename(work, dest)
        shutil.rmtree(old, ignore_errors=True)
        return {"site": site, "pages": pages, "version": version}


def active_sites():
    now = time.time()
    for site in CFG.get("sites", []):
        try:
            if now - os.path.getmtime(os.path.join(STATE, f"preview-viewed-{site}")) < ACTIVE_MINUTES * 60:
                yield site
        except OSError:
            pass


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    if sys.argv[1] == "--active":
        for s in active_sites():
            print(json.dumps(capture(s)))
    else:
        print(json.dumps(capture(sys.argv[1])))
