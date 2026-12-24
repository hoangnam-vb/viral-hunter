"""Vietnamese-first Streamlit editorial dashboard for Viral Hunter AI.

Every recommendation is trend research, not permission to republish footage.
TikTok publication remains a user-confirmed action on an Android phone.
"""
from __future__ import annotations

import csv
import io
import os
import tempfile
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import streamlit as st
from dotenv import set_key

from ai_ideas import suggest_original_idea
from android_publisher import (AndroidDeviceError, connected_device,
                               open_tiktok_on_phone, stage_video)
from core import (connect, initialize, update_review, create_queue_item,
                  list_queue_items, update_queue_item, record_android_transfer)
from import_reels import import_rows
from scoring import compute_cards
from ui_helpers import (PLATFORM_LABELS, RIGHTS_LABELS, TIKTOK_LABELS,
                        candidate_rows, filter_candidates, performance_report,
                        summary_counts, validated_link)

st.set_page_config(page_title='Viral Hunter AI | Radar xu hướng', page_icon='📡',
                   layout='wide', initial_sidebar_state='expanded')

# All HTML/CSS here is static. Never interpolate untrusted titles, URLs or notes.
st.markdown('''
<style>
.block-container {max-width: 1480px; padding-top: 1.45rem; padding-bottom: 2rem;}
[data-testid="stSidebar"] {background: #EEF4F6;}
[data-testid="stMetric"] {border: 1px solid #DDE7ED; background: #FFFFFF;
    padding: 1rem 1.1rem; border-radius: 14px; min-height: 112px;}
[data-testid="stMetricLabel"] {font-weight: 600; color: #53677A;}
[data-testid="stMetricValue"] {color: #122B3C;}
[data-testid="stForm"] {border: 1px solid #E0E8EF; border-radius: 14px;}
div.stButton > button[kind="primary"] {font-weight: 700;}
.vh-hero {padding: 1.55rem 1.75rem; border-radius: 18px;
    background: linear-gradient(116deg, #0C2837 0%, #124D55 67%, #117D73 100%);
    color: #FFFFFF; margin-bottom: 1.15rem;}
.vh-hero h1 {font-weight: 760; font-size: 1.85rem; margin: 0 0 .45rem 0; color: #FFFFFF;}
.vh-hero p {color: #DBEFEC; margin: 0; font-size: .95rem;}
.vh-badge {display:inline-block; padding:.2rem .55rem; border-radius: 999px;
    color:#D2F2EA; border: 1px solid #5FA69C; font-size:.75rem; margin-bottom:.7rem;}
.vh-section-note {color:#5A6D7D; font-size:.91rem; margin-bottom:.75rem;}
</style>
''', unsafe_allow_html=True)


QUEUE_LABELS = {'idea': 'Ý tưởng', 'production': 'Đang sản xuất',
                'ready': 'Sẵn sàng', 'transferred': 'Đã chuyển Android',
                'posted': 'Đã đăng (tự xác nhận)'}


def hero(title: str, subtitle: str, tag: str) -> None:
    # Values are static strings from the call sites below.
    st.markdown(f'''<div class="vh-hero"><span class="vh-badge">{tag}</span>
      <h1>{title}</h1><p>{subtitle}</p></div>''', unsafe_allow_html=True)


def safe_source_button(label: str, url: str, hosts=()) -> None:
    checked = validated_link(url, hosts)
    if checked:
        st.link_button(label, checked, use_container_width=True)
    else:
        st.caption('Liên kết nguồn chưa hợp lệ; không thể mở trực tiếp.')


