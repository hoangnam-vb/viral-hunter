import sqlite3
import unittest
from datetime import datetime, timedelta, timezone
from core import initialize, upsert_video, add_snapshot, update_review
from scoring import compute_cards
from youtube_collector import duration_seconds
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

if __name__=='__main__': unittest.main()
