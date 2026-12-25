import re
import time as clock_time
from datetime import time

import streamlit as st
import re
import time as clock_timequests

from posting_agent import OUTBOX, creator, token
from core import HOME, confirm_post

LABELS = {'facebook': 'Facebook Reels', 'tiktok': 'TikTok'}
STATES = {'review': 'Chờ duyệt', 'planned': 'Đã xếp lịch', 'sending': 'Đang gửi',
          'processing': 'Đang xử lý', 'check': 'Cần kiểm tra', 'done': 'Đã đăng'}


def render(db):
    st.title('Agent đăng video')
    st.write('Mỗi ngày một video cho mỗi kênh đang bật. Giờ Việt Nam · Giữ cửa sổ khởi động Windows mở.')
    heartbeat = HOME / 'local_data' / 'agent.heartbeat'
    if heartbeat.exists() and clock_time.time() - heartbeat.stat().st_mtime < 180:
        st.success('Agent đã hoạt động trong 3 phút qua.')
    else:
        st.warning('Chưa thấy tín hiệu gần đây. Mở START_VIRAL_HUNTER.bat để chạy agent.')
    st.code(str(OUTBOX))
    st.caption('Đặt MP4 đã được phép đăng vào thư mục này (tối đa 200 MB). Tên tệp là caption mặc định. '
               'Ollama chọn theo tên tệp. Nếu AI không phản hồi, agent chọn theo thứ tự tên.')
    with st.expander('Thêm kênh và đặt giờ'):
        network = st.radio('Nền tảng', list(LABELS), format_func=LABELS.get, horizontal=True)
        channel = st.text_input('ID Trang Facebook' if network == 'facebook' else 'Tên TikTok không có @').strip()
        if network == 'tiktok':
            channel = channel.lower()
            st.caption('TikTok cần duyệt từng video trước khi gửi. Chỉ dùng cho nội dung phi thương mại.')
        if channel and re.fullmatch(r'[0-9]+' if network == 'facebook' else r'[a-z0-9_.]+', channel):
            key = 'AGENT_' + network.upper() + '_' + channel.upper().replace('.', '_')
            st.caption('Đặt access token trong tệp .env trên máy, dưới tên biến sau')
            st.code(key)
            topic = st.text_input('Từ khóa bắt buộc trong tên tệp (để trống để chọn từ toàn bộ kho)')
            clock = st.time_input('Giờ đăng hằng ngày', value=time(19, 30))
            consent = st.checkbox('Tôi có quyền đăng các MP4 này và cho phép agent đăng theo lịch trên kênh đã chọn.')
            if st.button('Bật lịch hằng ngày', disabled=not consent):
                OUTBOX.mkdir(parents=True, exist_ok=True)
                with db:
                    db.execute("""INSERT INTO agent_channels VALUES(?,?,?,?,1)
                        ON CONFLICT(platform,channel) DO UPDATE SET topic=excluded.topic,
                        clock=excluded.clock,enabled=1""", (network, channel, topic.strip(), clock.strftime('%H:%M')))
                st.success('Đã bật. Thay đổi giờ và từ khóa áp dụng từ lịch tiếp theo.')
        elif channel:
            st.error('Kiểm tra lại ID hoặc tên tài khoản.')
    st.subheader('Kênh và lịch đăng')
    channels = db.execute('SELECT * FROM agent_channels').fetchall()
    if not channels:
        st.info('Thêm kênh để bắt đầu. Chưa có kênh nào được tự động đăng.')
    for c in channels:
        net, name = c['platform'], c['channel']
        left, right = st.columns([3, 1])
        left.text(f"{LABELS[net]} · {name} · {c['clock']} · {c['topic'] or 'Tất cả'}")
        if not token(net, name):
            left.warning('Thiếu token. Agent chỉ xếp lịch.')
        if right.button('Tạm dừng' if c['enabled'] else 'Tiếp tục', key=f'pause_{net}_{name}'):
            with db:
                db.execute('UPDATE agent_channels SET enabled=1-enabled WHERE platform=? AND channel=?', (net, name))
            st.rerun()
    st.button('Làm mới lịch')
    for job in db.execute("SELECT * FROM agent_jobs WHERE state!='done' ORDER BY due").fetchall():
        key = job['id']
        with st.container(border=True):
            st.text(f"{job['due'][:16].replace('T', ' ')} · {LABELS[job['platform']]} · {job['channel']}")
            st.text(f"{job['filename']} · {job['method']} · {STATES[job['state']]}")
            if job['state'] == 'review':
                review(db, job)
            if job['state'] == 'check':
                st.warning('Kiểm tra bài trên kênh trước khi xử lý. Agent không tự gửi lại.')
                link = st.text_input('Link bài đã xuất bản', key=f'link_{key}')
                if st.button('Xác nhận bài', key=f'confirm_{key}'):
                    try:
                        confirm_post(db, job['item_id'], job['platform'], link)
                        with db:
                            db.execute("UPDATE agent_jobs SET state='done' WHERE id=?", (key,))
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))
                checked = st.checkbox('Tôi đã kiểm tra trên kênh và chắc chắn bài chưa đăng.',
                                      key=f'checked_{key}')
                if st.button('Xếp lại sau khi kiểm tra', disabled=not checked, key=f'retry_{key}'):
                    with db:
                        db.execute("UPDATE agent_jobs SET state=?, remote=NULL WHERE id=? AND state='check'",
                                   ('review' if job['platform'] == 'tiktok' else 'planned', key))
                    st.rerun()
            if job['state'] in ('planned', 'review') and st.button('Hủy lịch', key=f'cancel_{key}'):
                with db:
                    if db.execute("DELETE FROM agent_jobs WHERE id=? AND state IN ('planned','review')", (key,)).rowcount:
                        db.execute("DELETE FROM publications WHERE item_id=? AND platform=? AND url=''",
                                   (job['item_id'], job['platform']))
                        db.execute('UPDATE agent_channels SET enabled=0 WHERE platform=? AND channel=?',
                                   (job['platform'], job['channel']))
                st.rerun()
    st.caption('Hủy lịch cũng tạm dừng kênh. Xem bài đã đăng trong Lịch sử đăng.')


def review(db, job):
    key = job['id']
    if not st.checkbox('Xem và duyệt TikTok', key=f'preview_{key}'):
        return
    path = OUTBOX / job['filename']
    secret = token('tiktok', job['channel'])
    if not secret or not path.is_file() or path.is_symlink():
        st.warning('Thiếu token hoặc video.')
        return
    try:
        account = creator(secret, job['channel'])
    except (requests.RequestException, KeyError, ValueError):
        st.error('Không xác minh được tài khoản hoặc quyền video.publish.')
        return
    st.text(account['creator_nickname'])
    st.video(str(path))
    caption = st.text_input('Caption TikTok', job['caption'], key=f'title_{key}', max_chars=2200)
    privacy = st.selectbox('Ai có thể xem?', account['privacy_level_options'], index=None, key=f'privacy_{key}')
    st.caption('Tắt bình luận, Duet và Stitch. Chỉ dùng cho video không quảng cáo.')
    ok = st.checkbox('Tôi đồng ý đăng video này và tuân thủ chính sách sử dụng nhạc của TikTok.',
                     key=f'ok_{key}')
    if st.button('Duyệt đăng theo lịch', key=f'yes_{key}', disabled=not (privacy and ok)):
        with db:
            db.execute("UPDATE agent_jobs SET privacy=?, caption=?, state='planned' WHERE id=? AND state='review'",
                       (privacy, caption, key))
        st.rerun()