def radar_page(db) -> None:
    hero('Radar video đang lên xu hướng',
         'Săn tín hiệu tăng trưởng, chọn ý tưởng và duyệt quyền sử dụng trước khi sản xuất.',
         '01 / Khám phá')

    with st.container(border=True):
        c1, c2, c3, c4 = st.columns([1.2, 1, 1, 1], gap='small')
        with c1:
            keyword = st.text_input('Tìm tiêu đề, kênh, chủ đề', placeholder='Ví dụ: thú cưng, hài hước...')
        with c2:
            age = st.selectbox('Đăng trong', [24, 72, 168], index=1,
                               format_func=lambda hours: f'{hours} giờ gần đây')
        with c3:
            platform = st.selectbox('Nền tảng', ['all', 'youtube', 'facebook'],
                                    format_func=lambda value: {'all': 'Tất cả',
                                        'youtube': 'YouTube', 'facebook': 'Facebook'}[value])
        with c4:
            min_score = st.selectbox('Điểm tối thiểu', [0, 45, 65, 80], index=0,
                                     format_func=lambda value: f'Từ {value} điểm')
        f1, f2 = st.columns(2)
        with f1:
            confidence = st.selectbox('Độ tin cậy', ['all', 'measured', 'high'],
                                      format_func=lambda value: {'all': 'Tất cả dữ liệu',
                                          'measured': 'Đã đo tăng trưởng',
                                          'high': 'Tin cậy ≥70%'}[value])
        with f2:
            rights = st.selectbox('Tình trạng bản quyền', ['all', *RIGHTS_LABELS],
                                  format_func=lambda value: 'Tất cả quyền' if value == 'all'
                                  else RIGHTS_LABELS[value])

    all_cards = compute_cards(db, max_age_h=age)
    cards = filter_candidates(all_cards, keyword=keyword, platform=platform,
                              rights=rights, confidence=confidence, min_score=min_score)
    stats = summary_counts(cards)
    a, b, c, d = st.columns(4, gap='small')
    a.metric('Video phù hợp', stats['total'])
    b.metric('Tiềm năng ≥65 điểm', stats['promising'])
    c.metric('Có tăng trưởng đo được', stats['measured'])
    d.metric('Cần xác minh quyền', stats['rights_pending'])
    st.caption('Điểm viral là ước tính thử nghiệm, không bảo đảm lên xu hướng trên TikTok. '
               'Facebook và YouTube có cách tính lượt xem khác nhau.')

    if not cards:
        st.info('Chưa có video phù hợp bộ lọc. Thử mở rộng thời gian/giảm điểm hoặc chạy run_scan.bat, '
                'sau đó quay lại đây. Facebook Reels cần nhập CSV hợp lệ.')
        return

    table, guide = st.tabs(['📊  Bảng xếp hạng', 'ℹ️  Cách đọc điểm'])
    with table:
        st.subheader(f'Danh sách ưu tiên · {len(cards)} video')
        df = pd.DataFrame(candidate_rows(cards))
        event = st.dataframe(
            df, hide_index=True, use_container_width=True, height=395,
            on_select='rerun', selection_mode='single-row', key='radar_table',
            column_config={
                'Điểm': st.column_config.ProgressColumn('Điểm viral', min_value=0, max_value=100,
                                                       format='%.1f'),
                'Tin cậy (%)': st.column_config.NumberColumn('Tin cậy', format='%d%%'),
                'Lượt xem': st.column_config.NumberColumn('Lượt xem', format='%d'),
                'View/giờ': st.column_config.NumberColumn('View/giờ', format='%d'),
                'URL': st.column_config.LinkColumn('Link nguồn', display_text='Mở video'),
            })
        st.download_button('⬇️ Tải danh sách CSV', df.to_csv(index=False).encode('utf-8-sig'),
                           file_name='viral_candidates.csv', mime='text/csv',
                           help='Xuất đúng danh sách đang hiển thị, gồm cả trạng thái duyệt.')
    with guide:
        st.markdown('**Điểm cao không đồng nghĩa được phép đăng lại video.** '
                    'Hệ thống xem xét tốc độ tăng, gia tốc, mức tương tác, độ mới '
                    'và độ phù hợp làm chuỗi nội dung.')
        st.markdown('**Tin cậy thấp:** lượt xem/giờ có thể chỉ là ước tính từ ngày đăng. '
                    '**Có tăng trưởng đo được:** đã thu thập ít nhất hai lần đủ xa nhau.')
        st.markdown('**Trạng thái “Chưa tìm thấy” trên TikTok:** chỉ cho biết chưa phát hiện '
                    'trong phạm vi đã kiểm tra, không chứng minh video chưa tồn tại.')

    selected_rows = event.selection.rows
    selected_index = selected_rows[0] if selected_rows and selected_rows[0] < len(cards) else 0
    selected = cards[selected_index]
    st.subheader('Chi tiết & kiểm duyệt')
    st.caption('Chọn một hàng trong bảng để chuyển video đang xét duyệt.')
    detail, form = st.columns([1.02, 1.5], gap='large')
    with detail:
        with st.container(border=True):
            st.text(selected['title'])
            st.caption(f"{PLATFORM_LABELS.get(selected['platform'], selected['platform'])}"
                       f"  ·  {selected['channel_title'] or 'Không rõ kênh'}")
            m1, m2 = st.columns(2)
            m1.metric('Điểm viral', selected['score'])
            m2.metric('Tin cậy', f"{selected['confidence']:.0%}")
            m3, m4 = st.columns(2)
            m3.metric('View/giờ', f"{selected['vph']:,}")
            m4.metric('Mẫu đo', selected['snapshots'])
            st.caption('Phương pháp: ' + ('Tăng view giữa các lần quan sát' if
                       selected['method'] == 'observed_delta' else 'Ước tính từ thời điểm đăng'))
            safe_source_button('↗ Mở video nguồn', selected['url'],
                               ('youtube.com', 'youtu.be') if selected['platform'] == 'youtube'
                               else ('facebook.com', 'fb.watch'))
            safe_source_button('↗ Tìm tiêu đề trên TikTok',
                               'https://www.tiktok.com/search?q=' + quote(selected['title'][:90]),
                               ('tiktok.com',))
            current = selected['rights_status']
            if current in ('owned', 'licensed'):
                st.success('Đã ghi nhận bằng chứng quyền sử dụng. Cần đối chiếu phạm vi giấy phép.')
            elif current == 'idea_only':
                st.info('Chỉ dùng ý tưởng chung để tự quay hoặc tạo nội dung độc lập.')
            else:
                st.warning('Chưa được phép dùng lại video gốc. Không tải và đăng lại.')
            if st.button('✨ Đề xuất ý tưởng TikTok gốc', key=f"ai_{selected['id']}",
                         use_container_width=True):
                with st.spinner('AI đang viết ý tưởng từ tiêu đề/chủ đề...'):
                    try:
                        st.session_state['idea_result'] = (selected['id'], suggest_original_idea(selected))
                    except Exception as exc:
                        st.error(f'Không kết nối được Ollama: {exc}')
            if 'idea_result' in st.session_state and st.session_state['idea_result'][0] == selected['id']:
                st.markdown(st.session_state['idea_result'][1])
            with st.form(key=f"queue_from_radar_{selected['id']}"):
                st.markdown('**Thêm ý tưởng mới vào Content Queue**')
                draft_title = st.text_input('Tên ý tưởng gốc của bạn',
                    placeholder='Ví dụ: Tự thử một mẹo thú vị để kiểm chứng')
                if st.form_submit_button('＋ Lưu ý tưởng vào hàng đợi'):
                    try:
                        create_queue_item(db, draft_title, selected['topic'], selected['id'])
                        st.toast('Đã thêm vào Content Queue', icon='✅')
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))
    with form:
        with st.form(key=f"review_{selected['id']}", border=True):
            st.markdown('**Phiếu kiểm duyệt nội dung**')
            st.caption('Lưu trạng thái trùng TikTok và giấy phép để tránh chọn nhầm video.')
            p1, p2 = st.columns(2)
            with p1:
                rights_status = st.selectbox('Quyền sử dụng', list(RIGHTS_LABELS),
                    index=list(RIGHTS_LABELS).index(selected['rights_status']),
                    format_func=lambda s: RIGHTS_LABELS[s])
                rights_evidence = st.text_input('Bằng chứng quyền sở hữu/giấy phép',
                    value=selected['rights_evidence'],
                    help='Bắt buộc khi chọn Tự sở hữu hoặc Đã cấp phép.')
                follow_fit = st.slider('Tiềm năng kéo follow (1–5)', 1, 5,
                                       int(selected['follow_fit']))
            with p2:
                tiktok_status = st.selectbox('Kết quả đối chiếu TikTok', list(TIKTOK_LABELS),
                    index=list(TIKTOK_LABELS).index(selected['tiktok_status']),
                    format_func=lambda s: TIKTOK_LABELS[s])
                tiktok_url = st.text_input('Liên kết bản tương tự (nếu có)',
                                            value=selected['tiktok_match_url'])
                topic = st.text_input('Chủ đề / series', value=selected['topic'])
            notes = st.text_area('Ghi chú ý tưởng, rủi ro và bước tiếp theo',
                                 value=selected['notes'], height=95)
            submitted = st.form_submit_button('Lưu kiểm duyệt', type='primary',
                                              use_container_width=True)
            if submitted:
                try:
                    update_review(db, selected['id'], rights_status, rights_evidence,
                                  tiktok_status, tiktok_url, follow_fit, notes, topic)
                    st.toast('Đã lưu kiểm duyệt', icon='✅')
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))



