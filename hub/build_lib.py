#!/usr/bin/env python3
"""Package the TV screens and the TV app.

  build_lib.py <roku-ai-ui folder> <output folder> [<roku-ai-shell folder>]

Writes to <output>:
  lib.zip, lib-<version>.zip   the TV screens as a component library, downloaded by the app from the hub
  lib.json                     {"version": ..., "built": ...}; version is a hash of the contents
  roku-ai-shell.zip            (if the app folder is given) the TV app to sideload, with a built-in copy of the
                               screens so it still works if the library can't load. The setup page links to it.
Run by the installers. After editing the screens, run it again and press "Restart the app on the TVs".
"""
import glob, hashlib, json, os, sys, time, zipfile

TEXT = (".brs", ".xml", ".json")


def walk(src):
    files = []
    for root, dirs, names in os.walk(src):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        files += [os.path.join(root, n) for n in sorted(names) if not n.startswith(".")]
    return files


def read(path):
    with open(path, "rb") as fh:
        data = fh.read()
    if path.endswith(TEXT) or os.path.basename(path) == "manifest":
        data = data.replace(b"\r\n", b"\n")
    return data


def write_zip(path, entries):
    """entries: list of (name inside zip, bytes). Forward slashes, manifest at the root, atomic replace."""
    tmp = path + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in entries:
            z.writestr(name, data)
    os.replace(tmp, path)


def build(ui, out, shell=None):
    files = walk(ui)
    if not any(os.path.basename(f) == "manifest" for f in files):
        raise SystemExit(f"no manifest in {ui}")
    entries = [(os.path.relpath(f, ui).replace("\\", "/"), read(f)) for f in files]
    h = hashlib.sha1()
    for name, data in entries:
        h.update(name.encode() + data)
    version = h.hexdigest()[:12]
    os.makedirs(out, exist_ok=True)
    write_zip(os.path.join(out, "lib.zip"), entries)
    for old in glob.glob(os.path.join(out, "lib-*.zip")):
        os.remove(old)
    write_zip(os.path.join(out, f"lib-{version}.zip"), entries)
    info = {"version": version, "built": time.strftime("%Y-%m-%d %H:%M:%S"), "component": "RokuAiUi:HubMain"}
    if shell:
        app = [(os.path.relpath(f, shell).replace("\\", "/"), read(f)) for f in walk(shell)]
        # built-in copy of the screens: same files, with libpkg:/ paths pointing into the app's own package
        app += [(n, d.replace(b"libpkg:/", b"pkg:/")) for n, d in entries if n.startswith(("components/", "images/"))
                and n not in {a for a, _ in app}]
        write_zip(os.path.join(out, "roku-ai-shell.zip"), app)
        info["app"] = "roku-ai-shell.zip"
    with open(os.path.join(out, "lib.json"), "w") as f:
        json.dump(info, f)
    return info


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        raise SystemExit(__doc__)
    print(json.dumps(build(*sys.argv[1:])))
