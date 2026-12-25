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
    from core import (VN_TIME, connect, initialize, update_review, create_queue_item,
                      list_queue_items, update_queue_item, schedule_video, confirm_post, transfer_to_channel)
    from import_reels import import_rows
    from scoring import compute_cards
    from settings_page import render_settings_page
    from ui_helpers import (PLATFORM_LABELS, RIGHTS_LABELS, TIKTOK_LABELS,
                            candidate_rows, filter_candidates, performance_report,
                            summary_counts, validated_link)

st.set_page_config(page_title='Viral Hunter AI | Radar xu hướng', page_icon='📡',
                   layout='wide', initial_sidebar_state='auto')

# All HTML/CSS here is static. Never interpolate untrusted titles, URLs or notes.
st.markdown('''
<style>
.block-container {max-width:1440px;padding:4rem 4% 2rem}
[data-testid="stHeader"] {background:#f6f7fc}
[data-testid="stSidebar"] {background:#16182f;color:white}
[data-testid="stSidebar"] :is(p,small,label,button) {color:#d4d6ee!important}
[data-testid="stSidebar"] hr {border-color:#343650;margin:.45rem 0}
[data-testid="stSidebar"] [role=radiogroup] {gap:5px}
[data-testid="stSidebar"] [role=radiogroup] label {
    max-width:none;width:100%;padding:12px;border-radius:10px;cursor:pointer;position:relative}
[data-testid="stSidebar"] [role=radiogroup] label>div:first-child,
[data-testid="stSidebar"] [role=radiogroup] label>span+div>div:first-child {
    position:absolute;opacity:0}
[data-testid="stSidebar"] [role=radiogroup] label:hover {background:#272944}
[data-testid="stSidebar"] [role=radiogroup] label:has(:checked) {background:#6446de}
[data-testid="stSidebar"] label:has(:checked) p {color:white!important;font-weight:600}
[data-testid="stSidebar"] label:has(:focus-visible) {outline:2px solid white}
[data-testid="stSidebar"] [role=radiogroup] p {display:flex;align-items:center;gap:12px}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {opacity:1;color:#ccd0e9}
[data-testid="stSidebar"] [role=radiogroup] {align-items:stretch}
.vh-brand {display:flex;align-items:center;gap:11px;color:white;font-size:22px;font-weight:750}
.vh-brand b {color:#baaaff;font-size:14px}
.vh-brand svg {background:#7254ef;border-radius:11px;padding:6px}
.vh-hero {border-radius:20px;padding:26px 30px;color:white;position:relative;overflow:hidden;margin-bottom:16px;
    background:linear-gradient(110deg,#262157,#4732a4 62%,#7955ee)}
.vh-hero svg {position:absolute;right:0;top:0;height:100%;max-width:38%}
.vh-hero h1 {color:white;font-size:2rem;letter-spacing:-.025em;padding:8px 0}
.vh-hero p {color:#ebe8ff;margin:0;font-size:15px;max-width:67%}
.vh-badge {font-size:12px;letter-spacing:.14em;font-weight:700;text-transform:uppercase;color:#ddd6ff}
.vh-badge:before {content:"";display:inline-block;background:#64efce;width:8px;height:8px;
    border-radius:100%;margin-right:10px;box-shadow:0 0 0 4px #64efce22}
[data-testid="stMetric"],[data-testid="stForm"],.st-key-filters,.st-key-start {
    background:white;border:1px solid #e4e5f0;border-radius:15px;padding:16px 19px;
    box-shadow:0 3px 8px #24205205}
[data-testid="stMetricLabel"] p {color:#545972;font-weight:550}
[data-testid="stMetricValue"] {font-weight:700;font-variant-numeric:tabular-nums}
.st-key-summary [data-testid="stMetricLabel"] span[role=img] {
    color:var(--accent);padding:6px;background:color-mix(in srgb,var(--accent) 10%,white);
    border-radius:9px;margin-right:6px}
.st-key-summary [data-testid="stColumn"]:nth-child(1) {--accent:#6948dd}
.st-key-summary [data-testid="stColumn"]:nth-child(2) {--accent:#df6808}
.st-key-summary [data-testid="stColumn"]:nth-child(3) {--accent:#00866b}
.st-key-summary [data-testid="stColumn"]:nth-child(4) {--accent:#3471dd}
.stButton button[kind="primary"] {background:#6446de;border-color:#6446de;color:white}
.stButton button[kind="primary"]:hover {background:#5035be}
[role="tab"][aria-selected="true"] {color:#6446de}
[data-baseweb="tab-highlight"] {background:#6446de}
[data-baseweb="tab-list"] {gap:24px}
[data-baseweb="tab"] p {font-weight:600}
[data-baseweb="tab-panel"] {padding-top:18px}
.stButton button,.stDownloadButton button,.stLinkButton a {border-radius:10px;min-height:42px}
.st-key-start {text-align:left;padding:25px}
.st-key-start h3 {padding:0;font-size:1.25rem}
@media(max-width:768px) {
    .block-container {padding:3.8rem .9rem 2rem}
    .vh-hero {padding:18px}
    .vh-hero h1 {font-size:1.5rem}
    .vh-hero p {max-width:none;font-size:14px}
    .vh-hero svg {opacity:.22}
    .st-key-summary [data-testid="stColumn"] {min-width:45%;flex:1 1 45%}
    [data-testid="stMetric"] {padding:10px}
    [data-testid="stMetricLabel"] p {font-size:12px}
    [data-baseweb="tab-list"] {gap:15px}
}
</style>
''', unsafe_allow_html=True)