def queue_page(db) -> None:
    hero('Content Queue · Hàng đợi TikTok',
         'Từ ý tưởng gốc đến đăng bằng Android. Không tự động đăng hoặc sử dụng video nguồn.',
         '02 / Quản lý sản xuất')
    with st.expander('＋ Thêm ý tưởng độc lập', expanded=False):
        with st.form('new_queue_item'):
            title = st.text_input('Tên ý tưởng / video mới')
            topic = st.text_input('Chủ đề / series', value='general')
            if st.form_submit_button('Thêm vào hàng đợi', type='primary'):
                try:
                    create_queue_item(db, title, topic)
                    st.toast('Đã thêm ý tưởng', icon='✅')
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))

    items = list_queue_items(db)
    k1, k2, k3 = st.columns(3)
    k1.metric('Tổng ý tưởng', len(items))
    k2.metric('Chưa đăng', sum(q['status'] != 'posted' for q in items))
    k3.metric('Đã đăng · tự xác nhận', sum(q['status'] == 'posted' for q in items))
    if not items:
        st.info('Chưa có ý tưởng. Chọn một video trong Radar hoặc tạo ý tưởng mới ở đây.')
        return
    filter_status = st.selectbox('Lọc trạng thái', ['all', *QUEUE_LABELS],
                                 format_func=lambda s: 'Tất cả' if s == 'all' else QUEUE_LABELS[s])
    visible = [q for q in items if filter_status == 'all' or q['status'] == filter_status]
    df = pd.DataFrame([{
        'ID': q['id'], 'Ý tưởng': q['title'], 'Series': q['topic'],
        'Trạng thái': QUEUE_LABELS[q['status']],
        'Nguồn': q['source_platform'] or 'Tự tạo',
        'Cập nhật (UTC)': q['updated_at'], 'Link TikTok': q['tiktok_url'],
    } for q in visible])
    event = st.dataframe(df, hide_index=True, use_container_width=True, height=330,
                         on_select='rerun', selection_mode='single-row', key='queue_table',
                         column_config={'Link TikTok': st.column_config.LinkColumn('Link TikTok')})
    selected_rows = event.selection.rows
    index = selected_rows[0] if selected_rows and selected_rows[0] < len(visible) else 0
    item = visible[index] if visible else None
    if not item:
        return
    st.subheader(f'Chi tiết #{item["id"]}')
    if item['source_url']:
        st.caption('Video nguồn chỉ để tham khảo xu hướng, không mặc định có quyền tái sử dụng.')
        safe_source_button('Mở video tham khảo', item['source_url'],
                           ('youtube.com', 'youtu.be') if item['source_platform'] == 'youtube'
                           else ('facebook.com', 'fb.watch'))
    if item['remote_video']:
        st.caption('Đã chuyển vào điện thoại (không đồng nghĩa đã đăng):')
        st.code(item['remote_video'], language='text')
    with st.form(key=f'queue_edit_{item["id"]}'):
        title = st.text_input('Tiêu đề ý tưởng / video', value=item['title'])
        topic = st.text_input('Chủ đề / series', value=item['topic'])
        caption = st.text_area('Caption / hashtag cho video do bạn sản xuất',
                               value=item['caption'], max_chars=4000)
        status = st.selectbox('Trạng thái', list(QUEUE_LABELS),
                              index=list(QUEUE_LABELS).index(item['status']),
                              format_func=lambda s: QUEUE_LABELS[s])
        tiktok_url = st.text_input('Link TikTok sau khi bạn đã đăng',
                                   value=item['tiktok_url'],
                                   help='Chỉ đánh dấu Đã đăng khi bạn tự xác nhận và có link video thật.')
        if st.form_submit_button('Lưu tiến độ', type='primary'):
            try:
                update_queue_item(db, item['id'], title=title, topic=topic,
                                  caption=caption, status=status, tiktok_url=tiktok_url)
                st.toast('Đã lưu tiến độ', icon='✅')
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
    st.caption('Chỉ đánh dấu Đã chuyển Android sau khi chuyển MP4 thành công tại trang Đăng qua Android.')


