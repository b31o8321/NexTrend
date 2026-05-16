"""Apple Notes publisher — pushes a markdown digest into macOS Notes app.

First run will trigger a macOS permission prompt (System Settings → Privacy → Automation
→ Terminal → Notes). User must grant. Subsequent runs are silent.
"""
from __future__ import annotations
import subprocess
import logging
from html import escape

log = logging.getLogger(__name__)

DEFAULT_FOLDER = "NexTrend"

APPLESCRIPT = r"""
on run argv
    set folderName to item 1 of argv
    set noteTitle to item 2 of argv
    set noteBody to item 3 of argv
    tell application "Notes"
        if not (exists folder folderName) then
            make new folder with properties {name:folderName}
        end if
        tell folder folderName
            make new note with properties {name:noteTitle, body:noteBody}
        end tell
    end tell
end run
"""


def md_to_notes_html(md: str) -> str:
    """Minimal markdown → HTML for Apple Notes."""
    out: list[str] = []
    for raw in md.split("\n"):
        s = raw.rstrip()
        if not s:
            out.append("<br>")
            continue
        if s.startswith("## "):
            out.append(f"<h2>{escape(s[3:])}</h2>")
            continue
        if s.startswith("# "):
            out.append(f"<h1>{escape(s[2:])}</h1>")
            continue
        s = s.replace("**", "").replace("*", "")
        out.append(f"<div>{escape(s)}</div>")
    return "\n".join(out)


def publish_to_notes(
    title: str,
    body_md: str,
    folder: str = DEFAULT_FOLDER,
) -> tuple[bool, str | None]:
    """Push one note into Apple Notes under `folder` (creates folder if missing).

    Returns (success, error_message).
    """
    html_body = md_to_notes_html(body_md)
    try:
        result = subprocess.run(
            ["osascript", "-e", APPLESCRIPT, folder, title, html_body],
            capture_output=True, text=True, timeout=30,
        )
        if result.returncode == 0:
            return True, None
        err = (result.stderr or result.stdout).strip()
        log.warning("notes publish failed: %s", err)
        return False, err
    except FileNotFoundError:
        return False, "osascript not available (macOS only)"
    except subprocess.TimeoutExpired:
        return False, "osascript timed out"
    except Exception as e:
        log.warning("notes publish exception: %s", e)
        return False, str(e)
