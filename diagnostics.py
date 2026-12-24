"""Local structured events. Only controlled messages and frame metadata cross the log boundary."""

import json
import os
import re
import socket
import sqlite3
import ssl
import sys
import traceback
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parent
LOGS = ROOT / 'local_data' / 'logs'
LIMIT = 5 * 1024**2
NA = 'Không có dữ liệu'
SESSION = ContextVar('session', default=uuid4().hex)
OP = ContextVar('operation', default=uuid4().hex)
HTTP = {
    400: 'Yêu cầu không hợp lệ',
    401: 'Xác thực thất bại',
    403: 'Truy cập bị từ chối',
    404: 'Không tìm thấy tài nguyên',
    408: 'Hết thời gian chờ',
    429: 'Vượt giới hạn yêu cầu',
    500: 'Lỗi máy chủ',
    502: 'Lỗi cổng trung gian',
    503: 'Dịch vụ không khả dụng',
    504: 'Cổng trung gian hết thời gian chờ',
}
REASONS = set(
    'quotaExceeded dailyLimitExceeded rateLimitExceeded userRateLimitExceeded keyInvalid accessNotConfigured forbidden insufficientPermissions backendError SERVICE_DISABLED API_KEY_INVALID API_KEY_EXPIRED API_KEY_NOT_FOUND API_KEY_HTTP_REFERRER_BLOCKED API_KEY_IP_ADDRESS_BLOCKED API_KEY_SERVICE_BLOCKED ipRefererBlocked'.split()
)
GUIDE = {
    'UnicodeEncodeError': 'Lỗi mã hóa ký tự. Cập nhật bộ quét và khởi động lại ứng dụng.',
    'INVALID_JSON': 'Không đọc được phản hồi JSON. Kiểm tra proxy hoặc kết nối rồi thử lại.',
    'DNS_ERROR': 'Không phân giải được tên miền. Kiểm tra DNS và mạng.',
    'SSL_ERROR': 'TLS thất bại. Kiểm tra ngày giờ và chứng chỉ.',
    'TIMEOUT': 'Hết thời gian chờ. Kiểm tra mạng và thử lại.',
    'CONNECTION_REFUSED': 'Kết nối bị từ chối. Kiểm tra dịch vụ và cổng.',
    'CONNECTION_RESET': 'Kết nối bị ngắt. Kiểm tra proxy và mạng.',
    'DB_LOCKED': 'SQLite đang bị khóa. Chờ tác vụ ghi kết thúc.',
    'PermissionError': 'Thiếu quyền. Kiểm tra quyền đọc và ghi thư mục.',
    'FileNotFoundError': 'Thiếu tệp. Kiểm tra đường dẫn và bộ cài.',
}


def classify(exc):
    try:
        import requests
    except ImportError:
        return type(exc).__name__
    message = str(exc).lower()
    if isinstance(exc, (ssl.SSLError, requests.exceptions.SSLError)):
        return 'SSL_ERROR'
    if isinstance(exc, (TimeoutError, requests.Timeout)) or type(exc).__name__ == 'TimeoutExpired':
        return 'TIMEOUT'
    if isinstance(exc, socket.gaierror) or any(
        x in message for x in ('nameresolution', 'getaddrinfo', 'failed to resolve')
    ):
        return 'DNS_ERROR'
    if isinstance(exc, ConnectionRefusedError) or 'refused' in message or '10061' in message:
        return 'CONNECTION_REFUSED'
    if isinstance(exc, ConnectionResetError) or 'reset by peer' in message or '10054' in message:
        return 'CONNECTION_RESET'
    if isinstance(exc, sqlite3.Error) and 'locked' in message:
        return 'DB_LOCKED'
    if isinstance(exc, (json.JSONDecodeError, requests.exceptions.JSONDecodeError)):
        return 'INVALID_JSON'
    return type(exc).__name__


def clean(value):
    if isinstance(value, dict):
        return {
            k: clean(v)
            for k, v in value.items()
            if not re.search(r'(?i)key|password|cookie|authorization|token|secret|headers', k)
        }
    if isinstance(value, list):
        return [clean(v) for v in value]
    if not isinstance(value, str):
        return value
    key = os.getenv('YOUTUBE_API_KEY')
    if key and len(key) >= 8:
        value = value.replace(key, '[ẩn]')
    value = re.sub(
        r'(?i)\b(?:access_token|refresh_token|api[_-]?key|authorization|password|cookie|secret|token|bearer)\b["\x27\s:=]+[^\n]*',
        '[ẩn]',
        value,
    )
    value = re.sub(r'https?://[^\s]+', '[URL]', value, flags=re.I)
    return re.sub(r'(?i)\bkey["\x27\s]*[:=].*|AIza[\w-]{30,}', '[ẩn]', value)