def reels_page(db) -> None:
    hero('Nhập dữ liệu Facebook Reels',
         'Thêm dữ liệu hợp lệ theo từng mốc thời gian để đo đà tăng trưởng.', '02 / Nguồn dữ liệu')
    st.info('Facebook không được quét toàn nền tảng trong MVP. Chỉ nhập dữ liệu bạn có quyền truy cập.')
    st.markdown('**Quy trình:** lấy mẫu CSV → điền video có nguồn → cập nhật lại lượt xem '
                'sau vài giờ → tải CSV mới để đo tốc độ tăng.')
    sample = ('id,url,title,creator,published_at,views,likes,comments,shares,observed_at,topic\n'
              'example_001,https://www.facebook.com/reel/123456789,Video mau,Trang mau,2026-12-23T08:00:00+07:00,12000,210,15,30,2026-12-23T12:00:00+07:00,humor\n')
    st.download_button('⬇️ Tải CSV mẫu Facebook Reels', sample.encode('utf-8-sig'),
                       file_name='reels_example.csv', mime='text/csv')
    with st.container(border=True):
        uploaded = st.file_uploader('Chọn bảng Facebook Reels CSV', type=['csv'], key='fb_csv')
        if uploaded is not None and st.button('Nhập dữ liệu', type='primary'):
            try:
                rows = csv.DictReader(io.StringIO(uploaded.getvalue().decode('utf-8-sig')))
                count, errors = import_rows(db, rows)
                if count:
                    st.success(f'Đã lưu {count} mẫu đo. Mở Radar để xem bảng xếp hạng.')
                if errors:
                    st.warning(f'{len(errors)} dòng chưa nhập được.')
                    for issue in errors[:12]:
                        st.error(issue)
            except (UnicodeDecodeError, ValueError, csv.Error) as exc:
                st.error(f'CSV không hợp lệ: {exc}')


