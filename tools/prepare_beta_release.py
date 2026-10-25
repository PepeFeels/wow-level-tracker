"""Local release assembly only. No Git, GitHub, network, install or deployment calls.

ZIP assembly is deterministic for identical reviewed input bytes. This does not
claim that PyInstaller builds are bit-for-bit reproducible or certify readiness.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile

VERSION = '0.1.0-beta'
TAG = 'v' + VERSION
ROOT = Path(__file__).resolve().parents[1]
RELEASE = 'releases/' + TAG + '/'
EXE = 'build/windows-beta/WoWForeverLevelTracker.exe'
GATES = ('addon_target_evidence', 'lua_regressions', 'browser_auth',
         'enrollment_updates', 'auth_recovery_privacy', 'windows_runtime',
         'windows_build', 'content_privacy_review', 'end_to_end', 'synthetic_tests')
WAIVABLE_GATES = {'addon_target_evidence'}
RUNTIME_WAIVER = {
    'accepted_by': 'Project owner',
    'scope': 'WoW Forever addon loading and authentic SavedVariables generation only',
    'evidence': 'Explicit project-owner acceptance in release task step 53; no claim of runtime compatibility.',
}
PACKAGES = {
    'WoWForeverLevelTracker-Addon-' + TAG + '.zip': {
        'GuildLevelTracker/GuildLevelTracker.toc': 'addon/GuildLevelTracker/GuildLevelTracker.toc',
        'GuildLevelTracker/Tracker.lua': 'addon/GuildLevelTracker/Tracker.lua',
        'GuildLevelTracker/README-BETA.md': RELEASE + 'INSTALL-ADDON.md',
        'GuildLevelTracker/CHANGELOG.md': RELEASE + 'RELEASE-CHANGELOG.md',
    },
    'WoWForeverLevelTracker-Windows-' + TAG + '.zip': {
        'WoWForeverLevelTracker/WoWForeverLevelTracker.exe': EXE,
        'WoWForeverLevelTracker/INSTALL.md': RELEASE + 'INSTALL-WINDOWS.md',
        'WoWForeverLevelTracker/CHANGELOG.md': RELEASE + 'RELEASE-CHANGELOG.md',
    },
}
INPUTS = sorted({source for package in PACKAGES.values() for source in package.values()}
                | {RELEASE + 'RELEASE-NOTES.md'})


def regular_bytes(root, name):
    root = root.resolve()
    path = root / name
    # Refuse symlinks in the file and every intermediate directory.
    if not path.is_relative_to(root) or any(p.is_symlink() for p in (path, *path.parents) if p != root):
        raise ValueError('Symlink or escaping input refused: ' + name)
    if not path.is_file():
        raise ValueError('Missing regular input: ' + name)
    return path.read_bytes()


def scan_payload(name, data):
    # Defense in depth only. Manual provenance/privacy review is mandatory,
    # especially for the executable: scanning cannot prove absence of secrets.
    patterns = (
        rb'-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----',
        rb'(?i)authorization\s*:\s*bearer\s+[A-Za-z0-9._~+/=-]{16,}',
        rb'(?i)(?:bot_token|client_secret|api_token)\s*=\s*[\x22\x27]?[A-Za-z0-9._-]{20,}',
        rb'mfa\.[A-Za-z0-9_-]{40,}',
    )
    if any(re.search(pattern, data) for pattern in patterns):
        raise ValueError('Potential credential material refused in ' + name)


def inspect(root):
    blockers, payloads = [], {}
    try:
        state = json.loads(regular_bytes(root, RELEASE + 'release-readiness.json'))
    except (ValueError, OSError) as exc:
        return ['Invalid or missing readiness record: ' + str(exc)], {}
    if not isinstance(state, dict) or state.get('tag') != TAG:
        return ['Wrong readiness tag or record type'], {}
    gates = state.get('gates', {})
    if not isinstance(gates, dict) or set(gates) != set(GATES):
        blockers.append('Readiness record must contain every required gate exactly once')
        gates = {}
    waivers = state.get('accepted_risks', {})
    if not isinstance(waivers, dict) or set(waivers) - WAIVABLE_GATES:
        blockers.append('Only the documented WoW Forever runtime risk may be waived')
        waivers = {}
    for name in GATES:
        gate = gates.get(name, {})
        if not isinstance(gate, dict) or not isinstance(gate.get('evidence'), str) or not gate['evidence'].strip():
            blockers.append('Unverified gate: ' + name)
            continue
        if gate.get('status') == 'passed':
            if name in waivers:
                blockers.append('A passed gate cannot also be marked waived: ' + name)
            continue
        if name in WAIVABLE_GATES and gate.get('status') == 'waived' and waivers.get(name) == RUNTIME_WAIVER:
            continue
        blockers.append('Unverified gate: ' + name)
    expected = state.get('reviewed_input_sha256', {})
    if not isinstance(expected, dict) or set(expected) != set(INPUTS):
        blockers.append('Every exact package input and release notes need a reviewed SHA-256')
        expected = {}
    for name in INPUTS:
        try:
            data = regular_bytes(root, name)
            scan_payload(name, data)
            payloads[name] = data
            if expected.get(name) != hashlib.sha256(data).hexdigest():
                blockers.append('Missing/stale reviewed SHA-256: ' + name)
        except (ValueError, OSError) as exc:
            blockers.append(str(exc))
    toc = payloads.get('addon/GuildLevelTracker/GuildLevelTracker.toc', b'').decode('utf-8')
    if not re.search(r'^## Interface:\s*[1-9][0-9]*(?:\s*,\s*[1-9][0-9]*)*\s*$', toc, re.M):
        blockers.append('Addon Interface is absent or invalid; do not guess it')
    if '## Version: ' + VERSION not in toc or '## SavedVariables: GuildLevelTrackerDB' not in toc:
        blockers.append('Addon version/SavedVariables contract mismatch')
    refs = [line.strip() for line in toc.splitlines() if line.strip() and not line.startswith('#')]
    if refs != ['Tracker.lua']:
        blockers.append('Unexpected addon manifest references')
    if not payloads.get(EXE, b'').startswith(b'MZ'):
        blockers.append('Validated Windows executable is missing (MZ is only a format sanity check)')
    for name in INPUTS:
        if name.endswith('.md') and re.search(rb'\b(?:HOLD|BLOCKED|DRAFT)\b', payloads.get(name, b'')):
            blockers.append('Unfinished distribution document: ' + name)
    return blockers, payloads


def write_zip(path, members):
    with zipfile.ZipFile(path, 'x', compression=zipfile.ZIP_STORED) as archive:
        for name, data in sorted(members.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    with zipfile.ZipFile(path) as archive:
        if archive.testzip() is not None or sorted(archive.namelist()) != sorted(members):
            raise ValueError('Archive verification failed')
        if any(archive.read(name) != data for name, data in members.items()):
            raise ValueError('Archive payload mismatch')


def assemble(root, output):
    blockers, payloads = inspect(root)
    if blockers:
        raise ValueError('Release blocked:\n' + '\n'.join(blockers))
    # Output is always a NEW directory within this repository's dedicated tree.
    output = Path(output)
    base = root.resolve() / 'dist/release-candidates'
    if not output.is_absolute():
        output = root / output
    if output.is_symlink() or not output.resolve().is_relative_to(base) or output.resolve() == base:
        raise ValueError('Output must be a new child of dist/release-candidates')
    if output.exists():
        raise FileExistsError('Refusing to overwrite release output')
    if any(p.is_symlink() for p in output.parents if p != root.resolve()):
        raise ValueError('Output parent symlinks refused')
    output.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive output creation prevents a second build overwriting this one.
    # A failed build retains its diagnostic directory and must never be uploaded.
    output.mkdir(exist_ok=False)
    checksums = []
    for name, mapping in sorted(PACKAGES.items()):
        path = output / name
        write_zip(path, {member: payloads[source] for member, source in mapping.items()})
        checksums.append(hashlib.sha256(path.read_bytes()).hexdigest() + '  ' + name)
    (output / 'SHA256SUMS.txt').write_text('\n'.join(checksums) + '\n', encoding='ascii')
    (output / 'RELEASE-NOTES.md').write_bytes(payloads[RELEASE + 'RELEASE-NOTES.md'])
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Read-only readiness check; creates nothing')
    parser.add_argument('--output', type=Path, default=Path('dist/release-candidates/' + TAG))
    args = parser.parse_args()
    blockers, _ = inspect(ROOT)
    if blockers:
        print('BLOCKED: no release packages assembled.\n' + '\n'.join(blockers))
        return 1
    if args.check:
        print('Local assembly gates satisfied; publication still requires explicit approval.')
        return 0
    print('Local candidate prepared:', assemble(ROOT, args.output))
    print('No GitHub actions performed; publication requires explicit approval.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
