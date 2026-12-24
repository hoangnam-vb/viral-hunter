"""Local app configuration and explicit connection checks, without logging secrets."""
from __future__ import annotations

import diagnostics as diag
import time
import io
import os
import re
import tempfile
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import requests
from dotenv import dotenv_values, set_key

ENV_PATH = Path(__file__).resolve().parent / '.env'
DEFAULTS = {
    'YOUTUBE_API_KEY': '',
    'OLLAMA_URL': 'http://localhost:11434/api/generate',
    'OLLAMA_MODEL': 'qwen3:4b',
    'ADB_PATH': '',
}


def load_settings(env_path: Path | str | None = None) -> dict[str, str]:
    path = Path(env_path) if env_path is not None else ENV_PATH
    saved = dotenv_values(stream=io.StringIO(path.read_text(encoding='utf-8-sig')),
                          interpolate=False) if path.exists() else {}
    # An explicitly empty saved key must override an inherited process key.
    values = {name: (saved[name] if name in saved else os.environ.get(name, default)) or default
              for name, default in DEFAULTS.items()}
    os.environ.update(values)
    return values


def _single_line(value: str, label: str) -> str:
    if not isinstance(value, str) or any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise ValueError(f'{label} phải là một dòng văn bản, không có ký tự điều khiển.')
    return value.strip()


def validate_youtube_key(value: str) -> str:
    """Validate input shape only; a real API request verifies connectivity."""
    value = _single_line(value, 'YouTube API key')
    if value and (not re.fullmatch(r'[A-Za-z0-9_-]{20,200}', value) or value.lower() in {
            'put_your_own_api_key_here', 'dien_api_key_rieng_cua_ban', 'your_youtube_api_key'}):
        raise ValueError('Hãy sao chép API key thật từ Google Cloud, không dùng giá trị mẫu.')
    return value


def configured_youtube_key(value: str | None = None) -> bool:
    if value is None:
        value = load_settings()['YOUTUBE_API_KEY']
    try:
        return bool(validate_youtube_key(value))
    except ValueError:
        return False


def _validate_setting(name: str, value: str) -> str:
    if name == 'YOUTUBE_API_KEY':
        return validate_youtube_key(value)
    value = _single_line(value, name)
    if name == 'OLLAMA_MODEL':
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._:/-]{0,199}', value):
            raise ValueError('Tên model Ollama không hợp lệ. Ví dụ: qwen3:4b.')
    elif name == 'OLLAMA_URL':
        message = ('URL Ollama phải là địa chỉ http/https kết thúc bằng /api/generate, '
                   'không chứa tài khoản, mật khẩu, tham số hoặc dấu #.')
        try:
            parsed = urlsplit(value)
            valid = (parsed.scheme in {'http', 'https'} and parsed.hostname
                     and parsed.username is None and parsed.password is None
                     and not parsed.query and not parsed.fragment
                     and parsed.path.rstrip('/') == '/api/generate'
                     and (parsed.port is None or parsed.port > 0)
                     and not any(char.isspace() for char in value))
        except ValueError:
            valid = False
        if not valid:
            raise ValueError(message)
        value = urlunsplit((parsed.scheme, parsed.netloc, '/api/generate', '', ''))
    elif name == 'ADB_PATH':
        value = value.strip('"')
    return value


def save_settings(updates: dict[str, str], env_path: Path | str | None = None) -> None:
    """Atomically save only supplied settings, preserving unrelated local settings."""
    if any(name not in DEFAULTS for name in updates):
        raise ValueError('Chỉ được đổi cấu hình YouTube, Ollama và đường dẫn ADB tại đây.')
    values = {name: _validate_setting(name, value) for name, value in updates.items()}
    if not values:
        return
    path = Path(env_path) if env_path is not None else ENV_PATH
    original = path.read_text(encoding='utf-8-sig') if path.exists() else ''
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                         prefix='.env.', suffix='.tmp', delete=False) as file:
            temporary = Path(file.name)
            file.write(original)
        for name, value in values.items():
            set_key(str(temporary), name, value, quote_mode='always')
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    # A disk failure must leave the currently running configuration unchanged.
    os.environ.update(values)


def youtube_error_message(response) -> str:
    """Classify API failures without returning body text, URLs or the API key."""
    try:
        payload = response.json()
        error = payload.get('error', {}) if isinstance(payload, dict) else {}
        records = error.get('errors', []) + error.get('details', []) if isinstance(error, dict) else []
        reasons = {item.get('reason', '').lower() for item in records if isinstance(item, dict)}
    except (ValueError, TypeError, AttributeError):
        reasons = set()
    if reasons & {'quotaexceeded', 'dailylimitexceeded'}:
        return 'YouTube đã hết quota. Xem Quotas của dự án Google Cloud và thử lại sau khi quota được cấp lại.'
    if response.status_code == 429 or reasons & {'ratelimitexceeded', 'userratelimitexceeded'}:
        return 'YouTube đang giới hạn tốc độ yêu cầu. Chờ một lúc rồi thử lại.'
    if reasons & {'accessnotconfigured', 'service_disabled'}:
        return 'Chưa bật YouTube Data API v3 cho dự án chứa key. Bật API trong Google Cloud rồi thử lại.'
    if response.status_code == 401 or reasons & {'keyinvalid', 'api_key_invalid', 'api_key_expired', 'api_key_not_found'}:
        return 'YouTube API key không hợp lệ hoặc đã bị thu hồi. Sao chép lại key trong Google Cloud.'
    if reasons & {'iprefererblocked', 'api_key_http_referrer_blocked',
                  'api_key_ip_address_blocked', 'api_key_service_blocked'}:
        return 'Key bị chặn bởi giới hạn sử dụng. Kiểm tra API restrictions và Application restrictions trong Google Cloud.'
    if reasons & {'forbidden', 'insufficientpermissions'}:
        return 'YouTube từ chối quyền. Kiểm tra quyền truy cập tài nguyên và phạm vi xác thực.'
    if 'backenderror' in reasons:
        return 'Dịch vụ YouTube gặp lỗi nội bộ. Thử lại sau.'
    if response.status_code == 403:
        return 'YouTube từ chối quyền truy cập. Kiểm tra API đã bật, giới hạn key và quota trong Google Cloud.'
    if response.status_code >= 500:
        return 'Máy chủ YouTube tạm thời gặp lỗi. Vui lòng thử lại sau.'
    return f'YouTube trả lỗi HTTP {response.status_code}. Kiểm tra cấu hình trong Google Cloud rồi thử lại.'