def performance_page() -> None:
    hero('Hiệu quả tăng follower TikTok',
         'Theo dõi follower trên mỗi 1.000 lượt xem, thay vì chỉ tối ưu view.',
         '03 / Phân tích chuyển đổi')
    st.caption('CSV phải là số liệu của kênh TikTok bạn quản lý; báo cáo chỉ xử lý cục bộ.')
    sample = ('video_url,topic,views,new_follows,profile_visits\n'
              'https://www.tiktok.com/@example/video/123,thu_cung,10000,42,230\n')
    st.download_button('⬇️ Tải CSV mẫu TikTok', sample.encode('utf-8-sig'),
                       file_name='tiktok_performance_example.csv', mime='text/csv')
    uploaded = st.file_uploader('Chọn bảng hiệu suất TikTok CSV', type=['csv'], key='tt_csv')
    if uploaded is None:
        st.info('Tải CSV mẫu và điền số liệu của bạn để xem tỷ lệ chuyển đổi theo chủ đề.')
        return
    try:
        raw = pd.read_csv(uploaded)
        details, by_topic, overall = performance_report(raw)
        k1, k2, k3 = st.columns(3)
        k1.metric('Follow / 1.000 view', overall)
        k2.metric('Tổng follower mới', f"{int(details['new_follows'].sum()):,}")
        k3.metric('Số video đã nhập', len(details))
        st.subheader('Chủ đề mang lại follower')
        st.bar_chart(by_topic.set_index('topic')['follows_per_1000_views'],
                     x_label='Chủ đề', y_label='Follow / 1.000 view')
        st.dataframe(by_topic, hide_index=True, use_container_width=True)
        with st.expander('Xem dữ liệu từng video'):
            st.dataframe(details, hide_index=True, use_container_width=True)
    except (ValueError, KeyError, pd.errors.ParserError) as exc:
        st.error(f'Không đọc được số liệu: {exc}')


