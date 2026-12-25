"""In-app connection settings and official setup guides."""
from __future__ import annotations

import diagnostics as diag
import subprocess
import sys
from pathlib import Path

import streamlit as st

from app_settings import (check_ollama_connection, check_youtube_connection,
                          configured_youtube_key, load_settings, save_settings)


def _save(updates: dict[str, str], message: str, check_key: str) -> None:
    try:
        save_settings(updates)
    except ValueError as exc:
        diag.capture('Cài đặt')
        st.error(str(exc))
    except OSError:
        diag.capture('Cài đặt')
        st.error('Không lưu được cài đặt. Kiểm tra quyền ghi vào thư mục phần mềm rồi thử lại.')
    else:
        st.session_state.pop(check_key, None)
        if 'YOUTUBE_API_KEY' in updates:
            st.session_state['clear_youtube_input'] = True
        st.session_state['settings_notice'] = message
        st.rerun()


def _check_result(key: str) -> None:
    result = st.session_state.get(key)
    if result:
        ok, message = result
        (st.success if ok else st.error)(message)
        st.caption('Kết quả lần kiểm tra gần nhất trong phiên này. Lưu cấu hình mới sẽ xóa kết quả cũ.')


def _scan() -> tuple[bool, str]:
    root = Path(__file__).resolve().parent
    operation = diag.OP.get()
    try:
        result = subprocess.run(
            [sys.executable, '-X', 'utf8', str(root / 'youtube_collector.py'),
             '--mode', 'both', '--max-terms', '8', '--operation', operation],
            cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=600, check=False)
    except subprocess.TimeoutExpired:
        diag.capture('YouTube')
        return False, 'Quét quá 10 phút. Kiểm tra mạng và dữ liệu đã lưu trong Radar.'
    except OSError:
        row = diag.capture('YouTube')
        return False, f"Không khởi chạy được bộ quét ({row['code']}). {row['message']}"

    # Only read structured, sanitized events from this scan. Never display raw stderr.
    try:
        events = sorted(diag.history(operation), key=lambda row: row['time'], reverse=True)
    except OSError:
        diag.capture('Nhật ký')
        events = []
    if result.returncode == 0:
        summary = next((r['message'] for r in events if r['code'] == 'SCAN_DONE'), 'Quét xong.')
        return True, summary + ' Mở Radar để xem dữ liệu.'
    for row in events:
        if row['module'] == 'youtube_collector' and row['code'] == 'RuntimeError':
            continue  # the underlying API error was logged before the wrapper
        if row['level'] not in ('ERROR', 'CRITICAL'):
            continue
        detail = ' · '.join(str(row[k]) for k in ('module','code','provider','endpoint') if row.get(k))
        return False, f"Quét thất bại ({detail}). {row['message']}"
    diag.event('YouTube', 'SUBPROCESS', exit_code=result.returncode)
    return False, f'Bộ quét dừng với mã {result.returncode}. Không có chi tiết từ tiến trình quét.'


