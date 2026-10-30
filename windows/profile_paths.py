"""Version-isolated per-user paths for the Build 7 Windows client."""
import os
from pathlib import Path


def build7_profile_path(environ=None, *, home=None):
    """Return a profile root separate from Build 6's credential directory."""
    env = os.environ if environ is None else environ
    override = env.get("WOW_LEVEL_TRACKER_CONFIG_DIR")
    if override:
        path = Path(override).expanduser()
        if not path.is_absolute():
            raise ValueError("WOW_LEVEL_TRACKER_CONFIG_DIR must be an absolute path")
        return path
    local = env.get("LOCALAPPDATA") or str(Path(home or Path.home()) / "AppData" / "Local")
    return Path(local) / "WoWLevelTracker" / "Build7"

