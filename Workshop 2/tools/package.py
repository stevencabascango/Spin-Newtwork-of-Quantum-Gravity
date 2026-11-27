#!/usr/bin/env python3
"""Prepare only Workshop 2, preserving its unique files and the Workshop 1 snapshot."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import stat
import tempfile
from urllib.parse import urlparse
import zipfile
from verify import source_inventory, binary_inventory

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = {".git", ".openai", ".cache", ".pytest_cache", ".mypy_cache", "__pycache__", "node_modules",
            "build", ".build", "obj", "sanitized", "deliverables", "Workshop 1", "Workshop 2"}
ROOT_FILES = ("main.cpp", "README.md", "ENTREGA.txt", "CMakeLists.txt", "SpinNetworkLaboratory.cbp", ".gitignore", "project.json")
ROOT_DIRS = ("include", "src", "tests", "assets", "docs", "tools", "site", "bin", "licenses")


def allowed(relative):
    return (not any(part in EXCLUDED or part.startswith(".workshop2-") for part in relative.parts)
            and relative.suffix.lower() not in {".zip", ".pyc", ".pyo", ".o", ".obj"})


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else hashlib.sha256(stream.read()).hexdigest()


def snapshot(directory):
    entries = []
    if directory.exists():
        for path in sorted(directory.rglob("*")):
            relative = path.relative_to(directory).as_posix()
            if path.is_symlink():
                value = "symlink:" + str(path.readlink())
            elif path.is_file():
                value = digest(path)
            else:
                value = "directory"
            entries.append((relative, stat.S_IMODE(path.lstat().st_mode), value))
    return hashlib.sha256(json.dumps(entries, ensure_ascii=False).encode()).hexdigest()


def copy_tree(source, destination):
    def ignore(directory, names):
        return [name for name in names if not allowed((Path(directory) / name).relative_to(source))]
    if source.exists():
        shutil.copytree(source, destination, dirs_exist_ok=True, ignore=ignore)


def check_inputs():
    metadata = json.loads((ROOT / "project.json").read_text())
    members = metadata.get("members")
    if not isinstance(members, list) or not members or not all(isinstance(n, str) and n.strip() for n in members):
        raise ValueError("project.json must contain members as a nonempty list of real names.")
    if any(re.search(r"completar|pendiente|your name|\[nombre", member, re.I) for member in members):
        raise ValueError("project.json still contains a member placeholder.")
    repository = metadata.get("repository", "")
    if not isinstance(repository, str):
        raise ValueError("project.json repository must be a URL string.")
    parsed = urlparse(repository)
    if parsed.scheme not in ("https", "http") or not parsed.netloc or parsed.netloc == "example.com":
        raise ValueError("project.json must contain the actual repository URL.")
    verification = json.loads((ROOT / "docs/verification.json").read_text())
    if verification.get("schema_version") != 1:
        raise ValueError("docs/verification.json must use schema_version 1.")
    if verification.get("completed") is not True:
        raise ValueError("Verification has not completed; run tools/verify.py before packaging.")
    if not verification.get("source_manifest") or source_inventory(ROOT) != verification["source_manifest"]:
        raise ValueError("Sources changed after verification; run tools/verify.py again.")
    if not verification.get("binary_manifest") or binary_inventory(ROOT) != verification["binary_manifest"]:
        raise ValueError("Binaries changed after verification; run tools/verify.py again.")
    checks = verification.get("checks", {})
    for key in ("cpp_tests", "web_tests", "desktop_build"):
        if checks.get(key, {}).get("status") != "passed":
            raise ValueError(f"Cannot prepare the final delivery: {key} has not passed.")
    if checks["cpp_tests"].get("total") != 8 or checks["cpp_tests"].get("passed") != 8:
        raise ValueError("All eight C++ suites must have passed.")
    if any(check.get("status") == "failed" for check in checks.values()):
        raise ValueError("A recorded verification check failed; resolve it before packaging.")
    for required in ("ENTREGA.txt", "README.md", "docs/report/workshop2.pdf", "bin/spin_network", "bin/spin_console"):
        if not (ROOT / required).is_file():
            raise ValueError(f"Required delivery file missing: {required}")
    return metadata, verification


def remove_nested_download_links(stage):
    index = stage / "site/dist/index.html"
    if index.exists():
        text = index.read_text()
        text = re.sub(r'<a\b[^>]*\bhref\s*=\s*[\"\'](?:\./)?(?:SpinNetworkLaboratory|Workshop-[12])\.zip[\"\'][^>]*>.*?</a>',
                      "", text, flags=re.I | re.S)
        index.write_text(text)


def prepare_standalone_docs(stage):
    readme = stage / "README.md"
    text = readme.read_text()
    start = text.find("## Carpetas para entregar al tutor")
    end = text.find("## Componentes implementados")
    if start >= 0 and end > start:
        text = text[:start] + """## Workshop 2: entrega independiente

Esta carpeta contiene el proyecto final. Empieza por **ENTREGA.txt**.
El informe está en `docs/report/workshop2.pdf` y la presentación en
`docs/presentation/Workshop_2_Spin_Network_Laboratory.pptx`.
Código, pruebas, recursos y herramientas funcionan desde esta misma carpeta.
El ZIP completo incluye binarios y SDK SFML para Linux. En el repositorio GitHub
se publican las fuentes; `tools/fetch_sfml.sh` permite preparar el SDK Linux.
La primera entrega se conserva y se envía por separado.

