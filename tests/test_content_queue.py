import sqlite3
import unittest
from datetime import datetime, timezone

from core import (initialize, upsert_video, create_queue_item, list_queue_items,
                  update_queue_item, record_android_transfer, schedule_video,
                  confirm_post, transfer_to_channel)


class ContentQueueTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.row_factory = sqlite3.Row
        self.db.execute('PRAGMA foreign_keys=ON')
        initialize(self.db)
        self.source = upsert_video(
            self.db, platform='youtube', external_id='source-1',
            url='https://www.youtube.com/watch?v=abc',
            title='Video tham khao', published_at=datetime.now(timezone.utc).isoformat())
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def test_existing_database_migration_is_idempotent(self):
        initialize(self.db)
        self.assertEqual(len(list_queue_items(self.db)), 0)
        self.assertTrue(create_queue_item(self.db, 'Tu quay video') > 0)
        initialize(self.db)
        self.assertEqual(len(list_queue_items(self.db)), 1)

    def ready(self):
        item = create_queue_item(self.db, 'A')
        update_queue_item(self.db, item, title='A', topic='', caption='', status='ready')
        return item

    def test_channel_guard(self):
        item, other = self.ready(), self.ready()
        for platform, url in [('tiktok', 'https://www.tiktok.com/@a/video/123'),
                              ('facebook', 'https://www.facebook.com/reel/123')]:
            schedule_video(self.db, item, platform, 'A', b'video')
            with self.assertRaises(ValueError):
                schedule_video(self.db, item, platform, 'B', b'edited')
            with self.assertRaises(ValueError):
                schedule_video(self.db, other, platform, 'B', b'video')
            with self.assertRaises(ValueError):
                confirm_post(self.db, item, platform, 'https://example.com/123')
            confirm_post(self.db, item, platform, url)
            with self.assertRaises(ValueError):
                confirm_post(self.db, item, platform, url)
            schedule_video(self.db, other, platform, 'B', b'other')
        initialize(self.db)
        with self.assertRaises(ValueError):
            update_queue_item(self.db, item, title='A', topic='', caption='', status='ready')
        self.assertEqual(self.db.execute("SELECT count(*) FROM publications WHERE url<>''").fetchone()[0], 2)

    def test_channel_transfer_retry(self):
        item = self.ready()
        schedule_video(self.db, item, 'facebook', 'A', b'video')
        def fail():
            raise OSError('USB')
        with self.assertRaises(OSError):
            transfer_to_channel(self.db, item, 'facebook', b'video', fail)
        with self.assertRaises(ValueError):
            transfer_to_channel(self.db, item, 'facebook', b'other', fail)
        transfer_to_channel(self.db, item, 'facebook', b'video', lambda: {})
        with self.assertRaises(ValueError):
            transfer_to_channel(self.db, item, 'facebook', b'video', fail)

    def test_add_source_and_prevent_duplicate_or_empty_idea(self):
        item = create_queue_item(self.db, 'Kiem tra meo vat', 'meo_vat', self.source)
        found = next(q for q in list_queue_items(self.db) if q['id'] == item)
        self.assertEqual(found['source_video_id'], self.source)
        self.assertEqual(found['source_platform'], 'youtube')
        self.assertEqual(found['status'], 'idea')
        with self.assertRaises(ValueError):
            create_queue_item(self.db, 'Trung', source_video_id=self.source)
        with self.assertRaises(ValueError):
            create_queue_item(self.db, '  ')
        with self.assertRaises(ValueError):
            create_queue_item(self.db, 'Invalid source', source_video_id=987654)

    def test_edit_and_post_require_valid_tiktok_link(self):
        item = create_queue_item(self.db, 'Du an doc lap')
        with self.assertRaises(ValueError):
            update_queue_item(self.db, item, title='A', topic='', caption='', status='transferred')
        for url in ('', 'http://www.tiktok.com/@a/video/123',
                    'https://www.tiktok.com.evil.org/@a/video/123',
                    'https://www.tiktok.com/'):
            with self.subTest(url=url), self.assertRaises(ValueError):
                update_queue_item(self.db, item, title='A', topic='', caption='',
                                  status='posted', tiktok_url=url)
        update_queue_item(self.db, item, title=' Tieu de moi ', topic='thu_cung',
                          caption='Noi dung goc', status='production')
        self.assertEqual(list_queue_items(self.db)[0]['title'], 'Tieu de moi')
        update_queue_item(self.db, item, title='Tieu de moi', topic='thu_cung',
                          caption='Noi dung goc', status='posted',
                          tiktok_url='https://www.tiktok.com/@creator/video/123456789')
        self.assertEqual(list_queue_items(self.db)[0]['status'], 'posted')

    def test_transfer_requires_ready_and_is_not_posted(self):
        item = create_queue_item(self.db, 'Da san sang')
        remote = '/sdcard/Movies/ViralHunter/VH_sample.mp4'
        with self.assertRaises(ValueError):
            record_android_transfer(self.db, item, remote)
        update_queue_item(self.db, item, title='Da san sang', topic='',
                          caption='#original', status='ready')
        with self.assertRaises(ValueError):
            record_android_transfer(self.db, item, '/sdcard/Download/untrusted.mp4')
        record_android_transfer(self.db, item, remote)
        found = list_queue_items(self.db)[0]
        self.assertEqual(found['status'], 'transferred')
        self.assertEqual(found['remote_video'], remote)
        self.assertEqual(found['tiktok_url'], '')
        update_queue_item(self.db, item, title='Da san sang', topic='',
                          caption='#original', status='posted',
                          tiktok_url='https://vt.tiktok.com/abc123/')
        with self.assertRaises(ValueError):
            record_android_transfer(self.db, item, remote)

    def test_cleanup_of_source_does_not_delete_original_idea(self):
        item = create_queue_item(self.db, 'Noi dung tu san xuat', source_video_id=self.source)
        self.db.execute('DELETE FROM videos WHERE id=?', (self.source,))
        self.db.commit()
        found = list_queue_items(self.db)[0]
        self.assertEqual(found['id'], item)
        self.assertIsNone(found['source_video_id'])
        self.assertEqual(found['title'], 'Noi dung tu san xuat')


if __name__ == '__main__':
    unittest.main()
