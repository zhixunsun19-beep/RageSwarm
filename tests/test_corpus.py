import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "rageswarm" / "references" / "rage-language-engine"


class CorpusTests(unittest.TestCase):
    def test_verified_sources_are_indexed_without_quotes(self):
        data = json.loads((CORPUS / "corpus" / "verified-sources.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(data["sources"]), 8)
        for row in data["sources"]:
            self.assertEqual(row["verification"], "indexed")
            self.assertIsNone(row["original_text"])

    def test_speech_patterns_nine_features(self):
        data = json.loads((CORPUS / "corpus" / "speech-patterns.json").read_text(encoding="utf-8"))
        self.assertEqual(len(data["features"]), 9)
        self.assertTrue(all(f.get("synthetic") for f in data["features"]))

    def test_domain_files_exist(self):
        for name in ("academic", "programming", "mathematics", "data-science", "translation", "general"):
            path = CORPUS / "domains" / f"{name}.md"
            self.assertTrue(path.is_file(), name)
            self.assertGreater(path.stat().st_size, 40)


if __name__ == "__main__":
    unittest.main()
