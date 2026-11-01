"""Build an unsigned, provenance-gated Qt 1.1.0 Inno Setup candidate."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'windows'))
sys.path.insert(0, str(ROOT / 'tools'))
from product_version import (PRODUCT_NAME, QT_INSTALLATION_ID,
                             QT_RELEASE_VERSION, INSTALLATION_ID)
from wow_detection import ordinary_path
from build_qt_candidate import allowed_data
from qt_provenance import validate_candidate

OUTPUT_ROOT = ROOT / 'dist' / 'qt-installers'
ISS = ROOT / 'installer' / 'WoWForeverLevelTrackerQt.iss'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate_qt_candidate(candidate, evidence):
    candidate, evidence = Path(candidate), Path(evidence)
    for path in (candidate, evidence):
        if (not path.is_file() or not ordinary_path(path) or
                any(p.is_symlink() or getattr(p, 'is_junction', lambda: False)()
                    for p in (path, *path.parents))):
            raise ValueError('Qt candidate and evidence must be regular unlinked files')
    proof = validate_candidate(candidate, evidence, root=ROOT,
                               assets=tuple(source for source, _ in allowed_data()))
    if proof.get('client_type') != 'Qt' or proof.get('product_version') != QT_RELEASE_VERSION:
        raise ValueError('Qt 1.1.0 candidate required')
    if not ISS.is_file() or not ordinary_path(ISS):
        raise ValueError('Qt installer script is missing or linked')
    if proof['source_sha256'].get(ISS.relative_to(ROOT).as_posix()) != digest(ISS):
        raise ValueError('Candidate provenance does not cover the current Qt installer script')
    return proof


def stage_payload(candidate, proof, output):
    """Copy only the reviewed Qt executable, addon and non-secret metadata."""
    output = Path(output)
    payload = output / 'payload'
    payload.mkdir(parents=True, exist_ok=False)
    exe_name = 'PepeLevelTrackerQt.exe'
    staged_exe = payload / exe_name
    shutil.copyfile(candidate, staged_exe)
    if digest(staged_exe) != proof['exe_sha256']:
        raise ValueError('Qt candidate changed while staging payload')
    addon = payload / 'addon' / 'GuildLevelTracker'
    addon.mkdir(parents=True)
    files = [staged_exe]
    for name in ('GuildLevelTracker.toc', 'Tracker.lua'):
        source = ROOT / 'addon' / 'GuildLevelTracker' / name
        if not ordinary_path(source) or digest(source) != proof['source_sha256'].get(
                source.relative_to(ROOT).as_posix()):
            raise ValueError('Verified Qt addon source changed')
        destination = addon / name
        shutil.copyfile(source, destination)
        files.append(destination)
    product = payload / 'product.json'
    product.write_text(json.dumps({'name': PRODUCT_NAME, 'version': QT_RELEASE_VERSION,
                                   'client_type': 'Qt', 'channel': 'unsigned-test-candidate'},
                                  sort_keys=True, separators=(',', ':')), encoding='utf-8')
    owner = payload / 'installation-owner.txt'
    owner.write_text(QT_INSTALLATION_ID, encoding='ascii')
    files.extend((product, owner))
    files.sort(key=lambda item: item.relative_to(payload).as_posix())
    sums = ''.join(f'{digest(path)}  {path.relative_to(payload).as_posix()}\n'
                   for path in files)
    (payload / 'SHA256SUMS.txt').write_text(sums, encoding='ascii')
    manifest = {'schema': 1, 'client_type': 'Qt', 'product_version': QT_RELEASE_VERSION,
                'files': {path.relative_to(payload).as_posix(): digest(path) for path in files}}
    manifest['files']['SHA256SUMS.txt'] = digest(payload / 'SHA256SUMS.txt')
    manifest_path = payload / 'payload-manifest.json'
    manifest_path.write_text(json.dumps(manifest, sort_keys=True, indent=2), encoding='utf-8')
    return payload, manifest_path


def build(candidate, evidence, compiler, output, compiler_sha256):
    if os.name != 'nt':
        raise ValueError('Native Windows required for Inno Setup compilation')
    candidate, evidence, compiler, output = (
        Path(value).absolute() for value in (candidate, evidence, compiler, output))
    proof = validate_qt_candidate(candidate, evidence)
    if compiler.name.casefold() != 'iscc.exe' or not compiler.is_file() or not ordinary_path(compiler):
        raise ValueError('Approved installed Inno Setup compiler required')
    if (not re.fullmatch(r'[0-9a-fA-F]{64}', str(compiler_sha256)) or
            digest(compiler) != compiler_sha256.lower()):
        raise ValueError('ISCC must match its independently approved SHA-256')
    if (not ordinary_path(output) or not output.resolve().is_relative_to(OUTPUT_ROOT.resolve()) or
            output.resolve() == OUTPUT_ROOT.resolve() or output.exists()):
        raise ValueError('Use a fresh output directory under dist/qt-installers')

    output.mkdir(parents=True, exist_ok=False)
    payload, manifest_path = stage_payload(candidate, proof, output)
    shutil.copyfile(ISS, output / ISS.name)
    if digest(output / ISS.name) != proof['source_sha256'][ISS.relative_to(ROOT).as_posix()]:
        raise ValueError('Qt installer script changed while staging')

    artifact = f"PepeLevelTrackerQt-{QT_RELEASE_VERSION}-Setup"
    command = [str(compiler), '/DQtProductVersion=' + QT_RELEASE_VERSION,
               '/DQtProductId=' + QT_INSTALLATION_ID,
               '/DQtLegacyProductId=' + INSTALLATION_ID,
               '/DQtPayloadDir=' + str(payload), '/O' + str(output),
               '/F' + artifact, str(output / ISS.name)]
    with (output / 'compiler.log').open('w', encoding='utf-8') as log:
        subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT)
    installer = output / (artifact + '.exe')
    if not installer.is_file() or installer.read_bytes()[:2] != b'MZ':
        raise ValueError('Inno Setup did not produce a Windows installer')
    result = {'schema': 1, 'client_type': 'Qt', 'product_version': QT_RELEASE_VERSION,
              'installer_sha256': digest(installer), 'exe_sha256': proof['exe_sha256'],
              'candidate_provenance_sha256': digest(evidence),
              'compiler_sha256': digest(compiler), 'installer_script_sha256': digest(ISS),
              'payload_manifest_sha256': digest(manifest_path),
              'status': 'unsigned test candidate; installation acceptance and signing not verified'}
    (output / 'installer-provenance.json').write_text(
        json.dumps(result, sort_keys=True, indent=2), encoding='utf-8')
    (output / 'SHA256SUMS.txt').write_text(
        f"{result['installer_sha256']}  {installer.name}\n", encoding='ascii')
    return installer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('candidate', 'evidence', 'compiler', 'output'):
        parser.add_argument('--' + name, required=True, type=Path)
    parser.add_argument('--compiler-sha256', required=True)
    args = parser.parse_args()
    print(build(args.candidate, args.evidence, args.compiler, args.output,
                args.compiler_sha256))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from None