QUEUE_LABELS = {'idea': 'Ý tưởng', 'production': 'Đang sản xuất',
                'ready': 'Sẵn sàng', 'transferred': 'Đã chuyển Android',
                'posted': 'Đã đăng (tự xác nhận)'}


def hero(title: str, subtitle: str, tag: str) -> None:
    # Values are static strings from the call sites below.
    st.markdown(f'''<div class="vh-hero"><svg viewBox="0 0 360 160" aria-hidden="true">
      <defs><linearGradient id="beam"><stop stop-color="#affff3" stop-opacity=".05"/>
      <stop offset="1" stop-color="#affff3" stop-opacity=".7"/></linearGradient></defs>
      <g transform="translate(202 80)" fill="none" stroke="#ffffff42">
      <circle r="32"/><circle r="60"/><circle r="88"/><circle r="116"/><circle r="144"/>
      <path d="M-158 0H158M0 -80V80M-80 -80L80 80M-80 80L80 -80"/>
      <path d="M0 0L43 -109A117 117 0 0 1 115 -22Z" fill="url(#beam)" stroke="none"/>
      <path d="M0 0L115 -22" stroke="#98ffec" stroke-width="2"/>
      <g fill="#76ffe3" stroke="#76ffe344" stroke-width="9">
      <circle r="6"/><circle cx="74" cy="-45" r="5"/><circle cx="-54" cy="26" r="4"/></g>
      <g fill="white"><circle cx="-80" cy="-37" r="4"/><circle cx="45" cy="39" r="4"/>
      <circle cx="112" cy="30" r="3"/><circle cx="-108" cy="44" r="3"/></g></g></svg>
      <span class="vh-badge">{tag}</span>
      <h1>{title}</h1><p>{subtitle}</p></div>''', unsafe_allow_html=True)


def safe_source_button(label: str, url: str, hosts=()) -> None:
    checked = validated_link(url, hosts)
    if checked:
        st.link_button(label, checked, use_container_width=True)
    else:
        st.caption('Liên kết nguồn chưa hợp lệ; không thể mở trực tiếp.')


def reset_filters():
    for name in ('keyword', 'age', 'platform', 'min_score', 'confidence', 'rights'):
        st.session_state.pop('radar_' + name, None)


