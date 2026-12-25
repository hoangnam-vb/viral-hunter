"""Stage reviewed, authorized original videos on a connected Android phone.

This module does NOT drive TikTok's UI, silently post videos, or download third-party
footage. TikTok publishing is completed by the user in the Android app.
"""
from __future__ import annotations

import diagnostics as diag
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

REMOTE_ROOT = "/sdcard/Movies/ViralHunter"
PROJECT_DIR = Path(__file__).resolve().parent


class AndroidDeviceError(RuntimeError):
    """Failure to connect or stage on an Android device."""


@dataclass
class AndroidDevice:
    serial: str
    model: str


def parse_devices(output: str) -> tuple[list[str], list[tuple[str, str]]]:
    ready, other = [], []
    for line in output.splitlines():
        if line.startswith('List of devices') or not line.strip() or line.startswith('* '):
            continue
        match = re.match(r'^([^\s]+)\s+(device|unauthorized|offline|recovery|sideload)\b', line)
        if not match:
            continue
        serial, status = match.groups()
        if status == 'device':
            ready.append(serial)
        else:
            other.append((serial, status))
    return ready, other


def find_adb() -> str:
    configured = os.environ.get('ADB_PATH', '').strip().strip('"')
    if configured:
        path = Path(configured).expanduser()
        if not path.is_file():
            raise AndroidDeviceError(f'ADB_PATH does not exist: {path}')
        return str(path)
    executable = shutil.which('adb')
    if executable:
        return executable
    default = PROJECT_DIR / 'platform-tools' / ('adb.exe' if os.name == 'nt' else 'adb')
    if default.is_file():
        return str(default)
    raise AndroidDeviceError('ADB not found. Install Android SDK Platform Tools, or set ADB_PATH in .env.')


def run_adb(adb: str, args: list[str], *, serial: str | None = None,
            timeout: int = 120) -> str:
    cmd = [adb]
    if serial:
        cmd.extend(['-s', serial])
    cmd.extend(args)
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8',
                           errors='replace', timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise AndroidDeviceError(f'ADB command failed: {exc}') from exc
    if p.returncode:
        details = (p.stderr or p.stdout or '').strip()
        raise AndroidDeviceError(f'ADB returned an error: {details[:450]}')
    return (p.stdout or '').strip()


def connected_device(serial: str | None = None, *, adb: str | None = None) -> AndroidDevice:
    adb = adb or find_adb()
    output = run_adb(adb, ['devices', '-l'], timeout=15)
    ready, other = parse_devices(output)
    if serial:
        if serial not in ready:
            raise AndroidDeviceError(f'Device {serial} is not authorized/connected. Other states: {other}')
    elif len(ready) != 1:
        if len(ready) == 0:
            details = ', '.join(f'{s}={state}' for s,state in other)
            raise AndroidDeviceError('No authorized Android devices. Unlock the phone, turn on USB debugging '
                                     f'and accept the connection permission prompt. {details}')
        raise AndroidDeviceError('Multiple Android devices connected. Specify a serial number with --serial.')
    else:
        serial = ready[0]
    model = run_adb(adb, ['shell','getprop','ro.product.model'], serial=serial, timeout=15)
    return AndroidDevice(serial=serial, model=model or 'Unknown Android')


def validate_publish_rights(status: str, evidence: str) -> None:
    if status == 'authorized' and evidence.strip():
        return
    if status not in {'owned', 'licensed'}:
        raise ValueError('Only owned videos or videos with verified license can be staged.')
    if status == 'licensed' and not evidence.strip():
        raise ValueError('A licensed video requires a license/authorization record.')


