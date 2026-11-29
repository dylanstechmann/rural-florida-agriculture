"""CLI smoke test for the isolated indoor simulate-day command."""

import contextlib
import io
import json
import hashlib
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from floridafarm.cli import main  # noqa: E402

CONFIG_PATH = os.path.join(ROOT, "config", "indoor-simulation.json")
COUPLED_CONFIG_PATH = os.path.join(ROOT, "config", "indoor-power-coupled-recovery.json")


class IndoorCliTests(unittest.TestCase):
    def test_water_handoff_pins_the_report_and_reads_configured_capacity(self):
        from pathlib import Path

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            config = json.loads(Path(CONFIG_PATH).read_bytes())
            config["water"]["capacity_l"] = 1250
            (root / "config.json").write_text(json.dumps(config), encoding="utf-8")
            argv = ["simulate-day", "--config", str(root / "config.json"),
                    "--json-out", str(root / "day.json"), "--markdown-out", str(root / "day.md"),
                    "--water-handoff-out", str(root / "handoff.json")]
            self.assertEqual(main(argv), 0)
            self.assertEqual(json.loads((root / "handoff.json").read_bytes()), {
                "schema": "synthetic-farm-water-handoff/1",
                "report_sha256": hashlib.sha256((root / "day.json").read_bytes()).hexdigest(),
                "reservoir_capacity_l": 1250,
            })
            self.assertEqual(main(argv + ["--makeup-outage", "0", "1440"]), 0)
            variant = (root / "day.json").read_bytes()
            self.assertEqual(json.loads(variant)["water_summary"]["makeup_l"], 0)
            self.assertIn("minute 1440", (root / "day.md").read_text(encoding="utf-8"))
            self.assertEqual(json.loads((root / "handoff.json").read_bytes())["report_sha256"],
                             hashlib.sha256(variant).hexdigest())
            with self.assertRaises(SystemExit):
                main(argv + ["--makeup-outage", "100", "100"])
            self.assertEqual((root / "day.json").read_bytes(), variant)
            with self.assertRaises(SystemExit):
                main(argv[:-1] + [str(root / "config.json")])
            self.assertEqual(json.loads((root / "config.json").read_bytes()), config)

    def test_simulate_day_rejects_shared_paths_without_a_handoff(self):
        with tempfile.TemporaryDirectory() as td:
            config = os.path.join(td, "config.json")
            with open(CONFIG_PATH, "rb") as source:
                original = source.read()
            with open(config, "wb") as target:
                target.write(original)
            dry_run = os.path.join(td, "day.json")
            for report, markdown in ((config, dry_run), (dry_run, config), (dry_run, dry_run)):
                argv = [
                    "simulate-day", "--config", config,
                    "--json-out", report, "--markdown-out", markdown,
                ]
                with self.subTest(report=report, markdown=markdown):
                    with self.assertRaises(SystemExit) as error:
                        main(argv)
                    self.assertEqual(error.exception.code, 2)
                    self.assertFalse(os.path.exists(dry_run))
                    with open(config, "rb") as source:
                        self.assertEqual(source.read(), original)

    def test_duplicate_load_name_reports_input_error_before_writing(self):
        from pathlib import Path

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cfg = json.loads(Path(COUPLED_CONFIG_PATH).read_bytes())
            cfg["timers"].append(cfg["timers"][0])
            source = root / "config.json"
            source.write_text(json.dumps(cfg), encoding="utf-8")
            report, markdown, handoff = [root / name for name in ("day.json", "day.md", "handoff.json")]
            args = ["simulate-day", "--config", str(source), "--json-out", str(report),
                    "--markdown-out", str(markdown), "--water-handoff-out", str(handoff)]
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
                main(args)
            self.assertEqual(error.exception.code, 2)
            self.assertIn("duplicate load name in timers", stderr.getvalue())
            self.assertFalse(any(path.exists() for path in (report, markdown, handoff)))

    def test_power_coupled_handoff_v2_pins_report_and_coupling(self):
        from pathlib import Path

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            paths = [root / name for name in ("day.json", "day.md", "handoff.json")]
            argv = [
                "simulate-day", "--config", COUPLED_CONFIG_PATH,
                "--json-out", str(paths[0]), "--markdown-out", str(paths[1]),
                "--water-handoff-out", str(paths[2]),
            ]
            self.assertEqual(main(argv), 0)
            first = [path.read_bytes() for path in paths]
            report = json.loads(first[0])
            handoff = json.loads(first[2])
            self.assertEqual(report["schema_version"], 2)
            self.assertEqual(handoff, {
                "schema": "synthetic-farm-water-handoff/2",
                "report_sha256": hashlib.sha256(first[0]).hexdigest(),
                "reservoir_capacity_l": 1000.0,
                "recovery_power_load": "continuous: pump skid (synthetic load)",
                "coupling_model": report["water_power_coupling"]["model"],
            })
            self.assertEqual(main(argv), 0)
            self.assertEqual([path.read_bytes() for path in paths], first)

    def test_power_coupled_output_collision_fails_before_writing(self):
        from pathlib import Path

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            config = root / "config.json"
            config.write_bytes(Path(COUPLED_CONFIG_PATH).read_bytes())
            original = config.read_bytes()
            for outputs in (
                ("day.json", "day.md", "day.json"),
                ("day.json", "day.md", "day.md"),
                ("day.json", "day.md", "config.json"),
            ):
                with self.subTest(outputs=outputs):
                    argv = [
                        "simulate-day", "--config", str(config),
                        "--json-out", str(root / outputs[0]),
                        "--markdown-out", str(root / outputs[1]),
                        "--water-handoff-out", str(root / outputs[2]),
                    ]
                    with self.assertRaises(SystemExit) as error:
                        main(argv)
                    self.assertEqual(error.exception.code, 2)
                    self.assertEqual(config.read_bytes(), original)
                    self.assertFalse((root / "day.json").exists())
                    self.assertFalse((root / "day.md").exists())

    def test_simulate_day_writes_deterministic_json_and_markdown(self):
        with tempfile.TemporaryDirectory() as td:
            json_out = os.path.join(td, "day.json")
            markdown_out = os.path.join(td, "day.md")
            argv = [
                "simulate-day", "--config", CONFIG_PATH,
                "--json-out", json_out, "--markdown-out", markdown_out,
            ]
            self.assertEqual(main(argv), 0)
            with open(json_out, encoding="utf-8") as fh:
                first_json = fh.read()
            with open(markdown_out, encoding="utf-8") as fh:
                first_markdown = fh.read()
            self.assertEqual(json.loads(first_json)["interval_count"], 24)
            self.assertIn("NON-OPERATIONAL", first_markdown)
            self.assertEqual(main(argv), 0)
            with open(json_out, encoding="utf-8") as fh:
                self.assertEqual(fh.read(), first_json)
            with open(markdown_out, encoding="utf-8") as fh:
                self.assertEqual(fh.read(), first_markdown)


if __name__ == "__main__":
    unittest.main()
