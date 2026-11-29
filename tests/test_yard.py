"""A dry-yard load may consume only same-interval curtailment from the farm."""

import contextlib
import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from floridafarm.cli import main
from floridafarm.indoor import IndoorScenarioError
from floridafarm.yard import yard_window


class YardWindowTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.config = ROOT / "config/indoor-simulation.json"
        self.manifest = self.root / "component-manifest.json"
        self.component = {"componentId": "BF-001", "name": "OCE-CTL-01", "kind": "fleet_entry",
                          "revision": "test", "electricEnergy_kWh": 12}
        self.document = {"schemaVersion": "1.0.0", "exportId": "BUNKER-01-COMPONENT-MANIFEST",
                         "exportType": "SYNTHETIC_COMPONENT_MANIFEST_EXPORT", "projectId": "BUNKER-01",
                         "status": "SYNTHETIC_UNREVIEWED", "constructionAuthorized": False,
                         "habitatDailyOperatingDemandIncluded": False, "physicalValidationPerformed": False,
                         "components": [self.component]}

    def write_manifest(self):
        self.manifest.write_text(json.dumps(self.document), encoding="utf-8")
        return hashlib.sha256(self.manifest.read_bytes()).hexdigest()

    def test_cli_reports_shortage_and_exact_farm_producer_digest(self):
        digest = self.write_manifest()
        farm = self.root / "farm.json"
        with contextlib.redirect_stdout(io.StringIO()):
            main(["simulate-day", "--config", str(self.config), "--json-out", str(farm),
                  "--markdown-out", str(self.root / "farm.md")])
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            main(["yard-window", "--config", str(self.config), "--equipment-manifest", str(self.manifest),
                  "--expect-equipment-sha256", digest, "--window", "690", "780", "--task-power-kw", "2"])
        report = json.loads(output.getvalue())
        self.assertEqual(report["component"]["component_manifest_sha256"], digest)
        self.assertEqual(report["farm_report_sha256"], hashlib.sha256(farm.read_bytes()).hexdigest())
        self.assertEqual(report["totals"]["task_unserved_kwh"], 3)
        self.assertEqual(report["totals"]["task_credited_kwh"], 0)

    def test_partial_interval_spill_cannot_cover_later_shortage_or_replace_construction_energy(self):
        cfg = json.loads(self.config.read_bytes())
        cfg["solar"]["power_kw_by_interval"][11] = 100
        modified = self.root / "solar.json"
        modified.write_text(json.dumps(cfg), encoding="utf-8")
        farm = self.root / "farm.json"
        with contextlib.redirect_stdout(io.StringIO()):
            main(["simulate-day", "--config", str(modified), "--json-out", str(farm),
                  "--markdown-out", str(self.root / "farm.md")])
        spill = json.loads(farm.read_bytes())["intervals"][11]["solar_curtailed_kwh"]
        self.assertGreater(spill, 6)
        for construction_kwh in (None, 0, 12, 9999):
            with self.subTest(construction_kwh=construction_kwh):
                self.component["electricEnergy_kWh"] = construction_kwh
                report = yard_window(modified, self.manifest, self.write_manifest(), 690, 780, 2.0)
                first, second = report["intervals"]
                self.assertEqual((first["start_minute"], first["end_minute"]), (690, 720))
                self.assertAlmostEqual(first["curtailed_solar_in_window_kwh"], spill / 2)
                self.assertAlmostEqual(first["remaining_curtailed_kwh"], spill / 2 - 1)
                self.assertEqual((first["task_credited_kwh"], second["task_credited_kwh"]), (1, 0))
                self.assertEqual(report["totals"]["task_unserved_kwh"], 2)
                self.assertEqual(report["totals"]["task_requested_kwh"], 3)

    def test_manifest_binding_identity_and_bounds(self):
        digest = self.write_manifest()
        for start, end, power in ((0, 0, 1), (-1, 120, 1), (30, 1441, 1), (0, 10, -1),
                                  (0, 10, float("nan")), (0, 10, float("inf"))):
            with self.subTest(start=start, end=end, power=power), self.assertRaises(IndoorScenarioError):
                yard_window(self.config, self.manifest, digest, start, end, power)
        self.manifest.write_bytes(self.manifest.read_bytes() + b"\n")
        with self.assertRaisesRegex(IndoorScenarioError, "SHA-256"):
            yard_window(self.config, self.manifest, digest, 0, 60, 1)
        for key, bad in (("components", []), ("components", [self.component, self.component]),
                         ("components", [{**self.component, "kind": "work_package"}]),
                         ("constructionAuthorized", True), ("physicalValidationPerformed", 0)):
            with self.subTest(key=key):
                previous = self.document[key]
                self.document[key] = bad
                with self.assertRaises(IndoorScenarioError):
                    yard_window(self.config, self.manifest, self.write_manifest(), 0, 60, 1)
                self.document[key] = previous
