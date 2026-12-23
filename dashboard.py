"""Streamlit dashboard with manual editorial and rights review."""
from __future__ import annotations

import csv
import io
import tempfile
from pathlib import Path
from urllib.parse import quote
import pandas as pd
import streamlit as st
from core import connect, initialize, update_review
from scoring import compute_cards
from import_reels import import_rows
from ai_ideas import suggest_original_idea
from android_publisher import connected_device, stage_video, open_tiktok_on_phone, AndroidDeviceError

st.set_page_config(page_title='Viral Hunter AI',layout='wide',page_icon=':mag:')
st.title('Viral Hunter AI')
st.caption('Trend research for Vietnam. A high score is not a license to reuse a video.')

db=connect();initialize(db)
tab1,tab2,tab3,tab4=st.tabs(['Radar','Import Facebook Reels','TikTok performance','Android TikTok handoff'])

with tab1:
    top=st.columns([1,1,1])
    with top[0]: max_age=st.selectbox('Published in last', [24,72,168],index=1,format_func=lambda h:f'{h} hours')
    with top[1]:platform=st.selectbox('Platform',['both','youtube','facebook'])
    with top[2]:min_score=st.slider('Minimum viral score',0,100,0,5)
    items=[r for r in compute_cards(db,max_age_h=max_age) if r['score']>=min_score
           and (platform=='both' or r['platform']==platform)]
    st.metric('Tracked candidates',len(items))
    st.warning('YouTube entries are short-duration candidates, not verified Shorts. No-match on TikTok never proves absence. Reuse requires permission.')
    if items:
        view=[]
        for r in items:
            view.append({
                'ID':r['id'],'Platform':r['platform'], 'Title':r['title'][:85],
                'Score':r['score'],'Confidence':r['confidence'],
                'Views':r['views'],'Views/hour':r['vph'],
                'Samples':r['snapshots'],'Age (h)':r['age_hours'],
                'Rights':r['rights_status'],'TikTok':r['tiktok_status'],
                'Format':r['format_label'],'URL':r['url']})
        df=pd.DataFrame(view)
        st.dataframe(df,hide_index=True,use_container_width=True,
                     column_config={'URL':st.column_config.LinkColumn('Source URL')})
        st.download_button('Export ranked CSV',df.to_csv(index=False).encode('utf-8-sig'),
                           file_name='viral_candidates.csv',mime='text/csv')
        choice=st.selectbox('Select candidate for review',items,format_func=lambda r:f'#{r["id"]} / {r["score"]} - {r["title"][:75]}')
        st.markdown(f'**Source:** {choice["url"]}')
        st.caption(f'Method: {choice["method"]}; sampled {choice["snapshots"]} time(s). '
                   f'Confidence {choice["confidence"]:.0%}; views/h {choice["vph"]:,}.')
        title_query=quote(choice['title'][:85])
        st.link_button('Search this title on TikTok',f'https://www.tiktok.com/search?q={title_query}')
        with st.form('review'):
            rights=['unknown','requested','licensed','owned','denied','idea_only']
            tik=['not_checked','no_match_found','possible_match','match_found']
            col1,col2=st.columns(2)
            with col1:
                rights_status=st.selectbox('Rights review',rights,index=rights.index(choice['rights_status']))
                rights_evidence=st.text_input('Permission / license evidence link or record',choice['rights_evidence'])
                follow_fit=st.slider('Editorial follow potential (1-5)',1,5,int(choice['follow_fit']))
            with col2:
                tik_status=st.selectbox('TikTok similarity status',tik,index=tik.index(choice['tiktok_status']))
                tik_url=st.text_input('Potential TikTok match URL',choice['tiktok_match_url'])
                topic=st.text_input('Series / category',choice['topic'])
            notes=st.text_area('Editorial notes',choice['notes'])
            if st.form_submit_button('Save editorial review'):
                try:
                    update_review(db,choice['id'],rights_status,rights_evidence,
                                  tik_status,tik_url,follow_fit,notes,topic)
                    st.success('Review saved. Refresh the page to see changed rankings.')
                except ValueError as exc:st.error(str(exc))
        if choice['rights_status'] in ('owned','licensed'):
            st.success('Rights status recorded as approved; verify the authorized scope before using any source material.')
        elif choice['rights_status']=='idea_only':
            st.info('Use only the general trend as inspiration. Film or create a new work independently.')
        else:
            st.error('No reuse approval recorded. Do not republish or edit source footage.')
        if st.button('Generate an ORIGINAL TikTok concept via local Ollama'):
            with st.spinner('Generating a new concept from title/metadata only...'):
                try:st.markdown(suggest_original_idea(choice))
                except Exception as e:st.error(f'Local AI unavailable: {e}. Install Ollama and pull the configured model.')
    else:
        st.info('No candidates yet. Configure a YouTube API key and run youtube_collector.py, or import a Facebook Reels CSV.')

