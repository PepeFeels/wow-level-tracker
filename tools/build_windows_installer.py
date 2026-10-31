"""Build an unsigned development installer from verified native candidate evidence.
No download, install, signing, publication, game writes or profile migration.
"""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'windows'))
from product_version import VERSION, PRODUCT_NAME, INSTALLATION_ID, OWNER_MARKER
from wow_detection import ordinary_path

OUTPUT_ROOT = ROOT / 'dist'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_candidate(candidate, evidence):
    candidate, evidence = Path(candidate), Path(evidence)
    for path in (candidate, evidence):
        if not path.is_file() or any(p.is_symlink() or getattr(p, 'is_junction', lambda: False)() for p in (path, *path.parents)):
            raise ValueError('Candidate and evidence must be regular files without linked parents')
    proof = json.loads(evidence.read_text(encoding='utf-8'))
    if not isinstance(proof, dict) or not isinstance(proof.get('source_sha256'), dict):
        raise ValueError('Invalid native build provenance')
    if proof.get('client_type') not in (None, 'Tk'):
        raise ValueError('Qt installer integration is not enabled')
    if proof.get('product_version') != VERSION or proof.get('exe_sha256') != digest(candidate):
        raise ValueError('Candidate version or checksum does not match native provenance')
    if candidate.read_bytes()[:2] != b'MZ':
        raise ValueError('Native Windows executable required')
    for group in ('source_tests', 'frozen_tests'):
        results = proof.get(group, {})
        if (not isinstance(results, dict) or type(results.get('tests')) is not int or results['tests'] <= 0 or
                any(type(results.get(key)) is not int or results[key] != 0 for key in ('failures', 'errors', 'skipped'))):
            raise ValueError('Native source and frozen tests must pass without skips')
    # Do not mix a previously verified EXE with edited installer/client/addon sources.
    for folder in ('windows', 'addon', 'installer'):
        for path in sorted((ROOT / folder).rglob('*')):
            if not path.is_file() or '__pycache__' in path.parts or path.name.endswith('.before-autosync-fix'):
                continue
            if not ordinary_path(path):
                raise ValueError('Linked product sources are not allowed')
            if proof.get('source_sha256', {}).get(path.relative_to(ROOT).as_posix()) != digest(path):
                raise ValueError('Native candidate sources differ from this checkout: ' + path.relative_to(ROOT).as_posix())
    return proof


def build(candidate, evidence, compiler, output, compiler_sha256):
    if os.name != 'nt':
        raise ValueError('Native Windows required; installer compilation is not verified on Linux')
    candidate, evidence, compiler, output = map(lambda p: Path(p).absolute(), (candidate, evidence, compiler, output))
    proof = validate_candidate(candidate, evidence)
    if not compiler.is_file() or compiler.name.casefold() != 'iscc.exe' or not ordinary_path(compiler):
        raise ValueError('Supply an installed Inno Setup compiler (ISCC.exe)')
    if not re.fullmatch(r'[0-9a-fA-F]{64}', compiler_sha256) or digest(compiler) != compiler_sha256.lower():
        raise ValueError('Compiler must match the independently approved SHA-256')
    if not ordinary_path(output) or not output.resolve().is_relative_to(OUTPUT_ROOT.resolve()) or output.resolve() == OUTPUT_ROOT.resolve():
        raise ValueError('Installer output must be a fresh child of this checkout dist directory')
    if output.exists() or output.is_symlink():
        raise ValueError('Use a new output directory; previous evidence is never overwritten')
    output.mkdir(parents=True, exist_ok=False)
    payload = output / 'payload'
    payload.mkdir()
    shutil.copyfile(candidate, payload / 'WoWForeverLevelTracker.exe')
    exe_hash = digest(payload / 'WoWForeverLevelTracker.exe')
    if exe_hash != proof['exe_sha256']:
        raise ValueError('Candidate changed while staging installer')
    (payload / 'SHA256SUMS.txt').write_text(exe_hash + '  WoWForeverLevelTracker.exe\n', encoding='ascii')
    (payload / 'product.json').write_text(json.dumps({'name': PRODUCT_NAME, 'version': VERSION, 'channel': 'development'}), encoding='utf-8')
    (payload / OWNER_MARKER).write_text(INSTALLATION_ID, encoding='ascii')
    addon = payload / 'addon' / 'GuildLevelTracker'
    addon.mkdir(parents=True)
    for name in ('GuildLevelTracker.toc', 'Tracker.lua'):
        source = ROOT / 'addon' / 'GuildLevelTracker' / name
        if not ordinary_path(source):
            raise ValueError('Linked addon source refused before staging')
        shutil.copyfile(source, addon / name)
        if digest(addon / name) != proof['source_sha256'][source.relative_to(ROOT).as_posix()]:
            raise ValueError('Addon source changed while staging installer')
    if not ordinary_path(ROOT / 'installer/WoWForeverLevelTracker.iss'):
        raise ValueError('Linked installer source refused before staging')
    staged_script = output / 'setup.iss'
    shutil.copyfile(ROOT / 'installer/WoWForeverLevelTracker.iss', staged_script)
    if digest(staged_script) != proof['source_sha256']['installer/WoWForeverLevelTracker.iss']:
        raise ValueError('Installer source changed while staging')
    artifact = f'WoWForeverLevelTracker-{VERSION}-Setup'
    command = [str(compiler), '/DProductVersion=' + VERSION, '/DProductId=' + INSTALLATION_ID, '/DPayloadDir=' + str(payload),
               '/O' + str(output), '/F' + artifact, str(staged_script)]
    with (output / 'compiler.log').open('w', encoding='utf-8') as log:
        subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT)
    installer = output / (artifact + '.exe')
    if not installer.is_file() or installer.read_bytes()[:2] != b'MZ':
        raise ValueError('Inno Setup did not produce a Windows installer')
    provenance = {'product_version': VERSION, 'installer_sha256': digest(installer),
                  'exe_sha256': exe_hash, 'native_evidence_sha256': digest(evidence), 'compiler_sha256': digest(compiler),
                  'installer_script_sha256': digest(staged_script),
                  'command': command, 'status': 'unsigned development candidate; native install/upgrade/uninstall and signing not verified'}
    (output / 'installer-provenance.json').write_text(json.dumps(provenance, indent=2), encoding='utf-8')
    (output / 'SHA256SUMS.txt').write_text(digest(installer) + '  ' + installer.name + '\n', encoding='ascii')
    return installer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('candidate', 'evidence', 'compiler', 'output'):
        parser.add_argument('--' + name, required=True, type=Path)
    parser.add_argument('--compiler-sha256', required=True, help='Independently approved ISCC.exe SHA-256')
    args = parser.parse_args()
    print(build(args.candidate, args.evidence, args.compiler, args.output, args.compiler_sha256))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from None
