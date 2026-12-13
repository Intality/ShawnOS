"""Exercise CPU matrix cache decisions through its CLI; no QEMU is launched."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[1]
CASES = json.loads((REPO / "tests/cpu-reports.json").read_text())["cases"]
DESKTOP_DRIVER = r'''
import argparse, hashlib, json
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("iso")
parser.add_argument("--output-dir", required=True)
parser.add_argument("--memory", required=True)
parser.add_argument("--expect-size", default="1024x768")
parser.add_argument("--cpu", required=True)
parser.add_argument("--firmware-cpu-mhz", required=True, type=int)
parser.add_argument("--smbios-entry-point", required=True)
parser.add_argument("--expect-cpu-speed", required=True)
parser.add_argument("--expect-cpu-label", required=True)
args = parser.parse_args()
with Path("driver-calls.jsonl").open("a") as calls:
    calls.write(json.dumps(vars(args)) + "\n")
folder = Path(args.output_dir)
folder.mkdir(parents=True, exist_ok=True)
report = {
    "iso_sha256": hashlib.sha256(Path(args.iso).read_bytes()).hexdigest(),
    "result": "passed", "cpu_model": args.cpu,
    "cpu_speed": args.expect_cpu_speed, "cpu_speed_label": args.expect_cpu_label,
    "firmware_cpu_mhz": args.firmware_cpu_mhz,
    "smbios_entry_point": args.smbios_entry_point,
    "memory": args.memory, "resolution": args.expect_size, "cpus": 1,
}
(folder / "result.json").write_text(json.dumps(report))
'''


class CpuResumeTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="cpu-resume-test-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "scripts").mkdir()
        (self.root / "tests").mkdir()
        self.runner = self.root / "scripts/cpu-test.py"
        shutil.copyfile(REPO / "scripts/cpu-test.py", self.runner)
        (self.root / "scripts/desktop-test.py").write_text(DESKTOP_DRIVER)
        self.iso = self.root / "fixture.iso"
        self.iso.write_bytes(b"CPU runner fixture, not a bootable ISO")
        self.digest = hashlib.sha256(self.iso.read_bytes()).hexdigest()
        self.output = self.root / "evidence"
        self.output.mkdir()
        self.aggregate = self.output / "result.json"
        self.calls = self.root / "driver-calls.jsonl"
        self.select_case("amd-k8-800")

    def select_case(self, name):
        self.case = copy.deepcopy(next(case for case in CASES if case["name"] == name))
        (self.root / "tests/cpu-reports.json").write_text(json.dumps({"schema": 1, "cases": [self.case]}))
        folder = self.output / self.case["name"]
        folder.mkdir(exist_ok=True)
        self.report = folder / "result.json"

    def seed_cache(self):
        self.calls.unlink(missing_ok=True)
        self.aggregate.write_text(json.dumps({
            "iso_sha256": self.digest, "status": "passed",
            "cases": [{**self.case, "result": "passed", "actual": self.case["expected"]}],
        }))
        self.report.write_text(json.dumps({
            "iso_sha256": self.digest, "result": "passed", "cpu_model": self.case["cpu"],
            "cpu_speed": self.case["expected"], "cpu_speed_label": self.case["label"],
            "firmware_cpu_mhz": self.case["firmware_mhz"], "smbios_entry_point": self.case["entry"],
            "memory": "64M", "resolution": "1024x768", "cpus": 1,
        }))

    def run_matrix(self, *, resume=True):
        return subprocess.run([sys.executable, str(self.runner), str(self.iso), "--output-dir", str(self.output),
                               *(["--resume"] if resume else [])], cwd=self.root,
                              capture_output=True, text=True, timeout=10)

    def assert_rerun(self, process):
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertNotIn("REUSE VERIFIED CASE", process.stdout)
        self.assertTrue(self.calls.exists(), process.stdout)
        calls = [json.loads(line) for line in self.calls.read_text().splitlines()]
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["firmware_cpu_mhz"], self.case["firmware_mhz"])
        self.assertEqual(calls[0]["smbios_entry_point"], self.case["entry"])
        self.assertEqual(calls[0]["memory"], "64M")
        self.assertEqual(calls[0]["expect_size"], "1024x768")
        self.assertEqual(json.loads(self.aggregate.read_text())["status"], "passed")

    def change_report(self, key, value):
        report = json.loads(self.report.read_text())
        report[key] = value
        self.report.write_text(json.dumps(report))

    def test_matching_cache_is_reused(self):
        self.seed_cache()
        process = self.run_matrix()
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertIn("REUSE VERIFIED CASE amd-k8-800", process.stdout)
        self.assertFalse(self.calls.exists())
        self.assertEqual(json.loads(self.aggregate.read_text())["status"], "passed")

    def test_mismatched_firmware_entry_reruns(self):
        self.seed_cache()
        self.change_report("smbios_entry_point", "64")
        self.assert_rerun(self.run_matrix())

    def test_mismatched_firmware_speed_reruns(self):
        self.seed_cache()
        self.change_report("firmware_cpu_mhz", 3600)
        self.assert_rerun(self.run_matrix())

    def test_fixed_settings_mismatch_reruns(self):
        for key, value in [("memory", "128M"), ("resolution", "640x480"), ("cpus", 2)]:
            with self.subTest(key=key):
                self.seed_cache()
                self.change_report(key, value)
                self.assert_rerun(self.run_matrix())

    def test_missing_report_fields_rerun(self):
        self.seed_cache()
        fields = list(json.loads(self.report.read_text()))
        for key in fields:
            with self.subTest(key=key):
                self.seed_cache()
                report = json.loads(self.report.read_text())
                del report[key]
                self.report.write_text(json.dumps(report))
                self.assert_rerun(self.run_matrix())

    def test_malformed_report_fields_rerun(self):
        for key, value in [("firmware_cpu_mhz", "800"), ("firmware_cpu_mhz", 800.0),
                           ("firmware_cpu_mhz", None), ("smbios_entry_point", 32),
                           ("smbios_entry_point", None), ("memory", 64),
                           ("resolution", [1024, 768]), ("cpus", True), ("cpus", 1.0)]:
            with self.subTest(key=key, value=value):
                self.seed_cache()
                self.change_report(key, value)
                self.assert_rerun(self.run_matrix())

    def test_incompatible_report_identity_reruns(self):
        for key, value in [("iso_sha256", "other ISO"), ("cpu_model", "qemu64"),
                           ("cpu_speed", "3.60 GHz"), ("cpu_speed_label", "CPU base speed"),
                           ("result", "failed")]:
            with self.subTest(key=key):
                self.seed_cache()
                self.change_report(key, value)
                self.assert_rerun(self.run_matrix())

    def test_missing_or_corrupt_case_report_reruns(self):
        for contents in [None, "{", "[]", "null", '"not a report"']:
            with self.subTest(contents=contents):
                self.seed_cache()
                if contents is None:
                    self.report.unlink()
                else:
                    self.report.write_text(contents)
                self.assert_rerun(self.run_matrix())

    def test_malformed_aggregate_fails_clearly(self):
        for contents in ["{", "[]", "null", "{}", json.dumps({"iso_sha256": self.digest, "cases": {}})]:
            with self.subTest(contents=contents):
                self.seed_cache()
                self.aggregate.write_text(contents)
                process = self.run_matrix()
                self.assertEqual(process.returncode, 2)
                self.assertIn("Cannot resume malformed CPU test report", process.stderr)
                self.assertFalse(self.calls.exists())
                self.assertEqual(self.aggregate.read_text(), contents)

    def test_malformed_aggregate_case_reruns(self):
        for prior in [None, [], 1, {"name": False}]:
            with self.subTest(prior=prior):
                self.seed_cache()
                saved = json.loads(self.aggregate.read_text())
                saved["cases"] = [prior]
                self.aggregate.write_text(json.dumps(saved))
                self.assert_rerun(self.run_matrix())

    def test_mismatched_aggregate_configuration_reruns(self):
        for key, value in [("entry", "64"), ("firmware_mhz", "800"), ("cpu", "qemu64")]:
            with self.subTest(key=key):
                self.seed_cache()
                saved = json.loads(self.aggregate.read_text())
                saved["cases"][0][key] = value
                self.aggregate.write_text(json.dumps(saved))
                self.assert_rerun(self.run_matrix())

    def test_boolean_zero_firmware_is_not_reused(self):
        self.select_case("missing-frequency")
        self.seed_cache()
        self.change_report("firmware_cpu_mhz", False)
        self.assert_rerun(self.run_matrix())

    def test_boolean_zero_aggregate_is_not_reused(self):
        self.select_case("missing-frequency")
        self.seed_cache()
        saved = json.loads(self.aggregate.read_text())
        saved["cases"][0]["firmware_mhz"] = False
        self.aggregate.write_text(json.dumps(saved))
        self.assert_rerun(self.run_matrix())

    def test_default_run_does_not_reuse_matching_cache(self):
        self.seed_cache()
        self.assert_rerun(self.run_matrix(resume=False))

    def test_resume_without_aggregate_runs_fresh(self):
        self.assert_rerun(self.run_matrix())

    def test_other_iso_is_refused(self):
        self.seed_cache()
        self.iso.write_bytes(b"changed ISO")
        saved = self.aggregate.read_text()
        process = self.run_matrix()
        self.assertEqual(process.returncode, 2)
        self.assertIn("Cannot resume evidence from a different ISO", process.stderr)
        self.assertFalse(self.calls.exists())
        self.assertEqual(self.aggregate.read_text(), saved)

    def test_passed_cases_in_partial_matrix_are_reused(self):
        for status in ["running", "failed"]:
            with self.subTest(status=status):
                self.seed_cache()
                saved = json.loads(self.aggregate.read_text())
                saved["status"] = status
                self.aggregate.write_text(json.dumps(saved))
                process = self.run_matrix()
                self.assertEqual(process.returncode, 0, process.stderr)
                self.assertIn("REUSE VERIFIED CASE", process.stdout)
                self.assertFalse(self.calls.exists())


if __name__ == "__main__":
    unittest.main()
