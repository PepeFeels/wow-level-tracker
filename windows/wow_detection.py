"""Bounded, read-only WoW discovery. A discovered client is not proof of Forever compatibility."""
from dataclasses import dataclass
import os
import stat
from pathlib import Path

EXECUTABLES = ('Wow.exe', 'WowClassic.exe', 'WowB.exe', 'WoW.exe')


def ordinary_path(path):
    """Refuse symlink/junction traversal before a path can become an install target."""
    path = Path(path)
    for item in (path, *path.parents):
        if item.is_symlink() or getattr(item, 'is_junction', lambda: False)():
            return False
        try:
            attributes = getattr(item.lstat(), 'st_file_attributes', 0)
        except FileNotFoundError:
            continue
        except OSError:
            return False
        if attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            return False  # Unknown Windows reparse tags are not verified ownership.
    return True


@dataclass(frozen=True)
class Installation:
    root: Path
    executable: Path

    @property
    def addons(self):
        return self.root / 'Interface' / 'AddOns'


def validate_installation(value):
    root = Path(value).absolute()
    if not ordinary_path(root) or not root.is_dir():
        raise ValueError('Choose a real WoW client folder, not a shortcut or linked folder.')
    data = root / 'Data'
    shared = root.parent / 'Data'
    if not any(p.is_dir() and ordinary_path(p) for p in (data, shared)):
        raise ValueError('This folder has no WoW Data directory.')
    for name in EXECUTABLES:
        exe = root / name
        if not exe.is_file() or not ordinary_path(exe):
            continue
        with exe.open('rb') as stream:
            if stream.read(2) == b'MZ':
                return Installation(root.resolve(), exe.resolve())
    raise ValueError('Choose the folder containing a WoW Windows executable and its game data.')


def registry_locations(registry=None):
    """Use uninstall metadata, including Battle.net installs, without parsing private launcher data."""
    if registry is None:
        if os.name != 'nt':
            return []
        import winreg as registry
    found = []
    for hive in (registry.HKEY_CURRENT_USER, registry.HKEY_LOCAL_MACHINE):
        for view in (registry.KEY_WOW64_32KEY, registry.KEY_WOW64_64KEY):
            try:
                with registry.OpenKey(hive, r'Software\Microsoft\Windows\CurrentVersion\Uninstall',
                                      0, registry.KEY_READ | view) as entries:
                    for index in range(registry.QueryInfoKey(entries)[0]):
                        try:
                            with registry.OpenKey(entries, registry.EnumKey(entries, index)) as key:
                                title = registry.QueryValueEx(key, 'DisplayName')[0]
                                if isinstance(title, str) and 'world of warcraft' in title.casefold():
                                    value = registry.QueryValueEx(key, 'InstallLocation')[0]
                                    if isinstance(value, str) and value.strip():
                                        found.append(Path(value))
                        except OSError:
                            continue
            except OSError:
                continue
    return found


def default_roots(environ=None, drives=None):
    env = os.environ if environ is None else environ
    roots = [Path(env[key]) / 'World of Warcraft' for key in ('ProgramFiles', 'ProgramFiles(x86)') if env.get(key)]
    if drives is None:
        drives = []
        if os.name == 'nt':
            import ctypes
            for letter in 'CDEFGHIJKLMNOPQRSTUVWXYZ':
                drive = f'{letter}:/'
                if ctypes.windll.kernel32.GetDriveTypeW(ctypes.c_wchar_p(drive)) == 3:
                    drives.append(Path(drive))
    for drive in drives:
        for parent in ('', 'Games', 'Battle.net', 'Program Files', 'Program Files (x86)'):
            roots.append(Path(drive) / parent / 'World of Warcraft')
    return roots


def discover_installations(roots=None, *, remembered=None, registry_paths=None):
    """Inspect only each hint and its immediate children. Never walk whole drives."""
    hints = list(default_roots() if roots is None else roots)
    hints += list(registry_locations() if registry_paths is None else registry_paths)
    if remembered:
        hints.insert(0, Path(remembered))
    installations = {}
    visited = set()
    for hint in hints:
        path = Path(hint).absolute()
        if path in visited or not ordinary_path(path):
            continue
        visited.add(path)
        try:
            candidates = [path] + sorted(p for p in path.iterdir() if p.is_dir()) if path.is_dir() else []
        except OSError:
            continue
        for candidate in candidates:
            try:
                item = validate_installation(candidate)
            except (OSError, ValueError):
                continue
            installations[os.path.normcase(str(item.root))] = item
    return sorted(installations.values(), key=lambda item: str(item.root).casefold())


def preselected(installations, remembered=None):
    if remembered:
        chosen = Path(remembered).absolute()
        if ordinary_path(chosen):
            try:
                chosen = chosen.resolve(strict=True)
            except OSError:
                pass
            else:
                for item in installations:
                    if item.root == chosen:
                        return item
    return installations[0] if len(installations) == 1 else None
