import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import requests
from dotenv import dotenv_values

from app_settings import (DEFAULTS, check_ollama_connection, check_youtube_connection,
                          configured_youtube_key, load_settings, save_settings)

TEST_KEY = 'test-youtube-key-0123456789'


def response(status=200, data=None):
    result = Mock(status_code=status, ok=200 <= status < 300)
    result.json.return_value = data
    return result


class SettingsPersistenceTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / '.env'
        environment = patch.dict(os.environ, {}, clear=True)
        environment.start()
        self.addCleanup(environment.stop)

    def test_save_preserves_key_comments_database_and_unknown_settings(self):
        self.path.write_text(f'# Local settings\nYOUTUBE_API_KEY={TEST_KEY}\n'
                             'DB_PATH=private.db\nCUSTOM_FLAG=keep\n', encoding='utf-8')
        save_settings({'OLLAMA_MODEL': 'qwen3:8b', 'ADB_PATH': 'C:\\Ứng dụng\\adb.exe'}, self.path)
        saved = dotenv_values(self.path)
        self.assertEqual(saved['YOUTUBE_API_KEY'], TEST_KEY)
        self.assertEqual(saved['DB_PATH'], 'private.db')
        self.assertEqual(saved['CUSTOM_FLAG'], 'keep')
        self.assertIn('# Local settings', self.path.read_text(encoding='utf-8'))
        self.assertEqual(load_settings(self.path)['ADB_PATH'], 'C:\\Ứng dụng\\adb.exe')
        self.assertEqual(os.environ['OLLAMA_MODEL'], 'qwen3:8b')

    def test_new_key_and_explicit_delete_survive_restart_environment(self):
        save_settings({'YOUTUBE_API_KEY': TEST_KEY}, self.path)
        self.assertTrue(configured_youtube_key(load_settings(self.path)['YOUTUBE_API_KEY']))
        save_settings({'YOUTUBE_API_KEY': ''}, self.path)
        os.environ['YOUTUBE_API_KEY'] = TEST_KEY
        self.assertEqual(load_settings(self.path)['YOUTUBE_API_KEY'], '')
        self.assertEqual(os.environ['YOUTUBE_API_KEY'], '')

    def test_defaults_and_process_configuration_without_file(self):
        os.environ['OLLAMA_MODEL'] = 'custom:latest'
        values = load_settings(self.path)
        self.assertEqual(values['OLLAMA_URL'], DEFAULTS['OLLAMA_URL'])
        self.assertEqual(values['OLLAMA_MODEL'], 'custom:latest')
        self.assertFalse(self.path.exists())

    def test_invalid_update_rejects_entire_save(self):
        self.path.write_text('DB_PATH=keep.db\n', encoding='utf-8')
        invalid = [
            {'DB_PATH': 'new.db'},
            {'YOUTUBE_API_KEY': 'PUT_YOUR_OWN_API_KEY_HERE'},
            {'YOUTUBE_API_KEY': TEST_KEY + '\nADB_PATH=bad'},
            {'OLLAMA_MODEL': 'bad model'},
            {'OLLAMA_URL': 'https://user:password@localhost:11434/api/generate'},
            {'OLLAMA_URL': 'http://localhost:11434/api/generate?key=secret'},
            {'OLLAMA_URL': 'http://localhost:11434/wrong'},
            {'OLLAMA_URL': 'file:///api/generate'},
            {'ADB_PATH': 'adb.exe\x00'},
        ]
        for updates in invalid:
            with self.subTest(updates=list(updates)):
                with self.assertRaises(ValueError):
                    save_settings({'OLLAMA_MODEL': 'changed:latest', **updates}, self.path)
                self.assertEqual(self.path.read_text(encoding='utf-8'), 'DB_PATH=keep.db\n')
                self.assertNotIn('OLLAMA_MODEL', os.environ)

    def test_failed_replace_keeps_original_file_and_runtime(self):
        self.path.write_text(f'YOUTUBE_API_KEY={TEST_KEY}\n', encoding='utf-8')
        os.environ['YOUTUBE_API_KEY'] = TEST_KEY
        with patch('app_settings.os.replace', side_effect=OSError('permission denied')):
            with self.assertRaises(OSError):
                save_settings({'YOUTUBE_API_KEY': 'new-test-youtube-key-0123456789'}, self.path)
        self.assertEqual(dotenv_values(self.path)['YOUTUBE_API_KEY'], TEST_KEY)
        self.assertEqual(os.environ['YOUTUBE_API_KEY'], TEST_KEY)
        self.assertEqual(list(self.path.parent.glob('.env.*.tmp')), [])

    def test_lan_url_and_quoted_windows_path_are_supported(self):
        save_settings({'OLLAMA_URL': 'http://192.168.1.20:11434/api/generate/',
                       'ADB_PATH': '"C:\\Tools\\adb.exe"'}, self.path)
        saved = load_settings(self.path)
        self.assertEqual(saved['OLLAMA_URL'], 'http://192.168.1.20:11434/api/generate')
        self.assertEqual(saved['ADB_PATH'], 'C:\\Tools\\adb.exe')


