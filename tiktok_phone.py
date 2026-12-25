"""TikTok Android UI adapter. Never persist screen dumps or guess tap positions."""
import re
import time
import xml.etree.ElementTree as ET

from android_publisher import AndroidDeviceError, connected_device, find_adb, run_adb, stage_video
from core import utc_now

PACKAGES = {'com.zhiliaoapp.musically', 'com.ss.android.ugc.trill'}


def marker(digest):
    return 'vh' + digest[:14]


def labels(node):
    return (node.get('text', '').strip(), node.get('content-desc', '').strip())


def matches(nodes, *names):
    return [n for n in nodes if any(s.casefold() in names for s in labels(n))]


def own_profile(nodes, channel):
    return (bool(matches(nodes, '@' + channel.lower().lstrip('@'))) and
            bool(matches(nodes, 'edit profile', 'sửa hồ sơ', 'chỉnh sửa hồ sơ')))


def evidence(nodes, channel, digest):
    if not own_profile(nodes, channel):
        return None
    found = set()
    for node in nodes:
        text = ' '.join(labels(node))
        if not re.search(r'\b' + marker(digest) + r'\b', text, re.I):
            continue
        if re.search(r'draft|bản nháp|uploading|đang tải|processing|đang xử lý', text, re.I):
            continue
        if not re.search(r'\b(video|views?|lượt xem|plays?)\b', text, re.I):
            continue
        link = re.search(r'https://www\.tiktok\.com/@' + re.escape(channel.lstrip('@')) +
                         r'/video/\d+\b', text, re.I)
        found.add(link.group() if link else '')
    return found.pop() if len(found) == 1 else None


