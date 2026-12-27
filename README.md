# ALSA Equalizer Web API

A lightweight HTTP API and web UI for controlling ALSA audio equalizer presets. Provides a browser page and a simple REST endpoint to apply predefined EQ profiles (vocal, rock, pop, jazz, classical, etc.) to your audio output.

Part of [MPD Music Tools](https://github.com/bonelifer/mpd-music-tools), a list of related tools for MPD, myMPD and music libraries.

Perfect for streaming devices, media servers, or any Linux system with ALSA and the `equal` plugin.

## Features

- 19 built-in EQ presets: vocal (general, male, female, speech), genre-specific (rock, pop, metal, hip-hop, rap, jazz, blues, classical, ambient, electronic, EDM), and utility presets (flat, warm, bright, bass/treble boost)
- Browser UI: `GET /` shows a page of buttons, grouped by category, to apply a preset with one click
- curl-friendly API: `GET /eq/<preset>` (or `POST`) applies any preset, for scripting or automation
- HTTP Basic Auth: both the UI and the API are gated behind a username/password
- systemd integration: runs as a background service with automatic restart
- Logging: all preset changes logged with timestamps

## Presets

| Group   | Preset         | 31 Hz | 63 Hz | 125 Hz | 250 Hz | 500 Hz | 1 kHz | 2 kHz | 4 kHz | 8 kHz | 16 kHz | Description |
|---------|----------------|------:|------:|-------:|-------:|-------:|------:|------:|------:|------:|-------:|-------------|
| Vocal   | `vocal`        |   55  |   48  |    45  |    65  |    60  |   68  |   70  |   66  |   58  |    52  | General vocals — moderate presence, slight bass reduction |
| Vocal   | `vocal_male`   |   62  |   58  |    48  |    64  |    58  |   64  |   68  |   62  |   54  |    50  | Male vocals — deeper bass to complement lower register |
| Vocal   | `vocal_female` |   52  |   45  |    42  |    68  |    62  |   70  |   72  |   68  |   60  |    54  | Female vocals — higher presence, tighter bass |
| Vocal   | `speech`       |   48  |   45  |    55  |    70  |    58  |   68  |   72  |   70  |   62  |    50  | Podcasts, audiobooks, dialogue — extreme clarity |
| Genre   | `rock`         |   70  |   60  |    45  |    65  |    55  |   60  |   68  |   70  |   64  |    58  | Bass boost + presence peak — emphasizes drums and vocals |
| Genre   | `pop`          |   65  |   58  |    50  |    60  |    55  |   58  |   62  |   64  |   60  |    56  | Moderate bass + treble — warm and clear |
| Genre   | `metal`        |   75  |   65  |    40  |    68  |    50  |   58  |   68  |   74  |   68  |    60  | Heavy bass + aggressive presence — drums and guitars |
| Genre   | `hip_hop`      |   75  |   70  |    50  |    58  |    52  |   54  |   56  |   58  |   56  |    52  | Heavy bass + sub-bass emphasis — thump-focused |
| Genre   | `rap`          |   72  |   68  |    48  |    62  |    54  |   60  |   64  |   62  |   56  |    52  | Similar to `hip_hop` with slight vocal clarity |
| Genre   | `jazz`         |   60  |   55  |    55  |    58  |    56  |   58  |   60  |   58  |   54  |    52  | Smooth bass, less aggressive |
| Genre   | `blues`        |   65  |   62  |    52  |    60  |    56  |   60  |   62  |   60  |   54  |    50  | Warm bass, vocal emphasis |
| Genre   | `classical`    |   55  |   52  |    52  |    56  |    54  |   56  |   58  |   56  |   54  |    52  | Subtle, natural boost — clarity without aggression |
| Genre   | `ambient`      |   52  |   50  |    48  |    54  |    52  |   54  |   56  |   54  |   56  |    58  | Smooth, spacious — emphasis on atmosphere |
| Genre   | `electronic`   |   70  |   65  |    48  |    65  |    52  |   56  |   62  |   66  |   64  |    60  | Punchy bass + presence — synths and beats |
| Genre   | `edm`          |   78  |   72  |    45  |    70  |    50  |   54  |   64  |   72  |   68  |    62  | Heavy sub-bass + aggressive presence |
| Utility | `flat`         |   50  |   50  |    50  |    50  |    50  |   50  |   50  |   50  |   50  |    50  | Neutral reference — no boost/cut |
| Utility | `off`          |   50  |   50  |    50  |    50  |    50  |   50  |   50  |   50  |   50  |    50  | Neutral (alias of `flat`) |
| Utility | `bass_boost`   |   66  |   56  |    48  |    62  |    54  |   50  |   50  |   48  |   46  |    44  | Heavy low-end emphasis |
| Utility | `treble_boost` |   45  |   50  |    60  |    68  |    58  |   64  |   68  |   72  |   74  |    76  | Opposite of `bass_boost` — emphasizes highs |
| Utility | `warm`         |   58  |   56  |    54  |    52  |    52  |   50  |   48  |   46  |   44  |    42  | Reduces harshness — good for bright headphones/speakers |
| Utility | `bright`       |   52  |   54  |    56  |    62  |    64  |   66  |   68  |   70  |   72  |    74  | Counteracts dull sources |

Values are `amixer` percentage levels across all 10 bands of the ALSA `equal` plugin. See `PRESETS` in `app.py` for the source of truth. [mpd-audio](https://github.com/bonelifer/mpd-audio)'s `mpd-eq` helper (from `setup-alsa-equalizer.sh`) ships the identical values as built-in presets, so `mpd-eq load rock` and `/eq/rock` here apply the same settings — the two tables are kept in sync by hand across the two repos.

## Requirements

- Debian/Ubuntu Linux with ALSA (for the `apt-get` packages `install.sh` installs)
- ALSA `equal` plugin wired into your ALSA config (the plugin package is installed automatically by `install.sh`; the `.asoundrc`/`asound.conf` wiring is hardware-specific and covered below)

`install.sh` installs the rest for you: `amixer` comes from `alsa-utils`, and it also installs `libasound2-plugin-equal` and `python3-cherrypy3` via `apt-get`.

## Configuring the ALSA `equal` plugin

Installing `libasound2-plugin-equal` gives you the plugin, but ALSA still needs to be told to route audio through it. This goes in `~/.asoundrc` for the user whose audio you want equalized (not necessarily the user running `eqctl`), or `/etc/asound.conf` to apply system-wide:

```
pcm.plugequal {
    type equal;
    slave.pcm "plughw:0,0";
}

ctl.equal {
    type equal;
}

pcm.!default {
    type plug;
    slave.pcm "plugequal";
}
```

Replace `plughw:0,0` with your actual card/device (check `aplay -l`). Making `pcm.!default` point at `plugequal` means any application writing to the default ALSA device gets equalized automatically. Apps that open a hardware device directly (e.g. `hw:0`) bypass it. After editing, verify the mixer exists with:

```bash
alsamixer -D equal
```

If that opens without error, `eqctl`'s `amixer -D equal sset ...` calls will work.

For more detail or a different routing setup (e.g. layering with `dmix` for multiple simultaneous outputs), see:

- [Advanced Linux Sound Architecture (ArchWiki)](https://wiki.archlinux.org/title/Advanced_Linux_Sound_Architecture), Equalizer section.
- [Adding equalization using alsaeq (HiFiBerry)](https://www.hifiberry.com/docs/software/guide-adding-equalization-using-alsaeq/), a worked `asound.conf` example. The config is hardware-agnostic even though the guide is published by a Raspberry Pi audio HAT vendor.

## Setup

1. Run the installer as root — it installs all dependencies via `apt-get`, then detects the user that invoked `sudo` and installs/runs the service as that user, not root:
   ```bash
   sudo bash install.sh
   ```
   Invoking it as `bash install.sh` (rather than `sudo ./install.sh`) avoids relying on the script's execute bit.
   This installs `python3-cherrypy3` and `libasound2-plugin-equal`, copies `app.py` to `~/bin/`. On first install, it prompts for a username and password (confirmed by re-entry, rejecting blank values or the literal `changeme`) and writes them to `~/bin/eqctl.env` — later reinstalls leave an existing `eqctl.env` untouched. It then installs and starts the `eqctl` systemd service under your user/group.
2. Check status:
   ```bash
   systemctl status eqctl
   ```

To change credentials later, edit `~/bin/eqctl.env` directly and restart the service (`sudo systemctl restart eqctl`).

## Usage

Open `http://<host>:5000/` in a browser and log in with the credentials from `eqctl.env`.

Or from the command line with curl:
```bash
curl -u changeme:changeme http://localhost:5000/eq/vocal
curl -u changeme:changeme http://localhost:5000/eq/rock
curl -u changeme:changeme http://localhost:5000/eq/hip_hop
```

### Python client (`eqclient.py`)

`eqclient.py` is a small `requests`-based CLI that applies a preset the same way curl does above, useful for scripting or calling the API from another Python program. Requires `python3-requests` and `python3-dotenv` (`sudo apt-get install python3-requests python3-dotenv`).

If `--user`/`--password` aren't given, it falls back to reading `EQCTL_USER`/`EQCTL_PASS` from an `eqctl.env` file — checked in order: an explicit `--env-file` path, `eqctl.env` next to `eqclient.py`, then `~/bin/eqctl.env` (where `install.sh` puts it). This lets you run `eqclient.py` on the same box as the service without repeating credentials on every call. Calling `eqclient.py` from a *different* machine than the server needs its own `eqctl.env` — copy `eqctl.env.example` and fill in the same credentials the server was installed with.

```
usage: eqclient.py [-h] [--host HOST] [--port PORT] [--scheme {http,https}]
                    [--user USER] [--password PASSWORD]
                    [--env-file ENV_FILE] [--timeout TIMEOUT]
                    preset

Apply an ALSA EQ preset via the eqctl web API.

positional arguments:
  preset                Preset name, e.g. vocal, rock, flat

options:
  -h, --help            show this help message and exit
  --host HOST           API host (default: localhost)
  --port PORT           API port (default: 5000)
  --scheme {http,https}
                        URL scheme (default: http)
  --user USER           Basic auth username (EQCTL_USER on the server).
                        Falls back to EQCTL_USER in eqctl.env if omitted.
  --password PASSWORD   Basic auth password (EQCTL_PASS on the server).
                        Falls back to EQCTL_PASS in eqctl.env if omitted.
  --env-file ENV_FILE   Path to an eqctl.env file to read EQCTL_USER/
                        EQCTL_PASS from. Defaults to checking next to
                        eqclient.py, then ~/bin/eqctl.env.
  --timeout TIMEOUT     Request timeout in seconds (default: 5)
```

Examples, from simplest to using every parameter:
```bash
# Credentials picked up automatically from eqctl.env (no --user/--password needed)
python3 eqclient.py vocal

# Explicit credentials
python3 eqclient.py vocal --user changeme --password changeme

# Apply a genre preset
python3 eqclient.py rock --user changeme --password changeme

# Target a different host/port
python3 eqclient.py hip_hop --host 192.168.1.50 --port 5000 --user changeme --password changeme

# Read credentials from a specific env file instead of the default search path
python3 eqclient.py bass_boost --env-file /path/to/eqctl.env

# Every parameter set explicitly
python3 eqclient.py flat \
  --host 192.168.1.50 \
  --port 5000 \
  --scheme http \
  --user changeme \
  --password changeme \
  --env-file /path/to/eqctl.env \
  --timeout 10
```

Exits `0` and prints `OK` on success. Exits `1` and prints an error (`not recognized`, an HTTP status, or a connection error) otherwise, so it's safe to use in scripts.

## Security notes

- Basic Auth credentials are sent base64-encoded, not encrypted. This is fine on a trusted LAN but should sit behind TLS (e.g. a reverse proxy) if exposed beyond that.
- `eqctl.env` contains plaintext credentials — keep it out of version control (already in `.gitignore`) and `chmod 600`.

## Credits

Inspired by [Rogier Reerink](https://github.com/rogierreerink)'s [alsaequal-web-api](https://github.com/rogierreerink/alsaequal-web-api), the original Bash + netcat implementation this project was rewritten from.

## Contributing

Contributions are welcome!

- **Bug reports**: [Open an issue](https://github.com/bonelifer/alsaequal-web-api/issues).
- **Everything else** (questions, feature requests, ideas, general discussion): [Use Discussions](https://github.com/bonelifer/alsaequal-web-api/discussions).
- Pull requests are welcome for bug fixes or discussed features.

## License

This project is licensed under the **GNU General Public License v3.0**.

See [LICENSE](LICENSE) for more information.