def radar_page(db):
    hero('Radar xu hướng',
         'Tìm video tăng trưởng nhanh trên YouTube Shorts và Facebook Reels.',
         'Khám phá · Việt Nam')
    summary = st.container(key='summary')
    selected_summary = st.empty()
    table_tab, review_tab, ideas_tab, guide_tab = st.tabs(
        [':material/leaderboard: Bảng xếp hạng', ':material/fact_check: Kiểm duyệt',
         ':material/auto_awesome: Ý tưởng mới', ':material/help: Hướng dẫn'])
    selected = None
    with table_tab:
        with st.container(key="filters"):
            c1, c2, c3, c4 = st.columns([1.6, 1, 1, 1], gap='small')
            with c1:
                keyword = st.text_input('Tìm video, kênh hoặc chủ đề', key='radar_keyword', placeholder='Ví dụ: thú cưng, hài hước...')
            with c2:
                age = st.selectbox('Đăng trong', [24, 72, 168], key='radar_age', index=1,
                                   format_func=lambda hours: f'{hours} giờ gần đây')
            with c3:
                platform = st.selectbox('Nền tảng', ['all', 'youtube', 'facebook'], key='radar_platform',
                                        format_func=lambda value: {'all': 'Tất cả',
                                            'youtube': 'YouTube', 'facebook': 'Facebook'}[value])
            with c4:
                min_score = st.selectbox('Điểm tối thiểu', [0, 45, 65, 80], key='radar_min_score', index=0,
                                         format_func=lambda value: f'Từ {value} điểm')
            advanced, reset = st.columns([3, 1])
            with advanced.expander('Bộ lọc nâng cao', icon=':material/tune:'):
                f1, f2 = st.columns(2)
                with f1:
                    confidence = st.selectbox('Độ tin cậy', ['all', 'measured', 'high'], key='radar_confidence',
                                              format_func=lambda value: {'all': 'Tất cả dữ liệu',
                                                  'measured': 'Đã đo tăng trưởng',
                                                  'high': 'Tin cậy ≥70%'}[value])
                with f2:
                    rights = st.selectbox('Tình trạng bản quyền', ['all', *RIGHTS_LABELS], key='radar_rights',
                                          format_func=lambda value: 'Tất cả quyền' if value == 'all'
                                          else RIGHTS_LABELS[value])
            reset.button('Đặt lại', icon=':material/restart_alt:', on_click=reset_filters,
                         use_container_width=True)

        all_cards = compute_cards(db, max_age_h=age)
        cards = filter_candidates(all_cards, keyword=keyword, platform=platform,
                                  rights=rights, confidence=confidence, min_score=min_score)
        stats = summary_counts(cards)
        a, b, c, d = summary.columns(4, gap='small')
        a.metric(':material/video_library: Video phù hợp', stats['total'])
        b.metric(':material/local_fire_department: Từ 65 điểm', stats['promising'])
        c.metric(':material/trending_up: Đã đo tăng trưởng', stats['measured'])
        d.metric(':material/shield: Cần xác minh quyền', stats['rights_pending'])

        if not cards:
            with st.container(key='start'):
                if all_cards:
                    st.subheader('Không có video khớp với bộ lọc')
                    st.write('Thử từ khóa khác hoặc đặt lại bộ lọc.')
                else:
                    st.subheader('Chưa có video trong khoảng thời gian này')
                    st.write('Chọn khoảng thời gian dài hơn hoặc thêm dữ liệu từ một trong hai nguồn.')
                    left, right = st.columns(2)
                    left.button('Cài đặt quét YouTube', icon=':material/play_circle:', type='primary',
                                use_container_width=True,
                                on_click=lambda: st.session_state.update(navigation='⚙️ Cài đặt'))
                    right.button('Nhập Facebook Reels', icon=':material/upload_file:',
                                 use_container_width=True,
                                 on_click=lambda: st.session_state.update(navigation='📥 Nhập Facebook Reels'))
        else:
            st.caption('Điểm viral là ước tính, không bảo đảm lên xu hướng trên TikTok. '
                       'Facebook và YouTube có cách tính lượt xem khác nhau.')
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


