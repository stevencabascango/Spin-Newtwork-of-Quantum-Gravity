#!/usr/bin/env python3
"""Check the distributed ZIP and rebuild it in an independent temporary folder."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import tempfile
import zipfile


def main():
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, default=root / 'deliverables/Workshop-2.zip')
    parser.add_argument('--output', type=Path, default=root / 'deliverables/Workshop-2.release-check.json')
    args = parser.parse_args()
    archive = args.archive.resolve()
    results = {'archive': str(archive), 'sha256': hashlib.sha256(archive.read_bytes()).hexdigest(), 'checks': {}}
    results['status'] = 'in_progress'
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(results, indent=2, ensure_ascii=False) + '\n')
    logs = args.output.parent / 'release-check-logs'
    logs.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='snl-release-check-') as folder:
        target = Path(folder)
        with zipfile.ZipFile(archive) as bundle:
            if bundle.testzip() is not None:
                raise ValueError('ZIP CRC failed')
            for entry in bundle.infolist():
                destination = (target / entry.filename).resolve()
                if not destination.is_relative_to(target) or not entry.filename.startswith('Workshop 2/'):
                    raise ValueError('Unexpected ZIP path')
                bundle.extract(entry, target)
                if destination.is_file():
                    destination.chmod((entry.external_attr >> 16) & 0o777)
        project = target / 'Workshop 2'
        for line in (project / 'MANIFEST.sha256').read_text().splitlines():
            expected, name = line.split('  ', 1)
            if hashlib.sha256((project / name).read_bytes()).hexdigest() != expected:
                raise ValueError(f'Manifest mismatch: {name}')
        results['checks']['archive_manifest'] = 'passed'
        required = ['main.cpp', 'project.json', 'ENTREGA.txt', 'tools/build.sh',
                    'docs/report/workshop2.pdf', 'docs/presentation/Workshop_2_Spin_Network_Laboratory.pptx']
        if not all((project / name).is_file() for name in required):
            raise ValueError('A required delivery file is missing')
        results['checks']['required_files'] = 'passed'
        evidence = json.loads((project / 'docs/verification.json').read_text())
        for kind in ('source_manifest', 'binary_manifest'):
            for name, expected in evidence[kind].items():
                if hashlib.sha256((project / name).read_bytes()).hexdigest() != expected:
                    raise ValueError(f'Distributed {kind} differs: {name}')
            results['checks'][kind] = 'passed'
        commands = [('portable_ui_binary', [str(project / 'bin/test_ui')]),
                    ('rebuild_and_cpp_tests', ['bash', 'tools/build.sh']),
                    ('web_tests', ['node', 'tests/test_web.cjs'])]
        environment = {key: value for key, value in os.environ.items() if key not in ('SNL_BIN_DIR', 'SNL_SFML_ROOT', 'LD_LIBRARY_PATH')}
        for name, command in commands:
            process = subprocess.run(command, cwd=project, env=environment, capture_output=True, text=True, timeout=240)
            (logs / (name + '.log')).write_text(process.stdout + process.stderr)
            results['checks'][name] = 'passed' if process.returncode == 0 else 'failed'
            if process.returncode:
                raise ValueError(f'Relocated check failed: {name}')
        dependencies = subprocess.run(['readelf', '-d', str(project / 'bin/spin_network')], capture_output=True, text=True, check=True)
        (logs / 'runtime-path.log').write_text(dependencies.stdout)
        if '$ORIGIN/lib' not in dependencies.stdout or str(root) in dependencies.stdout:
            raise ValueError('Runtime path is not portable')
        results['checks']['relative_runtime_path'] = 'passed'
    before_file = root / 'docs/verification/workshop1-before.json'
    if before_file.is_file():
        expected = json.loads(before_file.read_text())
        first = root / 'Workshop 1'
        actual = {str(path.relative_to(first)): hashlib.sha256(path.read_bytes()).hexdigest()
                  for path in sorted(first.rglob('*')) if path.is_file()}
        if actual != expected:
            raise ValueError('Workshop 1 differs from its preserved snapshot')
        results['checks']['workshop1_unchanged'] = 'passed'
    results['status'] = 'passed'
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(results, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