with tab2:
    st.subheader('Import Facebook Reels observations')
    st.write('Only enter metadata you are authorized to access. Import a second CSV later with new observed_at to measure growth.')
    sample=('id,url,title,creator,published_at,views,likes,comments,shares,observed_at,topic\n'
            'example_001,https://www.facebook.com/reel/123456789,Example title,Example page,2026-12-23T08:00:00+07:00,12000,210,15,30,2026-12-23T12:00:00+07:00,humor\n')
    st.download_button('Download sample CSV',sample.encode('utf-8-sig'),file_name='reels_example.csv')
    uploaded=st.file_uploader('Select Facebook Reels CSV',type='csv')
    if uploaded is not None and st.button('Import CSV'):
        try:
            content=io.StringIO(uploaded.getvalue().decode('utf-8-sig'))
            success,errors=import_rows(db,csv.DictReader(content))
            st.success(f'{success} snapshots imported.')
            for error in errors[:20]:st.error(error)
        except Exception as exc:st.error(str(exc))

with tab3:
    st.subheader('TikTok follower conversion')
    st.write('Import your own TikTok analytics manually: video_url,topic,views,new_follows,profile_visits')
    sample='video_url,topic,views,new_follows,profile_visits\nhttps://www.tiktok.com/@example/video/123,animals,10000,42,230\n'
    st.download_button('Download performance CSV template',sample.encode('utf-8-sig'),file_name='tiktok_performance_example.csv')
    upload=st.file_uploader('TikTok performance CSV',type='csv')
    if upload is not None:
        try:
            df=pd.read_csv(upload)
            for column in ['views','new_follows','profile_visits']:
                df[column]=pd.to_numeric(df[column],errors='coerce').fillna(0)
            df['follows_per_1000_views']=(1000*df['new_follows']/df['views'].clip(lower=1)).round(2)
            st.dataframe(df,use_container_width=True,hide_index=True)
            grouped=df.groupby('topic',as_index=False)[['views','new_follows','profile_visits']].sum()
            grouped['follows_per_1000_views']=(1000*grouped['new_follows']/grouped['views'].clip(lower=1)).round(2)
            st.dataframe(grouped.sort_values('follows_per_1000_views',ascending=False),hide_index=True)
            st.metric('Overall follows / 1,000 views',round(1000*df['new_follows'].sum()/max(1,df['views'].sum()),2))
        except Exception as exc:st.error(f'Invalid CSV: {exc}')

with tab4:
    st.subheader('Chuyển video sang Android để đăng TikTok')
    st.info('Máy tính chỉ chuyển video gốc/đã cấp phép sang điện thoại. BẠN trực tiếp kiểm tra và nhấn Đăng trong ứng dụng TikTok trên Android. Không tự động chạm nút Đăng.')
    try:
        device = connected_device()
        st.success(f'Đã kết nối: {device.model} (serial: {device.serial})')
    except AndroidDeviceError as exc:
        st.warning(f'Chưa kết nối qua ADB: {exc}')
        st.caption('Cài Android SDK Platform Tools; bật USB debugging, kết nối bằng cáp dữ liệu và chấp nhận kết nối trên màn hình điện thoại.')

    with st.form('android_handoff'):
        up = st.file_uploader('Chọn file MP4 do bạn sở hữu hoặc có quyền đăng', type=['mp4'], key='phone_mp4')
        caption = st.text_area('Mô tả / hashtag (được chuyển sang file .txt trên điện thoại)', max_chars=4000)
        rights = st.selectbox('Cơ sở quyền sử dụng', ['owned','licensed'],format_func=lambda v:'Video tôi sở hữu / tự tạo' if v=='owned' else 'Video đã được cấp phép bằng văn bản')
        evidence = st.text_input('Tham chiếu giấy phép (bắt buộc với licensed)')
        verified = st.checkbox('Tôi xác nhận đã kiểm tra quyền hình ảnh, âm thanh và có quyền đăng video này.')
        submit = st.form_submit_button('Chuyển video sang điện thoại Android',type='primary')
    if submit:
        if not up:
            st.error('Bạn chưa chọn video MP4.')
        elif not verified:
            st.error('Cần xác nhận quyền sử dụng trước khi chuyển video.')
        else:
            temp_path = None
            try:
                with tempfile.NamedTemporaryFile(prefix='vh_upload_',suffix='.mp4',delete=False) as temp:
                    temp_path=Path(temp.name)
                    temp.write(up.getbuffer())
                with st.spinner('Đang chuyển video qua USB...'):
                    result=stage_video(temp_path,caption=caption,rights_status=rights,
                                       evidence=evidence,original_name=up.name)
                st.success('Đã chuyển video sang điện thoại! Đây KHÔNG phải xác nhận đã đăng TikTok.')
                st.code(result['remote_video'])
                st.write('Trên điện thoại: mở TikTok → + → Tải lên → chọn video trong Movies/ViralHunter → xem lại → nhấn Đăng.')
                st.caption('Nếu TikTok chưa hiện video, mở Trình quản lý tệp và tìm trong Bộ nhớ trong > Movies > ViralHunter. Chờ hệ thống quét thư viện hoặc mở lại ứng dụng.')
            except (AndroidDeviceError,ValueError) as exc:
                st.error(str(exc))
            finally:
                if temp_path:
                    temp_path.unlink(missing_ok=True)

    if st.button('Mở TikTok trên điện thoại (không tự đăng)',key='open_tiktok_android'):
        try:
            st.info(open_tiktok_on_phone())
        except AndroidDeviceError as exc:
            st.error(str(exc))

st.caption('This MVP does not download videos, scrape logged-in services, guarantee TikTok matches or post automatically. Android handoff transfers only authorized local MP4 files; publication requires an explicit user action in TikTok.')
db.close()
