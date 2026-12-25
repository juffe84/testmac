import importlib.util
import pathlib
import sqlite3
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace('-', '_'), ROOT / 'scripts' / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


validate = load('validate_config')
session = load('session')
tcc = load('configure-tcc')


class SettingsTests(unittest.TestCase):
    def setUp(self):
        self.env = dict(TS_OAUTH_CLIENT_ID='test-id', TS_OAUTH_SECRET='fake-test-secret',
                        MACOS_PASSWORD='only-a-dummy-test-password', VNC_PASSWORD='Dummy!12', SESSION_MINUTES='30')

    def test_valid(self):
        self.assertEqual(validate.errors(self.env), [])

    def test_missing_secret_is_named_without_value(self):
        del self.env['TS_OAUTH_SECRET']
        messages = '\n'.join(validate.errors(self.env))
        self.assertIn('TS_OAUTH_SECRET', messages)
        self.assertNotIn(self.env['MACOS_PASSWORD'], messages)

    def test_vnc_rejects_silent_truncation_and_unicode(self):
        for password in ('too-long-password', 'short', 'bad pass', 'ä2345678', '1234567\n'):
            self.env['VNC_PASSWORD'] = password
            self.assertTrue(validate.errors(self.env))

    def test_duration_rejects_unbounded_or_shell_input(self):
        for value in ('0', '-1', '9999', '30; echo test', '', '1.5'):
            self.env['SESSION_MINUTES'] = value
            self.assertTrue(validate.errors(self.env))
            with self.assertRaises(ValueError):
                session.duration(value)
        self.assertEqual(session.duration('240'), 14400)

    def test_macos_password_is_not_vnc_password(self):
        self.env['MACOS_PASSWORD'] = 'Dummy!12'
        self.assertTrue(validate.errors(self.env))

    def test_refuses_to_change_this_linux_host(self):
        result = subprocess.run(['bash', str(ROOT/'scripts/start-desktop.sh')], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('restricted', result.stderr)


class TCCTests(unittest.TestCase):
    def test_missing_database_does_not_create_one(self):
        with tempfile.TemporaryDirectory() as name:
            path = pathlib.Path(name)/'absent.db'
            with self.assertRaises(RuntimeError): tcc.configure(path)
            self.assertFalse(path.exists())

    def test_unknown_schema_is_not_modified(self):
        with tempfile.TemporaryDirectory() as name:
            path = pathlib.Path(name)/'test.db'
            with sqlite3.connect(path) as db: db.execute('CREATE TABLE access (service TEXT)')
            with self.assertRaises(RuntimeError): tcc.configure(path)
            with sqlite3.connect(path) as db:
                self.assertEqual(db.execute('SELECT count(*) FROM access').fetchone()[0], 0)

    def test_grants_are_limited_and_idempotent(self):
        with tempfile.TemporaryDirectory() as name:
            path = pathlib.Path(name)/'test.db'
            with sqlite3.connect(path) as db:
                db.execute('''CREATE TABLE access (
                    service TEXT, client TEXT, client_type INTEGER, auth_value INTEGER,
                    auth_reason INTEGER, auth_version INTEGER, indirect_object_identifier TEXT,
                    flags INTEGER, last_modified INTEGER,
                    PRIMARY KEY(service,client,client_type,indirect_object_identifier))''')
                db.execute("INSERT INTO access VALUES ('unrelated','existing.app',0,0,0,1,'UNUSED',0,0)")
            tcc.configure(path)
            tcc.configure(path)
            with sqlite3.connect(path) as db:
                records = db.execute('SELECT service,client,auth_value FROM access').fetchall()
            self.assertEqual(len(records), 7)
            self.assertIn(('unrelated', 'existing.app', 0), records)
            for service, client, value in records:
                if client != 'existing.app':
                    self.assertIn(client, tcc.AGENTS)
                    self.assertIn(service, tcc.SERVICES)
                    self.assertEqual(value, 2)


if __name__ == '__main__': unittest.main()