def response_info(response):
    status = response.status_code
    info = dict(http=status, retry=0)
    headers = getattr(response, 'headers', {}) or {}
    request_id = headers.get('x-request-id')
    if isinstance(request_id, str) and re.fullmatch(r'[a-fA-F0-9-]{16,64}', request_id):
        info['request_id'] = request_id
    if status != 200:
        info['code'] = f'HTTP_{status}'
        try:
            error = response.json().get('error')
            for group in ('errors', 'details'):
                for item in error.get(group) or []:
                    reason = item.get('reason')
                    if reason in REASONS:
                        info.update(provider=reason, body=json.dumps({'reason': reason}))
                        return info
        except (ValueError, AttributeError, TypeError):
            return info
    return info


@contextmanager
def locked():
    LOGS.mkdir(parents=True, exist_ok=True)
    with (LOGS / 'write.lock').open('a+b') as lock:
        lock.seek(0)
        if os.name == 'nt':
            import msvcrt

            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(lock, fcntl.LOCK_EX)
        yield  # close releases the OS lock even on failure


def event(module, code='', message='', level='ERROR', exc=None, **fields):
    if exc is not None:
        code = code or classify(exc)
        frames = traceback.extract_tb(exc.__traceback__)[-12:]
        fields['exception'] = type(exc).__name__
        if frames:
            fields.update(
                file=Path(frames[-1].filename).name,
                function=frames[-1].name,
                line=frames[-1].lineno,
                trace='\n'.join(f'{Path(f.filename).name}:{f.lineno} {f.name}' for f in frames),
            )
    code = code or 'OK'
    if exc is not None and isinstance(getattr(exc,'errno',None),int):
        fields['errno']=exc.errno
    if isinstance(exc,sqlite3.Error):
        fields['sqlite']=getattr(exc,'sqlite_errorname',NA)
    if fields.get('check'):
        fields['steps'] = 'Chẩn đoán hệ thống → Kiểm tra toàn bộ hệ thống → ' + module
    if fields.get('http') in HTTP:
        message = HTTP[fields['http']] + '. ' + message
    if code in GUIDE and message:
        message = GUIDE[code] + ' ' + message
    if code == 'PackageNotFoundError':
        message = 'Thiếu thư viện. Kiểm tra môi trường Python và chạy lại launcher.'
    if code == 'AndroidDeviceError':
        message = 'Kiểm tra ADB, đường dẫn Platform Tools và quyền USB Debugging.'
    if code == 'API_NOT_CONFIGURED' and not message:
        message = 'Mở Cài đặt và kiểm tra YouTube API key.'
    if code == 'MODEL_MISSING':
        fields['connected'] = True
    if code == 'SUBPROCESS':
        message = 'Quét thất bại. Kiểm tra nhật ký YouTube và cấu hình API.'
    row = clean(
        dict(
            id=uuid4().hex,
            session=SESSION.get(),
            operation=OP.get(),
            time=datetime.now(timezone.utc).isoformat(timespec='milliseconds'),
            module=module,
            level=level,
            code=code,
            message=message
            or GUIDE.get(code, 'Kiểm tra dữ liệu đầu vào và cấu hình. Thử lại hoặc gửi báo cáo.'),
            status='Đã ghi nhận' if level in ('DEBUG', 'INFO') else 'Cần kiểm tra',
            **fields,
        )
    )
    try:
        data = (json.dumps(row, ensure_ascii=False) + '\n').encode()
        path = LOGS / 'system.log'
        with locked():
            if path.exists() and path.stat().st_size + len(data) > LIMIT:
                for i in (3, 2, 1):
                    source = LOGS / ('system.log' + (f'.{i - 1}' if i > 1 else ''))
                    if source.exists():
                        source.replace(LOGS / f'system.log.{i}')
            with path.open('ab') as stream:
                stream.write(data)
    except (OSError, TypeError, ValueError):
        row['storage'] = 'Không ghi được nhật ký'
        print(row['storage'], file=sys.stderr)
    return row


