"""Synchronise a reviewed list of official CloudStream extensions."""
from __future__ import annotations

import hashlib
import json
import re
import sys
import urllib.request
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent
REPO = "recloudstream/extensions"
BRANCH = "builds"
BRANCH_RAW = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/"
REVISION_API = f"https://api.github.com/repos/{REPO}/branches/{BRANCH}"
MAX_BYTES = 8 * 1024 * 1024
SHA = re.compile(r"[0-9a-f]{40}")
HASH = re.compile(r"sha256-[0-9a-f]{64}")
NAME = re.compile(r"[A-Za-z0-9_]+")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("Unexpected HTTP redirect")


def fetch(url: str) -> bytes:
    # All callers construct exact HTTPS GitHub URLs, not URLs from remote JSON.
    req = urllib.request.Request(url, headers={"User-Agent": "NicoStream-manifest/1"})
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=30) as resp:
        body = resp.read(MAX_BYTES + 1)
    if len(body) > MAX_BYTES:
        raise ValueError("Response exceeds size limit")
    return body


def validated_names(config: dict) -> list[str]:
    if config.get("upstream") != REPO or config.get("branch") != BRANCH:
        raise ValueError("Upstream must be the reviewed official repository")
    names = config.get("enabled")
    if not isinstance(names, list) or not names or any(
        not isinstance(n, str) or not NAME.fullmatch(n) for n in names
    ):
        raise ValueError("Invalid extension selection")
    if len(set(names)) != len(names):
        raise ValueError("Duplicate extension in selection")
    return names


def pinned_base(sha: str) -> str:
    if not isinstance(sha, str) or not SHA.fullmatch(sha):
        raise ValueError("Invalid upstream commit")
    return f"https://raw.githubusercontent.com/{REPO}/{sha}/"


def positive(value) -> bool:
    return type(value) is int and value > 0


def verify_artifact(blob: bytes, size: int, digest: str) -> None:
    if len(blob) != size or "sha256-" + hashlib.sha256(blob).hexdigest() != digest:
        raise ValueError("Artifact size or SHA-256 mismatch")


def collect(upstream: list, names: list[str], sha: str, previous: list,
            get: Callable[[str], bytes] = fetch) -> list:
    base = pinned_base(sha)
    if not isinstance(upstream, list) or any(not isinstance(p, dict) for p in upstream):
        raise ValueError("Invalid upstream manifest")
    if not isinstance(previous, list) or any(not isinstance(p, dict) for p in previous):
        raise ValueError("Invalid previous manifest")
    old = {p["internalName"]: p for p in previous}
    out = []
    for name in names:
        found = [p for p in upstream if p.get("internalName") == name]
        if len(found) != 1:
            raise ValueError(f"{name}: missing or duplicate")
        p = dict(found[0])
        if (p.get("status") != 1 or p.get("apiVersion") != 1
                or not positive(p.get("version")) or p.get("name") != name
                or p.get("repositoryUrl") != f"https://github.com/{REPO}"
                or not p.get("authors") or not p.get("tvTypes")):
            raise ValueError(f"{name}: unexpected metadata")
        prior = old.get(name)
        if prior and p["version"] < prior["version"]:
            raise ValueError(f"{name}: version downgrade blocked")
        for ext, url_key, size_key, hash_key in (
                (".cs3", "url", "fileSize", "fileHash"),
                (".jar", "jarUrl", "jarFileSize", "jarHash")):
            if (p.get(url_key) != BRANCH_RAW + name + ext
                    or not positive(p.get(size_key)) or p[size_key] > MAX_BYTES
                    or not isinstance(p.get(hash_key), str)
                    or not HASH.fullmatch(p[hash_key])):
                raise ValueError(f"{name}: unsafe artifact metadata")
            if prior and p["version"] == prior["version"] and p[hash_key] != prior.get(hash_key):
                raise ValueError(f"{name}: artifact changed without version increase")
            p[url_key] = base + name + ext
            verify_artifact(get(p[url_key]), p[size_key], p[hash_key])
        out.append(p)
    return out


def sync(root: Path = ROOT, get: Callable[[str], bytes] = fetch) -> bool:
    config = json.loads((root / "sources.json").read_text(encoding="utf-8"))
    names = validated_names(config)
    path = root / "plugins.json"
    old = json.loads(path.read_text(encoding="utf-8"))
    sha = json.loads(get(REVISION_API))["commit"]["sha"]
    upstream = json.loads(get(pinned_base(sha) + "plugins.json"))
    updated = collect(upstream, names, sha, old, get)
    if updated == old:
        print(f"Catalogue inchangé : {len(updated)} extensions vérifiées.")
        return False
    temp = root / "plugins.json.tmp"
    temp.write_text(json.dumps(updated, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)
    print(f"Catalogue mis à jour : {len(updated)} extensions vérifiées.")
    return True


if __name__ == "__main__":
    try:
        sync()
    except Exception as exc:
        # Never change the published catalogue on a failed check.
        print(f"Échec de validation : {exc}", file=sys.stderr)
        sys.exit(1)
