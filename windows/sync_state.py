"""Stable-write observation and bounded non-secret sync evidence."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time

from addon_manager import atomic_write, read_regular


class StableSnapshot:
    def __init__(self, *, settle=2.0, clock=time.monotonic):
        self.settle, self.clock = settle, clock
        self.fingerprint, self.since = None, 0

    def observe(self, text):
        stamp = hashlib.sha256(text.encode('utf-8')).hexdigest()
        now = self.clock()
        if stamp != self.fingerprint:
            self.fingerprint, self.since = stamp, now
            return False
        return now - self.since >= self.settle


class SyncJournal:
    """Fixed fields/codes only: never accepts receiver URLs, errors or tokens."""
    def __init__(self, folder):
        self.folder = Path(folder)
        self.path = self.folder / 'sync-status.json'
        self.log = self.folder / 'sync-events.json'

    def last_success(self):
        if not self.path.exists():
            return 'Never'
        value = json.loads(read_regular(self.path, 4096))
        stamp = value.get('last_success')
        if not isinstance(stamp, str):
            raise ValueError('Invalid sync status')
        parsed = datetime.fromisoformat(stamp)
        if parsed.tzinfo is None:
            raise ValueError('Invalid sync timestamp')
        return stamp

    def record(self, counts):
        if (not isinstance(counts, dict) or set(counts) != {'sent', 'skipped', 'failed'} or
                any(type(v) is not int or not 0 <= v <= 10000 for v in counts.values())):
            raise ValueError('Invalid sync result')
        self.folder.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).isoformat()
        events = [] if not self.log.exists() else json.loads(read_regular(self.log, 65536))
        if not isinstance(events, list):
            raise ValueError('Invalid sync diagnostics')
        # Existing log data is never copied forward except validated fixed fields.
        fields = {'time', 'sent', 'skipped', 'failed'}
        if any(not isinstance(e, dict) or set(e) != fields or
               not isinstance(e['time'], str) or len(e['time']) > 40 or
               any(type(e[k]) is not int or not 0 <= e[k] <= 10000
                   for k in ('sent', 'skipped', 'failed')) for e in events):
            raise ValueError('Invalid sync diagnostics')
        events = (events + [{'time': stamp, **counts}])[-100:]
        atomic_write(self.log, json.dumps(events, separators=(',', ':')).encode())
        if counts['sent'] > 0 and counts['failed'] == 0:
            atomic_write(self.path, json.dumps({'last_success': stamp}).encode())
