"""YouTube API v3 official endpoints; no video download or scraping."""
from __future__ import annotations

import diagnostics as diag
import argparse
import time
import re
import sys
from datetime import datetime, timedelta, timezone
import requests
from app_settings import configured_youtube_key, load_settings, youtube_error_message
from core import connect, initialize, upsert_video, add_snapshot

API = 'https://www.googleapis.com/youtube/v3'
QUERIES = [
    'h\u00e0i h\u01b0\u1edbc t\u00ecnh hu\u1ed1ng', 'th\u00fa c\u01b0ng h\u00e0i h\u01b0\u1edbc',
    'chuy\u1ec7n l\u1ea1 c\u00f3 th\u1eadt', 'm\u1eb9o v\u1eb7t cu\u1ed9c s\u1ed1ng',
    '\u1ea9m th\u1ef1c \u0111\u01b0\u1eddng ph\u1ed1', 'th\u1eed th\u00e1ch b\u1ea5t ng\u1edd',
    'kh\u00e1m ph\u00e1 th\u00fa v\u1ecb', 'c\u00e2u chuy\u1ec7n c\u1ea3m \u0111\u1ed9ng'
]


def get(session, url, params):
    endpoint = next((path for path in ('/search','/videos','/videos:batchGetStats')
                     if url == API + path), '')
    info = dict(endpoint='/youtube/v3' + endpoint, method='GET', timeout=25)
    start = time.monotonic()
    try:
        resp = session.get(url, params=params, timeout=25, allow_redirects=False)
    except requests.RequestException as exc:
        diag.event('YouTube', exc=exc, ms=round((time.monotonic()-start)*1000), **info)
        raise RuntimeError('Không kết nối được YouTube. Kiểm tra mạng rồi thử lại.') from None
    info.update(ms=round((time.monotonic()-start)*1000), **diag.response_info(resp))
    if resp.status_code != 200:
        message = youtube_error_message(resp)
        diag.event('YouTube', message=message, **info)
        raise RuntimeError(message)
    try:
        return resp.json()
    except ValueError as exc:
        diag.event('YouTube', 'INVALID_JSON', exc=exc, **info)
        raise RuntimeError('YouTube trả dữ liệu không hợp lệ. Vui lòng thử lại.') from None


