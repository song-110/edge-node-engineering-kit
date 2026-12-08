from __future__ import annotations

import copy
import json
import re
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from edgekit.validation import load_json, validate_document  # noqa: E402


class ValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.examples = ROOT / "examples"
        self.sensor = load_json(self.examples / "sensor-manifest.example.json")
        self.node = load_json(self.examples / "node-profile.example.json")
        self.contract = load_json(
            self.examples / "interface-contract.example.json"
        )

    def test_examples_are_valid(self) -> None:
        for document in (self.sensor, self.node, self.contract):
            with self.subTest(schema=document["schema_version"]):
                self.assertEqual([], validate_document(document))

    def test_sensor_rejects_inverted_range(self) -> None:
        document = copy.deepcopy(self.sensor)
        document["sensor"]["measurement"]["minimum"] = 200
        messages = [issue.message for issue in validate_document(document)]
        self.assertIn("must be greater than minimum", messages)

    def test_sensor_requires_i2c_address(self) -> None:
        document = copy.deepcopy(self.sensor)
        del document["sensor"]["transport"]["address"]
        messages = [issue.message for issue in validate_document(document)]
        self.assertTrue(
            any("I2C transport requires" in message for message in messages)
        )

    def test_non_idempotent_operation_cannot_retry(self) -> None:
        document = copy.deepcopy(self.contract)
        document["interface"]["operations"][0]["idempotency"] = "forbidden"
        messages = [issue.message for issue in validate_document(document)]
        self.assertIn("non-idempotent operations cannot be retried", messages)

    def test_duplicate_service_names_are_rejected(self) -> None:
        document = copy.deepcopy(self.node)
        document["services"].append(copy.deepcopy(document["services"][0]))
        messages = [issue.message for issue in validate_document(document)]
        self.assertIn("service names must be unique", messages)

    def test_unknown_schema_is_rejected(self) -> None:
        document = {"schema_version": "edgekit.unknown/1.0"}
        issues = validate_document(document)
        self.assertEqual(1, len(issues))
        self.assertIn("unsupported", issues[0].message)

    def test_json_round_trip_examples(self) -> None:
        for path in self.examples.glob("*.json"):
            text = path.read_text(encoding="utf-8")
            parsed = json.loads(text)
            self.assertEqual(parsed, json.loads(json.dumps(parsed)))

    def test_schema_files_are_valid_json(self) -> None:
        schema_files = list((ROOT / "schemas").glob("*.schema.json"))
        self.assertGreater(len(schema_files), 0)
        for path in schema_files:
            with self.subTest(path=path.name):
                document = load_json(path)
                self.assertIn("$schema", document)
                self.assertIn("$id", document)

    def test_markdown_relative_links_exist(self) -> None:
        link_pattern = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
        markdown_files = [ROOT / "README.md", *ROOT.glob("docs/*.md")]
        for path in markdown_files:
            text = path.read_text(encoding="utf-8")
            for target in link_pattern.findall(text):
                if target.startswith(("http://", "https://", "#")):
                    continue
                relative_target = target.split("#", 1)[0]
                with self.subTest(document=path.name, target=target):
                    self.assertTrue(
                        (path.parent / relative_target).exists(),
                        f"{target} does not exist from {path}",
                    )


if __name__ == "__main__":
    unittest.main()
