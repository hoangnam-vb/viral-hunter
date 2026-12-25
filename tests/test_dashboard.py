"""Exercise actual Streamlit forms/navigation with isolated settings and SQLite."""
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from dotenv import dotenv_values
from streamlit.testing.v1 import AppTest

import core
from ai_ideas import suggest_original_idea
from app_settings import DEFAULTS

ROOT = Path(__file__).resolve().parents[1]
TEST_KEY = 'test-youtube-key-0123456789'


class DashboardTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.env = Path(directory.name) / '.env'
        self.db = Path(directory.name) / 'test.db'
        for context in (patch.dict(os.environ, DEFAULTS),
                        patch('app_settings.ENV_PATH', self.env),
                        patch('core.DB_PATH', self.db)):
            context.start()
            self.addCleanup(context.stop)

    def app(self, page='📈 Radar xu hướng'):
        app = AppTest.from_file(str(ROOT / 'dashboard.py'), default_timeout=10)
        app.session_state['navigation'] = page
        app.run()
        self.assertEqual(list(app.exception), [])
        return app

    def click(self, app, label):
        next(button for button in app.button if button.label == label).click().run()
        self.assertEqual(list(app.exception), [])

    def test_radar_reset_and_source_shortcuts(self):
        app = self.app()
        app.text_input(key='radar_keyword').set_value('test')
        app.selectbox(key='radar_age').set_value(168).run()
        self.click(app, 'Đặt lại')
        self.assertEqual(app.text_input(key='radar_keyword').value, '')
        self.assertEqual(app.selectbox(key='radar_age').value, 72)
        self.click(app, 'Cài đặt quét YouTube')
        self.assertEqual(app.session_state['navigation'], '⚙️ Cài đặt')
        app.sidebar.radio[0].set_value('📈 Radar xu hướng').run()
        self.click(app, 'Nhập Facebook Reels')
        self.assertEqual(app.session_state['navigation'], '📥 Nhập Facebook Reels')

    def test_empty_pages_keep_tabs_without_background_connections(self):
        with patch('app_settings.requests.get') as network, \
             patch('android_publisher.connected_device',
                   return_value=SimpleNamespace(model='Test device')) as device:
            app = self.app()
            for page in ['📥 Nhập Facebook Reels', '🎬 Content Queue',
                         '🎯 Phân tích TikTok', '📱 Đăng qua Android', '⚙️ Cài đặt']:
                app.sidebar.radio[0].set_value(page).run()
                self.assertEqual(list(app.exception), [], page)
                self.assertGreaterEqual(len(app.tabs), 2, page)
            network.assert_not_called()
            device.assert_not_called()
            app.sidebar.radio[0].set_value('📱 Đăng qua Android').run()
            self.click(app, 'Kiểm tra kết nối Android')
            device.assert_called_once()

    def test_youtube_save_replace_blank_keep_and_delete(self):
        self.env.write_text(f'YOUTUBE_API_KEY={TEST_KEY}\nDB_PATH=keep.db\n', encoding='utf-8')
        app = self.app('⚙️ Cài đặt')
        self.assertEqual(app.text_input(key='settings_youtube_key').value, '')
        new_key = 'replacement-test-key-0123456789'
        app.text_input(key='settings_youtube_key').set_value(new_key)
        self.click(app, 'Lưu key YouTube')
        self.assertEqual(dotenv_values(self.env)['YOUTUBE_API_KEY'], new_key)
        self.assertEqual(app.text_input(key='settings_youtube_key').value, '')
        self.click(app, 'Lưu key YouTube')
        self.assertEqual(dotenv_values(self.env)['YOUTUBE_API_KEY'], new_key)
        with patch('settings_page.check_youtube_connection', return_value=(True, 'Connected')) as check:
            self.click(app, 'Kiểm tra YouTube')
            check.assert_called_once_with(new_key)
        self.click(app, 'Xóa key đã lưu')
        self.assertEqual(dotenv_values(self.env)['YOUTUBE_API_KEY'], '')
        self.assertEqual(dotenv_values(self.env)['DB_PATH'], 'keep.db')
        self.assertEqual(os.environ['YOUTUBE_API_KEY'], '')
        self.assertNotIn('youtube_check', app.session_state)
        self.assertEqual(app.text_input(key='settings_youtube_key').value, '')
        for element in [*app.info, *app.success, *app.caption, *app.error]:
            self.assertNotIn(new_key, element.value)

    def test_ollama_save_is_used_by_ai_without_restart(self):
        app = self.app('⚙️ Cài đặt')
        endpoint = 'http://127.0.0.1:11434/api/generate'
        app.text_input(key='settings_ollama_url').set_value(endpoint)
        app.text_input(key='settings_ollama_model').set_value('qwen3:8b')
        self.click(app, 'Lưu Ollama')
        self.assertEqual(dotenv_values(self.env)['OLLAMA_MODEL'], 'qwen3:8b')
        with patch('settings_page.check_ollama_connection', return_value=(True, 'Connected')) as check:
            self.click(app, 'Kiểm tra Ollama đã lưu')
            check.assert_called_once_with(endpoint, 'qwen3:8b')
        with patch('ai_ideas.requests.post') as post:
            post.return_value = Mock()
            post.return_value.json.return_value = {'response': 'Test idea'}
            self.assertEqual(suggest_original_idea({'title': 'Test', 'topic': 'test',
                                                    'channel_title': 'Test channel'}), 'Test idea')
            self.assertEqual(post.call_args.args[0], endpoint)
            self.assertEqual(post.call_args.kwargs['json']['model'], 'qwen3:8b')

    def test_history_separates_channels_platforms_and_pending_posts(self):
        db = core.connect(self.db)
        self.addCleanup(db.close)
        core.initialize(db)
        for n, channel in enumerate(['A', 'B', 'A', 'C']):
            item = core.create_queue_item(db, str(n))
            core.update_queue_item(db, item, title=f'Clip {n}', topic='', caption='', status='ready')
            for network in ('tiktok', 'facebook'):
                core.schedule_video(db, item, network, channel, str(n).encode())
                if n != 3 and (network == 'tiktok' or n == 0):
                    core.confirm_post(db, item, network, f'https://www.{network}.com/video/{n}')
        app = self.app('🕘 Lịch sử đăng')
        self.assertEqual(app.dataframe[0].value['Video'].tolist(), ['Clip 2', 'Clip 0'])
        app.selectbox(key='history_tiktok').select('B').run()
        self.assertEqual(app.dataframe[0].value['Video'].tolist(), ['Clip 1'])
        app.selectbox(key='history_tiktok').select('C').run()
        self.assertFalse(app.dataframe)
        next(r for r in app.radio if r.label == 'Nền tảng đăng').set_value('facebook').run()
        self.assertEqual(app.dataframe[0].value['Bài đăng'].tolist(), ['https://www.facebook.com/video/0'])

    def test_agent_disabled_by_default(self):
        app = self.app('🤖 Agent đăng video')
        self.assertTrue(any('Thêm kênh' in msg.value for msg in app.info))

    def test_channel_forms_and_android_targets(self):
        db = core.connect(self.db)
        self.addCleanup(db.close)
        core.initialize(db)
        item = core.create_queue_item(db, 'Test')
        core.update_queue_item(db, item, title='Test', topic='', caption='', status='ready')
        app = self.app('🎬 Content Queue')
        self.assertIn('Kênh Facebook', [w.label for w in app.selectbox])
        core.schedule_video(db, item, 'facebook', 'FB1', b'video')
        core.schedule_video(db, item, 'tiktok', 'TT1', b'video')
        app = self.app('📱 Đăng qua Android')
        targets = next(w for w in app.selectbox if w.label == 'Video và kênh nhận')
        self.assertEqual(len(targets.options), 2)

    def test_shared_scans_and_saved_tiktok_metrics_without_csv(self):
        db = core.connect(self.db)
        self.addCleanup(db.close)
        core.initialize(db)
        vid = core.upsert_video(db, platform='youtube', external_id='shared',
                                url='https://www.youtube.com/watch?v=shared',
                                title='Shared video', published_at=core.utc_now())
        core.add_snapshot(db, vid, 100, observed_at='2025-01-01T00:00:00+00:00')
        db.commit()
        for page in ['🎬 Content Queue', '📥 Nhập Facebook Reels', '📱 Đăng qua Android',
                     '🎯 Phân tích TikTok']:
            app = self.app(page)
            self.assertEqual(app.dataframe[0].value['Lượt xem'].tolist(), [100])
        self.click(app, 'Thêm vào Content Queue')
        item = core.list_queue_items(db)[0]
        self.assertEqual(item['source_video_id'], vid)
        core.add_snapshot(db, vid, 200)
        db.commit()
        core.update_queue_item(db, item['id'], title='Original', topic='pets', caption='',
                               status='posted', tiktok_url='https://www.tiktok.com/@test/video/123')
        app = self.app('🎯 Phân tích TikTok')
        self.assertEqual(app.dataframe[0].value['Lượt xem'].tolist(), [200])
        self.assertEqual(len(app.metric), 0)
        app.number_input[0].set_value(1000)
        app.number_input[1].set_value(25)
        self.click(app, 'Lưu số liệu TikTok')
        app = self.app('🎯 Phân tích TikTok')
        self.assertEqual(float(app.metric[0].value), 25)
        self.assertEqual(len(core.list_queue_items(db)), 1)

    def test_radar_to_queue_edit_works_after_tab_reorganization(self):
        db = core.connect(self.db)
        self.addCleanup(db.close)
        core.initialize(db)
        video_id = core.upsert_video(db, platform='youtube', external_id='test-id',
                                    url='https://www.youtube.com/watch?v=test-id',
                                    title='Test candidate', published_at=core.utc_now(),
                                    channel_title='Test channel')
        core.add_snapshot(db, video_id, 100)
        db.commit()
        app = self.app()
        next(field for field in app.text_input if field.label == 'Tên ý tưởng gốc của bạn').set_value('My own idea')
        self.click(app, '＋ Lưu ý tưởng vào hàng đợi')
        self.assertEqual(core.list_queue_items(db)[0]['title'], 'My own idea')
        app.sidebar.radio[0].set_value('🎬 Content Queue').run()
        next(field for field in app.text_input if field.label == 'Tiêu đề ý tưởng / video').set_value('Edited idea')
        next(field for field in app.selectbox if field.label == 'Trạng thái').select('production')
        self.click(app, 'Lưu tiến độ')
        item = core.list_queue_items(db)[0]
        self.assertEqual((item['title'], item['status']), ('Edited idea', 'production'))


if __name__ == '__main__':
    unittest.main()
