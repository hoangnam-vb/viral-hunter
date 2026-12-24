import json
import os
import socket
import sqlite3
import ssl
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import requests
from streamlit.testing.v1 import AppTest

import app_settings as settings
import diagnostics as d
from diagnostics_page import reports, select

KEY = 'private-diagnostic-test-0123456789'


class DiagnosticsTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        for ctx in (
            patch.object(d, 'LOGS', self.root / 'logs'),
            patch.object(settings, 'ENV_PATH', self.root / '.env'),
            patch.dict(os.environ, dict(settings.DEFAULTS, YOUTUBE_API_KEY=KEY)),
        ):
            ctx.start()
            self.addCleanup(ctx.stop)

    @patch('requests.get')
    def test_no_key_or_invalid(self, get):
        for key, code in [('', 'API_NOT_CONFIGURED'), ('short', 'INVALID_CONFIG')]:
            info = {}
            settings.check_youtube_connection(key, details=info)
            self.assertEqual(info['code'], code)
        get.assert_not_called()

    @patch('requests.get')
    def test_http_and_reasons(self, get):
        for status in d.HTTP:
            for reason in d.REASONS if status == 403 else ['unknown']:
                get.return_value = Mock(status_code=status)
                get.return_value.json.return_value = {
                    'error': {'message': KEY, 'errors': [{'reason': reason}]}
                }
                row = d.probe('YouTube')
                self.assertEqual(row['code'], f'HTTP_{status}')
                if status == 403:
                    self.assertEqual(row['provider'], reason)
                self.assertNotIn(KEY, str(row))
                self.assertIn('ms', row)

    @patch('requests.get')
    def test_network(self, get):
        for exc, code in [
            (requests.Timeout(), 'TIMEOUT'),
            (socket.gaierror(), 'DNS_ERROR'),
            (ssl.SSLError(), 'SSL_ERROR'),
            (ConnectionRefusedError(), 'CONNECTION_REFUSED'),
            (ConnectionResetError(), 'CONNECTION_RESET'),
        ]:
            get.side_effect = exc
            self.assertEqual(d.probe('Ollama')['code'], code)
        get.side_effect = None
        get.return_value.status_code = 200
        get.return_value.json.return_value = {'models': []}
        self.assertEqual(d.probe('Ollama')['code'], 'MODEL_MISSING')
        get.return_value.json.side_effect = ValueError(KEY)
        self.assertEqual(d.probe('YouTube')['code'], 'INVALID_JSON')

    def test_locked(self):
        path = self.root / 'db'
        with patch('core.DB_PATH', path):
            db = sqlite3.connect(path)
            self.addCleanup(db.close)
            db.execute('BEGIN EXCLUSIVE')
            self.assertEqual(d.probe('SQLite', d.database)['code'], 'DB_LOCKED')

    def test_independent(self):
        with patch.object(d, 'ROOT', self.root):
            self.assertEqual(d.probe('files', d.startup)['code'], 'MISSING_FILE')
        with patch('tempfile.TemporaryFile', side_effect=PermissionError):
            self.assertEqual(d.probe('permissions', d.permissions)['code'], 'PermissionError')
        self.assertEqual(d.probe('disk', lambda: 'ok')['code'], 'OK')

    @patch('android_publisher.run_adb')
    @patch('android_publisher.find_adb')
    def test_android(self, adb, run):
        adb.side_effect = FileNotFoundError
        self.assertEqual(d.probe('ADB', d.checks()['ADB'])['level'], 'WARNING')
        adb.side_effect = None
        for output, code in [
            ('', 'NO_DEVICE'),
            ('serial\tunauthorized', 'UNAUTHORIZED'),
            ('serial\tdevice', 'OK'),
        ]:
            run.return_value = output
            self.assertEqual(d.probe('Android', d.devices)['code'], code)
        self.assertNotIn('serial', (d.LOGS / 'system.log').read_text())

    def test_unhandled_and_export(self):
        with self.assertRaises(RuntimeError), d.monitor('Radar'):
            raise RuntimeError(
                'https://user:pass@example.org/?key=' + KEY + ' Authorization: Bearer secret-value'
            )
        rows = list(d.history())
        self.assertEqual(rows[0]['level'], 'CRITICAL')
        self.assertIn('test_unhandled', rows[0]['trace'])
        files = reports(rows + [{'message': 'token=secret-value', 'password': 'secret-value'}], [], {})
        self.assertEqual(len(files), 4)
        json.loads(files['system.json'])
        for data in [*files.values(), (d.LOGS / 'system.log').read_text()]:
            for value in (KEY, 'user:pass', 'secret-value'):
                self.assertNotIn(value, data)

    def test_rotation_and_filter(self):
        with patch.object(d, 'LIMIT', 1):
            for n in range(6):
                d.event('Radar', str(n), 'Test', level='DEBUG')
        rows = list(d.history())
        self.assertEqual(len(rows), 4)
        self.assertEqual(len(select(rows, {'code': '3'}, 'test', '', '9999')), 1)
        self.assertEqual(list(d.history()), rows)

    @patch('requests.get')
    def test_page(self, get):
        app = AppTest.from_file(str(d.ROOT / 'dashboard.py'), default_timeout=12)
        app.session_state['navigation'] = '🩺 Chẩn đoán hệ thống'
        app.run()
        self.assertEqual(len(app.tabs), 6)
        get.assert_not_called()
        get.return_value.status_code = 200
        get.return_value.json.return_value = {'items': []}
        next(b for b in app.button if b.label == 'Kiểm tra lại YouTube').click().run()
        app.checkbox[0].check().run()
        self.assertFalse(list(app.exception))
        get.assert_called_once()
        self.assertEqual(len(list(d.history())), 1)
        self.assertEqual(len(app.get('download_button')), 4)
        self.assertNotIn(KEY, str(app.code))

    def test_parallel_processes_and_restart(self):
        import subprocess
        import sys

        script = (
            'import diagnostics as d,sys;d.LOGS=d.Path(sys.argv[1]);'
            "[d.event('Radar',str(i)) for i in range(15)]"
        )
        processes = [
            subprocess.Popen([sys.executable, '-c', script, str(d.LOGS)], cwd=d.ROOT) for _ in range(3)
        ]
        self.assertEqual([p.wait(timeout=20) for p in processes], [0] * 3)
        self.assertEqual(len({r['id'] for r in d.history()}), 45)

    def test_startup_history(self):
        d.LOGS.mkdir()
        (d.LOGS / 'launcher.log').write_text('Launcher failed 2026/12/24 13:01:01 exit 1\n')
        row = dict(
            time='2026-12-24T10:00:00+00:00',
            level='CRITICAL',
            code='Pip',
            module='Launcher',
            message='Setup',
            id='1',
            status='Open',
        )
        (d.LOGS / 'startup.log').write_text(json.dumps(row) + '\n{', encoding='utf-8-sig')
        self.assertEqual({r['code'] for r in d.history()}, {'BAT', 'Pip'})

    @patch('diagnostics.network', return_value='ok')
    @patch('android_publisher.find_adb', side_effect=FileNotFoundError)
    @patch('requests.get', side_effect=requests.Timeout)
    def test_full_run(self, get, adb, network):
        with patch('core.DB_PATH', self.root / 'missing.db'):
            app = AppTest.from_file(str(d.ROOT / 'dashboard.py'), default_timeout=15)
            app.session_state['navigation'] = '🩺 Chẩn đoán hệ thống'
            app.run()
            next(b for b in app.button if 'toàn bộ hệ thống' in b.label).click().run()
            self.assertFalse(list(app.exception))
            self.assertEqual(get.call_count, 2)
            self.assertEqual(len(list(d.history())), len(d.checks()) + 2)
            self.assertFalse((self.root / 'missing.db').exists())

    def test_older_incidents_and_pagination(self):
        from diagnostics_page import incident_page

        d.event('YouTube', 'HTTP_403', provider='quotaExceeded')
        for _ in range(501):
            d.event('SQLite', level='INFO', message='OK')
        d.event('YouTube', 'HTTP_403', provider='forbidden')
        d.event('Radar', 'ValueError')
        args = ('Chỉ API', 'Tất cả', '', ())
        rows, more, counts, groups, _ = incident_page(*args, size=1)
        self.assertTrue(more)
        self.assertEqual((counts['total'], counts['found'], len(groups)), (3, 2, 2))
        next_rows, more, *_ = incident_page(*args, before=(rows[0]['time'], rows[0]['id']), size=1)
        self.assertFalse(more)
        self.assertEqual({rows[0]['provider'], next_rows[0]['provider']}, {'quotaExceeded', 'forbidden'})
        self.assertEqual(
            incident_page('YouTube', 'ERROR', 'quota', ())[0][0]['provider'], 'quotaExceeded'
        )

    @patch('requests.get')
    def test_error_center(self, get):
        app = AppTest.from_file(str(d.ROOT / 'dashboard.py'), default_timeout=12)
        app.session_state['navigation'] = '🚨 Trung tâm lỗi'
        app.run()
        self.assertFalse(list(app.exception))
        get.assert_not_called()
        get.return_value.status_code = 403
        get.return_value.json.return_value = {
            'error': {'errors': [{'reason': 'quotaExceeded'}], 'message': KEY}
        }
        app.button(key='probe_YouTube').click().run()
        app.selectbox[0].select('Chỉ API').run()
        self.assertFalse(list(app.exception))
        get.assert_called_once()
        detail = json.loads(app.code[-1].value)
        self.assertEqual(
            (detail['http'], detail['provider'], detail['method']), (403, 'quotaExceeded', 'GET')
        )
        self.assertNotIn(KEY, app.code[-1].value)

    def test_collector_context(self):
        import youtube_collector

        session = Mock()
        session.get.side_effect = requests.Timeout(KEY)
        with self.assertRaises(RuntimeError):
            youtube_collector.get(session, youtube_collector.API + '/search', {'key': KEY})
        row = next(d.history())
        self.assertEqual(
            (row['code'], row['endpoint'], row['timeout']), ('TIMEOUT', '/youtube/v3/search', 25)
        )
        self.assertNotIn(KEY, str(row))

    @patch('settings_page.subprocess.run')
    def test_scan_failure_uses_only_matching_safe_error(self, run):
        import settings_page
        run.return_value.returncode = 1
        run.return_value.stderr = KEY
        d.event('YouTube', 'HTTP_403', 'Hết quota.', endpoint='/youtube/v3/search', provider='quotaExceeded')
        d.event('youtube_collector', 'RuntimeError', level='CRITICAL')
        token = d.OP.set('a' * 32)
        try:
            d.event('YouTube', 'HTTP_401')
        finally:
            d.OP.reset(token)
        ok, message = settings_page._scan()
        self.assertFalse(ok)
        for label in ('HTTP_403', 'quotaExceeded', '/youtube/v3/search'):
            self.assertIn(label, message)
        self.assertNotIn(KEY, message)
        self.assertNotIn('HTTP_401', message)
        self.assertIn(d.OP.get(), run.call_args.args[0])
        self.assertIn('utf8', run.call_args.args[0])

    @patch('settings_page.subprocess.run')
    def test_scan_timeout_and_no_results(self, run):
        import settings_page
        import subprocess
        run.side_effect = subprocess.TimeoutExpired('collector', 600)
        self.assertIn('10 phút', settings_page._scan()[1])
        run.side_effect = None
        run.return_value.returncode = 0
        d.event('YouTube', 'SCAN_DONE', 'Ghi nhận 0 video phù hợp.', level='INFO')
        self.assertIn('0 video', settings_page._scan()[1])