class Phone:
    def __init__(self):
        self.adb = find_adb()
        self.serial = connected_device(adb=self.adb).serial

    def run(self, *args):
        return run_adb(self.adb, list(args), serial=self.serial, timeout=25)

    def screen(self):
        raw = self.run('exec-out', 'uiautomator', 'dump', '/dev/tty')
        try:
            root = ET.fromstring(raw[raw.index('<hierarchy'):raw.index('</hierarchy>') + 12])
        except (ValueError, ET.ParseError) as exc:
            raise AndroidDeviceError('Không đọc được màn hình.') from exc
        nodes = [n for n in root.iter('node') if n.get('visible-to-user') != 'false']
        if not nodes or nodes[0].get('package') not in PACKAGES:
            raise AndroidDeviceError('TikTok chưa mở hoặc điện thoại đang khóa.')
        self.package = nodes[0].get('package')
        return [n for n in nodes if n.get('package') == self.package]

    def tap(self, buttons):
        if len(buttons) != 1 or buttons[0].get('enabled') != 'true':
            raise AndroidDeviceError('Không xác định được nút.')
        bounds = re.fullmatch(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', buttons[0].get('bounds', ''))
        if not bounds:
            raise AndroidDeviceError('Thiếu vị trí nút.')
        x, y, right, bottom = map(int, bounds.groups())
        self.run('shell', 'input', 'tap', str((x + right)//2), str((y + bottom)//2))
        time.sleep(2)

    def profile(self):
        nodes = self.screen()
        if not matches(nodes, 'edit profile', 'sửa hồ sơ', 'chỉnh sửa hồ sơ'):
            self.tap(matches(nodes, 'profile', 'hồ sơ'))
            nodes = self.screen()
        return nodes

    def inspect_tiles(self, nodes, channel, digest):
        """Some builds expose only view counts until a tile is opened."""
        if not own_profile(nodes, channel) or evidence(nodes, channel, digest) is not None:
            return nodes
        for index in range(3):
            if not own_profile(nodes, channel):
                break
            tiles = [n for n in nodes if n.get('clickable') == 'true'
                     and re.search(r'\b(views?|lượt xem|plays?)\b', n.get('content-desc', ''), re.I)
                     and not re.search(r'draft|bản nháp|pinned|đã ghim', n.get('content-desc', ''), re.I)]
            if index >= len(tiles):
                break
            self.tap([tiles[index]])
            detail = self.screen()
            caption = [s for n in detail for s in labels(n)
                       if re.search(r'\b' + marker(digest) + r'\b', s, re.I)]
            author = matches(detail, '@' + channel.lower().lstrip('@'))
            if not matches(detail, 'share', 'chia sẻ', 'thêm tùy chọn', 'more options'):
                break
            self.run('shell', 'input', 'keyevent', 'KEYCODE_BACK')
            time.sleep(1)
            nodes = self.screen()
            if author and len(caption) == 1 and own_profile(nodes, channel):
                return nodes + [{'content-desc': tiles[index].get('content-desc') + ' ' + caption[0]}]
        return nodes

    def send(self, job, path):
        if not own_profile(self.profile(), job['channel']):
            raise AndroidDeviceError('Sai hồ sơ.')
        tag = marker(job['digest'])
        result = stage_video(path, caption=job['caption'] + ' ' + tag, serial=self.serial,
                             rights_status='authorized', evidence='Agent channel consent', adb_path=self.adb)
        remote = result['remote_video']
        if self.run('shell', 'sha256sum', remote).split(' ')[0] != job['digest']:
            raise AndroidDeviceError('MP4 trên điện thoại không khớp.')
        for _ in range(5):
            rows = self.run('shell', 'content', 'query', '--uri', 'content://media/external/video/media',
                            '--projection', '_id', '--where', f'"_data=\'{remote}\'"')
            ids = re.findall(r'_id=(\d+)', rows)
            if len(ids) == 1:
                break
            time.sleep(2)
        else:
            raise AndroidDeviceError('MediaStore chưa nhận MP4.')
        uri = 'content://media/external/video/media/' + ids[0]
        launched = self.run('shell', 'am', 'start', '-a', 'android.intent.action.SEND', '-t', 'video/mp4',
                 '--eu', 'android.intent.extra.STREAM', uri, '--grant-read-uri-permission', '-p', self.package)
        if 'Error' in launched or 'Exception' in launched:
            raise AndroidDeviceError('Không thể mở video trong TikTok.')
        time.sleep(4)
        for _ in range(3):
            nodes = self.screen()
            if matches(nodes, 'post', 'đăng'):
                break
            self.tap(matches(nodes, 'next', 'tiếp', 'tiếp theo'))
        nodes = self.screen()
        fields = [n for n in nodes if n.get('class') == 'android.widget.EditText']
        if not matches(nodes, 'post', 'đăng'):
            raise AndroidDeviceError('Chưa tới bước đăng.')
        self.tap(fields)
        # Android input text only reliably supports ASCII and uses a shell.
        import unicodedata
        plain = unicodedata.normalize('NFD', job['caption'].replace('đ', 'd').replace('Đ', 'D'))
        caption = re.sub('[^a-zA-Z0-9 ]', ' ', ''.join(ch for ch in plain if not unicodedata.combining(ch))).strip()
        self.run('shell', 'input', 'text', (caption + ' ' + tag).strip().replace(' ', '%s'))
        nodes = self.screen()
        if not any(n.get('class') == 'android.widget.EditText' and tag in n.get('text', '') for n in nodes):
            raise AndroidDeviceError('Chưa xác minh mã video.')
        authors = {s.casefold() for n in nodes for s in labels(n) if re.fullmatch(r'@[a-zA-Z0-9_.]+', s)}
        if authors and authors != {'@' + job['channel'].lower()}:
            raise AndroidDeviceError('Tài khoản hiển thị không khớp.')
        self.tap(matches(nodes, 'post', 'đăng'))
        return remote


def verify(db, row, nodes):
    url = evidence(nodes, row['channel'], row['digest'])
    if url is None:
        return False
    now = utc_now()
    with db:
        if not db.execute("""UPDATE publications SET posted_at=?, url=?, sent=1
                WHERE item_id=? AND platform='tiktok' AND digest=? AND channel=? AND posted_at IS NULL""",
                (now, url, row['item_id'], row['digest'], row['channel'])).rowcount:
            return False
        db.execute("UPDATE content_queue SET status='posted', tiktok_url=?, updated_at=? WHERE id=?",
                   (url, now, row['item_id']))
        db.execute("UPDATE agent_jobs SET state='done' WHERE item_id=? AND platform='tiktok'", (row['item_id'],))
    return True
