"""Local daily planner. Only files in the opted-in outbox may be published."""
import hashlib
import json
import logging
import time
from datetime import datetime, timedelta
from urllib.parse import urlsplit

import requests
from dotenv import dotenv_values

from core import HOME, VN_TIME, connect, initialize, utc_now, _confirm_post
from app_settings import load_settings

OUTBOX = HOME / 'media' / 'approved'
GRAPH = 'https://graph.facebook.com/v23.0'
TT = 'https://open.tiktokapis.com/v2/post/publish/'


def token(platform, channel):
    key = 'AGENT_' + platform.upper() + '_' + channel.upper().replace('.', '_')
    return dotenv_values(HOME / '.env', interpolate=False).get(key, '')


def files():
    if not OUTBOX.is_dir():
        return {}
    result = {}
    for path in sorted(OUTBOX.glob('*.mp4')):
        if path.is_symlink() or not path.is_file() or time.time() - path.stat().st_mtime < 60:
            continue
        if not 0 < path.stat().st_size <= 200 * 1024**2:
            continue
        with path.open('rb') as stream:
            if stream.read(12)[4:8] != b'ftyp':
                continue
            stream.seek(0)
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        result.setdefault(digest, path.name)
    return result


def choose(topic, names):
    cfg = load_settings()
    prompt = ('Chọn một video phù hợp nhất với kênh. Chỉ dựa trên tên tệp. '
              'Trả JSON {"index": số thứ tự từ 0}. Chủ đề: ' + topic +
              '\nDanh sách: ' + json.dumps(names, ensure_ascii=False))
    try:
        response = requests.post(cfg['OLLAMA_URL'], json=dict(model=cfg['OLLAMA_MODEL'],
                                 prompt=prompt, stream=False, format='json'), timeout=25)
        response.raise_for_status()
        index = json.loads(response.json()['response'])['index']
        if type(index) is int and 0 <= index < len(names):
            return names[index], 'Ollama'
    except (requests.RequestException, ValueError, KeyError, TypeError):
        pass
    return names[0], 'Theo tên tệp'


def reserve(db, c, due, digest, name, method):
    platform, channel = c['platform'], c['channel']
    with db:
        db.execute('BEGIN IMMEDIATE')
        if not db.execute('SELECT 1 FROM agent_channels WHERE enabled=1 AND platform=? AND channel=? AND topic=? AND clock=?',
                          (platform, channel, c['topic'], c['clock'])).fetchone():
            return
        if db.execute("SELECT 1 FROM agent_jobs WHERE platform=? AND channel=? AND (due=? OR state!='done')",
                      (platform, channel, due)).fetchone():
            return
        if db.execute('SELECT 1 FROM publications WHERE platform=? AND digest=?',
                      (platform, digest)).fetchone():
            return
        other = db.execute('SELECT item_id FROM publications WHERE digest=?', (digest,)).fetchone()
        caption = name[:-4].replace('_', ' ')[:150]
        now = utc_now()
        item = other[0] if other else db.execute("""
            INSERT INTO content_queue(title,topic,caption,status,created_at,updated_at)
            VALUES(?,?,?,'ready',?,?)""", (caption, c['topic'], caption, now, now)).lastrowid
        db.execute('INSERT INTO publications(item_id,platform,channel,digest) VALUES(?,?,?,?)',
                   (item, platform, channel, digest))
        db.execute("""INSERT INTO agent_jobs(platform,channel,due,item_id,filename,digest,caption,state,method)
                      VALUES(?,?,?,?,?,?,?,?,?)""", (platform, channel, due, item, name, digest, caption,
                      'review' if platform == 'tiktok' else 'planned', method))


def plan(db, now):
    pool = None
    for c in db.execute("""SELECT c.* FROM agent_channels c WHERE enabled=1
            ORDER BY (SELECT count(*) FROM agent_jobs j WHERE j.platform=c.platform
                      AND j.channel=c.channel AND j.state='done'), clock, channel""").fetchall():
        hour, minute = map(int, c['clock'].split(':'))
        due = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if due < now:
            due += timedelta(days=1)
        if db.execute("SELECT 1 FROM agent_jobs WHERE platform=? AND channel=? AND state IN ('planned','review','sending','processing','check')",
                      (c['platform'], c['channel'])).fetchone():
            continue
        if pool is None:
            pool = files()
        used = {r[0] for r in db.execute('SELECT digest FROM publications WHERE platform=?', (c['platform'],))}
        choices = {n: d for d, n in pool.items() if d not in used and c['topic'].casefold() in n.casefold()}
        if choices:
            name, method = choose(c['topic'], list(choices)[:80])
            reserve(db, c, due.isoformat(), choices[name], name, method)


def api(url, secret, method='POST', **kwargs):
    response = requests.request(method, url, headers={'Authorization': 'Bearer ' + secret},
                                timeout=60, allow_redirects=False, **kwargs)
    response.raise_for_status()
    obj = response.json()
    if url.startswith(TT):
        if obj['error']['code'] != 'ok':
            raise ValueError('TikTok')
        return obj['data']
    return obj


def creator(secret, channel):
    info = api(TT + 'creator_info/query/', secret, json={})
    if info['creator_username'].casefold() != channel.casefold():
        raise ValueError('Sai tài khoản')
    return info


