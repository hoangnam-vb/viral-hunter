"""Vietnamese-first Streamlit editorial dashboard for Viral Hunter AI.

Every recommendation is trend research, not permission to republish footage.
TikTok publication remains a user-confirmed action on an Android phone.
"""
from __future__ import annotations

import diagnostics as diag
import csv
import io
import tempfile
import time
from pathlib import Path
from urllib.parse import quote

with diag.monitor('Dashboard'):
    import pandas as pd
    import streamlit as st

    from ai_ideas import suggest_original_idea
    from app_settings import load_settings, configured_youtube_key
    from android_publisher import (AndroidDeviceError, connected_device,
                                   open_tiktok_on_phone, stage_video)
    from core import (connect, initialize, update_review, create_queue_item,
                      list_queue_items, update_queue_item, record_android_transfer)
    from import_reels import import_rows
    from scoring import compute_cards
    from settings_page import render_settings_page
    from ui_helpers import (PLATFORM_LABELS, RIGHTS_LABELS, TIKTOK_LABELS,
                            candidate_rows, filter_candidates, performance_report,
                            summary_counts, validated_link)

st.set_page_config(page_title='Viral Hunter AI | Radar xu hướng', page_icon='📡',
                   layout='wide', initial_sidebar_state='expanded')

# All HTML/CSS here is static. Never interpolate untrusted titles, URLs or notes.
st.markdown('''
<style>
.block-container {max-width: 1480px; padding-top: 1.45rem; padding-bottom: 2rem;}
[data-testid="stSidebar"] {background: #142438;}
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

[data-testid="stSidebar"] :is(h1,h2,h3,p,label,small) {color:#E2EAF4;}
[data-testid="stSidebar"] [role="radiogroup"] {gap:.35rem;}
[data-testid="stSidebar"] [role="radiogroup"] label {padding:.65rem .75rem; border-radius:8px;}
[data-testid="stSidebar"] [role="radiogroup"] label:hover {background:#253C51;}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {background:#21564F;}
[data-testid="stSidebar"] button {background:#253C51; color:#FFFFFF; border-color:#476078;}
[data-testid="stSidebar"] button p {color:#FFFFFF;}
[data-testid="stSidebar"] hr {border-color:#35495E;}
[data-testid="stMetric"] {box-shadow:0 2px 8px rgba(20,36,56,.05); border-radius:12px;}
[data-testid="stMetricValue"] {font-variant-numeric:tabular-nums; font-weight:700;}
[data-testid="stVerticalBlockBorderWrapper"] {border-radius:12px;}
[data-testid="stDataFrame"] {border-radius:10px; overflow:hidden;}
.stButton button, .stDownloadButton button, .stLinkButton a {border-radius:8px; min-height:2.65rem;}
.stButton button:focus-visible, .stLinkButton a:focus-visible {outline:3px solid #159E91; outline-offset:2px;}
[data-baseweb="tab-list"] {gap:1rem;}
[data-baseweb="tab"] {font-weight:600; padding:.75rem .25rem;}
.vh-brand {font-size:1.25rem; font-weight:800; letter-spacing:.025em; color:#FFFFFF;}
.vh-brand-sub {font-size:.72rem; color:#A9BBCD; letter-spacing:.09em; margin-top:.35rem;}
@media(max-width:768px) {
    .block-container {padding:1rem .85rem 2rem;}
    .vh-hero {padding:1.1rem;}
    .vh-hero h1 {font-size:1.4rem;}
    [data-testid="stMetric"] {min-height:90px; padding:.75rem;}
}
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

    top_left, top_right = st.columns([3, 1])
    top_left.caption('KHÁM PHÁ / RADAR')
    top_right.button('Mở cài đặt quét', use_container_width=True,
                     on_click=lambda: st.session_state.update(navigation='⚙️ Cài đặt'))
    selected_summary = st.empty()
    table_tab, review_tab, ideas_tab, guide_tab = st.tabs(
        ['📊 Bảng xếp hạng', '🔎 Chi tiết & kiểm duyệt', '✨ Ý tưởng mới', 'ℹ️ Hướng dẫn'])
    selected = None
    with table_tab:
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
            st.info('Chưa có video phù hợp. Thử mở rộng bộ lọc hoặc cấu hình YouTube trong '
                    'Cài đặt → YouTube API rồi bấm Quét YouTube ngay. Facebook Reels cần nhập CSV hợp lệ.')
        else:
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
            selected_rows = event.selection.rows
            selected_index = selected_rows[0] if selected_rows and selected_rows[0] < len(cards) else 0
            selected = cards[selected_index]

    if selected is not None:
        selected_summary.text(f'Đang chọn: #{selected["id"]} · {selected["title"][:120]}')
    with review_tab:
        if selected is None:
            st.info('Chưa có video để xét duyệt. Hãy thêm dữ liệu tại Radar hoặc nhập Facebook Reels.')
        else:
            st.subheader('Chi tiết & kiểm duyệt')
            st.caption('Đổi video đang xét duyệt tại tab Bảng xếp hạng.')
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
                            diag.capture('Radar')
                            st.error(str(exc))

    with ideas_tab:
        if selected is None:
            st.info('Chọn một video ở tab Bảng xếp hạng để đề xuất ý tưởng mới.')
        else:
            st.caption('AI chỉ dùng tiêu đề, chủ đề và tên kênh. Cấu hình Ollama tại Cài đặt.')
            if st.button('✨ Đề xuất ý tưởng TikTok gốc', key=f"ai_{selected['id']}",
                         use_container_width=True):
                with st.spinner('AI đang viết ý tưởng từ tiêu đề/chủ đề...'):
                    started = time.monotonic()
                    try:
                        st.session_state['idea_result'] = (selected['id'], suggest_original_idea(selected))
                    except Exception as exc:
                        diag.capture('Ollama', endpoint='/api/generate', method='POST', timeout=180,
                                     ms=round((time.monotonic()-started)*1000))
                        st.error('Không kết nối được Ollama. Mở Chẩn đoán hệ thống để kiểm tra.')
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
                        diag.capture('Content Queue')
                        st.error(str(exc))

    with guide_tab:
        st.markdown('**Điểm cao không đồng nghĩa được phép đăng lại video.** '
                    'Hệ thống xem xét tốc độ tăng, gia tốc, mức tương tác, độ mới '
                    'và độ phù hợp làm chuỗi nội dung.')
        st.markdown('**Tin cậy thấp:** lượt xem/giờ có thể chỉ là ước tính từ ngày đăng. '
                    '**Có tăng trưởng đo được:** đã thu thập ít nhất hai lần đủ xa nhau.')
        st.markdown('**Trạng thái “Chưa tìm thấy” trên TikTok:** chỉ cho biết chưa phát hiện '
                    'trong phạm vi đã kiểm tra, không chứng minh video chưa tồn tại.')


def queue_page(db) -> None:
    hero('Content Queue · Hàng đợi TikTok',
         'Từ ý tưởng gốc đến đăng bằng Android. Không tự động đăng hoặc sử dụng video nguồn.',
         '02 / Quản lý sản xuất')
    selected_summary = st.empty()
    list_tab, edit_tab, new_tab = st.tabs(
        ['📋 Danh sách', '✏️ Chi tiết & tiến độ', '＋ Thêm ý tưởng'])
    item = None
    with list_tab:
        items = list_queue_items(db)
        k1, k2, k3 = st.columns(3)
        k1.metric('Tổng ý tưởng', len(items))
        k2.metric('Chưa đăng', sum(q['status'] != 'posted' for q in items))
        k3.metric('Đã đăng · tự xác nhận', sum(q['status'] == 'posted' for q in items))
        if not items:
            st.info('Chưa có ý tưởng. Mở tab Thêm ý tưởng hoặc chọn một video trong Radar.')
        else:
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
            if not visible:
                st.info('Chưa có ý tưởng ở trạng thái này. Hãy đổi bộ lọc.')
    if item is not None:
        selected_summary.text(f'Đang chọn: #{item["id"]} · {item["title"][:120]}')
    with edit_tab:
        if item is None:
            st.info('Chọn một ý tưởng trong tab Danh sách để cập nhật tiến độ.')
        else:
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
                        diag.capture('Content Queue')
                        st.error(str(exc))
            st.caption('Chỉ đánh dấu Đã chuyển Android sau khi chuyển MP4 thành công tại trang Đăng qua Android.')

    with new_tab:
        with st.form('new_queue_item'):
            title = st.text_input('Tên ý tưởng / video mới')
            topic = st.text_input('Chủ đề / series', value='general')
            if st.form_submit_button('Thêm vào hàng đợi', type='primary'):
                try:
                    create_queue_item(db, title, topic)
                    st.toast('Đã thêm ý tưởng', icon='✅')
                    st.rerun()
                except ValueError as exc:
                    diag.capture('Content Queue')
                    st.error(str(exc))


def reels_page(db) -> None:
    hero('Nhập dữ liệu Facebook Reels',
         'Thêm dữ liệu hợp lệ theo từng mốc thời gian để đo đà tăng trưởng.', '02 / Nguồn dữ liệu')
    import_tab, guide_tab = st.tabs(['📥 Nhập CSV', 'ℹ️ Hướng dẫn & CSV mẫu'])
    with import_tab:
        st.info('Facebook không được quét toàn nền tảng trong MVP. Chỉ nhập dữ liệu bạn có quyền truy cập.')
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
                    diag.capture('Facebook CSV')
                    st.error(f'CSV không hợp lệ: {exc}')
    with guide_tab:
        st.markdown('**Quy trình:** lấy mẫu CSV → điền video có nguồn → cập nhật lại lượt xem '
                    'sau vài giờ → tải CSV mới để đo tốc độ tăng.')
        sample = ('id,url,title,creator,published_at,views,likes,comments,shares,observed_at,topic\n'
                  'example_001,https://www.facebook.com/reel/123456789,Video mau,Trang mau,2026-12-23T08:00:00+07:00,12000,210,15,30,2026-12-23T12:00:00+07:00,humor\n')
        st.download_button('⬇️ Tải CSV mẫu Facebook Reels', sample.encode('utf-8-sig'),
                           file_name='reels_example.csv', mime='text/csv')
        st.markdown('**Cột bắt buộc:** `id`, `url`, `title`, `creator`, `published_at`, `views`. '
                    'URL dùng HTTPS của Facebook hoặc fb.watch; số lượt xem không âm.')
        st.markdown('**Mốc đo:** giữ nguyên `id` cho cùng video và ghi `observed_at` mỗi lần đo. '
                    'Ngày giờ nên theo ISO-8601, ví dụ `2026-12-24T09:00:00+07:00`. '
                    'Các cột tương tác được để trống khi chưa có dữ liệu.')


def performance_page() -> None:
    hero('Hiệu quả tăng follower TikTok',
         'Theo dõi follower trên mỗi 1.000 lượt xem, thay vì chỉ tối ưu view.',
         '03 / Phân tích chuyển đổi')
    import_tab, overview_tab, videos_tab = st.tabs(
        ['📥 Nhập CSV & hướng dẫn', '📊 Theo chủ đề', '🎞️ Từng video'])
    details = by_topic = overall = None
    with import_tab:
        st.caption('CSV phải là số liệu của kênh TikTok bạn quản lý; báo cáo chỉ xử lý cục bộ.')
        sample = ('video_url,topic,views,new_follows,profile_visits\n'
                  'https://www.tiktok.com/@example/video/123,thu_cung,10000,42,230\n')
        st.download_button('⬇️ Tải CSV mẫu TikTok', sample.encode('utf-8-sig'),
                           file_name='tiktok_performance_example.csv', mime='text/csv')
        uploaded = st.file_uploader('Chọn bảng hiệu suất TikTok CSV', type=['csv'], key='tt_csv')
        with st.expander('Cách chuẩn bị số liệu'):
            st.markdown('Điền đủ năm cột của CSV mẫu; các số liệu không được âm. '
                        '`new_follows` là follower được ghi nhận từ video, '
                        'không phải tổng follower của toàn kênh. '
                        'Dùng số liệu có cùng khoảng đo để so sánh giữa các video.')
            st.caption('CSV chỉ dùng trong phiên làm việc này, chưa lưu lịch sử vào cơ sở dữ liệu.')
        if uploaded is None:
            st.info('Tải CSV mẫu, điền số liệu và tải lên. Kết quả nằm ở hai tab bên cạnh.')
        else:
            try:
                raw = pd.read_csv(io.BytesIO(uploaded.getvalue()))
                details, by_topic, overall = performance_report(raw)
                st.success(f'Đã đọc {len(details)} video. Mở tab Theo chủ đề hoặc Từng video để xem.')
            except (ValueError, KeyError, pd.errors.ParserError) as exc:
                diag.capture('TikTok Analytics')
                st.error(f'Không đọc được số liệu: {exc}')
    with overview_tab:
        if details is None:
            st.info('Hãy tải CSV hợp lệ tại tab Nhập CSV & hướng dẫn.')
        else:
            k1, k2, k3 = st.columns(3)
            k1.metric('Follow / 1.000 view', overall)
            k2.metric('Tổng follower mới', f"{int(details['new_follows'].sum()):,}")
            k3.metric('Số video đã nhập', len(details))
            st.subheader('Chủ đề mang lại follower')
            st.bar_chart(by_topic.set_index('topic')['follows_per_1000_views'],
                         x_label='Chủ đề', y_label='Follow / 1.000 view')
            st.dataframe(by_topic, hide_index=True, use_container_width=True)
    with videos_tab:
        if details is None:
            st.info('Hãy tải CSV hợp lệ tại tab Nhập CSV & hướng dẫn.')
        else:
            st.dataframe(details, hide_index=True, use_container_width=True, height=400)


def android_page(db) -> None:
    hero('Chuyển video sang Android',
         'Máy tính chuẩn bị nội dung · điện thoại thực hiện bước đăng TikTok.',
         '04 / Xuất bản an toàn')
    connection_tab, transfer_tab, after_tab = st.tabs(
        ['1 · Kết nối', '2 · Chuyển video', '3 · Sau khi chuyển'])
    with connection_tab:
        st.markdown('1. Kết nối điện thoại bằng **cáp USB truyền dữ liệu**.\n'
                    '2. Bật **Tùy chọn nhà phát triển → Gỡ lỗi USB / USB debugging**.\n'
                    '3. Mở khóa điện thoại và xác nhận cho phép máy tính này gỡ lỗi.\n'
                    '4. Bấm **Kiểm tra kết nối Android**, rồi chuyển sang tab Chuyển video.')
        st.caption('Trình khởi động đã chuẩn bị ADB. Nếu cần đổi đường dẫn, mở Cài đặt. '
                   'Không cần chạy tệp kiểm tra riêng.')
        if st.button('Kiểm tra kết nối Android', key='check_android_connection', type='primary'):
            try:
                device = connected_device()
                st.session_state['android_connection_result'] = (True, device.model)
            except AndroidDeviceError as exc:
                diag.capture('Android')
                st.session_state['android_connection_result'] = (False, str(exc))
        status = st.session_state.get('android_connection_result')
        if status:
            connected, message = status
            if connected:
                st.success(f'Lần kiểm tra gần nhất: đã nhận điện thoại {message}.')
            else:
                st.warning(f'Lần kiểm tra gần nhất: chưa kết nối Android qua ADB. {message}')
            st.caption('Kiểm tra lại sau khi thay cáp hoặc thiết bị. Kết nối được kiểm tra lại khi chuyển file.')
        else:
            st.info('Chưa kiểm tra kết nối trong phiên này.')
    with transfer_tab:
        st.caption('Chọn MP4 bạn có quyền sử dụng. Sau khi chuyển, mở tab Sau khi chuyển để đăng bằng điện thoại.')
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
                    diag.capture('Android')
                    st.error(f'Không thể chuyển video: {exc}')
                finally:
                    if temp_path:
                        temp_path.unlink(missing_ok=True)
    with after_tab:
        st.subheader('Hoàn tất trên điện thoại')
        if st.session_state.get('last_transfer_path'):
            st.code(st.session_state['last_transfer_path'], language='text')
            st.caption('TikTok → + → Tải lên → Movies/ViralHunter → kiểm tra nội dung → bạn nhấn Đăng.')
        if not st.session_state.get('last_transfer_path'):
            st.info('Chưa có tệp được chuyển trong phiên này. Nếu video đã ở trên điện thoại, bạn có thể mở TikTok.')
        if st.button('📱 Mở ứng dụng TikTok trên điện thoại (không tự đăng)'):
            try:
                st.info(open_tiktok_on_phone())
            except AndroidDeviceError as exc:
                diag.capture('Android')
                st.error(f'Chưa thể mở TikTok: {exc}')
        st.caption('Hệ thống không điều khiển nút Đăng và không xác nhận video đã được xuất bản.')
        st.caption('Sau khi tự đăng thành công, mở Content Queue → Chi tiết & tiến độ, '
                   'chọn Đã đăng và lưu link TikTok của video.')


diag.SESSION.set(st.session_state.setdefault('diag_session', diag.uuid4().hex))
diag.OP.set(diag.uuid4().hex)
try:
    config = load_settings()
except (OSError, UnicodeError):
    diag.capture('Cấu hình')
    config = {'YOUTUBE_API_KEY': ''}
    st.error('Không đọc được .env. Kiểm tra quyền đọc và mã hóa UTF-8.')

with st.sidebar:
    st.markdown('<div class="vh-brand">VIRAL HUNTER AI</div><div class="vh-brand-sub">TREND INTELLIGENCE · VIỆT NAM</div>', unsafe_allow_html=True)
    st.divider()
    page = st.radio('Điều hướng',
                    ['📈 Radar xu hướng', '📥 Nhập Facebook Reels',
                     '🎬 Content Queue', '🎯 Phân tích TikTok', '📱 Đăng qua Android',
                     '⚙️ Cài đặt', '🩺 Chẩn đoán hệ thống', '🚨 Trung tâm lỗi'], key='navigation', label_visibility='collapsed')
    st.divider()
    st.caption('**Quy trình:** Radar → Content Queue → Chuyển Android → Xác nhận đăng.')
    st.caption('Ứng dụng chạy trên máy của bạn; không tự đăng TikTok.')
    st.caption('KẾT NỐI HỆ THỐNG')
    if configured_youtube_key(config['YOUTUBE_API_KEY']):
        st.success('YouTube · Đã cấu hình key')
    else:
        st.warning('YouTube · Chưa cấu hình key')
    if page != '⚙️ Cài đặt':
        st.button('⚙️ Mở cài đặt', use_container_width=True,
                  on_click=lambda: st.session_state.update(navigation='⚙️ Cài đặt'))

with diag.monitor(page):
    if page == '🩺 Chẩn đoán hệ thống':
        from diagnostics_page import render
        render()
    elif page == '🚨 Trung tâm lỗi':
        from diagnostics_page import render_errors
        render_errors()
    elif page == '⚙️ Cài đặt':
        render_settings_page()
    elif page == '🎯 Phân tích TikTok':
        performance_page()
    else:
        connection = connect()
        try:
            initialize(connection)
            if page == '📈 Radar xu hướng':
                radar_page(connection)
            elif page == '📥 Nhập Facebook Reels':
                reels_page(connection)
            elif page == '🎬 Content Queue':
                queue_page(connection)
            else:
                android_page(connection)
        finally:
            connection.close()

st.divider()
st.caption('Viral Hunter AI • Chỉ nghiên cứu xu hướng. Video gốc cần được sở hữu hoặc cấp quyền; '
           'kết quả đối chiếu TikTok không bảo đảm tìm thấy mọi bản trùng.')