class ConnectionChecksTest(unittest.TestCase):
    @patch('app_settings.requests.get')
    def test_youtube_success_uses_metadata_endpoint(self, get):
        get.return_value = response(data={'items': []})
        ok, message = check_youtube_connection(TEST_KEY)
        self.assertTrue(ok)
        self.assertNotIn(TEST_KEY, message)
        args, kwargs = get.call_args
        self.assertTrue(args[0].endswith('/videoCategories'))
        self.assertEqual(kwargs['params']['key'], TEST_KEY)
        self.assertEqual(kwargs['timeout'], 10)
        self.assertFalse(kwargs['allow_redirects'])

    @patch('app_settings.requests.get')
    def test_missing_or_placeholder_key_never_calls_api(self, get):
        for key in ('', 'PUT_YOUR_OWN_API_KEY_HERE', 'a b', TEST_KEY + '\n'):
            self.assertFalse(check_youtube_connection(key)[0])
        get.assert_not_called()

    @patch('app_settings.requests.get')
    def test_youtube_failure_reasons_are_distinct_and_redacted(self, get):
        cases = [('quotaExceeded', 'quota'), ('rateLimitExceeded', 'tốc độ'),
                 ('accessNotConfigured', 'Chưa bật'), ('API_KEY_INVALID', 'không hợp lệ'),
                 ('API_KEY_HTTP_REFERRER_BLOCKED', 'giới hạn sử dụng')]
        for reason, expected in cases:
            with self.subTest(reason=reason):
                get.return_value = response(403, {'error': {'message': TEST_KEY,
                    'errors': [{'reason': reason}]}})
                ok, message = check_youtube_connection(TEST_KEY)
                self.assertFalse(ok)
                self.assertIn(expected, message)
                self.assertNotIn(TEST_KEY, message)

    @patch('app_settings.requests.get')
    def test_request_failures_never_expose_exception_url(self, get):
        for failure in (requests.Timeout('key=' + TEST_KEY),
                        requests.ConnectionError('key=' + TEST_KEY)):
            get.side_effect = failure
            ok, message = check_youtube_connection(TEST_KEY)
            self.assertFalse(ok)
            self.assertNotIn(TEST_KEY, message)

    @patch('app_settings.requests.get')
    def test_ollama_checks_model_without_generating(self, get):
        get.return_value = response(data={'models': [{'name': 'qwen3:4b'}]})
        self.assertTrue(check_ollama_connection(DEFAULTS['OLLAMA_URL'], 'qwen3:4b')[0])
        self.assertTrue(get.call_args.args[0].endswith('/api/tags'))
        missing = check_ollama_connection(DEFAULTS['OLLAMA_URL'], 'qwen3:8b')
        self.assertFalse(missing[0])
        self.assertIn('chưa có model', missing[1])
        get.side_effect = requests.ConnectionError('private details')
        unavailable = check_ollama_connection(DEFAULTS['OLLAMA_URL'], 'qwen3:4b')
        self.assertFalse(unavailable[0])
        self.assertIn('Không kết nối', unavailable[1])
        self.assertNotIn('private details', unavailable[1])

    @patch('app_settings.requests.get')
    def test_invalid_responses_are_not_reported_as_success(self, get):
        for data in ({}, [], {'models': None}):
            get.return_value = response(data=data)
            self.assertFalse(check_ollama_connection(DEFAULTS['OLLAMA_URL'], 'qwen3:4b')[0])
            self.assertFalse(check_youtube_connection(TEST_KEY)[0])
        get.return_value = response(data={'models': [{'name': 'my-model:latest'}]})
        self.assertTrue(check_ollama_connection(DEFAULTS['OLLAMA_URL'], 'my-model')[0])
        get.return_value = response(data={'models': [{'name': []}, None]})
        self.assertFalse(check_ollama_connection(DEFAULTS['OLLAMA_URL'], 'qwen3:4b')[0])
        get.return_value = response(302, {'items': [], 'models': [{'name': 'qwen3:4b'}]})
        self.assertFalse(check_youtube_connection(TEST_KEY)[0])
        self.assertFalse(check_ollama_connection(DEFAULTS['OLLAMA_URL'], 'qwen3:4b')[0])


if __name__ == '__main__':
    unittest.main()
