import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from sync_plugins import BRANCH_RAW, REPO, REVISION_API, collect, pinned_base, sync, validated_names

SHA = "a" * 40
NAME = "ExampleProvider"
DATA = {NAME + ".cs3": b"demo extension", NAME + ".jar": b"demo jar"}
def digest(b):
    return "sha256-" + hashlib.sha256(b).hexdigest()

ENTRY = {
    "name": NAME, "internalName": NAME, "version": 1, "apiVersion": 1, "status": 1,
    "authors": ["Example"], "tvTypes": ["Others"], "repositoryUrl": f"https://github.com/{REPO}",
    "url": BRANCH_RAW + NAME + ".cs3",
    "fileSize": len(DATA[NAME+".cs3"]), "fileHash": digest(DATA[NAME+".cs3"]),
    "jarUrl": BRANCH_RAW + NAME + ".jar",
    "jarFileSize": len(DATA[NAME+".jar"]), "jarHash": digest(DATA[NAME+".jar"])
}
CONFIG = {"upstream": REPO, "branch": "builds", "enabled": [NAME]}


def get(url):
    if url == REVISION_API:
        return json.dumps({"commit": {"sha": SHA}}).encode()
    if url == pinned_base(SHA) + "plugins.json":
        return json.dumps([ENTRY]).encode()
    return DATA[url.removeprefix(pinned_base(SHA))]


class CatalogTests(unittest.TestCase):
    def test_valid(self):
        new = collect([ENTRY], [NAME], SHA, [], get)
        self.assertEqual(new[0]["url"], pinned_base(SHA) + NAME + ".cs3")
        self.assertEqual(new[0]["fileHash"], ENTRY["fileHash"])

    def test_missing_and_duplicate(self):
        for entries in ([], [ENTRY, ENTRY]):
            with self.assertRaises(ValueError):
                collect(entries, [NAME], SHA, [], get)

    def test_unsafe_url(self):
        bad = dict(ENTRY, url="https://example.invalid/plugin.cs3")
        with self.assertRaises(ValueError):
            collect([bad], [NAME], SHA, [], get)

    def test_corrupt_bytes(self):
        with self.assertRaises(ValueError):
            collect([ENTRY], [NAME], SHA, [], lambda _: b"bad")

    def test_downgrade(self):
        with self.assertRaises(ValueError):
            collect([ENTRY], [NAME], SHA, [dict(ENTRY, version=2)], get)

    def test_same_version_hash_change(self):
        with self.assertRaises(ValueError):
            collect([ENTRY], [NAME], SHA, [dict(ENTRY, fileHash=digest(b"old"))], get)

    def test_selection_validation(self):
        for config in (dict(CONFIG, upstream="unknown/repo"), dict(CONFIG, enabled=[NAME, NAME])):
            with self.assertRaises(ValueError):
                validated_names(config)

    def test_transactional_update(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root/"sources.json").write_text(json.dumps(CONFIG))
            (root/"plugins.json").write_text("[]")
            self.assertTrue(sync(root, get))
            saved = (root/"plugins.json").read_bytes()
            self.assertFalse(sync(root, get))
            failing = lambda url: b"bad" if url.endswith(".cs3") else get(url)
            with self.assertRaises(ValueError):
                sync(root, failing)
            self.assertEqual((root/"plugins.json").read_bytes(), saved)

    def test_published_manifest(self):
        root = Path(__file__).resolve().parent
        names = validated_names(json.loads((root/"sources.json").read_text()))
        entries = json.loads((root/"plugins.json").read_text())
        self.assertEqual([p["internalName"] for p in entries], names)
        for p in entries:
            for field in ("url", "jarUrl"):
                self.assertRegex(p[field], r"^https://raw\.githubusercontent\.com/recloudstream/extensions/[0-9a-f]{40}/")


if __name__ == "__main__":
    unittest.main()
