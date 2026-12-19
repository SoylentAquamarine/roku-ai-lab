#!/usr/bin/env python3
"""Runs on a machine whose UPS the hub can't see directly.
Every 60 s it reads the UPS (ups_read.py, same folder) and POSTs it to the hub:
    POST <hub>/api/ups/<name>     body: ups_read.py's JSON
Usage: ups_push.py http://HUB_IP:8090 batocera
Start it at boot (on Batocera: from /userdata/system/custom.sh). Part of roku-ai-lab: hub/ups/ups_push.py
"""
import json, os, sys, time, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ups_read

hub, name = sys.argv[1].rstrip("/"), sys.argv[2]
while True:
    try:
        body = json.dumps(ups_read.read_all()).encode()
        req = urllib.request.Request(f"{hub}/api/ups/{name}", data=body, method="POST",
                                     headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=10).read()
    except Exception as e:  # hub down or UPS unplugged: try again next minute
        print(f"ups_push: {e}", file=sys.stderr)
    time.sleep(60 - time.time() % 60)