def check_youtube_connection(key: str, *, details=None):
    return _check('YouTube', details, _youtube, key)


def check_ollama_connection(url: str, model: str, *, details=None):
    return _check('Ollama', details, _ollama, url, model)


def _check(service, details, check, *args):
    info = {'endpoint': '/youtube/v3/videoCategories' if service == 'YouTube' else '/api/tags'}
    start = time.monotonic()
    ok, message = check(info, *args)
    if 'http' in info or 'exc' in info:
        info.update(method='GET',timeout=10)
        info['ms'] = round((time.monotonic() - start)*1000)
    if 'exc' in info:
        exc = info['exc']
        info['code'] = 'INVALID_JSON' if isinstance(exc, ValueError) else diag.classify(exc)
    if not ok and 'code' not in info:
        info['code'] = 'INVALID_RESPONSE' if 'http' in info else 'INVALID_CONFIG'
    level = 'INFO' if ok or info.get('code') == 'API_NOT_CONFIGURED' else (
        'WARNING' if service == 'Ollama' else 'ERROR')
    row = diag.event(service, message=message, level=level, check=True, **info)
    if details is not None:
        details.update(row)
    return ok, message


def _youtube(info, key: str) -> tuple[bool, str]:
    try:
        key = validate_youtube_key(key)
    except ValueError as exc:
        return False, str(exc)
    if not key:
        info['code'] = 'API_NOT_CONFIGURED'
        return False, 'Chưa có YouTube API key. Nhập và lưu key trước khi kiểm tra.'
    try:
        response = requests.get('https://www.googleapis.com/youtube/v3/videoCategories',
                                params={'key': key, 'part': 'snippet', 'regionCode': 'VN'},
                                timeout=10, allow_redirects=False)
        info.update(diag.response_info(response))
        if response.status_code != 200:
            return False, youtube_error_message(response)
        data = response.json()
        if not isinstance(data, dict) or not isinstance(data.get('items'), list):
            return False, 'YouTube trả dữ liệu không đúng định dạng. Vui lòng thử lại.'
    except requests.Timeout as exc:
        info['exc'] = exc
        return False, 'Kết nối YouTube quá thời gian. Kiểm tra Internet rồi thử lại.'
    except requests.RequestException as exc:
        info['exc'] = exc
        return False, 'Không kết nối được YouTube. Kiểm tra Internet, proxy hoặc tường lửa.'
    except ValueError as exc:
        info['exc'] = exc
        return False, 'Không đọc được phản hồi YouTube. Vui lòng thử lại.'
    return True, 'Kết nối YouTube Data API v3 thành công. Key dùng được tại thời điểm kiểm tra.'


def _ollama(info, url: str, model: str) -> tuple[bool, str]:
    try:
        url = _validate_setting('OLLAMA_URL', url)
        model = _validate_setting('OLLAMA_MODEL', model)
    except ValueError as exc:
        return False, str(exc)
    parsed = urlsplit(url)
    endpoint = urlunsplit((parsed.scheme, parsed.netloc, '/api/tags', '', ''))
    try:
        response = requests.get(endpoint, timeout=10, allow_redirects=False)
        info.update(diag.response_info(response))
        if response.status_code != 200:
            return False, f'Ollama trả lỗi HTTP {response.status_code}. Kiểm tra địa chỉ máy chủ và ứng dụng Ollama.'
        data = response.json()
        if not isinstance(data, dict) or not isinstance(data.get('models'), list):
            return False, 'Máy chủ trả dữ liệu không đúng API Ollama. Kiểm tra lại URL.'
        installed = set()
        for item in data['models']:
            if isinstance(item, dict):
                name = item.get('name') or item.get('model')
                if isinstance(name, str):
                    installed.add(name)
        expected = model if ':' in model.rsplit('/', 1)[-1] else model + ':latest'
        if model not in installed and expected not in installed:
            info['code'] = 'MODEL_MISSING'
            return False, 'Đã kết nối Ollama nhưng chưa có model đã chọn. Tải model theo hướng dẫn rồi kiểm tra lại.'
    except requests.Timeout as exc:
        info['exc'] = exc
        return False, 'Kết nối Ollama quá thời gian. Kiểm tra Ollama đang chạy rồi thử lại.'
    except requests.RequestException as exc:
        info['exc'] = exc
        return False, 'Không kết nối được Ollama. Mở ứng dụng Ollama và kiểm tra địa chỉ máy chủ.'
    except ValueError as exc:
        info['exc'] = exc
        return False, 'Không đọc được phản hồi Ollama. Kiểm tra lại URL máy chủ.'
    return True, 'Đã kết nối Ollama và tìm thấy model đã chọn trên máy chủ.'
