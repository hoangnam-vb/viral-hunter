import re
import time as clock_time
from datetime import time

import streamlit as st
import re
import time as clock_timequests

from posting_agent import OUTBOX, token
from core import HOME, confirm_post

LABELS = {'facebook': 'Facebook Reels', 'tiktok': 'TikTok'}
STATES = {'profile': 'Đang xác minh hồ sơ', 'review': 'Lịch cũ · Hủy để đặt lại', 'planned': 'Đã xếp lịch', 'sending': 'Đang gửi',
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
            st.caption('Kết nối một Android qua USB, mở khóa và để TikTok ở đúng tài khoản. Agent sẽ nhấn Đăng với quyền riêng tư hiện có trên máy và dùng caption bỏ dấu kèm mã nhận diện công khai.')
        if channel and re.fullmatch(r'[0-9]+' if network == 'facebook' else r'[a-z0-9_.]+', channel):
            if network == 'facebook':
                key = 'AGENT_' + network.upper() + '_' + channel.upper().replace('.', '_')
                st.caption('Đặt access token trong tệp .env trên máy, dưới tên biến sau')
                st.code(key)
            topic = st.text_input('Từ khóa bắt buộc trong tên tệp (để trống để chọn từ toàn bộ kho)')
            clock = st.time_input('Giờ đăng hằng ngày', value=time(19, 30))
            consent = st.checkbox('Tôi có quyền đăng các MP4 này và cho phép agent đăng theo lịch trên kênh đã chọn.', key=f'consent_{network}_{channel}')
            if st.button('Bật lịch hằng ngày', disabled=not consent):
                OUTBOX.mkdir(parents=True, exist_ok=True)
                with db:
                    if network == 'tiktok':
                        db.execute("INSERT OR IGNORE INTO phone_opt_in VALUES(?)", (channel,))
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
        if net == 'tiktok' and not db.execute('SELECT 1 FROM phone_opt_in WHERE channel=?', (name,)).fetchone():
            left.warning('Lịch cũ bị khóa. Thêm lại kênh để cho phép đăng trên điện thoại.')
            continue
        if net == 'facebook' and not token(net, name):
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
            if job['platform'] == 'tiktok':
                st.caption('Mã nhận diện trong caption · ' + marker(job['digest']))
            if job['state'] == 'profile':
                st.info('Đã nhấn Đăng. Đang tìm video trên hồ sơ. Không gửi lại khi chưa xác minh.')
            if job['state'] in ('check', 'profile'):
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
                if st.button('Xếp lại sau khi kiểm tra', disabled=not checked or job['state']=='profile', key=f'retry_{key}'):
                    with db:
                        db.execute("UPDATE agent_jobs SET state=?, remote=NULL WHERE id=? AND state='check'",
                                   ('planned', key))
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
