#!/usr/bin/env python3
"""Command-line client for the ALSA Equalizer Web API.

Applies an EQ preset by calling GET /eq/<preset> over HTTP Basic Auth,
the same request curl examples in the README make, but as a reusable script.
"""

import argparse
import os
import sys

import requests
from dotenv import dotenv_values

# Where to look for EQCTL_USER/EQCTL_PASS if --user/--password aren't given,
# checked in order. Matches the eqctl.env location install.sh creates.
ENV_FILE_CANDIDATES = (
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "eqctl.env"),
    os.path.expanduser("~/bin/eqctl.env"),
)


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments for the eqctl client."""
    parser = argparse.ArgumentParser(
        description="Apply an ALSA EQ preset via the eqctl web API."
    )
    parser.add_argument("preset", help="Preset name, e.g. vocal, rock, flat")
    parser.add_argument(
        "--host", default="localhost", help="API host (default: localhost)"
    )
    parser.add_argument(
        "--port", type=int, default=5000, help="API port (default: 5000)"
    )
    parser.add_argument(
        "--scheme",
        default="http",
        choices=["http", "https"],
        help="URL scheme (default: http)",
    )
    parser.add_argument(
        "--user",
        help="Basic auth username (EQCTL_USER on the server). "
        "Falls back to EQCTL_USER in eqctl.env if omitted.",
    )
    parser.add_argument(
        "--password",
        help="Basic auth password (EQCTL_PASS on the server). "
        "Falls back to EQCTL_PASS in eqctl.env if omitted.",
    )
    parser.add_argument(
        "--env-file",
        help="Path to an eqctl.env file to read EQCTL_USER/EQCTL_PASS from. "
        f"Defaults to checking: {', '.join(ENV_FILE_CANDIDATES)}",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=5.0,
        help="Request timeout in seconds (default: 5)",
    )
    return parser.parse_args()


def find_env_file(explicit_path: str | None) -> str | None:
    """Resolve which eqctl.env file to read credentials from, if any."""
    if explicit_path:
        return explicit_path if os.path.isfile(explicit_path) else None
    for candidate in ENV_FILE_CANDIDATES:
        if os.path.isfile(candidate):
            return candidate
    return None


def resolve_credentials(args: argparse.Namespace) -> tuple[str, str]:
    """Get the username/password from CLI args, falling back to eqctl.env."""
    user = args.user
    password = args.password
    if user and password:
        return user, password

    env_path = find_env_file(args.env_file)
    env_values = dotenv_values(env_path) if env_path else {}
    user = user or env_values.get("EQCTL_USER")
    password = password or env_values.get("EQCTL_PASS")

    if not user or not password:
        print(
            "No credentials given and none found in an eqctl.env file. "
            "Pass --user/--password, or point --env-file at a file with "
            "EQCTL_USER/EQCTL_PASS set.",
            file=sys.stderr,
        )
        sys.exit(2)
    return user, password


def apply_preset(args: argparse.Namespace) -> int:
    """Send the preset request and print the result. Returns a process exit code."""
    user, password = resolve_credentials(args)
    url = f"{args.scheme}://{args.host}:{args.port}/eq/{args.preset}"
    try:
        response = requests.get(url, auth=(user, password), timeout=args.timeout)
    except requests.RequestException as exc:
        print(f"Request failed: {exc}", file=sys.stderr)
        return 1

    print(response.text.strip())
    if response.status_code != 200:
        print(f"HTTP {response.status_code}", file=sys.stderr)
        return 1
    return 0


def main() -> int:
    """Entry point."""
    return apply_preset(parse_args())


if __name__ == "__main__":
    sys.exit(main())
