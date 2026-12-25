import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import core
import posting_agent as agent


class AgentTests(unittest.TestCase):
    def setUp(self):
        self.db = core.connect(':memory:')
        self.addCleanup(self.db.close)
        core.initialize(self.db)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.data = b'1234ftypvideo'
        (self.folder / 'cats.mp4').write_bytes(self.data)
        self.now = datetime(2026, 1, 1, 12, 0, tzinfo=core.VN_TIME)
        self.due = self.now + timedelta(minutes=1)
        for key, value in [('HOME', self.folder), ('OUTBOX', self.folder), ('choose', lambda topic, names: (names[0], 'test')),
                           ('token', lambda *args: 'test')]:
            ctx = patch.object(agent, key, value)
            ctx.start()
            self.addCleanup(ctx.stop)
        self.db.executemany("INSERT INTO agent_channels VALUES(?,?,'cats','12:01',1)",
                            [('facebook', '123'), ('facebook', '456'), ('tiktok', 'cats')])
        self.db.commit()
        with patch('posting_agent.time.time', return_value=9999999999):
            agent.plan(self.db, self.now)
            agent.plan(self.db, self.now)

    def states(self):
        return dict(self.db.execute('SELECT platform,state FROM agent_jobs'))

    @patch('posting_agent.publish', return_value='123')
    def test_dual_platform_and_history(self, publish):
        self.assertEqual(self.states(), {'facebook': 'planned', 'tiktok': 'planned'})
        self.assertEqual(len(core.list_queue_items(self.db)), 1)
        self.assertEqual(self.db.execute('SELECT count(*) FROM agent_jobs').fetchone()[0], 2)
        with self.assertRaises(ValueError):
            core.transfer_to_channel(self.db, 1, 'facebook', self.data, lambda: {})
        agent.tick(self.db, self.due)
        with patch('posting_agent.status', return_value='https://www.facebook.com/reel/123'):
            agent.tick(self.db, self.due)
        publish.assert_called_once()
        self.assertEqual(self.states(), {'facebook': 'done', 'tiktok': 'planned'})
        self.assertTrue(self.db.execute("SELECT url FROM publications WHERE platform='facebook'").fetchone()[0])

    @patch('posting_agent.publish', side_effect=TimeoutError())
    def test_no_duplicate_after_timeout(self, publish):
        agent.tick(self.db, self.due)
        agent.tick(self.db, self.due)
        publish.assert_called_once()
        self.assertEqual(self.states()['facebook'], 'check')

    @patch('posting_agent.publish')
    def test_paused_changed_and_late(self, publish):
        self.db.execute('UPDATE agent_channels SET enabled=0')
        agent.tick(self.db, self.due)
        self.db.execute('UPDATE agent_channels SET enabled=1')
        agent.tick(self.db, self.due + timedelta(hours=1))
        (self.folder / 'cats.mp4').write_bytes(b'other file')
        agent.tick(self.db, self.due + timedelta(days=1))
        self.assertEqual(self.states()['facebook'], 'check')
        publish.assert_not_called()


    @patch('posting_agent.Phone')
    def test_phone_without_tiktok_token(self, phone):
        from tiktok_phone import marker
        self.db.execute("UPDATE agent_channels SET enabled=0 WHERE platform='facebook'")
        self.db.execute("INSERT INTO phone_opt_in VALUES('cats')")
        job = self.db.execute("SELECT * FROM agent_jobs WHERE platform='tiktok'").fetchone()
        profile = [{'text': '@cats'}, {'text': 'Hồ sơ'}, {'text': 'Sửa hồ sơ'}]
        device = phone.return_value
        device.profile.return_value = profile
        device.send.return_value = '/sdcard/Movies/ViralHunter/a.mp4'
        with patch('posting_agent.token', side_effect=AssertionError('TikTok token requested')):
            agent.tick(self.db, self.due)
            self.assertEqual(self.states()['tiktok'], 'profile')
            profile.append({'content-desc': 'Video ' + marker(job['digest']) + ' 12 lượt xem'})
            agent.tick(self.db, self.due)
            self.assertEqual(self.states()['tiktok'], 'done')
            device.send.assert_called_once()
            self.assertEqual(core.list_queue_items(self.db)[0]['status'], 'posted')


class ConnectorTests(unittest.TestCase):
    @patch('posting_agent.load_settings', return_value={'OLLAMA_URL': 'http://localhost', 'OLLAMA_MODEL': 'test'})
    @patch('posting_agent.requests.post')
    def test_ai_selection_and_fallback(self, request, config):
        request.return_value.json.return_value = {'response': '{"index":1}'}
        self.assertEqual(agent.choose('cats', ['a', 'b']), ('b', 'Ollama'))
        request.return_value.json.return_value = {'response': '{"index":99}'}
        self.assertEqual(agent.choose('cats', ['a', 'b'])[0], 'a')

    @patch('posting_agent.requests.post')
    @patch('posting_agent.api')
    def test_reels(self, api, upload):
        api.side_effect = [{'video_id': '1', 'upload_url': 'https://rupload.facebook.com/1'},
                           {'success': True}, {'status': {'publishing_phase': {'status': 'complete'}},
                                               'permalink_url': 'https://www.facebook.com/reel/1'}]
        upload.return_value.json.return_value = {'success': True}
        job = dict(platform='facebook', channel='123', caption='Hello')
        job['remote'] = agent.publish(job, 'secret', b'video')
        self.assertEqual(agent.status(job, 'secret'), 'https://www.facebook.com/reel/1')
