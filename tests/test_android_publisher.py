import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from android_publisher import (
    parse_devices, validate_publish_rights, stage_video,
    AndroidDevice, AndroidDeviceError,
)


class TestAndroidPublisher(unittest.TestCase):
    def test_parse_status(self):
        txt = 'List of devices attached\nA8BM4\tdevice product:foo model:Redmi_Note_13\nB7\tunauthorized\n'
        self.assertEqual(parse_devices(txt), (['A8BM4'], [('B7','unauthorized')]))

    def test_rights_gate(self):
        with self.assertRaises(ValueError):
            validate_publish_rights('unknown','')
        with self.assertRaises(ValueError):
            validate_publish_rights('licensed','')
        validate_publish_rights('owned','')
        validate_publish_rights('licensed','signed contract')

    def test_stage_mock_adb_no_real_phone(self):
        with tempfile.TemporaryDirectory() as d:
            video=Path(d)/'sample.mp4'
            video.write_bytes(b'fake testing video')
            calls=[]
            def adb_mock(adb,args,**kwargs):
                calls.append(args)
                return 'OK'
            with patch('android_publisher.find_adb',return_value='adb'), \
                 patch('android_publisher.connected_device',return_value=AndroidDevice('TEST','Redmi Note 13')), \
                 patch('android_publisher.run_adb',side_effect=adb_mock), \
                 patch('android_publisher.PROJECT_DIR',Path(d)):
                result=stage_video(video,caption='Vietnamese test: chào bạn',rights_status='owned')
            self.assertEqual(result['state'],'transferred_to_phone_NOT_published')
            self.assertTrue(result['remote_video'].startswith('/sdcard/Movies/ViralHunter/'))
            self.assertEqual(sum(x[0]=='push' for x in calls),2)
            self.assertTrue((Path(d)/'local_data'/'android_handoffs.jsonl').exists())


if __name__=='__main__': unittest.main()
