"""Fixed product data directory and opt-in exact-file cleanup. No game traversal."""
import os
from pathlib import Path
import re

from addon_manager import atomic_write, read_regular
from credential_manager import STORE, target
from wow_detection import ordinary_path

OWNER = b'WoWForeverLevelTracker.Profile.v2'
MARKER = '.wlt-profile-owner'
HEX = re.compile(r'[0-9a-f]{64}\Z')


def profile_root():
    return Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'WoWForeverLevelTracker'


def ensure_owned(root=None):
    root = profile_root() if root is None else Path(root)
    if not ordinary_path(root):
        raise ValueError('Linked product profile refused')
    if root.exists():
        if read_regular(root / MARKER, 128) != OWNER:
            raise ValueError('Unrecognized product profile; preserve it for review')
    else:
        root.mkdir(parents=True, mode=0o700)
        atomic_write(root / MARKER, OWNER)
    return root


def preflight_cleanup(*, root=None):
    """Validate exact owned destinations without changing files or credentials."""
    expected = profile_root().absolute()
    root = expected if root is None else Path(root).absolute()
    if root != expected or not ordinary_path(root) or read_regular(root / MARKER, 128) != OWNER:
        raise ValueError('Unknown profile ownership or location; nothing removed')
    credential_paths = [root / n for n in ('receiver_settings.dpapi', 'oauth_session.dpapi', 'oauth_characters.dpapi')]
    files = [root / 'gui_preferences.json'] + credential_paths
    directories = []
    for group in ('receivers', 'diagnostics'):
        parent = root / group
        if not ordinary_path(parent):
            raise ValueError('Linked product data refused')
        if not parent.exists():
            continue
        if not parent.is_dir():
            raise ValueError('Invalid product data directory')
        for index, child in enumerate(parent.iterdir()):
            if index >= 1024:
                raise ValueError('Product data limit exceeded; nothing removed')
            if not HEX.fullmatch(child.name):
                continue  # Unknown files/directories are always preserved.
            if not ordinary_path(child) or not child.is_dir():
                raise ValueError('Linked or invalid product data refused')
            names = ('oauth_session.dpapi', 'oauth_characters.dpapi') if group == 'receivers' else ('sync-status.json', 'sync-events.json')
            paths = [child / name for name in names]
            files.extend(paths)
            if group == 'receivers':
                credential_paths.extend(paths)
            directories.append(child)
        directories.append(parent)
    # Complete safety preflight before deleting any credential or file.
    for path in files:
        if not ordinary_path(path) or (path.exists() and not path.is_file()):
            raise ValueError('Unsafe product file; nothing removed')
    return root, files, credential_paths, directories


def cleanup(*, confirmed=False, root=None, store=STORE):
    if not confirmed:
        raise ValueError('Separate local data removal confirmation required')
    root, files, credential_paths, directories = preflight_cleanup(root=root)
    for path in credential_paths:
        store.native().delete(target(path))  # Exact product targets only; never enumerate credentials.
    for path in files:
        if not ordinary_path(path):
            raise ValueError('Product data redirected; cleanup stopped')
        path.unlink(missing_ok=True)
    for folder in sorted(directories, key=lambda p: len(p.parts), reverse=True):
        if not ordinary_path(folder):
            raise ValueError('Product data redirected; cleanup stopped')
        try:
            folder.rmdir()  # Empty directories only.
        except OSError:
            pass
    # Keep ownership marker with any unknown files; remove only an otherwise-empty root.
    if not ordinary_path(root):
        raise ValueError('Product data redirected; cleanup stopped')
    if set(root.iterdir()) == {root / MARKER} and read_regular(root / MARKER, 128) == OWNER:
        (root / MARKER).unlink()
        root.rmdir()