def duration_seconds(value):
    m = re.fullmatch(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', value or '')
    if not m: return None
    h, mins, seconds = (int(x or 0) for x in m.groups())
    return 3600*h+60*mins+seconds


def chunks(values, size=50):
    for i in range(0, len(values), size):
        yield values[i:i+size]


def discover(session, key, hours, max_terms):
    since = (datetime.now(timezone.utc)-timedelta(hours=hours)).isoformat(timespec='seconds').replace('+00:00','Z')
    found = {}
    terms = QUERIES[:max_terms]
    order = 'date' if (datetime.now(timezone.utc).hour // 3) % 2 == 0 else 'viewCount'
    for index, term in enumerate(terms, 1):
        data = get(session, API+'/search', {
            'key':key, 'part':'snippet', 'fields':'items(id(videoId))', 'type':'video', 'q':term, 'regionCode':'VN',
            'relevanceLanguage':'vi', 'publishedAfter':since, 'videoDuration':'short',
            'order':order, 'maxResults':50, 'safeSearch':'moderate'
        })
        for result in data.get('items', []):
            video_id = result.get('id',{}).get('videoId')
            if video_id: found[video_id] = term
        print(f'Search {index}/{len(terms)} ({order}): {len(data.get("items", []))} candidates')
    return found


def fetch_videos(session, key, ids):
    out=[]
    for batch in chunks(ids):
        data=get(session,API+'/videos', {
            'key':key,'part':'snippet,statistics,contentDetails','id':','.join(batch),
            'fields':'items(id,snippet(title,channelId,channelTitle,publishedAt),statistics(viewCount,likeCount,commentCount),contentDetails(duration))'
        })
        out.extend(data.get('items', []))
    return out


def refresh_statistics(session, key, ids):
    """Batch Get Stats added in 2026. Fallback to videos.list for compatibility."""
    out=[]
    for batch in chunks(ids):
        try:
            data=get(session,API+'/videos:batchGetStats',{
                'key':key, 'part':'statistics', 'id':','.join(batch)
            })
            out.extend(data.get('items', []))
        except RuntimeError:
            print('Batch endpoint not accessible; using videos.list fallback.',file=sys.stderr)
            data=get(session,API+'/videos',{'key':key,'part':'statistics','id':','.join(batch)})
            out.extend(data.get('items', []))
    return out


def run(key, db, mode='both', max_terms=8):
    s=requests.Session()
    seen=set()
    newcount=0
    if mode in ('both','discover'):
        ids=discover(s,key,72,max_terms)
        for item in fetch_videos(s,key,list(ids.keys())):
            dur=duration_seconds(item.get('contentDetails',{}).get('duration'))
            if dur is None or not 1 <= dur <= 180:
                continue
            vid=item['id']
            sn=item.get('snippet',{})
            rid=upsert_video(db, platform='youtube',external_id=vid,
                url=f'https://www.youtube.com/watch?v={vid}', title=sn.get('title',''),
                channel_id=sn.get('channelId',''),channel_title=sn.get('channelTitle',''),
                published_at=sn.get('publishedAt'),duration_seconds=dur,
                format_label='short_candidate_unverified')
            stats=item.get('statistics',{})
            add_snapshot(db,rid, int(stats.get('viewCount',0)),
                stats.get('likeCount'),stats.get('commentCount'))
            seen.add(vid);newcount+=1
        db.commit()
    refresh_ids=[r['external_id'] for r in db.execute('''SELECT external_id FROM videos
      WHERE platform='youtube' AND published_at >= ? ORDER BY published_at DESC LIMIT 500''',
      ((datetime.now(timezone.utc)-timedelta(days=7)).isoformat(timespec='seconds'),))]
    if mode in ('both','refresh'):
        to_refresh=[vid for vid in refresh_ids if vid not in seen]
        # Limit to 500 active videos per scan; only public statistics are retrieved.
        for item in refresh_statistics(s,key,to_refresh):
            row=db.execute('SELECT id FROM videos WHERE platform=? AND external_id=?',('youtube',item['id'])).fetchone()
            if not row:continue
            st=item.get('statistics',{})
            add_snapshot(db,row['id'],int(st.get('viewCount',0)),st.get('likeCount'),st.get('commentCount'))
        db.commit()
    print(f'Finished: {newcount} candidates recorded, {len(refresh_ids)} tracked videos in scope.')
    return newcount


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--mode',choices=['discover','refresh','both'],default='both')
    p.add_argument('--max-terms',type=int,default=8)
    p.add_argument('--operation', help=argparse.SUPPRESS)
    args=p.parse_args()
    if args.operation and re.fullmatch('[a-f0-9]{32}', args.operation):
        diag.OP.set(args.operation)
    key=load_settings()['YOUTUBE_API_KEY']
    if not configured_youtube_key(key):
        diag.event('YouTube', 'API_NOT_CONFIGURED')
        raise SystemExit('Chưa có YouTube API key hợp lệ. Mở Cài đặt → YouTube API trong phần mềm để nhập và kiểm tra key.')
    db=connect();initialize(db)
    count = run(key,db,args.mode,max(0,min(8,args.max_terms)))
    # Public API metadata/statistics may be retained only within the policy window.
    # Remove all YouTube records older than 30 days and their snapshots.
    cutoff=(datetime.now(timezone.utc)-timedelta(days=30)).isoformat(timespec='seconds')
    db.execute("DELETE FROM snapshots WHERE video_id IN (SELECT id FROM videos WHERE platform='youtube') AND observed_at < ?", (cutoff,))
    db.execute("DELETE FROM videos WHERE platform='youtube' AND discovered_at < ?", (cutoff,))
    db.commit()
    db.close()
    diag.event('YouTube', 'SCAN_DONE', f'Quét xong. Ghi nhận {count} video phù hợp.', level='INFO')

if __name__ == '__main__':
    with diag.monitor('youtube_collector'):
        main()
