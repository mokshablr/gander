"""What the three runners here share: Gander debug's names, its shell and what it logs."""
import os
import re
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "screenshots"))
import ui  # noqa: E402

PKG = "com.arjun.gander.debug"
SPIKE = f"{PKG}/com.arjun.gander.PdfSpikeActivity"
DOWNLOAD = "/sdcard/Download"


def sh(cmd):
    return ui.shell(cmd).strip()


def say(text):
    print(f"[{time.strftime('%H:%M:%S')}] {text}", flush=True)


def spike_lines(log):
    with open(log, errors="replace") as f:
        return [line.rstrip("\n") for line in f if "PdfSpike(" in line]


def media_id(collection, name):
    # API 28's scanner leaves _display_name empty for a file that isn't media, so the path too
    for where in (f"_display_name='{name}'", f"_data LIKE '%/{name}'"):
        out = sh(f"content query --uri content://media/external/{collection} --projection _id "
                 f"--where \"{where}\"")
        m = re.search(r"_id=(\d+)", out)
        if m:
            return m.group(1)
    return None