def capture(module, level='ERROR', **fields):
    exc = sys.exc_info()[1]
    if isinstance(exc, sqlite3.Error):
        module = 'SQLite'
    frames = traceback.extract_tb(exc.__traceback__)
    if any(Path(frame.filename).name == 'scoring.py' for frame in frames) and module != 'SQLite':
        module = 'Scoring'
    response = getattr(exc, 'response', None)
    info = response_info(response) if isinstance(getattr(response, 'status_code', None), int) else {}
    return event(module, level=level, exc=exc, **info, **fields)


def history(operation=None):
    for name in ('system.log', 'startup.log', 'launcher.log'):
        for suffix in ('', '.1', '.2', '.3'):
            try:
                path = LOGS / (name + suffix)
                with path.open(encoding='utf-8-sig', errors='replace') as stream:
                    for index, line in enumerate(stream):
                        if operation and operation not in line:
                            continue
                        if name == 'launcher.log' and line.startswith('Launcher failed'):
                            yield dict(
                                module='Launcher',
                                code='BAT',
                                level='CRITICAL',
                                time=NA,
                                id=f'BAT{suffix}-{index}',
                                status='Cần kiểm tra',
                                message='Không chạy được launcher. Kiểm tra PowerShell và quyền ghi.',
                                local_time=re.sub('[^0-9:./ -]', '', line)[:50],
                            )
                            continue
                        try:
                            row = json.loads(line)
                            if operation and (not isinstance(row, dict) or row.get('operation') != operation):
                                continue
                            if isinstance(row, dict) and all(
                                isinstance(row.get(k), str)
                                for k in ('time', 'module', 'code', 'message', 'level', 'id', 'status')
                            ):
                                datetime.fromisoformat(row['time'])
                                yield clean(row)
                        except ValueError:
                            continue  # incomplete final line during concurrent append
            except FileNotFoundError:
                continue


@contextmanager
def monitor(module):
    try:
        yield
    except Exception:
        capture(module, 'CRITICAL')
        raise


def environment():
    import platform
    import subprocess

    try:
        commit = subprocess.check_output(
            ['git', 'rev-parse', '--short', 'HEAD'],
            cwd=ROOT,
            stderr=subprocess.DEVNULL,
            timeout=2,
            text=True,
        ).strip()
    except (OSError, subprocess.SubprocessError):
        commit = NA
    return dict(
        version=NA,
        commit=commit,
        OS=platform.platform(),
        Python=platform.python_version(),
        runtime=Path(sys.executable).name,
        venv=sys.prefix != sys.base_prefix,
    )


def database():
    from contextlib import closing

    import core

    with closing(
        sqlite3.connect(core.DB_PATH.resolve().as_uri() + '?mode=ro', uri=True, timeout=0.5)
    ) as db:
        for table in ('videos', 'snapshots', 'content_queue'):
            db.execute(f'SELECT 1 FROM {table} LIMIT 1')
    return 'Đọc được ba bảng nghiệp vụ.'


def devices():
    import android_publisher as android

    ready, other = android.parse_devices(android.run_adb(android.find_adb(), ['devices'], timeout=5))
    if ready:
        return f'{len(ready)} thiết bị đã cấp quyền USB Debugging.'
    if any(state == 'unauthorized' for _, state in other):
        return ('UNAUTHORIZED', 'Mở khóa điện thoại và chấp nhận USB Debugging.')
    return ('NO_DEVICE', 'Chưa có thiết bị sẵn sàng. Kiểm tra cáp USB và bật gỡ lỗi.')


def network(kind):
    import subprocess

    # Bound resolver time too, including on Windows.
    script = """import socket, ssl, sys
host = 'www.googleapis.com'
socket.getaddrinfo(host, 443)
if sys.argv[1] != 'DNS':
    with socket.create_connection((host,443), timeout=3) as sock:
        if sys.argv[1] == 'TLS':
            ssl.create_default_context().wrap_socket(sock, server_hostname=host).close()
"""
    result = subprocess.run([sys.executable, '-c', script, kind], capture_output=True, timeout=6)
    if result.returncode:
        code = (
            'DNS_ERROR'
            if b'gaierror' in result.stderr
            else (
                'SSL_ERROR'
                if b'SSLError' in result.stderr or b'CERTIFICATE_VERIFY_FAILED' in result.stderr
                else 'NETWORK_ERROR'
            )
        )
        return code, GUIDE.get(code, 'Không kết nối được Google APIs. Kiểm tra tường lửa và mạng.')
    return 'Thành công với www.googleapis.com.'