def publish(job, secret, data):
    size = len(data)
    if job['platform'] == 'facebook':
        endpoint = GRAPH + '/' + job['channel'] + '/video_reels'
        start = api(endpoint, secret, data={'upload_phase': 'start'})
        url = start['upload_url']
        if urlsplit(url).hostname != 'rupload.facebook.com' or not url.startswith('https://'):
            raise ValueError('Upload host')
        response = requests.post(url, data=data, headers={'Authorization': 'OAuth ' + secret,
                                 'offset': '0', 'file_size': str(size)}, timeout=240, allow_redirects=False)
        response.raise_for_status()
        if not response.json()['success']:
            raise ValueError('Upload')
        remote = start['video_id']
        if not api(endpoint, secret, data=dict(upload_phase='finish', video_id=remote,
                   video_state='PUBLISHED', description=job['caption']))['success']:
            raise ValueError('Finish')
        return remote
    info = creator(secret, job['channel'])
    if job['privacy'] not in info['privacy_level_options']:
        raise ValueError('Privacy')
    chunk = min(size, 32 * 1024**2)
    count = size // chunk
    start = api(TT + 'video/init/', secret, json={
        'post_info': dict(title=job['caption'], privacy_level=job['privacy'],
                          disable_comment=True, disable_duet=True, disable_stitch=True),
        'source_info': dict(source='FILE_UPLOAD', video_size=size, chunk_size=chunk, total_chunk_count=count)})
    for i in range(count):
        left, right = i * chunk, size if i == count - 1 else (i + 1) * chunk
        response = requests.put(start['upload_url'], data=data[left:right], timeout=180,
                                headers={'Content-Type': 'video/mp4', 'Content-Range': f'bytes {left}-{right-1}/{size}'})
        response.raise_for_status()
    return start['publish_id']


def status(job, secret):
    if job['platform'] == 'facebook':
        info = api(GRAPH + '/' + job['remote'], secret, 'GET', params={'fields': 'status,permalink_url'})
        phase = info['status']['publishing_phase']['status']
        if phase in ('complete', 'published') or info['status']['publishing_phase'].get('publish_status') == 'published':
            return info['permalink_url']
        if phase == 'error':
            raise ValueError('Facebook')
    else:
        info = api(TT + 'status/fetch/', secret, json={'publish_id': job['remote']})
        if info['status'] == 'FAILED':
            raise ValueError('TikTok')
        ids = info.get('publicaly_available_post_id') or info.get('publicly_available_post_id')
        if info['status'] == 'PUBLISH_COMPLETE' and ids:
            return f"https://www.tiktok.com/@{job['channel']}/video/{ids[0]}"
        if info['status'] == 'PUBLISH_COMPLETE':
            raise ValueError('No public URL')


def tick(db, now):
    HOME.joinpath('local_data').mkdir(exist_ok=True)
    HOME.joinpath('local_data', 'agent.heartbeat').touch()
    # Never publish a backlog all at once after downtime or a delayed approval.
    with db:
        for late in db.execute("""SELECT * FROM agent_jobs WHERE state IN ('planned','review')
                                AND due<?""", ((now - timedelta(minutes=10)).isoformat(),)).fetchall():
            due = datetime.fromisoformat(late['due'])
            while due < now:
                due += timedelta(days=1)
            db.execute("UPDATE agent_jobs SET due=? WHERE id=? AND state IN ('planned','review')",
                       (due.isoformat(), late['id']))
        db.execute("UPDATE agent_jobs SET state='check' WHERE state='sending' AND due<?",
                   ((now - timedelta(hours=1)).isoformat(),))
    jobs = db.execute("""SELECT j.* FROM agent_jobs j JOIN agent_channels c USING(platform,channel)
        JOIN publications p USING(item_id,platform,channel)
        WHERE c.enabled=1 AND p.url='' AND j.state IN ('planned','processing') AND j.due<=?""",
        (now.isoformat(),)).fetchall()
    for job in jobs:
        secret = token(job['platform'], job['channel'])
        if not secret:
            continue
        if job['state'] == 'processing':
            try:
                url = status(job, secret)
                if url:
                    with db:
                        _confirm_post(db, job['item_id'], job['platform'], url)
                        db.execute("UPDATE agent_jobs SET state='done' WHERE id=?", (job['id'],))
            except requests.RequestException:
                continue
            except (KeyError, ValueError, TypeError):
                with db:
                    db.execute("UPDATE agent_jobs SET state='check' WHERE id=? AND state='processing'", (job['id'],))
            continue
        with db:
            if not db.execute("""UPDATE agent_jobs SET state='sending' WHERE id=? AND state='planned' AND due=?
                AND EXISTS(SELECT 1 FROM agent_channels c WHERE c.platform=agent_jobs.platform
                AND c.channel=agent_jobs.channel AND c.enabled=1)""", (job['id'], job['due'])).rowcount:
                continue
        try:
            path = OUTBOX / job['filename']
            if path.is_symlink() or path.stat().st_size > 200 * 1024**2:
                raise ValueError('File')
            data = path.read_bytes()
            if hashlib.sha256(data).hexdigest() != job['digest']:
                raise ValueError('File changed')
            remote = publish(job, secret, data)
        except (requests.RequestException, OSError, KeyError, ValueError, TypeError):
            with db:
                db.execute("UPDATE agent_jobs SET state='check' WHERE id=?", (job['id'],))
        else:
            with db:
                db.execute("UPDATE agent_jobs SET state='processing', remote=? WHERE id=?", (remote, job['id']))
    plan(db, now)


if __name__ == '__main__':
    db = connect()
    initialize(db)
    while True:
        try:
            tick(db, datetime.now(VN_TIME))
        except Exception as exc:
            db.rollback()
            logging.error('Agent: %s', type(exc).__name__)
        time.sleep(60)