def source_library(db):
    cards = compute_cards(db, max_age_h=float('inf'))
    if not cards:
        st.info('Chưa có video. Quét YouTube trong Cài đặt hoặc thêm dữ liệu Facebook Reels.')
        return
    st.caption('Dữ liệu từ Radar, cập nhật khi mở màn hình. Lượt xem thuộc nền tảng nguồn.')
    keyword = st.text_input('Tìm trong kho video', placeholder='Tiêu đề, kênh hoặc chủ đề')
    cards = filter_candidates(cards, keyword=keyword)
    if not cards:
        st.info('Không tìm thấy video phù hợp.')
        return
    queued = {q['source_video_id']: q for q in list_queue_items(db)}
    rows = candidate_rows(cards)
    for row in rows:
        item = queued.get(row['ID'])
        row['Hàng đợi'] = QUEUE_LABELS[item['status']] if item else 'Chưa chọn'
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True,
                 column_order=['Tiêu đề', 'Nguồn', 'Lượt xem', 'Điểm', 'Hàng đợi', 'Kênh',
                               'View/giờ', 'Quyền sử dụng', 'URL'],
                 column_config={'URL': st.column_config.LinkColumn('Nguồn video', display_text='Mở')})
    available = {c['id']: c for c in cards if c['id'] not in queued}
    if available:
        source = st.selectbox('Chọn video để tạo ý tưởng', list(available),
                              format_func=lambda i: f"#{i} · {available[i]['title']}")
        if st.button('Thêm vào Content Queue', icon=':material/add:'):
            card = available[source]
            try:
                create_queue_item(db, card['title'], card['topic'], source)
            except ValueError as exc:
                st.warning(str(exc))
            else:
                st.rerun()
    else:
        st.caption('Tất cả video đang hiển thị đã có trong Content Queue.')


def channel_panel(db, item, publications):
    st.subheader('Phân kênh')
    st.caption('Mỗi video chỉ dùng một lần trên mỗi nền tảng. Kiểm tra đúng kênh trước khi lưu.')
    if item['status'] not in ('ready', 'transferred', 'posted'):
        st.info('Lưu trạng thái Sẵn sàng để chọn kênh.')
        return
    for column, (platform, label) in zip(st.columns(2), [('facebook', 'Facebook'), ('tiktok', 'TikTok')]):
        key = f"{item['id']}_{platform}"
        entry = publications.get((item['id'], platform))
        with column:
            st.markdown(f'**{label}**')
            if entry:
                st.text(entry['channel'])
                if entry['posted_at'] and not entry['url']:
                    st.success('Đã xác minh qua hồ sơ Android · chưa có link')
                    continue
                if entry['url']:
                    safe_source_button('Đã đăng · Xem bài', entry['url'])
                    continue
                if db.execute('SELECT 1 FROM agent_jobs WHERE item_id=? AND platform=?',
                              (item['id'], platform)).fetchone():
                    st.info('Đang quản lý tại Agent đăng video.')
                    continue
                st.caption('Đã chuyển Android' if entry['sent'] else 'Đã phân kênh')
                with st.form('confirm_' + key):
                    url = st.text_input(f'Link bài {label} đã đăng')
                    if st.form_submit_button(f'Xác nhận đã đăng {label}'):
                        try:
                            confirm_post(db, item['id'], platform, url)
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))
            else:
                channels = sorted({r['channel'] for r in publications.values()
                                   if r['platform'] == platform and r['digest']})
                with st.form('assign_' + key):
                    channel = st.selectbox(f'Kênh {label}', channels, index=None,
                                           accept_new_options=True, placeholder='Chọn hoặc nhập tên kênh')
                    video = st.file_uploader('MP4 để kiểm tra trùng', type=['mp4'], key='file_' + key)
                    if st.form_submit_button(f'Phân kênh {label}'):
                        try:
                            schedule_video(db, item['id'], platform, channel or '',
                                           video.getbuffer() if video else None)
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))


