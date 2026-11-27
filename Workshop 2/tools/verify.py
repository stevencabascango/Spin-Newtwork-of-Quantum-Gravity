#!/usr/bin/env python3
"""Run local checks and record their actual results for the Workshop 2 report."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import shlex
import shutil
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
SUITES = ("core", "physics", "interaction", "doubly_list", "history", "metrics", "final", "ui")
CHECKS = ("cpp_tests", "web_tests", "desktop_build", "sanitizers", "native_window", "windows", "cmake")


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def fingerprint(paths, root=ROOT):
    return {path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(set(paths)) if path.is_file()}


def source_inventory(root=ROOT):
    paths = []
    for folder in ("include", "src", "tests", "assets", ".deps/sfml/usr/include"):
        base = root / folder
        if base.exists():
            paths.extend(path for path in base.rglob("*") if path.is_file()
                         and "__pycache__" not in path.parts and path.suffix not in (".pyc", ".pyo"))
    paths.extend(root / name for name in ("main.cpp", "CMakeLists.txt", "SpinNetworkLaboratory.cbp",
                 "tools/build.sh", "tools/verify.py", "site/dist/app.js"))
    return fingerprint(paths, root)


def binary_inventory(root=ROOT):
    paths = [root / "bin" / name for name in ("spin_network", "spin_console", *("test_" + s for s in SUITES))]
    paths.extend((root / "bin/lib").glob("*.so*"))
    return fingerprint(paths, root)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sanitizers", action="store_true", help="Run ASan/UBSan and attempt leak detection on seven non-GUI suites")
    parser.add_argument("--native-window", action="store_true", help="Attempt the native SFML smoke test")
    parser.add_argument("--cmake", action="store_true", help="Also configure/build/test using installed CMake")
    parser.add_argument("--output", type=Path, default=ROOT / "docs/verification.json")
    args = parser.parse_args()
    output = args.output.resolve()
    log_dir = output.parent / "verification-logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    compiler = os.environ.get("CXX", "g++")
    tested_sources = source_inventory()
    data = {
        "schema_version": 1, "generated_at": now(), "completed": False,
        "platform": {"system": platform.system(), "release": platform.release(), "machine": platform.machine(),
                     "python": platform.python_version(), "compiler": shutil.which(compiler) or compiler},
        "checks": {key: {"status": "not_run", "details": "Not requested or not reached.", "logs": []} for key in CHECKS},
    }

    def save():
        output.parent.mkdir(parents=True, exist_ok=True)
        temp = output.with_name(output.name + ".tmp")
        temp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        temp.replace(output)

    def run(name, command, timeout=180, env=None):
        path = log_dir / (name + ".log")
        start = time.monotonic()
        started = now()
        try:
            result = subprocess.run([str(v) for v in command], cwd=ROOT, env=env, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True, errors="replace", timeout=timeout)
            code, text = result.returncode, result.stdout
            status = "passed" if code == 0 else "failed"
        except (OSError, subprocess.TimeoutExpired) as error:
            code, text = None, str(error)
            status = "blocked" if isinstance(error, OSError) else "failed"
        lower = text.lower()
        if status == "failed" and any(s in lower for s in (
            "compiler unavailable", "sfml 2.6 sdk unavailable", "error while loading shared libraries",
            "cannot execute 'cc1plus'", "failed to open x11 display", "cannot open display",
            "leaksanitizer does not work under ptrace",
        )):
            status = "blocked"
        path.write_text(f"Started: {started}\nCommand: {shlex.join([str(v) for v in command])}\n"
                        f"Exit code: {code}\n\n{text}")
        try:
            log_path = str(path.relative_to(ROOT))
        except ValueError:
            log_path = str(path)
        return {"status": status, "exit_code": code, "command": [str(v) for v in command],
                "duration_seconds": round(time.monotonic() - start, 3), "logs": [log_path],
                "details": text[-3000:].strip()}, text

    def combine(results):
        states = [r["status"] for r in results]
        return "failed" if "failed" in states else "blocked" if "blocked" in states else "passed"

    save()
    build_env = {**os.environ, "SNL_BIN_DIR": str(ROOT / "bin")}
    build, _ = run("desktop-build", ["bash", "tools/build.sh", "--build-only"], timeout=300, env=build_env)
    data["checks"]["desktop_build"] = build
    save()
    suites = []
    for suite in SUITES:
        if build["status"] == "passed":
            result, _ = run("cpp-" + suite, [ROOT / "bin" / ("test_" + suite)])
        else:
            result = {"status": "blocked", "details": "Build did not complete; stale binaries were not run.", "logs": build["logs"]}
        suites.append({"name": suite, **result})
        data["checks"]["cpp_tests"] = {"status": combine(suites) if len(suites) == len(SUITES) else "not_run", "total": len(SUITES),
            "passed": sum(s["status"] == "passed" for s in suites), "suites": suites,
            "details": "C++ suites run without opening a window.", "logs": [p for s in suites for p in s["logs"]]}
        save()
    web, _ = run("web-node", ["node", "tests/test_web.cjs"])
    web["details"] = "Node tests for the JavaScript demo. Browser rendering was not tested here.\n" + web["details"]
    data["checks"]["web_tests"] = web
    save()

    if args.sanitizers:
        directory = ROOT / "bin/sanitized"
        directory.mkdir(exist_ok=True)
        results = []
        for suite in SUITES[:-1]:
            binary = directory / ("test_" + suite)
            built, _ = run("sanitize-build-" + suite, [compiler, "-std=c++17", "-O1", "-g", "-I", "include",
                "-fsanitize=address,undefined", "-fno-omit-frame-pointer", "tests/test_" + suite + ".cpp", "-o", binary])
            item = {"name": suite, "build": built, "status": built["status"], "logs": list(built["logs"])}
            if built["status"] == "passed":
                env = {**os.environ, "ASAN_OPTIONS": "detect_leaks=1:halt_on_error=1", "UBSAN_OPTIONS": "halt_on_error=1:print_stacktrace=1"}
                checked, text = run("sanitize-leaks-" + suite, [binary], env=env)
                item.update(status=checked["status"], with_leaks=checked)
                item["logs"] += checked["logs"]
                if checked["status"] == "blocked" and "leaksanitizer" in text.lower():
                    env["ASAN_OPTIONS"] = "detect_leaks=0:halt_on_error=1"
                    fallback, _ = run("sanitize-no-leaks-" + suite, [binary], env=env)
                    item["without_leaks"] = fallback
                    item["logs"] += fallback["logs"]
                    if fallback["status"] == "failed":
                        item["status"] = "failed"
            results.append(item)
            complete = len(results) == len(SUITES) - 1
            leak_runs = [s.get("with_leaks", {"status": "not_run"}) for s in results]
            leak_status = combine(leak_runs) if complete else "not_run"
            effective_runs = [s.get("without_leaks", s.get("with_leaks", s["build"])) for s in results]
            effective_passed = sum(s["status"] == "passed" for s in effective_runs)
            data["checks"]["sanitizers"] = {"status": combine(results) if complete else "not_run", "suites": results,
                "leak_detection": leak_status,
                "address_undefined_passed": effective_passed, "total": len(SUITES) - 1,
                "details": f"ASan/UBSan: {effective_passed}/7 suites passed. Leak detection: {leak_status}. Runtime blocks do not count as leak checks passed.",
                "logs": [p for s in results for p in s["logs"]]}
            save()

    if args.native_window:
        if build["status"] != "passed":
            native = {"status": "blocked", "details": "Desktop build did not complete.", "logs": build["logs"]}
        elif platform.system() == "Linux" and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
            native = {"status": "blocked", "details": "No DISPLAY or WAYLAND_DISPLAY is available.", "logs": []}
        else:
            started = time.time()
            native, text = run("native-window", [ROOT / "bin/spin_network", "--smoke-test"], timeout=30)
            screenshot = ROOT / "docs/screenshots/workshop2-sfml.png"
            if native["status"] == "passed":
                if "PASS: SFML window" not in text or not screenshot.is_file() or screenshot.stat().st_mtime < started - 2:
                    native["status"] = "failed"
                    native["details"] = "The process ended without a completed smoke test and a fresh screenshot."
                else:
                    native["artifacts"] = [str(screenshot.relative_to(ROOT))]
        data["checks"]["native_window"] = native
        save()
    data["checks"]["windows"]["details"] = "Windows/Code::Blocks was not executed by this local verifier."
    if args.cmake:
        commands = [["cmake", "-S", ".", "-B", "build/verification", "-DCMAKE_BUILD_TYPE=Release",
                     "-DCMAKE_PREFIX_PATH=" + str(ROOT / ".deps/sfml/usr"), "-DCMAKE_CXX_COMPILER=" + compiler],
                    ["cmake", "--build", "build/verification", "--parallel", "2"],
                    ["ctest", "--test-dir", "build/verification", "--output-on-failure"]]
        results = []
        for name, command in zip(("configure", "build", "test"), commands):
            result, _ = run("cmake-" + name, command, timeout=300)
            results.append(result)
            if result["status"] != "passed":
                break
        data["checks"]["cmake"] = {"status": combine(results), "steps": results,
            "details": "Configure, build and CTest with the installed CMake; no dependency downloads.",
            "logs": [p for r in results for p in r["logs"]]}
    data["source_manifest"] = tested_sources
    data["binary_manifest"] = binary_inventory() if build["status"] == "passed" else {}
    data["checks"]["source_consistency"] = {
        "status": "passed" if source_inventory() == tested_sources else "failed",
        "details": "Source SHA-256 inventory compared before and after verification.", "logs": []}
    data["completed"] = True
    data["completed_at"] = now()
    save()
    print(output)
    for key, check in data["checks"].items():
        print(f"{key}: {check['status']}")
    return 1 if any(c["status"] == "failed" for c in data["checks"].values()) else 0


if __name__ == "__main__":
    raise SystemExit(main())