def render_settings_page() -> None:
    settings = load_settings()
    st.title('Cài đặt kết nối')
    st.caption('Nhập và lưu ngay trong phần mềm. Cấu hình được áp dụng sau khi lưu, không cần sửa tệp thủ công.')
    if st.session_state.pop('clear_youtube_input', False):
        st.session_state['settings_youtube_key'] = ''
    notice = st.session_state.pop('settings_notice', None)
    if notice:
        st.success(notice)

    youtube, ollama, android, sources = st.tabs([
        'YouTube API', 'AI Ollama', 'Android / ADB', 'Facebook & TikTok'])

    with youtube:
        config, guide = st.columns([1, 1.15], gap='large')
        with config:
            st.subheader('Khóa YouTube Data API v3')
            has_key = configured_youtube_key(settings['YOUTUBE_API_KEY'])
            st.info('Đã có key · chưa đồng nghĩa kết nối thành công.' if has_key
                    else 'Chưa có key. Bạn vẫn dùng được các mục không cần quét YouTube.')
            with st.form('settings_youtube', clear_on_submit=True):
                key = st.text_input('YouTube API key', type='password',
                                    key='settings_youtube_key',
                                    placeholder='Dán API key từ Google Cloud',
                                    help='Để trống sẽ giữ key hiện tại. Key đã lưu không được điền lại vào ô này.')
                submitted = st.form_submit_button('Lưu key YouTube', type='primary')
            if submitted:
                if key.strip():
                    _save({'YOUTUBE_API_KEY': key},
                          'Đã lưu key YouTube trên máy. Bấm kiểm tra kết nối để xác minh.',
                          'youtube_check')
                else:
                    st.info('Bạn chưa nhập key mới; key đang lưu được giữ nguyên.')
            test, remove = st.columns(2)
            with test:
                if st.button('Kiểm tra YouTube', disabled=not has_key):
                    with st.spinner('Đang kiểm tra key đã lưu...'):
                        st.session_state['youtube_check'] = check_youtube_connection(
                            settings['YOUTUBE_API_KEY'])
            with remove:
                if st.button('Xóa key đã lưu', disabled=not has_key,
                             help='Chỉ xóa trên máy này; không thu hồi key trong Google Cloud.'):
                    _save({'YOUTUBE_API_KEY': ''}, 'Đã xóa key YouTube trên máy.', 'youtube_check')
            _check_result('youtube_check')
            if st.button('Quét YouTube ngay', disabled=not has_key, type='primary'):
                with st.spinner('Đang thu thập dữ liệu YouTube...'):
                    ok, message = _scan()
                    (st.success if ok else st.error)(message)
                    if not ok:
                        st.caption(f'Mở Trung tâm lỗi và tìm mã tác vụ {diag.OP.get()}')

            st.caption('Key nằm trong .env riêng trên máy, không được mã hóa và không đưa lên GitHub. '
                       'Không chia sẻ tệp này hoặc ảnh chụp chứa key.')

        with guide:
            st.subheader('Cách lấy key YouTube')
            st.markdown('''
1. Mở **Google Cloud Console**, đăng nhập tài khoản Google của bạn.
2. Chọn **New project / Dự án mới**, đặt tên **Viral Hunter AI**, rồi chọn dự án đó.
3. Vào **APIs & Services → Library**, tìm **YouTube Data API v3** và bấm **Enable / Bật**.
4. Vào **Credentials → Create credentials → API key**, sao chép key vừa tạo.
5. Mở key, chọn **API restrictions → Restrict key → YouTube Data API v3**, rồi **Save**.
6. Dán key vào ô bên trái, bấm **Lưu key YouTube**, sau đó **Kiểm tra YouTube**.
''')
            a, b = st.columns(2)
            a.link_button('Mở Google Cloud', 'https://console.cloud.google.com/')
            b.link_button('Mở trang tạo key', 'https://console.cloud.google.com/apis/credentials')
            with st.expander('Nếu key chưa hoạt động'):
                st.markdown('''
- **API chưa bật:** bật YouTube Data API v3 trong đúng dự án đã tạo key.
- **Key sai hoặc bị thu hồi:** sao chép lại key còn hiệu lực từ Credentials.
- **Bị giới hạn truy cập:** kiểm tra API restrictions. Phần mềm Python gọi API từ máy tính,
  nên giới hạn website bằng HTTP referrer không phù hợp; có thể giới hạn IP nếu có IP công cộng cố định.
- **Hết quota:** xem Quotas trong Google Cloud và điều chỉnh lịch quét hoặc chờ quota được cấp lại.
- **Mất kết nối:** kiểm tra mạng, proxy hoặc tường lửa rồi thử lại.
''')
            st.caption('Ứng dụng đọc dữ liệu công khai bằng API key; không cần mật khẩu Google hoặc OAuth client secret.')
            st.markdown('[Hướng dẫn chính thức của YouTube](https://developers.google.com/youtube/data/guides/authentication)'
                        ' · [Giới hạn key](https://docs.cloud.google.com/api-keys/docs/add-restrictions-api-keys)')

    with ollama:
        config, guide = st.columns([1, 1.15], gap='large')
        with config:
            st.subheader('AI tạo ý tưởng trên máy')
            st.info('Ollama local không cần API key. Cấu hình máy chủ và model tại đây.')
            with st.form('settings_ollama'):
                endpoint = st.text_input('Địa chỉ Ollama', value=settings['OLLAMA_URL'],
                                         key='settings_ollama_url',
                                         help='Địa chỉ đầy đủ kết thúc bằng /api/generate.')
                model = st.text_input('Tên model', value=settings['OLLAMA_MODEL'],
                                      key='settings_ollama_model',
                                      help='Dùng đúng tên được hiển thị bởi lệnh ollama list.')
                submitted = st.form_submit_button('Lưu Ollama', type='primary')
            if submitted:
                _save({'OLLAMA_URL': endpoint, 'OLLAMA_MODEL': model},
                      'Đã lưu cấu hình Ollama. Lần tạo ý tưởng tiếp theo sẽ dùng cấu hình này.',
                      'ollama_check')
            if st.button('Kiểm tra Ollama đã lưu'):
                with st.spinner('Đang kiểm tra máy chủ và model...'):
                    st.session_state['ollama_check'] = check_ollama_connection(
                        settings['OLLAMA_URL'], settings['OLLAMA_MODEL'])
            _check_result('ollama_check')
            st.caption('Nút kiểm tra đọc danh sách model; không tự tải model hay tạo nội dung.')
        with guide:
            st.subheader('Cài Ollama và model')
            st.markdown('''
1. Tải và cài Ollama cho Windows bằng liên kết bên dưới, sau đó mở Ollama.
2. Mở **PowerShell** hoặc **Command Prompt** và tải model mặc định:
''')
            st.code('ollama pull qwen3:4b', language='powershell')
            st.markdown('''
3. Đợi tải xong. Dùng `ollama list` để xem tên các model đã có.
4. Giữ địa chỉ `http://localhost:11434/api/generate` và model `qwen3:4b`, rồi bấm **Lưu Ollama**.
5. Bấm **Kiểm tra Ollama đã lưu**. Nếu thiếu model, tải đúng model; nếu không kết nối được, mở lại Ollama.
6. Vào **Radar → Bảng xếp hạng**, chọn video rồi mở **Ý tưởng mới** để tạo ý tưởng.
''')
            st.link_button('Tải Ollama cho Windows', 'https://ollama.com/download/windows')
            st.caption('Lần tải model cần mạng và dung lượng đĩa. AI chỉ nhận tiêu đề, chủ đề và tên kênh.')
            st.markdown('[Cài đặt Windows](https://docs.ollama.com/windows)'
                        ' · [Ollama local không cần key](https://docs.ollama.com/api/authentication)')

    with android:
        st.subheader('Đường dẫn Android Platform Tools')
        st.caption('Android / ADB không dùng API key. Bộ khởi động đã tự tải ADB; thông thường hãy để trống ô này.')
        with st.form('settings_adb'):
            adb_path = st.text_input('Đường dẫn adb.exe (tùy chọn)', value=settings['ADB_PATH'],
                                     key='settings_adb_path',
                                     placeholder=r'C:\platform-tools\adb.exe',
                                     help='Đường dẫn đến tệp adb.exe, không phải thư mục. Để trống để tự tìm ADB.')
            submitted = st.form_submit_button('Lưu đường dẫn ADB', type='primary')
        if submitted:
            _save({'ADB_PATH': adb_path}, 'Đã lưu cài đặt ADB.', 'android_connection_result')
        with st.expander('Hướng dẫn kết nối điện thoại', expanded=True):
            st.markdown('''
1. Bật **Developer options / Tùy chọn nhà phát triển** và **USB debugging / Gỡ lỗi USB** trên điện thoại.
2. Cắm cáp có truyền dữ liệu, mở khóa điện thoại và chấp nhận **Allow USB debugging** cho máy tính của bạn.
3. Vào **Đăng qua Android → Kết nối**, bấm kiểm tra thiết bị.
4. Chuyển MP4 có quyền sử dụng, mở TikTok trên điện thoại, kiểm tra rồi tự nhấn **Đăng**.
''')
            st.link_button('Android Platform Tools chính thức',
                           'https://developer.android.com/tools/releases/platform-tools')

    with sources:
        st.subheader('Các nguồn dữ liệu hiện có')
        st.markdown('''
| Nguồn | Cách sử dụng trong phiên bản này | API key |
|---|---|---|
| YouTube | Thu thập metadata và thống kê video công khai | Cài tại tab YouTube API |
| AI Ollama | Tạo ý tưởng qua máy chủ Ollama của bạn | Local không cần key |
| Facebook Reels | Nhập CSV ở mục Nhập Facebook Reels | Không cần key |
| TikTok | Nhập số liệu trực tiếp cho video đã đăng hoặc dùng CSV tùy chọn | Không cần key |

Mẫu CSV và cách điền nằm ngay tại màn hình nhập tương ứng.
Để đặt lịch Facebook qua API hoặc TikTok qua Android, mở Agent đăng video → Thêm kênh và đặt giờ.
''')
