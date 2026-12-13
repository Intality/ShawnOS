"""Pass-then-fail report lifecycle checks using isolated fake VM processes."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[1]
DRIVER = r'''
import importlib.util, signal, subprocess, sys
from pathlib import Path

script, mode, output, iso = sys.argv[1:]
output, iso = Path(output), Path(iso)
spec = importlib.util.spec_from_file_location("evidence_harness", script)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
desktop = Path(script).name == "desktop-test.py"
support = module if desktop else module.support
handlers, processes, builds = {}, [], []
if desktop:
    module.signal.signal = lambda signum, handler: handlers.update({signum: handler})
    module.signal.alarm = lambda seconds: None

def tick(_seconds):
    if desktop and mode == "timeout":
        handlers[signal.SIGALRM](signal.SIGALRM, None)

support.time.sleep = tick
if not desktop and mode == "timeout":
    ticks = iter([0, 61])
    module.time.monotonic = lambda: next(ticks)

cases = {"ud2": ("Invalid opcode", 6, 0), "divide": ("Divide error", 0, 0),
         "pagefault": ("Page fault", 14, 2), "doublefault": ("Double fault", 8, 0)}

def phase(name):
    (output / (name + "-state.txt")).write_text(
        "present" if (output / "result.json").exists() else "missing")

def build(command, **kwargs):
    phase("build")
    builds.append(command)
    if mode == "build-fail" or mode == "second-build-fail" and len(builds) == 2:
        raise subprocess.CalledProcessError(7, command, stderr="injected build failure")
    if mode == "build-timeout":
        raise subprocess.TimeoutExpired(command, 120)
    path = Path(next(arg[4:] for arg in command if arg.startswith("ISO=")))
    path.write_bytes(b"fresh fixture ISO for " + path.parent.name.encode())

class Process:
    def __init__(self, case):
        self.case, self.returncode = case, None
    def poll(self):
        return self.returncode
    def terminate(self):
        self.returncode = -15
        (output / "terminated.txt").write_text("terminated")
    def kill(self):
        self.returncode = -9
    def wait(self, timeout=None):
        return self.returncode

def start(command, **kwargs):
    phase("startup")
    kwargs["stderr"].write("fixture QEMU startup diagnostics\n")
    if mode == "startup-fail":
        raise FileNotFoundError("injected QEMU startup failure")
    image = Path(command[command.index("-cdrom") + 1])
    process = Process(image.parent.name)
    processes.append(process)
    serial = Path(next(arg[5:] for arg in command if arg.startswith("file:")))
    if desktop:
        text = ("MYOS: boot ok v0.4.0\nMYOS: GDT IDT TSS ready\nMYOS: memory map ready\n"
                "MYOS: frame allocator self-test passed\n") if mode == "assertion" else "boot starting\n"
    elif mode == "timeout":
        text = "panic boot starting\n"
    else:
        reason, vector, error = cases[process.case]
        text = (f"MYOS: kernel entry\nMYOS: PANIC {reason}\nVector=0x{vector:016x}\n"
                f"Error=0x{error:016x}\nRIP=0xffffffff80001000\nCR2=0x0000000000000000\n"
                "MYOS: double fault emergency stack\nMYOS: panic halted\n")
        if mode == "assertion":
            text = text.replace(f"Vector=0x{vector:016x}", "Vector=wrong")
    serial.write_text(text)
    return process

class QMP:
    def __init__(self, _socket, process):
        self.process = process
        if mode == "qmp-fail":
            raise RuntimeError("injected QMP startup failure")
    def execute(self, command, **kwargs):
        if command == "screendump":
            pixels = bytearray(bytes.fromhex("252b29") * (640 * 480))
            pixels[:3] = bytes.fromhex("c85b66")
            pixels[20 * 640 * 3:20 * 640 * 3 + 3] = bytes.fromhex("f5f8f6")
            Path(kwargs["filename"]).write_bytes(b"P6\n640 480\n255\n" + pixels)
        elif command == "human-monitor-command":
            return "HLT=1 fixture diagnostics\n"
        elif command == "quit":
            self.process.returncode = 0
    def close(self):
        if mode == "cleanup-fail":
            raise RuntimeError("injected QMP cleanup failure")

module.subprocess.Popen = start
if not desktop:
    module.subprocess.run = build
support.QMP = QMP
sys.argv = [script, "--output-dir", str(output)]
if desktop:
    sys.argv += [str(iso), "--memory", "64M"]
    if mode == "bad-env":
        import os
        os.environ["MYOS_DESKTOP_TIMEOUT"] = "not-a-number"
    if mode == "bad-firmware":
        sys.argv += ["--firmware-cpu-mhz", "65536"]
module.main()
'''


class EvidenceRerunTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="evidence-rerun-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.output = self.root / "output"
        self.output.mkdir()
        self.iso = self.root / "fixture.iso"
        self.iso.write_bytes(b"fixture ISO, never booted")
        self.report = self.output / "result.json"
        self.keep = self.output / "previous-diagnostics.txt"
        self.keep.write_text("retain this diagnostic")

    def seed_pass(self, harness):
        old = {"version": "0.4.0", "old_pass_marker": True}
        if harness == "desktop":
            old.update(result="passed", iso_sha256="0" * 64, memory="32M", resolution="640x480")
        else:
            old["checks"] = [{"case": name, "result": "passed"}
                             for name in ["ud2", "divide", "pagefault", "doublefault"]]
        self.report.write_text(json.dumps(old))

    def run_harness(self, harness, mode):
        return subprocess.run([sys.executable, "-c", DRIVER, str(REPO / "scripts" / f"{harness}-test.py"),
                               mode, str(self.output), str(self.iso)], capture_output=True, text=True, timeout=10)

    def assert_failed(self, harness, mode, phase=None):
        self.seed_pass(harness)
        result = self.run_harness(harness, mode)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertFalse(self.report.exists(), f"Old passed summary survived {harness} {mode}: {result.stderr}")
        self.assertEqual(self.keep.read_text(), "retain this diagnostic")
        if phase:
            self.assertEqual((self.output / f"{phase}-state.txt").read_text(), "missing")
        return result

    def test_desktop_startup_failure(self):
        result = self.assert_failed("desktop", "startup-fail", "startup")
        self.assertIn("injected QEMU startup failure", result.stderr)
        self.assertIn("fixture QEMU", (self.output / "qemu.log").read_text())

    def test_desktop_qmp_failure(self):
        self.assert_failed("desktop", "qmp-fail", "startup")
        self.assertTrue((self.output / "terminated.txt").exists())

    def test_desktop_assertion_keeps_diagnostics(self):
        result = self.assert_failed("desktop", "assertion", "startup")
        self.assertIn("AssertionError", result.stderr)
        self.assertTrue((self.output / "failure.ppm").exists())
        self.assertIn("fixture diagnostics", (self.output / "failure-registers.txt").read_text())

    def test_desktop_alarm_timeout_keeps_diagnostics(self):
        result = self.assert_failed("desktop", "timeout", "startup")
        self.assertIn("TimeoutError", result.stderr)
        self.assertTrue((self.output / "failure.ppm").exists())

    def test_desktop_invalid_timeout_setup(self):
        result = self.assert_failed("desktop", "bad-env")
        self.assertIn("ValueError", result.stderr)

    def test_desktop_invalid_firmware_setup(self):
        result = self.assert_failed("desktop", "bad-firmware")
        self.assertEqual(result.returncode, 2)

    def test_panic_build_failure(self):
        self.assert_failed("panic", "build-fail", "build")

    def test_panic_build_timeout(self):
        result = self.assert_failed("panic", "build-timeout", "build")
        self.assertIn("TimeoutExpired", result.stderr)

    def test_panic_startup_failure(self):
        self.assert_failed("panic", "startup-fail", "startup")

    def test_panic_assertion_keeps_logs(self):
        result = self.assert_failed("panic", "assertion", "startup")
        self.assertIn("AssertionError", result.stderr)
        self.assertIn("MYOS: PANIC", (self.output / "ud2/serial.log").read_text())
        self.assertIn("fixture QEMU", (self.output / "ud2/qemu.log").read_text())

    def test_panic_timeout(self):
        result = self.assert_failed("panic", "timeout", "startup")
        self.assertIn("missing panic marker", result.stderr)

    def test_panic_partial_suite_failure(self):
        self.assert_failed("panic", "second-build-fail", "build")
        self.assertTrue((self.output / "ud2/panic.ppm").exists())

    def test_panic_cleanup_failure(self):
        self.assert_failed("panic", "cleanup-fail", "startup")

    def test_panic_success_failure_success_has_current_identity(self):
        self.seed_pass("panic")
        for mode in ["pass", "build-fail", "pass"]:
            result = self.run_harness("panic", mode)
            if mode == "build-fail":
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(self.report.exists())
                continue
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(self.report.read_text())
            self.assertEqual(report["result"], "passed")
            self.assertNotIn("old_pass_marker", report)
            self.assertEqual(len(report["checks"]), 4)
            for case in report["checks"]:
                self.assertEqual(case["result"], "passed")
                actual = hashlib.sha256((self.output / case["case"] / "myos.iso").read_bytes()).hexdigest()
                self.assertEqual(case["iso_sha256"], actual)


if __name__ == "__main__":
    unittest.main()