def history_page(db):
    hero('Lịch sử đăng video', 'Xem các bài đã xác nhận theo từng kênh, mới nhất trước.',
         'TikTok · Facebook Reels')
    networks = {'tiktok': 'TikTok', 'facebook': 'Facebook Reels'}
    platform = st.radio('Nền tảng đăng', list(networks), format_func=networks.get, horizontal=True)
    channels = [r['channel'] for r in db.execute("""
        SELECT DISTINCT channel FROM publications
        WHERE platform=? AND digest IS NOT NULL ORDER BY channel COLLATE NOCASE
    """, (platform,))]
    if db.execute('SELECT 1 FROM publications WHERE platform=? AND digest IS NULL',
                  (platform,)).fetchone():
        channels.append('')
    if not channels:
        st.info('Chưa có kênh trên nền tảng này. Mở Content Queue → Chi tiết & tiến độ → Phân kênh.')
        return
    channel = st.selectbox('Kênh đăng', channels, key=f'history_{platform}',
                           format_func=lambda name: name or 'Bài cũ chưa rõ kênh')
    if not channel:
        st.caption('Các bài cũ chưa có tên kênh. Thời gian hiển thị là lần cập nhật đã lưu.')
    rows = db.execute("""
        SELECT p.item_id, p.posted_at, p.url, p.digest, q.title, q.topic
        FROM publications p JOIN content_queue q ON q.id=p.item_id
        WHERE p.platform=? AND p.posted_at IS NOT NULL
          AND CASE WHEN p.digest IS NULL THEN '' ELSE p.channel END = ?
        ORDER BY p.posted_at DESC, p.item_id DESC
    """, (platform, channel)).fetchall()
    if not rows:
        st.info('Kênh này chưa có bài được xác nhận. Sau khi đăng, lưu link bài trong Phân kênh.')
        return
    st.subheader(f'{len(rows)} video đã đăng')
    st.caption('Giờ Việt Nam (UTC+7) · Bài xác minh trên Android có thể chưa có link.')
    data = pd.DataFrame([{
        'Video': row['title'],
        'Xác nhận lúc' if channel else 'Cập nhật lúc':
            pd.Timestamp(row['posted_at']).tz_convert(VN_TIME).strftime('%d/%m/%Y %H:%M'),
        'Bài đăng': row['url'], 'Chủ đề': row['topic'], 'ID': row['item_id'],
    } for row in rows])
    st.dataframe(data, hide_index=True, width='stretch', column_config={
        'Bài đăng': st.column_config.LinkColumn('Bài đăng', display_text='Mở bài'),
    })