def android_page(db) -> None:
    hero('Chuyển video sang Android',
         'Máy tính chuẩn bị nội dung · điện thoại thực hiện bước đăng TikTok.',
         '04 / Xuất bản an toàn')
    steps = st.columns(3)
    steps[0].info('**Bước 1** · Kết nối cáp USB và bật gỡ lỗi USB.')
    steps[1].info('**Bước 2** · Chọn MP4 được phép sử dụng, kiểm tra caption.')
    steps[2].info('**Bước 3** · Mở TikTok trên điện thoại và tự nhấn Đăng.')
    try:
        device = connected_device()
        st.success(f'📱 Đã kết nối: {device.model}. Điện thoại sẵn sàng nhận video.')
    except AndroidDeviceError as exc:
        st.warning(f'Chưa kết nối Android qua ADB: {exc}')
        with st.expander('Hướng dẫn kết nối Redmi Note 13 / Android'):
            st.markdown('Cài Android SDK Platform Tools, bật **USB debugging** trong Tùy chọn nhà phát triển; '
                        'kết nối cáp USB truyền dữ liệu và xác nhận cho phép gỡ lỗi trên điện thoại. '
                        'Có thể chạy `check_android.bat` để kiểm tra.')

    queue_ready = [q for q in list_queue_items(db) if q['status'] in ('ready', 'transferred')]
    queue_by_id = {q['id']: q for q in queue_ready}
    queue_id = st.selectbox('Liên kết với Content Queue (tùy chọn)',
                            [None, *queue_by_id],
                            format_func=lambda value: 'Chuyển video độc lập' if value is None
                            else f'#{value} · {queue_by_id[value]["title"][:70]}')
    with st.form('android_handoff', border=True):
        st.markdown('**Chuẩn bị gói chuyển sang điện thoại**')
        video = st.file_uploader('Video MP4 do bạn sở hữu hoặc đã được cấp phép',
                                 type=['mp4'], key='phone_mp4')
        caption = st.text_area('Caption / hashtag', max_chars=4000,
                               value=queue_by_id[queue_id]['caption'] if queue_id else '',
                               key=f'phone_caption_{queue_id}',
                               placeholder='Mô tả ngắn, lời kêu gọi theo dõi, hashtag phù hợp...')
        rights = st.radio('Cơ sở quyền sử dụng', ['owned', 'licensed'], horizontal=True,
                          format_func=lambda v: 'Tôi sở hữu' if v == 'owned' else 'Được cấp phép')
        evidence = st.text_input('Bằng chứng / tham chiếu quyền sử dụng',
                                  help='Bắt buộc nếu video được cấp phép.')
        verified = st.checkbox('Tôi đã kiểm tra quyền hình ảnh, âm thanh và có quyền đăng video.')
        send = st.form_submit_button('Chuyển video sang Android', type='primary',
                                     use_container_width=True)
    if send:
        if video is None:
            st.error('Vui lòng chọn một tệp MP4.')
        elif not verified:
            st.error('Bạn phải xác nhận quyền sử dụng trước khi chuyển video.')
        elif rights == 'licensed' and not evidence.strip():
            st.error('Vui lòng cung cấp tham chiếu giấy phép.')
        else:
            temp_path = None
            try:
                with tempfile.NamedTemporaryFile(prefix='vh_upload_', suffix='.mp4', delete=False) as temp:
                    temp_path = Path(temp.name)
                    temp.write(video.getbuffer())
                with st.spinner('Đang chuyển dữ liệu qua USB...'):
                    result = stage_video(temp_path, caption=caption, rights_status=rights,
                                         evidence=evidence, original_name=video.name)
                st.session_state['last_transfer_path'] = result['remote_video']
                if queue_id is not None:
                    record_android_transfer(db, queue_id, result['remote_video'])
                st.success('Đã chuyển video đến điện thoại. Chưa đăng lên TikTok.')
            except (AndroidDeviceError, ValueError, OSError) as exc:
                st.error(f'Không thể chuyển video: {exc}')
            finally:
                if temp_path:
                    temp_path.unlink(missing_ok=True)
    if st.session_state.get('last_transfer_path'):
        st.code(st.session_state['last_transfer_path'], language='text')
        st.caption('TikTok → + → Tải lên → Movies/ViralHunter → kiểm tra nội dung → bạn nhấn Đăng.')
    if st.button('📱 Mở ứng dụng TikTok trên điện thoại (không tự đăng)'):
        try:
            st.info(open_tiktok_on_phone())
        except AndroidDeviceError as exc:
            st.error(f'Chưa thể mở TikTok: {exc}')
    st.caption('Hệ thống không điều khiển nút Đăng và không xác nhận video đã được xuất bản.')