def stage_video(path: str | Path, *, caption: str, rights_status: str,
                evidence: str = '', serial: str | None = None,
                original_name: str = '', adb_path: str | None = None) -> dict:
    validate_publish_rights(rights_status, evidence)
    source = Path(path).expanduser().resolve()
    if not source.is_file() or source.suffix.lower() != '.mp4':
        raise ValueError('Select an existing MP4 video file.')
    if source.stat().st_size == 0 or source.stat().st_size > 1024 * 1024 * 1024:
        raise ValueError('Video must be nonempty and no larger than 1 GB.')
    if len(caption) > 4000:
        raise ValueError('Caption is too long for the handoff tool (>4000 characters).')

    adb = adb_path or find_adb()
    device = connected_device(serial, adb=adb)
    digest = hashlib.sha256(source.read_bytes()[:1048576]).hexdigest()[:8]
    filename = 'VH_' + datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S') + '_' + digest + '.mp4'
    remote_video = f'{REMOTE_ROOT}/{filename}'
    run_adb(adb, ['shell','mkdir','-p',REMOTE_ROOT], serial=device.serial, timeout=20)
    run_adb(adb, ['push',str(source),remote_video], serial=device.serial, timeout=900)

    # A caption text file is also transferred so it can be read from the phone.
    remote_txt = remote_video[:-4] + '_caption.txt'
    with tempfile.NamedTemporaryFile('w',suffix='.txt',prefix='vh_caption_',
                                     encoding='utf-8',delete=False) as temp:
        temp.write(caption.strip() + '\n')
        caption_path = Path(temp.name)
    try:
        run_adb(adb, ['push',str(caption_path),remote_txt], serial=device.serial, timeout=30)
    finally:
        caption_path.unlink(missing_ok=True)

    # Some Android builds ignore this deprecated broadcast; it is best-effort only.
    try:
        run_adb(adb, ['shell','am','broadcast',
                      '-a','android.intent.action.MEDIA_SCANNER_SCAN_FILE',
                      '-d',f'file://{remote_video}'], serial=device.serial, timeout=15)
    except AndroidDeviceError:
        diag.capture('ADB', 'WARNING')

    result = {
        'transferred_at_utc': datetime.now(timezone.utc).isoformat(),
        'device': asdict(device),
        'remote_video': remote_video,
        'remote_caption': remote_txt,
        'original_name': original_name or source.name,
        'bytes': source.stat().st_size,
        'rights_status': rights_status,
        'evidence': evidence.strip(),
        'state': 'transferred_to_phone_NOT_published',
    }
    logdir = PROJECT_DIR / 'local_data'
    logdir.mkdir(exist_ok=True)
    with (logdir / 'android_handoffs.jsonl').open('a',encoding='utf-8') as out:
        out.write(json.dumps(result,ensure_ascii=False) + '\n')
    return result


def open_tiktok_on_phone(serial: str | None = None, adb_path: str | None = None) -> str:
    adb = adb_path or find_adb()
    device = connected_device(serial, adb=adb)
    # Package name may vary with region/build; detect from packages installed on THIS phone.
    packages = run_adb(adb,['shell','pm','list','packages'],serial=device.serial,timeout=30)
    candidates = ('com.zhiliaoapp.musically', 'com.ss.android.ugc.trill')
    installed = {line.removeprefix('package:').strip() for line in packages.splitlines()}
    package = next((name for name in candidates if name in installed),None)
    if not package:
        raise AndroidDeviceError('TikTok app was not found. Open TikTok manually on the phone.')
    run_adb(adb, ['shell','monkey','-p',package,'-c','android.intent.category.LAUNCHER','1'],
            serial=device.serial,timeout=30)
    return f'Opened {package} on {device.model}. Select Upload and tap Post manually.'


def main() -> None:
    parser = argparse.ArgumentParser(description='Stage MP4 on Android; publish in TikTok app manually.')
    sub = parser.add_subparsers(dest='action',required=True)
    status = sub.add_parser('status')
    status.add_argument('--serial')
    stage = sub.add_parser('stage')
    stage.add_argument('file')
    stage.add_argument('--caption',default='')
    stage.add_argument('--rights',choices=['owned','licensed'],required=True)
    stage.add_argument('--evidence',default='')
    stage.add_argument('--serial')
    open_app = sub.add_parser('open-tiktok')
    open_app.add_argument('--serial')
    args = parser.parse_args()
    try:
        if args.action == 'status':
            print(asdict(connected_device(serial=args.serial)))
        elif args.action == 'open-tiktok':
            print(open_tiktok_on_phone(serial=args.serial))
        else:
            print(json.dumps(stage_video(args.file,caption=args.caption,rights_status=args.rights,
                                         evidence=args.evidence, serial=args.serial),ensure_ascii=False,indent=2))
            print('Transferred only. Finish and confirm publishing inside TikTok on the Android phone.')
    except (ValueError,AndroidDeviceError) as exc:
        diag.capture('Android')
        parser.exit(2,f'ERROR: {exc}\n')


if __name__ == '__main__':
    with diag.monitor('android_publisher'):
        main()
