"""Fetch a newer published release; never update or download automatically."""
import json
import re
import urllib.request
from urllib.parse import urlparse

REPOSITORY = "az37661sammy/Cisco-Ringtone-Converter"
API_URL = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"


def _version_tuple(version):
    """Accept stable vMAJOR.MINOR.PATCH releases only."""
    match = re.fullmatch(r"[vV]?(\d+)\.(\d+)\.(\d+)", str(version).strip())
    return tuple(map(int, match.groups())) if match else None


def check_for_update(installed_version, timeout=6):
    """Return {version, url} only if a newer stable GitHub release exists."""
    installed = _version_tuple(installed_version)
    if installed is None:
        return None
    try:
        request = urllib.request.Request(
            API_URL,
            headers={
                "User-Agent": "Cisco-Ringtone-Converter-Update-Checker",
                "Accept": "application/vnd.github+json",
            },
        )
        with urllib.request.urlopen(request, timeout=timeout) as response:
            release = json.load(response)
        if not isinstance(release, dict) or release.get("draft") or release.get("prerelease"):
            return None
        tag = str(release.get("tag_name", ""))
        latest = _version_tuple(tag)
        url = str(release.get("html_url", ""))
        parsed = urlparse(url)
        expected_path = "/" + REPOSITORY + "/releases/tag/"
        if (latest is not None and latest > installed
                and parsed.scheme == "https"
                and parsed.netloc.lower() == "github.com"
                and parsed.path.startswith(expected_path)
                and not parsed.username and not parsed.password):
            return {"version": tag, "url": url}
    except Exception:
        # Offline, rate-limited, missing release, and network errors are nonfatal.
        return None
    return None