with st.sidebar:
    st.markdown('### 📡 Viral Hunter AI')
    st.caption('Bảng điều khiển · Việt Nam')
    st.divider()
    page = st.radio('Điều hướng',
                    ['📈 Radar xu hướng', '📥 Nhập Facebook Reels',
                     '🎬 Content Queue', '🎯 Phân tích TikTok', '📱 Đăng qua Android'],
                    label_visibility='collapsed')
    st.divider()
    st.caption('**Quy trình:** Radar → Content Queue → Chuyển Android → Xác nhận đăng.')
    st.caption('Ứng dụng chạy trên máy của bạn; không tự đăng TikTok.')
    with st.expander('⚙️ Cài đặt YouTube API', expanded=False):
        st.caption('Khóa API được lưu trong .env trên máy này, không đưa lên GitHub.')
        if os.environ.get('YOUTUBE_API_KEY', '').startswith('AIza'):
            st.success('Đã có khóa API.')
        api_key = st.text_input('YouTube API key', type='password',
                                placeholder='AIza...', key='local_youtube_api_key')
        if st.button('Lưu khóa API', key='save_local_youtube_api_key'):
            api_key = api_key.strip()
            if not api_key.startswith('AIza') or len(api_key) < 30 or any(c.isspace() for c in api_key):
                st.error('Khóa API không đúng định dạng. Hãy sao chép khóa từ Google Cloud.')
            else:
                set_key(str(Path(__file__).resolve().parent / '.env'), 'YOUTUBE_API_KEY', api_key)
                os.environ['YOUTUBE_API_KEY'] = api_key
                st.success('Đã lưu cục bộ. Có thể chạy run_scan.bat để quét YouTube.')

connection = connect()
try:
    initialize(connection)
    if page == '📈 Radar xu hướng':
        radar_page(connection)
    elif page == '📥 Nhập Facebook Reels':
        reels_page(connection)
    elif page == '🎬 Content Queue':
        queue_page(connection)
    elif page == '🎯 Phân tích TikTok':
        performance_page()
    else:
        android_page(connection)
finally:
    connection.close()

st.divider()
st.caption('Viral Hunter AI • Chỉ nghiên cứu xu hướng. Video gốc cần được sở hữu hoặc cấp quyền; '
           'kết quả đối chiếu TikTok không bảo đảm tìm thấy mọi bản trùng.')