""" + text[end:]
    text = text.replace("- Informe del avance: `Workshop 1/docs/report/workshop1.pdf`.\n", "")
    readme.write_text(text)
    # These are generated copies of the previous report, not final-report inputs.
    for name in ("workshop1.pdf", "workshop1.html", "build_report.py"):
        (stage / "docs/report" / name).unlink(missing_ok=True)
    (stage / "site/dist/workshop1-report.html").unlink(missing_ok=True)
    # Keep assistant prompts and environment probes in the working copy only.
    diagnostics = stage / "docs/verification"
    for pattern in ("claude-*", "browser-check.*", "environment-checks.json"):
        for path in diagnostics.glob(pattern):
            if path.is_file():
                path.unlink()


def write_manifest(stage):
    lines = [digest(path) + "  " + path.relative_to(stage).as_posix()
             for path in sorted(stage.rglob("*")) if path.is_file() and path != stage / "MANIFEST.sha256"]
    (stage / "MANIFEST.sha256").write_text("\n".join(lines) + "\n")


def make_archive(stage, destination):
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path in sorted(stage.rglob("*")):
            if not path.is_file():
                continue
            relative = path.relative_to(stage)
            if not allowed(relative):
                raise ValueError(f"Unexpected excluded file in staged delivery: {relative}")
            info = zipfile.ZipInfo("Workshop 2/" + relative.as_posix(), date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | stat.S_IMODE(path.stat().st_mode)) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, path.read_bytes())
    with zipfile.ZipFile(destination) as archive:
        damaged = archive.testzip()
        if damaged:
            raise ValueError(f"ZIP integrity check failed: {damaged}")
        for line in archive.read("Workshop 2/MANIFEST.sha256").decode().splitlines():
            expected, relative = line.split("  ", 1)
            if hashlib.sha256(archive.read("Workshop 2/" + relative)).hexdigest() != expected:
                raise ValueError(f"Archive manifest mismatch: {relative}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    standalone = ROOT.name == "Workshop 2"
    parent = ROOT.parent if standalone else ROOT
    parser.add_argument("--output-dir", type=Path, default=parent / "deliverables")
    parser.add_argument("--check-only", action="store_true", help="Validate inputs without changing a delivery or archive")
    args = parser.parse_args()
    metadata, verification = check_inputs()
    second = ROOT if standalone else ROOT / "Workshop 2"
    first = parent / "Workshop 1"
    output = args.output_dir.resolve()
    if output.is_relative_to(second.resolve()) or output.is_relative_to(first.resolve()):
        raise ValueError("Archive output must be outside both workshop folders.")
    if args.check_only:
        print(f"Inputs valid for Workshop 2: {len(metadata['members'])} members; eight C++ suites passed.")
        return
    before = snapshot(first)
    preserved = [p.relative_to(second).as_posix() for p in second.rglob("*")
                 if p.is_file() and allowed(p.relative_to(second)) and not (ROOT / p.relative_to(second)).exists()] if second.exists() and not standalone else []
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".workshop2-", dir=parent) as temporary:
        work = Path(temporary)
        stage = work / "delivery"
        copy_tree(second, stage)
        for name in ROOT_DIRS:
            copy_tree(ROOT / name, stage / name)
        copy_tree(ROOT / ".deps/sfml", stage / ".deps/sfml")
        for name in ROOT_FILES:
            if (ROOT / name).is_file():
                shutil.copy2(ROOT / name, stage / name)
        remove_nested_download_links(stage)
        prepare_standalone_docs(stage)
        write_manifest(stage)
        temporary_archive = work / "Workshop-2.zip"
        make_archive(stage, temporary_archive)
        # Publish from a temporary file on the output filesystem, including when
        # --output-dir is on a separate disk or OneDrive mount.
        with tempfile.NamedTemporaryFile(prefix=".workshop2-", suffix=".zip", dir=output, delete=False) as stream:
            output_temporary = Path(stream.name)
        try:
            shutil.copyfile(temporary_archive, output_temporary)
        except BaseException:
            output_temporary.unlink(missing_ok=True)
            raise
        if snapshot(first) != before:
            raise ValueError("Workshop 1 changed during packaging. Nothing was published.")
        backup = work / "previous"
        if second.exists():
            second.rename(backup)
        archive = output / "Workshop-2.zip"
        try:
            stage.rename(second)
            output_temporary.replace(archive)
        except BaseException:
            if second.exists() and backup.exists():
                shutil.rmtree(second)
            if backup.exists():
                backup.rename(second)
            raise
        finally:
            output_temporary.unlink(missing_ok=True)
    checksum = digest(archive)
    (output / "Workshop-2.zip.sha256").write_text(checksum + "  Workshop-2.zip\n")
    receipt = {"generated_at": datetime.now(timezone.utc).isoformat(), "archive": str(archive), "sha256": checksum,
               "zip_test": "passed", "manifest_test": "passed", "workshop1_unchanged": snapshot(first) == before,
               "preserved_unique_files": preserved, "verification_generated_at": verification.get("generated_at")}
    (output / "Workshop-2.verification.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n")
    if not receipt["workshop1_unchanged"]:
        raise ValueError("Workshop 1 changed during packaging; inspect the receipt.")
    print(f"Workshop 2 prepared: {archive}, {archive.stat().st_size} bytes")
    print(f"SHA-256 {checksum}; ZIP and manifest verified; Workshop 1 unchanged.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, json.JSONDecodeError, zipfile.BadZipFile) as error:
        raise SystemExit(f"Packaging failed: {error}")
