import unittest
from unittest.mock import Mock, patch

from tiktok_phone import Phone, evidence, marker, AndroidDeviceError


class ProfileTests(unittest.TestCase):
    def test_wrong_profile_pins_and_drafts(self):
        digest = 'a' * 64
        nodes = [{'text': '@cats'}, {'text': 'Edit profile'}, {'content-desc': 'Pinned video other'}]
        self.assertIsNone(evidence(nodes, 'cats', digest))
        nodes.append({'content-desc': 'Draft video ' + marker(digest)})
        self.assertIsNone(evidence(nodes, 'cats', digest))
        link = 'https://www.tiktok.com/@cats/video/123'
        nodes.append({'content-desc': 'Video ' + marker(digest) + ' ' + link})
        self.assertIsNone(evidence(nodes, 'dogs', digest))
        self.assertEqual(evidence(nodes, 'cats', digest), link)

    @patch('tiktok_phone.time.sleep')
    def test_navigate_to_profile(self, sleep):
        phone = Phone.__new__(Phone)
        phone.run = Mock(side_effect=[
            '<hierarchy><node package="com.ss.android.ugc.trill" text="Hồ sơ" enabled="true" '
            'bounds="[10,100][30,120]"/></hierarchy>UI dumped',
            '', '<hierarchy><node package="com.ss.android.ugc.trill" text="@cats"/></hierarchy>'])
        self.assertEqual(phone.profile()[0].get('text'), '@cats')
        phone.run.assert_any_call('shell', 'input', 'tap', '20', '110')

    def test_other_app_ignored(self):
        phone = Phone.__new__(Phone)
        phone.run = Mock(return_value='<hierarchy><node package="other" text="Profile"/></hierarchy>')
        with self.assertRaises(AndroidDeviceError):
            phone.profile()
        phone.run.assert_called_once()

    def test_detail_from_views_tile(self):
        phone = Phone.__new__(Phone)
        digest = 'a' * 64
        nodes = [{'text': '@cats'}, {'text': 'Sửa hồ sơ'},
                 {'content-desc': '50 lượt xem', 'clickable': 'true'}]
        phone.tap = Mock()
        phone.run = Mock()
        phone.screen = Mock(side_effect=[[{'text': '@cats'}, {'text': 'Chia sẻ'},
                                         {'text': 'Mèo ' + marker(digest)}], nodes])
        with patch('tiktok_phone.time.sleep'):
            proof = phone.inspect_tiles(nodes, 'cats', digest)
        self.assertEqual(evidence(proof, 'cats', digest), '')
        phone.run.assert_called_once_with('shell', 'input', 'keyevent', 'KEYCODE_BACK')