def permissions():
    import tempfile

    for folder in (ROOT, LOGS):
        with tempfile.TemporaryFile(dir=folder) as file:
            file.write(b'ok')
            file.seek(0)
            if file.read() != b'ok':
                raise OSError
    return 'Đọc và ghi được thư mục ứng dụng và nhật ký.'


def disk():
    import shutil

    free = shutil.disk_usage(ROOT).free
    message = f'Còn {free / 1024**3:.2f} GiB.'
    return message if free >= 1024**3 else ('LOW_SPACE', message + ' Dọn bớt tệp.')


def startup():
    for name in (
        'START_VIRAL_HUNTER.bat',
        'bootstrap_windows.ps1',
        'dashboard.py',
        '.env.example',
        'requirements.txt',
        'diagnostics.py',
        'diagnostics_page.py',
    ):
        if not (ROOT / name).is_file():
            return 'MISSING_FILE', f'Thiếu {name}. Khôi phục từ bộ cài.'
    return 'Đủ tệp khởi động.'


def configuration():
    import app_settings as settings

    if not settings.ENV_PATH.is_file():
        return 'MISSING_CONFIG', 'Thiếu .env. Chạy lại launcher.'
    settings.ENV_PATH.read_text(encoding='utf-8-sig')
    return 'Đọc được .env.'


def checks():
    import platform
    from functools import partial
    from importlib.metadata import version

    from packaging.requirements import Requirement

    import android_publisher

    def dependency(req):
        installed = version(req.name)
        if installed not in req.specifier:
            return 'VERSION', f'{installed} không phù hợp với {req}. Kiểm tra môi trường Python.'
        return installed

    tasks = {
        'Windows': lambda: (
            platform.release() if os.name == 'nt' else ('OTHER_OS', 'Launcher dành cho Windows.')
        ),
        'Python': lambda: json.dumps(environment(), ensure_ascii=False),
        'Tệp khởi động': startup,
        'Cấu hình': configuration,
        'Quyền đọc ghi': permissions,
        'Ổ đĩa': disk,
        'SQLite': database,
        'ADB': lambda: (
            'Đã tìm thấy ADB.'
            if android_publisher.find_adb()
            else ('MISSING_ADB', 'Cài Platform Tools.')
        ),
        'Android': devices,
    }
    for name in ('Internet', 'DNS', 'TLS'):
        tasks[name] = partial(network, name)
    try:
        requirements = (ROOT / 'requirements.txt').read_text(encoding='utf8').splitlines()
    except (OSError, UnicodeError):
        tasks['requirements.txt'] = lambda: (
            'READ_ERROR',
            'Kiểm tra tệp requirements.txt và mã hóa UTF-8.',
        )
        requirements = []
    for line in ['pip', *requirements]:
        if not line.strip() or line.startswith('#'):
            continue
        try:
            req = Requirement(line)
        except ValueError:
            tasks['requirements.txt'] = lambda: (
                'INVALID_REQUIREMENT',
                'Kiểm tra định dạng requirements.txt.',
            )
            continue
        tasks[req.name] = partial(dependency, req)
    return tasks


API = ('YouTube', 'Ollama')
OPTIONAL = {'ADB', 'Android', 'Ollama', 'YouTube', 'Internet', 'DNS', 'TLS', 'Windows', 'Ổ đĩa'}


def probe(name, task=None):
    from app_settings import (
        check_ollama_connection,
        check_youtube_connection,
        load_settings,
    )

    try:
        if name in API:
            settings = load_settings()
            row = {}
            if name == 'YouTube':
                check_youtube_connection(settings['YOUTUBE_API_KEY'], details=row)
            else:
                check_ollama_connection(settings['OLLAMA_URL'], settings['OLLAMA_MODEL'], details=row)
            return row
        result = task()
        if isinstance(result, str):
            return event(name, message=result, level='INFO', check=True)
        code, message = result
        return event(name, code, message, 'WARNING' if name in OPTIONAL else 'ERROR', check=True)
    except Exception as exc:
        return event(name, exc=exc, level='WARNING' if name in OPTIONAL else 'ERROR', check=True)
