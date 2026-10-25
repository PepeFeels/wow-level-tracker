"""Read-only PROD before/after evidence. Never prints or stores bearer tokens."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3


def snapshot(path):
    con = sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True)
    try:
        con.row_factory = sqlite3.Row
        con.execute('BEGIN')
        row = con.execute('SELECT c.name,c.realm,c.level,c.character_id,c.claimed_by,r.original_owner,r.unregistered_at '
                          'FROM characters c LEFT JOIN character_registrations r ON r.character_id=c.character_id '
                          'WHERE c.name=? AND c.realm=?', ('Druid', 'Test-Realm')).fetchone()
        if row is None:
            raise ValueError('Druid registration not found')
        data = dict(row)
        tokens = con.execute('SELECT token_hash,created_at,revoked_at FROM client_tokens '
                             'WHERE character_name=? AND character_realm=? ORDER BY token_hash', ('Druid', 'Test-Realm')).fetchall()
        data['active_tokens'] = sum(t['revoked_at'] is None for t in tokens)
        data['token_state_fingerprint'] = hashlib.sha256(json.dumps([tuple(t) for t in tokens]).encode()).hexdigest()
        # Hash every table, allowing only the intended Druid snapshot fields.
        fingerprints = {}
        for table, in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
            quoted = '"' + table.replace('"', '""') + '"'
            rows = []
            for record in con.execute('SELECT * FROM ' + quoted):
                item = dict(record)
                if table == 'characters' and item.get('character_id') == data['character_id']:
                    for field in ('level', 'class_name', 'updated_at'):
                        item.pop(field, None)
                rows.append(json.dumps(item, sort_keys=True, default=str))
            fingerprints[table] = hashlib.sha256(json.dumps(sorted(rows)).encode()).hexdigest()
        data['table_fingerprints'] = fingerprints
        return data
    finally:
        con.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', default='/var/lib/wlt-level-tracker/pilot.db')
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--before', type=Path)
    group.add_argument('--compare', type=Path)
    args = parser.parse_args()
    data = snapshot(args.database)
    if args.before:
        with args.before.open('x', encoding='utf-8') as stream:
            json.dump(data, stream, indent=2)
        print('Baseline saved; level:', data['level'], 'active tokens:', data['active_tokens'])
    else:
        old = json.loads(args.compare.read_text(encoding='utf-8'))
        if {k: v for k, v in data.items() if k != 'level'} != {k: v for k, v in old.items() if k != 'level'}:
            raise SystemExit('Unexpected identity/token/table change; stop and inspect privately')
        if data['level'] < old['level']:
            raise SystemExit('Level decreased; stop')
        print('Identity, token state and other database fields unchanged; level:', old['level'], '->', data['level'])


if __name__ == '__main__':
    main()
