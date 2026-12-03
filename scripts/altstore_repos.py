import argparse
import json
import os
import re
import urllib.request
from pathlib import Path

OWNER = "mrdrvt99"
REPO = "Telegram"
RAW_BASE = f"https://raw.githubusercontent.com/{OWNER}/{REPO}/main"
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")

CLIENTS = {
    "telegram": {
        "title": "Telegram Tweaks",
        "identifier": "com.mrdrvt99.telegram",
        "bundle_id": "ph.telegra.Telegraph",
        "subtitle": "Automated Telegram IPA builds",
        "description": "AltStore/Feather/SideStore/LiveContainer source for Telegram (Lead, TGExtra, iQTele).",
        "icon": f"{RAW_BASE}/assets/Telegram.png",
        "tint": "24A1DE",
        "keywords": ["telegram"],
        "exclude": ["swiftgram", "turrit", "nicegram", "vartagram", "nagram"],
    },
    "swiftgram": {
        "title": "Swiftgram Tweaks",
        "identifier": "com.mrdrvt99.swiftgram",
        "bundle_id": "app.swiftgram.ios",
        "subtitle": "Automated Swiftgram IPA builds",
        "description": "AltStore/Feather/SideStore/LiveContainer source for Swiftgram (Lead, TGExtra, iQTele).",
        "icon": f"{RAW_BASE}/assets/Swiftgram.png",
        "tint": "0088CC",
        "keywords": ["swiftgram"],
        "exclude": [],
    },
    "turrit": {
        "title": "Turrit Tweaks",
        "identifier": "com.mrdrvt99.turrit",
        "bundle_id": "com.seastar.turrit",
        "subtitle": "Automated Turrit IPA builds",
        "description": "AltStore/Feather/SideStore/LiveContainer source for Turrit (Lead, TGExtra, iQTele).",
        "icon": f"{RAW_BASE}/assets/Turrit.png",
        "tint": "1E90FF",
        "keywords": ["turrit"],
        "exclude": [],
    },
}

TWEAKS = [
    {"key": "lead", "label": "Lead", "dev": "Lead", "bundle_suffix": "lead"},
    {"key": "tgextra", "label": "TGExtra", "dev": "TGExtra", "bundle_suffix": "tgextra"},
    {"key": "iqtele", "label": "iQTele", "dev": "iQTele", "bundle_suffix": "iqtele"},
]

COMMON_ENTITLEMENTS = [
    "aps-environment",
    "com.apple.developer.associated-domains",
    "com.apple.security.application-groups",
    "keychain-access-groups",
    "com.apple.developer.siri",
    "com.apple.developer.usernotifications.time-sensitive",
    "com.apple.developer.usernotifications.communication",
    "get-task-allow",
]


def fetch_releases():
    url = f"https://api.github.com/repos/{OWNER}/{REPO}/releases?per_page=100"
    req = urllib.request.Request(url)
    req.add_header("Accept", "application/vnd.github+json")
    if GITHUB_TOKEN:
        req.add_header("Authorization", f"Bearer {GITHUB_TOKEN}")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))


def extract_version(filename: str, tag_name: str, tweak_key: str) -> str:
    stem = Path(filename).stem
    pattern = rf"^[A-Za-z0-9._-]+?_(\d+\.\d+(?:\.\d+)*)_{re.escape(tweak_key)}_"
    m = re.search(pattern, stem, re.IGNORECASE)
    if m:
        return m.group(1)
    m_tag = re.search(r"(\d+\.\d+(?:\.\d+)*)", tag_name)
    if m_tag:
        return m_tag.group(1)
    m_any = re.search(r"(\d+\.\d+(?:\.\d+)*)", stem)
    return m_any.group(1) if m_any else "1.0.0"


def matches_client(text: str, cfg: dict) -> bool:
    low = text.lower()
    if any(ex in low for ex in cfg["exclude"]):
        return False
    return any(kw in low for kw in cfg["keywords"])


def tweak_bundle_id(base_bundle_id: str, suffix: str) -> str:
    return f"{base_bundle_id}.{suffix}"


def resolve_target_clients(cli_client: str | None) -> list[str]:
    if cli_client:
        key = cli_client.strip().lower()
        if key in CLIENTS:
            return [key]
        return []
    env_client = os.environ.get("TARGET_CLIENT", "").strip().lower()
    if env_client in CLIENTS:
        return [env_client]
    return list(CLIENTS.keys())


