#!/usr/bin/env python3
"""ALSA Equalizer Web API.

CherryPy application that serves a browser UI and a curl-friendly HTTP
endpoint for applying ALSA `equal` plugin EQ presets. Replaces the previous
netcat + Bash implementation (server / handle_request / eqpreset).
"""

import datetime
import hmac
import os
import re
import subprocess

import cherrypy

LOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "log")

# name -> (31, 63, 125, 250, 500 Hz, 1, 2, 4, 8, 16 kHz) band levels, 0-100%.
# Kept identical to the built-in PRESETS array in mpd-audio's
# setup-alsa-equalizer.sh (https://github.com/bonelifer/mpd-audio), so its
# `mpd-eq load rock` and this project's `/eq/rock` apply the same
# settings. The two tables are maintained by hand in each repo - keep
# them in sync if you add or change a preset.
PRESETS = {
    "flat": (50, 50, 50, 50, 50, 50, 50, 50, 50, 50),
    "off": (50, 50, 50, 50, 50, 50, 50, 50, 50, 50),
    "vocal": (55, 48, 45, 65, 60, 68, 70, 66, 58, 52),
    "vocal_male": (62, 58, 48, 64, 58, 64, 68, 62, 54, 50),
    "vocal_female": (52, 45, 42, 68, 62, 70, 72, 68, 60, 54),
    "speech": (48, 45, 55, 70, 58, 68, 72, 70, 62, 50),
    "rock": (70, 60, 45, 65, 55, 60, 68, 70, 64, 58),
    "pop": (65, 58, 50, 60, 55, 58, 62, 64, 60, 56),
    "metal": (75, 65, 40, 68, 50, 58, 68, 74, 68, 60),
    "hip_hop": (75, 70, 50, 58, 52, 54, 56, 58, 56, 52),
    "rap": (72, 68, 48, 62, 54, 60, 64, 62, 56, 52),
    "jazz": (60, 55, 55, 58, 56, 58, 60, 58, 54, 52),
    "blues": (65, 62, 52, 60, 56, 60, 62, 60, 54, 50),
    "classical": (55, 52, 52, 56, 54, 56, 58, 56, 54, 52),
    "ambient": (52, 50, 48, 54, 52, 54, 56, 54, 56, 58),
    "electronic": (70, 65, 48, 65, 52, 56, 62, 66, 64, 60),
    "edm": (78, 72, 45, 70, 50, 54, 64, 72, 68, 62),
    "bass_boost": (66, 56, 48, 62, 54, 50, 50, 48, 46, 44),
    "treble_boost": (45, 50, 60, 68, 58, 64, 68, 72, 74, 76),
    "warm": (58, 56, 54, 52, 52, 50, 48, 46, 44, 42),
    "bright": (52, 54, 56, 62, 64, 66, 68, 70, 72, 74),
}

PRESET_GROUPS = (
    ("Vocal", ("vocal", "vocal_male", "vocal_female", "speech")),
    (
        "Genre",
        (
            "rock", "pop", "metal", "hip_hop", "rap", "jazz", "blues",
            "classical", "ambient", "electronic", "edm",
        ),
    ),
    ("Utility", ("flat", "bass_boost", "treble_boost", "warm", "bright", "off")),
)

def log(message: str) -> None:
    """Append a timestamped line to the log file."""
    timestamp = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    with open(LOG_PATH, "a", encoding="utf-8") as log_file:
        log_file.write(f"{timestamp}: {message}\n")


def get_band_controls() -> list[str]:
    """Return this system's `equal` ALSA control names, in plugin order.

    Discovered at runtime via `amixer -D equal scontrols` rather than
    hardcoded, since the exact band-name strings the plugin reports can
    vary. mpd-audio's mpd-eq helper does the same lookup for the same
    reason, so both tools stay correct without agreeing on a literal
    string.
    """
    result = subprocess.run(
        ["amixer", "-D", "equal", "scontrols"],
        check=True,
        capture_output=True,
        text=True,
    )
    return re.findall(r"'([^']+)'", result.stdout)


def apply_preset(name: str) -> bool:
    """Apply an EQ preset by name via amixer.

    Args:
        name: preset key into PRESETS.
    Returns:
        True if the preset was known and all amixer calls succeeded.
    """
    levels = PRESETS.get(name)
    if levels is None:
        return False
    try:
        band_controls = get_band_controls()
        for band, level in zip(band_controls, levels):
            subprocess.run(
                ["amixer", "-D", "equal", "sset", band, f"{level}%"],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False
    return True


def check_password(realm: str, username: str, password: str) -> bool:
    """Validate HTTP Basic Auth credentials against EQCTL_USER / EQCTL_PASS."""
    expected_user = os.environ.get("EQCTL_USER")
    expected_pass = os.environ.get("EQCTL_PASS")
    if not expected_user or not expected_pass:
        return False
    return hmac.compare_digest(username, expected_user) and hmac.compare_digest(
        password, expected_pass
    )


def render_index() -> str:
    """Render the preset picker page."""
    sections = []
    for group_name, preset_names in PRESET_GROUPS:
        buttons = "\n".join(
            f'<form method="post" action="/eq/{preset}">'
            f'<button type="submit">{preset}</button></form>'
            for preset in preset_names
        )
        sections.append(f"<section><h2>{group_name}</h2>{buttons}</section>")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>ALSA Equalizer</title>
<style>
  body {{ font-family: sans-serif; max-width: 40rem; margin: 2rem auto; }}
  section {{ margin-bottom: 1.5rem; }}
  form {{ display: inline-block; margin: 0.25rem; }}
  button {{ padding: 0.4rem 0.8rem; }}
</style>
</head>
<body>
<h1>ALSA Equalizer</h1>
{''.join(sections)}
</body>
</html>
"""


class EqualizerApp:
    """Root CherryPy handler: browser UI plus a curl-friendly preset endpoint."""

    @cherrypy.expose
    def index(self):
        return render_index()

    @cherrypy.expose
    def eq(self, preset):
        if apply_preset(preset):
            log(f"eq preset '{preset}' applied")
            return "OK"
        log(f"eq preset '{preset}' not recognized")
        cherrypy.response.status = 404
        return "not recognized"


if __name__ == "__main__":
    cherrypy.config.update(
        {
            "server.socket_host": "0.0.0.0",
            "server.socket_port": 5000,
        }
    )
    app_conf = {
        "/": {
            "tools.auth_basic.on": True,
            "tools.auth_basic.realm": "eqctl",
            "tools.auth_basic.checkpassword": check_password,
        }
    }
    cherrypy.quickstart(EqualizerApp(), "/", app_conf)
