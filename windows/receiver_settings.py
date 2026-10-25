"""GUI receiver selection. Never copy credentials between receiver profiles."""
import hashlib
from pathlib import Path

from browser_client import Client, WorkflowError, endpoint
from credential_vault import load_vault, save_vault

DEFAULT_RECEIVER = 'https://nololinux-server.tailccff07.ts.net:8443'


class ReceiverSettings:
    def __init__(self, root, *, load=load_vault, save=save_vault):
        self.root = Path(root)
        self.path = self.root / 'receiver_settings.dpapi'
        self.load, self.save = load, save

    def current(self):
        data = self.load(self.path)
        return endpoint(data.get('receiver', DEFAULT_RECEIVER))

    def profile(self, receiver):
        receiver = endpoint(receiver)
        selected = self.load(self.path)
        pinned = selected.get('profile:' + receiver) or (selected.get('profile') if selected.get('receiver') == receiver else None)
        if pinned:
            path = Path(pinned)
            if not path.is_absolute():
                raise WorkflowError('Selected profile must be an absolute path')
            self.validate(receiver, path, existing=True)
            return path
        # Preserve legacy profiles in place, only for their verified origin.
        legacy = [self.root / name for name in
                  ('oauth_session.dpapi', 'oauth_characters.dpapi')]
        origins = set()
        for path in legacy:
            data = self.load(path)
            if data:
                origin = data.get('_endpoint')
                if not isinstance(origin, str):
                    raise WorkflowError('Existing profile has no receiver binding')
                origins.add(endpoint(origin))
        if len(origins) > 1:
            raise WorkflowError('Existing session and character profiles disagree on receiver')
        if origins == {receiver}:
            return self.root
        key = hashlib.sha256(receiver.encode('utf-8')).hexdigest()
        return self.root / 'receivers' / key

    def client(self, receiver):
        return Client(receiver, self.profile(receiver), load=self.load, save=self.save)

    def validate(self, receiver, folder, *, existing=False):
        client = Client(receiver, folder, load=self.load, save=self.save)
        session = client.vault(client.session_path)
        characters = client.vault(client.characters_path)
        if existing and not (session or characters):
            raise WorkflowError('Selected profile is empty; select the existing credential folder')
        if session.get('_user') and characters.get('_user') and session['_user'] != characters['_user']:
            raise WorkflowError('Session and character profiles belong to different accounts')
        return client

    def select(self, receiver, profile=None):
        receiver = endpoint(receiver.strip())
        folder = Path(profile).resolve() if profile is not None else self.profile(receiver)
        client = self.validate(receiver, folder, existing=profile is not None)
        previous = self.load(self.path)
        data = {k: v for k, v in previous.items() if k.startswith('profile:')}
        # Retain earlier explicit selections across receiver switches.
        if previous.get('profile') and previous.get('receiver'):
            data['profile:' + previous['receiver']] = previous['profile']
        data['receiver'] = receiver
        if profile is not None:
            data['profile:' + receiver] = str(folder.resolve())
        if previous != data:
            self.save(self.path, data)
        return client
