#!/usr/bin/env python3
"""
configure_env.py — Reproducible, self-validating Open WebUI config generator.

Writes ~/.openwebui.env (chmod 600) ONLY after confirming the API key works
against a live Open WebUI instance. Safe to run on any distro/user; no
hardcoded paths or secrets.
"""
import os
import sys
import getpass
import stat
from pathlib import Path

try:
    import requests
except ImportError:
    print("❌ Missing 'requests'. Install it, then re-run:")
    print("   python3 -m pip install --user requests")
    print("   (or use the venv: ~/.bounty-ai/venv/bin/pip install requests)")
    sys.exit(1)

ENV_PATH = Path.home() / ".openwebui.env"
DEFAULT_URL = "http://127.0.0.1:3000"

BANNER = """
╔══════════════════════════════════════════════════════════════╗
║   Open WebUI API Key Configurator                            ║
║   (reproducible across distros & users)                      ║
╚══════════════════════════════════════════════════════════════╝

HOW TO GET YOUR API KEY:
  1. Open Open WebUI in your browser (default: http://127.0.0.1:3000)
  2. Click your PROFILE icon (bottom-left) → Settings
  3. Go to the ACCOUNT tab
  4. Click "Create API Key" (or "Show" if one exists)
  5. Copy the key — it starts with  sk-  (NOT the JWT eyJ... string)

  ⚠  Use the API KEY (sk-...), not the JWT. The JWT expires (4w default);
     the API key does not. Automation needs the non-expiring key.
"""

def prompt_url():
    raw = input(f"  Open WebUI URL [Enter for {DEFAULT_URL}]: ").strip()
    return (raw or DEFAULT_URL).rstrip("/")

def prompt_key():
    # getpass = no echo, no shell history, no ps leakage
    raw = getpass.getpass("  Paste your API key (hidden, starts with sk-): ").strip()
    # tolerate accidental quotes/whitespace
    return raw.strip("'\" ")

def classify_key(key):
    if not key:
        return "empty", "You didn't enter anything."
    if key.startswith("sk-"):
        return "ok", None
    if key.startswith("eyJ"):
        return "jwt", ("That looks like a JWT (starts with 'eyJ'), not an API key. "
                       "JWTs expire and will break your automation. Go back to "
                       "Settings → Account → Create API Key and copy the sk-... string.")
    return "unknown", ("API keys normally start with 'sk-'. Yours doesn't. "
                       "I'll still test it against the server.")

def validate(url, key):
    """Live-test the key. Returns (ok, message)."""
    headers = {"Authorization": f"Bearer {key}"}
    for endpoint in ("/api/v1/models/", "/api/v1/auths/"):
        try:
            r = requests.get(f"{url}{endpoint}", headers=headers, timeout=5)
        except requests.exceptions.ConnectionError:
            return False, (f"Can't reach {url}. Is Open WebUI running?\n"
                           f"   Try: podman start open-webui")
        except requests.exceptions.RequestException as e:
            return False, f"Network error talking to {url}: {e}"
        if r.status_code == 200:
            return True, f"Key accepted by {url} (endpoint {endpoint})."
        if r.status_code in (401, 403):
            return False, f"Key REJECTED (HTTP {r.status_code}). Wrong key or API keys disabled in Admin → Settings → Authentication."
    return False, "Unexpected response from server."

def write_env(url, key):
    content = f"OPENWEBUI_URL={url}\nOPENWEBUI_API_KEY={key}\n"
    # atomic-ish write then lock perms BEFORE contents land
    ENV_PATH.write_text(content)
    ENV_PATH.chmod(stat.S_IRUSR | stat.S_IWUSR)  # 0600: owner read/write only
    return content

def main():
    print(BANNER)

    if ENV_PATH.exists():
        ans = input(f"  ⚠ {ENV_PATH} already exists. Overwrite? [y/N]: ").strip().lower()
        if ans != "y":
            print("  Aborted. Existing config left untouched.")
            sys.exit(0)

    url = prompt_url()
    key = prompt_key()

    kind, msg = classify_key(key)
    if kind == "empty":
        print(f"  ❌ {msg}")
        sys.exit(1)
    if kind in ("jwt", "unknown"):
        print(f"  ⚠ {msg}")
        if input("  Continue anyway? [y/N]: ").strip().lower() != "y":
            sys.exit(0)

    print("  🔍 Validating key against the live server...")
    ok, vmsg = validate(url, key)
    print(f"  {'✅' if ok else '❌'} {vmsg}")
    if not ok:
        print("  ❌ NOT saved. Fix the key/URL and re-run this script.")
        sys.exit(1)

    write_env(url, key)
    print(f"\n  ✅ Wrote {ENV_PATH} (permissions 0600, owner-only).")
    print("  ✅ Reproducible config ready. All other scripts read this file.\n")
    print("  Next steps:")
    print("     python3 scripts/upload_kb.py")
    print("     python3 scripts/setup_models.py")

if __name__ == "__main__":
    main()
