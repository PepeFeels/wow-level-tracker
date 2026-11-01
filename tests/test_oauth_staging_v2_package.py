"""Offline safety checks for the isolated OAuth staging-v2 package."""

import tempfile
from pathlib import Path
import unittest

from receiver import enrollment
from tools import build_oauth_staging_v2_package as builder
from tools.init_oauth_staging_v2_db import initialize


class StagingV2PackageTests(unittest.TestCase):
    def test_initializer_creates_only_new_synthetic_path_and_refuses_reuse(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'synthetic-v2.db'
            self.assertEqual(initialize(path), path)
            with enrollment.database(path) as connection:
                enrollment.validate_schema(connection)
            with self.assertRaises(FileExistsError):
                initialize(path)

    def test_initializer_rejects_missing_parent(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'missing' / 'synthetic-v2.db'
            with self.assertRaises(ValueError):
                initialize(path)
            self.assertFalse(path.exists())

    def test_allowlist_closure_and_templates_enforce_v2_boundary(self):
        files = {name: builder.input_bytes(name) for name in builder.PAYLOAD}
        builder.verify_import_closure(files)
        builder.verify_templates(files)
        self.assertFalse(any(name.lower().endswith(('.db', '.sqlite', '.token', '.dpapi'))
                             for name in files))

    def test_unit_hides_both_existing_environments_and_writes_only_v2(self):
        unit = (builder.ROOT / 'deploy/staging/oauth-v2/wlt-oauth-staging-v2.service').read_text(encoding='utf-8')
        self.assertIn('--port 18871', unit)
        self.assertIn('--db /var/lib/wlt-oauth-staging-v2/staging.db', unit)
        self.assertIn('ReadWritePaths=/var/lib/wlt-oauth-staging-v2', unit)
        for protected in ('/opt/wlt-oauth-staging', '/var/lib/wlt-oauth-staging',
                          '/opt/wlt-level-tracker', '/var/lib/wlt-level-tracker'):
            self.assertIn(protected, unit)


if __name__ == '__main__':
    unittest.main()
