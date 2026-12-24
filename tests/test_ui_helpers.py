"""Regression tests for the upgraded Vietnamese dashboard data flow."""
import unittest

import pandas as pd

from ui_helpers import (candidate_rows, filter_candidates, normalized_search,
                        performance_report, summary_counts, validated_link)


class TestUiHelpers(unittest.TestCase):
    def setUp(self):
        self.cards = [
            {'id': 1, 'title': 'Thú Cưng Dễ Thương', 'channel_title': 'Kênh Một',
             'topic': 'animals', 'external_id': 'a', 'platform': 'youtube', 'score': 82,
             'rights_status': 'unknown', 'tiktok_status': 'not_checked',
             'confidence': .8, 'method': 'observed_delta', 'views': 30000, 'vph': 2000,
             'snapshots': 3, 'url': 'https://youtube.com/watch?v=abc'},
            {'id': 2, 'title': 'Chuyện hài', 'channel_title': 'Trang Hai',
             'topic': 'humor', 'external_id': 'b', 'platform': 'facebook', 'score': 55,
             'rights_status': 'owned', 'tiktok_status': 'no_match_found',
             'confidence': .45, 'method': 'estimated_since_publication',
             'views': 6000, 'vph': 100, 'snapshots': 1,
             'url': 'https://facebook.com/reel/123'},
        ]

    def test_accent_insensitive_filter_and_platform(self):
        self.assertEqual(normalized_search('Thú Cưng'), 'thu cung')
        self.assertEqual([c['id'] for c in filter_candidates(self.cards, keyword='thu cung')], [1])
        self.assertEqual([c['id'] for c in filter_candidates(self.cards, platform='facebook')], [2])
        self.assertEqual([c['id'] for c in filter_candidates(self.cards, min_score=65)], [1])
        self.assertEqual([c['id'] for c in filter_candidates(self.cards, rights='owned')], [2])
        self.assertEqual([c['id'] for c in filter_candidates(self.cards, confidence='measured')], [1])

    def test_readable_rows_and_counts(self):
        rows = candidate_rows(self.cards)
        self.assertEqual(rows[0]['Quyền sử dụng'], 'Chưa xác minh')
        self.assertEqual(rows[0]['Tin cậy (%)'], 80)
        self.assertEqual(summary_counts(self.cards),
                         {'total': 2, 'promising': 1, 'measured': 1, 'rights_pending': 1})

    def test_safe_urls_only(self):
        self.assertIsNone(validated_link('javascript:alert(1)'))
        self.assertIsNone(validated_link('https://youtube.com.evil.test/', ('youtube.com',)))
        self.assertIsNone(validated_link('https://user:pass@youtube.com/', ('youtube.com',)))
        self.assertEqual(validated_link('https://www.youtube.com/watch?v=123', ('youtube.com',)),
                         'https://www.youtube.com/watch?v=123')

    def test_performance_metrics_and_zero_views(self):
        raw = pd.DataFrame([
            {'video_url': 'a', 'topic': 'cats', 'views': 1000, 'new_follows': 5, 'profile_visits': 50},
            {'video_url': 'b', 'topic': 'cats', 'views': 1000, 'new_follows': 15, 'profile_visits': 100},
            {'video_url': 'c', 'topic': 'dogs', 'views': 0, 'new_follows': 0, 'profile_visits': 0},
        ])
        details, group, overall = performance_report(raw)
        self.assertEqual(overall, 10)
        self.assertEqual(details.iloc[2]['follows_per_1000_views'], 0)
        self.assertEqual(group[group.topic == 'cats'].iloc[0]['follows_per_1000_views'], 10)

    def test_performance_rejects_bad_input(self):
        with self.assertRaisesRegex(ValueError, 'thiếu cột'):
            performance_report(pd.DataFrame([{'views': 12}]))
        with self.assertRaisesRegex(ValueError, 'không âm'):
            performance_report(pd.DataFrame([{'video_url': 'a', 'topic': 'a',
               'views': -2, 'new_follows': 1, 'profile_visits': 2}]))
        with self.assertRaisesRegex(ValueError, 'không có dữ liệu'):
            performance_report(pd.DataFrame(columns=['video_url','topic','views',
                                                    'new_follows','profile_visits']))


if __name__ == '__main__':
    unittest.main()
