"""Create fresh synthetic WoW fixtures; verify preservation without reading real game data."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARKER = 'WLT synthetic installer fixtures v1'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def create(output):
    output = Path(output).absolute()
    if output.exists() or output.is_symlink():
        raise ValueError('Fixture destination must be new; no existing files will be replaced')
    output.mkdir(parents=True, exist_ok=False)
    for name in ('Client-A', 'Client-B'):
        client = output / 'Games' / name
        (client / 'Data').mkdir(parents=True)
        # Intentionally not executable code. Detection checks the header only.
        (client / 'Wow.exe').write_bytes(b'MZ-synthetic-not-an-executable')
        unrelated = client / 'Interface' / 'AddOns' / 'UnrelatedAddon'
        unrelated.mkdir(parents=True)
        (unrelated / 'preserve.txt').write_text('Synthetic unrelated-addon sentinel; never modify.\n')
        saved = client / 'WTF' / 'Account' / 'SYNTHETIC' / 'SavedVariables'
        saved.mkdir(parents=True)
        (saved / 'GuildLevelTracker.lua').write_bytes((ROOT / 'tests/fixtures/addon_beta/login.lua').read_bytes())
    (output / 'ForeignTarget').mkdir()
    (output / 'ForeignTarget' / 'preserve.txt').write_text('Unknown destination must be refused.\n')
    manifest = {'marker': MARKER, 'files': {p.relative_to(output).as_posix(): digest(p)
                                           for p in sorted(output.rglob('*')) if p.is_file()}}
    (output / 'fixture-manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    return output


def verify(output):
    output = Path(output)
    data = json.loads((output / 'fixture-manifest.json').read_text(encoding='utf-8'))
    if data.get('marker') != MARKER:
        raise ValueError('This is not our synthetic fixture directory')
    actual = {p.relative_to(output).as_posix(): digest(p) for p in output.rglob('*')
              if p.is_file() and p != output / 'fixture-manifest.json'}
    if actual != data['files']:
        raise ValueError('Synthetic game or unrelated files changed; stop and retain evidence')
    return len(actual)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if args.verify:
        print('Synthetic fixture hashes unchanged:', verify(args.output))
    else:
        print('Synthetic fixtures created:', create(args.output))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError) as error:
        raise SystemExit(str(error)) from None