def queue_page(db) -> None:
    hero('Content Queue · Facebook & TikTok',
         'Từ ý tưởng gốc đến đăng bằng Android. Đặt lịch tự động tại Agent đăng video.',
         '02 / Quản lý sản xuất')
    selected_summary = st.empty()
    list_tab, edit_tab, new_tab, library = st.tabs(
        ['📋 Danh sách', '✏️ Chi tiết & tiến độ', '＋ Thêm ý tưởng', 'Kho video đã quét'])
    with library:
        source_library(db)
    item = None
    with list_tab:
        items = list_queue_items(db)
        publications = {(r['item_id'], r['platform']): r for r in db.execute('SELECT * FROM publications')}
        k1, k2, k3 = st.columns(3)
        k1.metric('Tổng ý tưởng', len(items))
        k2.metric('Đã đăng Facebook', sum(bool(r['url']) for r in publications.values() if r['platform'] == 'facebook'))
        k3.metric('Đã đăng TikTok', sum(q['status'] == 'posted' for q in items))
        if not items:
            st.info('Chọn video trong tab Kho video đã quét hoặc mở Thêm ý tưởng.')
        else:
            filter_status = st.selectbox('Lọc trạng thái', ['all', *QUEUE_LABELS],
                                         format_func=lambda s: 'Tất cả' if s == 'all' else QUEUE_LABELS[s])
            visible = [q for q in items if filter_status == 'all' or q['status'] == filter_status]
            df = pd.DataFrame([{
                'ID': q['id'], 'Ý tưởng': q['title'], 'Series': q['topic'],
                'Trạng thái': QUEUE_LABELS[q['status']],
                **{name: (('Đã đăng · ' if entry['posted_at'] else 'Đã phân · ') + entry['channel']
                          if (entry := publications.get((q['id'], network))) else 'Chưa phân')
                   for network, name in [('facebook', 'Facebook'), ('tiktok', 'TikTok')]},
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
                options = ['posted'] if item['status'] == 'posted' else ['idea', 'production', 'ready']
                if item['status'] == 'transferred':
                    options.append('transferred')
                status = st.selectbox('Trạng thái', options, index=options.index(item['status']),
                                      format_func=lambda s: QUEUE_LABELS[s])
                if st.form_submit_button('Lưu tiến độ', type='primary'):
                    try:
                        update_queue_item(db, item['id'], title=title, topic=topic,
                                          caption=caption, status=status, tiktok_url=item['tiktok_url'])
                        st.toast('Đã lưu tiến độ', icon='✅')
                        st.rerun()
                    except ValueError as exc:
                        diag.capture('Content Queue')
                        st.error(str(exc))
            channel_panel(db, item, publications)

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
    hero('Kho video & Facebook Reels',
         'Video đã quét tự xuất hiện ở đây. CSV chỉ dùng để bổ sung dữ liệu Facebook bên ngoài.', '02 / Nguồn dữ liệu')
    library, import_tab, guide_tab = st.tabs(
        ['Kho video đã quét', 'Bổ sung Reels từ CSV', 'Hướng dẫn & CSV mẫu'])
    with library:
        source_library(db)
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


def performance_page(db) -> None:
    hero('Hiệu quả tăng follower TikTok',
         'Theo dõi follower trên mỗi 1.000 lượt xem, thay vì chỉ tối ưu view.',
         '03 / Phân tích chuyển đổi')
    library, entry, overview_tab, videos_tab, import_tab = st.tabs(
        ['Kho video đã quét', 'TikTok đã đăng', 'Theo chủ đề', 'Từng video', 'CSV tùy chọn'])
    with library:
        source_library(db)
    with entry:
        posted = {q['tiktok_url']: q for q in list_queue_items(db) if q['status'] == 'posted' and q['tiktok_url']}
        if not posted:
            st.info('Đánh dấu Đã đăng và lưu link TikTok trong Content Queue để nhập số liệu tại đây.')
        else:
            url = st.selectbox('Video TikTok', list(posted),
                               format_func=lambda u: f"#{posted[u]['id']} · {posted[u]['title']}")
            safe_source_button('Mở bài đăng', url)
            st.caption('Nhập số liệu tổng từ TikTok. Lưu lại sẽ thay thế số liệu cũ của bài đăng.')
            saved = db.execute('SELECT * FROM tiktok_metrics WHERE video_url=?', (url,)).fetchone()
            with st.form(f"metrics_{url}"):
                values = [st.number_input(label, min_value=0, value=saved[col] if saved else 0,
                                          key=f'{url}_{col}')
                          for col, label in [('views', 'Lượt xem TikTok'), ('new_follows', 'Follower mới'),
                                             ('profile_visits', 'Lượt vào hồ sơ')]]
                if st.form_submit_button('Lưu số liệu TikTok'):
                    db.execute('INSERT OR REPLACE INTO tiktok_metrics '
                               '(video_url, views, new_follows, profile_visits) VALUES (?,?,?,?)',
                               (url, *values))
                    db.commit()
                    st.success('Đã lưu. Xem kết quả trong Theo chủ đề và Từng video.')
    details = by_topic = overall = None
    records = [dict(row, topic=posted[row['video_url']]['topic'])
               for row in db.execute('SELECT * FROM tiktok_metrics') if row['video_url'] in posted]
    if records:
        details, by_topic, overall = performance_report(pd.DataFrame(records))
    csv_loaded = False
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
        if uploaded is not None:
            try:
                raw = pd.read_csv(io.BytesIO(uploaded.getvalue()))
                details, by_topic, overall = performance_report(raw)
                csv_loaded = True
                st.success(f'Đã đọc {len(details)} video. Mở tab Theo chủ đề hoặc Từng video để xem.')
            except (ValueError, KeyError, pd.errors.ParserError) as exc:
                diag.capture('TikTok Analytics')
                st.error(f'Không đọc được số liệu: {exc}')
    if csv_loaded:
        for tab in (overview_tab, videos_tab):
            tab.caption('Đang xem báo cáo CSV. Gỡ tệp để trở về số liệu đã lưu.')
    with overview_tab:
        if details is None:
            st.info('Chưa có số liệu. Mở TikTok đã đăng để nhập trực tiếp.')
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
            st.info('Chưa có số liệu. Mở TikTok đã đăng để nhập trực tiếp.')
        else:
            st.dataframe(details, hide_index=True, use_container_width=True, height=400)


def android_page(db) -> None:
    hero('Chuyển video sang Android',
         'Máy tính chuẩn bị nội dung · điện thoại thực hiện bước đăng TikTok.',
         '04 / Xuất bản an toàn')
    connection_tab, transfer_tab, after_tab, library = st.tabs(
        ['1 · Kết nối', '2 · Chuyển video', '3 · Sau khi chuyển', 'Kho video đã quét'])
    with library:
        st.caption('Kho lưu thông tin và liên kết nguồn. Để chuyển sang Android, chọn tệp MP4 của bạn.')
        source_library(db)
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
        from tiktok_phone import marker
        st.caption('Chọn MP4 bạn có quyền sử dụng. Sau khi chuyển, mở tab Sau khi chuyển để đăng bằng điện thoại.')
        targets = {(r['item_id'], r['platform']): r for r in db.execute("""
            SELECT p.*, q.title, q.caption FROM publications p JOIN content_queue q ON q.id=p.item_id
            WHERE NOT EXISTS(SELECT 1 FROM agent_jobs j WHERE j.item_id=p.item_id AND j.platform=p.platform) AND p.sent=0 AND p.url='' AND q.status IN ('ready','transferred','posted')""")}
        target = st.selectbox('Video và kênh nhận', list(targets),
                              format_func=lambda k: f"#{k[0]} · {k[1]} · {targets[k]['channel']} · {targets[k]['title']}")
        if not targets:
            st.info('Chưa có lượt chuyển mới. Mở Content Queue → Chi tiết & tiến độ → Phân kênh.')
        if target and target[1] == 'tiktok':
            st.info('Giữ mã này trong caption khi đăng để agent tự kiểm tra hồ sơ · ' + marker(targets[target]['digest']))
        with st.form(f'android_handoff_{target}', border=True):
            st.markdown('**Chuẩn bị gói chuyển sang điện thoại**')
            video = st.file_uploader('Video MP4 do bạn sở hữu hoặc đã được cấp phép',
                                     type=['mp4'], key=f'phone_mp4_{target}')
            caption = st.text_area('Caption / hashtag', max_chars=4000,
                                   value=targets[target]['caption'] if target else '',
                                   key=f'phone_caption_{target}',
                                   placeholder='Mô tả ngắn, lời kêu gọi theo dõi, hashtag phù hợp...')
            rights = st.radio('Cơ sở quyền sử dụng', ['owned', 'licensed'], horizontal=True,
                              format_func=lambda v: 'Tôi sở hữu' if v == 'owned' else 'Được cấp phép')
            evidence = st.text_input('Bằng chứng / tham chiếu quyền sử dụng',
                                      help='Bắt buộc nếu video được cấp phép.')
            verified = st.checkbox('Tôi đã kiểm tra quyền hình ảnh, âm thanh và có quyền đăng video.')
            send = st.form_submit_button('Chuyển video sang Android', type='primary', disabled=not target,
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
                    if target[1] == 'tiktok':
                        caption += ' ' + marker(targets[target]['digest'])
                    with st.spinner('Đang chuyển dữ liệu qua USB...'):
                        result = transfer_to_channel(
                            db, *target, video.getbuffer(),
                            lambda: stage_video(temp_path, caption=caption, rights_status=rights,
                                                evidence=evidence, original_name=video.name))
                    st.session_state['last_transfer_path'] = result['remote_video']
                    st.session_state['last_channel'] = f"{target[1]} · {targets[target]['channel']}"
                    st.rerun()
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
            st.text(st.session_state.get('last_channel', ''))
            st.caption('Kiểm tra đúng kênh trên điện thoại, chọn video trong Movies/ViralHunter rồi tự nhấn Đăng.')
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
                   'xác nhận link bài đăng tại Phân kênh.')


diag.SESSION.set(st.session_state.setdefault('diag_session', diag.uuid4().hex))
diag.OP.set(diag.uuid4().hex)
try:
    config = load_settings()
except (OSError, UnicodeError):
    diag.capture('Cấu hình')
    config = {'YOUTUBE_API_KEY': ''}
    st.error('Không đọc được .env. Kiểm tra quyền đọc và mã hóa UTF-8.')

with st.sidebar:
    st.markdown('''<div class="vh-brand"><svg width="38" height="38" viewBox="0 0 24 24"
      fill="none" stroke="white" stroke-width="2" stroke-linecap="round">
      <circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="5"/>
      <path d="M12 12L22 2"/></svg>Viral Hunter <b>AI</b></div>''', unsafe_allow_html=True)
    st.divider()
    icons = ['radar', 'upload_file', 'movie', 'schedule', 'history', 'monitoring', 'smartphone',
             'settings', 'vital_signs', 'bug_report']
    pages = ['📈 Radar xu hướng', '📥 Nhập Facebook Reels', '🎬 Content Queue', '🤖 Agent đăng video', '🕘 Lịch sử đăng',
             '🎯 Phân tích TikTok', '📱 Đăng qua Android', '⚙️ Cài đặt',
             '🩺 Chẩn đoán hệ thống', '🚨 Trung tâm lỗi']
    page = st.radio('Điều hướng', pages, key='navigation', label_visibility='collapsed',
                    format_func=lambda item: f":material/{icons[pages.index(item)]}: {item.split(' ', 1)[1]}")
    st.divider()
    if configured_youtube_key(config['YOUTUBE_API_KEY']):
        st.caption(':green[●] YouTube · Đã cấu hình')
    else:
        st.caption(':orange[●] YouTube · Chưa có khóa API')
    st.caption('Dữ liệu lưu trên máy của bạn. Quản lý lịch trong Agent đăng video.')

with diag.monitor(page):
    if page == '🩺 Chẩn đoán hệ thống':
        from diagnostics_page import render
        render()
    elif page == '🚨 Trung tâm lỗi':
        from diagnostics_page import render_errors
        render_errors()
    elif page == '⚙️ Cài đặt':
        render_settings_page()
    else:
        connection = connect()
        try:
            initialize(connection)
            if page == '🎯 Phân tích TikTok':
                performance_page(connection)
            elif page == '📈 Radar xu hướng':
                radar_page(connection)
            elif page == '📥 Nhập Facebook Reels':
                reels_page(connection)
            elif page == '🎬 Content Queue':
                queue_page(connection)
            elif page == '🤖 Agent đăng video':
                from agent_page import render
                render(connection)
            elif page == '🕘 Lịch sử đăng':
                history_page(connection)
            else:
                android_page(connection)
        finally:
            connection.close()

st.divider()
st.caption('Viral Hunter AI • Video gốc cần được sở hữu hoặc cấp quyền; '
           'kết quả đối chiếu TikTok không bảo đảm tìm thấy mọi bản trùng.')