def build_client_source(client_key: str, cfg: dict, releases: list[dict]) -> dict:
    client_apps = []

    for tweak in TWEAKS:
        versions = []
        for rel in releases:
            if rel.get("draft"):
                continue
            tag = rel.get("tag_name", "")
            rel_name = rel.get("name", "")

            for asset in rel.get("assets", []):
                asset_name = asset.get("name", "")
                if not asset_name.lower().endswith(".ipa"):
                    continue

                combined_context = f"{tag} {rel_name} {asset_name}"
                if not matches_client(combined_context, cfg):
                    continue
                if tweak["key"] not in asset_name.lower():
                    continue

                ver = extract_version(asset_name, tag, tweak["key"])
                date_str = asset.get("updated_at") or rel.get("published_at")
                versions.append({
                    "version": ver,
                    "date": date_str,
                    "localizedDescription": f"{cfg['title'].replace(' Tweaks', '')} {ver} with {tweak['label']}",
                    "downloadURL": asset["browser_download_url"],
                    "size": asset["size"],
                    "minOSVersion": "15.0",
                })

        seen = set()
        unique_versions = []
        for v in sorted(versions, key=lambda x: x["date"], reverse=True):
            if v["version"] not in seen:
                seen.add(v["version"])
                unique_versions.append(v)

        if not unique_versions:
            continue

        latest = unique_versions[0]
        client_label = cfg["title"].replace(" Tweaks", "")
        app_entry = {
            "name": f"{client_label} ({tweak['label']})",
            "bundleIdentifier": tweak_bundle_id(cfg["bundle_id"], tweak["bundle_suffix"]),
            "developerName": tweak["dev"],
            "subtitle": f"{client_label} + {tweak['label']}",
            "localizedDescription": f"{client_label} pre-patched with {tweak['label']}.",
            "category": "social",
            "version": latest["version"],
            "versionDate": latest["date"],
            "versionDescription": latest["localizedDescription"],
            "downloadURL": latest["downloadURL"],
            "size": latest["size"],
            "iconURL": cfg["icon"],
            "tintColor": cfg["tint"],
            "screenshotURLs": [],
            "appPermissions": {
                "entitlements": COMMON_ENTITLEMENTS,
                "privacy": {},
            },
            "versions": unique_versions,
        }
        client_apps.append(app_entry)

    source_json = {
        "name": cfg["title"],
        "identifier": cfg["identifier"],
        "apiVersion": "v2",
        "subtitle": cfg["subtitle"],
        "description": cfg["description"],
        "iconURL": cfg["icon"],
        "website": f"https://github.com/{OWNER}/{REPO}",
        "sourceURL": f"{RAW_BASE}/{client_key}.json",
        "apps": client_apps,
        "news": [],
    }
    Path(f"{client_key}.json").write_text(json.dumps(source_json, indent=2) + "\n", encoding="utf-8")
    return source_json


def rebuild_combined_apps():
    all_apps = []
    for client_key in CLIENTS:
        p = Path(f"{client_key}.json")
        if p.exists():
            data = json.loads(p.read_text(encoding="utf-8"))
            all_apps.extend(data.get("apps", []))

    combined_json = {
        "name": "Telegram Tweaks AIO",
        "identifier": "com.mrdrvt99.telegram.aio",
        "apiVersion": "v2",
        "subtitle": "All Telegram, Swiftgram & Turrit Tweaks",
        "description": "Combined AltStore/ESign/Feather/SideStore source for Telegram, Swiftgram, and Turrit (Lead, TGExtra, iQTele).",
        "iconURL": f"{RAW_BASE}/assets/Telegram.png",
        "website": f"https://github.com/{OWNER}/{REPO}",
        "sourceURL": f"{RAW_BASE}/apps.json",
        "apps": all_apps,
        "news": [],
    }
    Path("apps.json").write_text(json.dumps(combined_json, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--client", choices=list(CLIENTS.keys()), default=None)
    args = parser.parse_args()

    targets = resolve_target_clients(args.client)
    if not targets:
        return

    releases = fetch_releases()
    for client_key in targets:
        build_client_source(client_key, CLIENTS[client_key], releases)

    rebuild_combined_apps()


if __name__ == "__main__":
    main()
