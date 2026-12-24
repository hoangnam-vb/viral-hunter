import sqlite3
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, patch

import requests
from core import initialize, upsert_video, add_snapshot, update_review
from scoring import compute_cards
from youtube_collector import duration_seconds, get, main
from import_reels import import_rows


class TestMvp(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.row_factory = sqlite3.Row
        initialize(self.db)

    def tearDown(self):
        self.db.close()

    def test_duration(self):
        self.assertEqual(duration_seconds('PT2M30S'), 150)
        self.assertEqual(duration_seconds('PT1H2M3S'),3723)
        self.assertIsNone(duration_seconds('invalid'))

    def test_youtube_request_errors_do_not_expose_key(self):
        key = 'test-youtube-key-0123456789'
        session = Mock()
        session.get.side_effect = requests.ConnectionError('URL?key=' + key)
        with self.assertRaises(RuntimeError) as error:
            get(session, 'https://www.googleapis.com/youtube/v3/videos', {'key': key})
        self.assertNotIn(key, str(error.exception))
        self.assertTrue(error.exception.__suppress_context__)
        session.get.side_effect = None
        session.get.return_value.status_code = 403
        session.get.return_value.json.return_value = {
            'error': {'message': key, 'errors': [{'reason': 'quotaExceeded'}]}}
        with self.assertRaises(RuntimeError) as error:
            get(session, 'https://www.googleapis.com/youtube/v3/videos', {'key': key})
        self.assertIn('quota', str(error.exception))
        self.assertNotIn(key, str(error.exception))

    def test_scan_after_key_deletion_stops_before_connecting(self):
        with patch('sys.argv', ['youtube_collector.py']), \
             patch('youtube_collector.load_settings', return_value={'YOUTUBE_API_KEY': ''}), \
             patch('youtube_collector.connect') as connect:
            with self.assertRaisesRegex(SystemExit, 'Cài đặt'):
                main()
            connect.assert_not_called()

    def test_facebook_manual_import(self):
        now=datetime.now(timezone.utc)
        rows=[{'id':'fb-test','url':'https://www.facebook.com/reel/42',
               'title':'Permitted metadata','creator':'Sample',
               'published_at':(now-timedelta(hours=12)).isoformat(),
               'views':'12000','likes':'150','comments':'11','shares':'22',
               'observed_at':(now-timedelta(hours=2)).isoformat()}]
        count,err=import_rows(self.db,rows)
        self.assertEqual((count,err),(1,[]))
        self.assertEqual(compute_cards(self.db,now=now)[0]['platform'],'facebook')

    def test_snapshots_acceleration_and_rights(self):
        now=datetime.now(timezone.utc)
        pub=(now-timedelta(hours=10)).isoformat()
        vid=upsert_video(self.db,platform='youtube',external_id='test',url='https://www.youtube.com/watch?v=test',
            title='Test',published_at=pub,channel_id='testchannel',duration_seconds=45)
        for age,views in [(8,1000),(5,5000),(2,14000)]:
            add_snapshot(self.db,vid,views,100,10,observed_at=(now-timedelta(hours=age)).isoformat())
        self.db.commit()
        cards=compute_cards(self.db,now=now)
        self.assertEqual(len(cards),1)
        self.assertEqual(cards[0]['method'],'observed_delta')
        self.assertTrue(0 <= cards[0]['score'] <=100)
        self.assertGreater(cards[0]['accel'],.5)
        self.assertFalse(cards[0]['reuse_allowed'])
        with self.assertRaises(ValueError):
            update_review(self.db,vid,'licensed','','not_checked','',3,'','general')
        update_review(self.db,vid,'licensed','written permission reference','not_checked','',3,'','general')
        self.assertTrue(compute_cards(self.db,now=now)[0]['reuse_allowed'])


class ScanRegression(unittest.TestCase):
    def test_windows_output_and_vietnamese_search(self):
        import io
        import youtube_collector as collector
        session = Mock()
        session.get.return_value.status_code = 200
        session.get.return_value.json.return_value = {'items': [{'id': {'videoId': 'abc'}}]}
        with io.TextIOWrapper(io.BytesIO(), encoding='cp1252') as output, patch('sys.stdout', output):
            results = collector.discover(session, 'dummy', 72, 1)
        self.assertEqual(results, {'abc': collector.QUERIES[0]})
        params = session.get.call_args.kwargs['params']
        self.assertEqual(params['q'], 'hài hước tình huống')
        self.assertEqual(params['part'], 'snippet')
        self.assertEqual(params['fields'], 'items(id(videoId))')


if __name__=='__main__': unittest.main()
