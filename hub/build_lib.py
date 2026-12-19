#!/usr/bin/env python3
"""Package the TV screens (channels/roku-ai-ui) as a component library the Roku app downloads.

  build_lib.py <roku-ai-ui folder> <output folder>
Writes <output>/lib.zip and <output>/lib.json ({"version": ..., "built": ...}). The version is a hash of the
contents, so the TV downloads it again only when something changed. Run by the installers; run it again after
editing the screens, then press "Restart the app on the TVs" on the setup page.
"""
import hashlib, json, os, sys, time, zipfile


def build(src, out):
    files = []
    for root, dirs, names in os.walk(src):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        for n in sorted(names):
            if not n.startswith("."):
                files.append(os.path.join(root, n))
    if not any(os.path.basename(f) == "manifest" for f in files):
        raise SystemExit(f"no manifest in {src}")
    h = hashlib.sha1()
    for f in files:
        h.update(os.path.relpath(f, src).replace("\\", "/").encode())
        with open(f, "rb") as fh:
            h.update(fh.read().replace(b"\r\n", b"\n"))
    version = h.hexdigest()[:12]
    os.makedirs(out, exist_ok=True)
    tmp = os.path.join(out, ".lib.zip.tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            with open(f, "rb") as fh:
                data = fh.read()
            if f.endswith((".brs", ".xml")) or os.path.basename(f) == "manifest":
                data = data.replace(b"\r\n", b"\n")
            z.writestr(os.path.relpath(f, src).replace("\\", "/"), data)   # forward slashes, manifest at the root
    os.replace(tmp, os.path.join(out, "lib.zip"))
    info = {"version": version, "built": time.strftime("%Y-%m-%d %H:%M:%S"), "component": "RokuAiUi:HubMain"}
    with open(os.path.join(out, "lib.json"), "w") as f:
        json.dump(info, f)
    return info


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    print(json.dumps(build(sys.argv[1], sys.argv[2])))
