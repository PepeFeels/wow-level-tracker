"""Read-only profile diagnosis on the owning Windows account. No token output."""
import argparse
import json
import os
from pathlib import Path
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'windows'))
from receiver_settings import ReceiverSettings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--legacy', type=Path, help='Optional existing Build 2 credential directory; read-only validation')
    args = parser.parse_args()
    if os.name != 'nt' or not os.environ.get('LOCALAPPDATA'):
        raise SystemExit('Run under the Windows account owning the DPAPI files')
    root = Path(os.environ['LOCALAPPDATA']) / 'WoWLevelTracker'
    settings = ReceiverSettings(root)
    receiver = settings.current()
    client = settings.validate(receiver, args.legacy.resolve(), existing=True) if args.legacy else settings.client(receiver)
    session, characters = client.vault(client.session_path), client.vault(client.characters_path)
    try:
        valid_session = float(session.get('expires', '0')) > time.time() and bool(session.get('token'))
    except ValueError:
        valid_session = False
    print(json.dumps({'LOCALAPPDATA': os.environ['LOCALAPPDATA'], 'python': sys.executable,
                      'settings_exists': settings.path.is_file(), 'receiver': receiver,
                      'selected_profile': str(client.folder), 'session_present': bool(session),
                      'session_current': valid_session, 'account_matches': not session.get('_user') or not characters.get('_user') or session['_user'] == characters['_user'],
                      'Druid_Test_Realm_enrolled': bool(characters.get('Druid|Test-Realm'))}, indent=2))


if __name__ == '__main__':
    main()
