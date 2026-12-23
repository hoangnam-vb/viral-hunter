"""Transparent heuristic scoring: not a platform ranking score or performance promise."""
from __future__ import annotations

import math
import statistics
from collections import defaultdict
from datetime import datetime, timezone


def dtparse(text):
    return datetime.fromisoformat(text.replace('Z', '+00:00')).astimezone(timezone.utc)


def clamp(value, lo=0.0, hi=1.0):
    return max(lo, min(hi, value))


def compute_cards(db, max_age_h=168, now=None):
    now = now or datetime.now(timezone.utc)
    videos = [dict(r) for r in db.execute('SELECT * FROM videos')]
    rows = [dict(r) for r in db.execute('SELECT * FROM snapshots ORDER BY observed_at ASC, id ASC')]
    shots = defaultdict(list)
    for r in rows:
        shots[r['video_id']].append(r)

    channel_baselines = defaultdict(list)
    for v in videos:
        h = shots[v['id']]
        if not h:
            continue
        age = max((dtparse(h[-1]['observed_at']) - dtparse(v['published_at'])).total_seconds()/3600, 0.5)
        if 12 <= age <= 168:
            channel_baselines[(v['platform'], v['channel_id'])].append((v['id'], h[-1]['views']/age))

    cards = []
    for v in videos:
        h = shots[v['id']]
        if not h:
            continue
        age_h = max((now - dtparse(v['published_at'])).total_seconds()/3600, 0)
        if age_h > max_age_h:
            continue
        latest = h[-1]
        latest_obs = dtparse(latest['observed_at'])
        effective_age = max((latest_obs - dtparse(v['published_at'])).total_seconds()/3600, 0.5)
        vph = latest['views']/effective_age
        measured = False
        accel_value = 0.5
        observed_hours = 0
        if len(h) >= 2:
            a, b = h[-2], h[-1]
            observed_hours = (dtparse(b['observed_at']) - dtparse(a['observed_at'])).total_seconds()/3600
            if observed_hours >= 0.5:
                vph = max(0, b['views']-a['views'])/observed_hours
                measured = True
        if measured and len(h) >= 3:
            a, b, c = h[-3:]
            d1 = (dtparse(b['observed_at']) - dtparse(a['observed_at'])).total_seconds()/3600
            d2 = (dtparse(c['observed_at']) - dtparse(b['observed_at'])).total_seconds()/3600
            if d1 >= 0.5 and d2 >= 0.5:
                prev = max(1, (b['views']-a['views'])/d1)
                recent = max(1, (c['views']-b['views'])/d2)
                accel_value = clamp(0.5 + 0.20*math.log2(recent/prev))

        velocity = clamp(math.log1p(max(0,vph))/math.log1p(20000))
        peers = [val for row_id,val in channel_baselines[(v['platform'], v['channel_id'])]
                 if row_id != v['id']]
        has_baseline = len(peers) >= 3 and bool(v['channel_id'])
        if has_baseline:
            lift_ratio = vph/max(1,statistics.median(peers))
            lift = clamp(0.5 + 0.22*math.log2(max(.01, lift_ratio)))
        else:
            lift_ratio = None
            lift = .5
        has_engagement = latest['likes'] is not None and latest['comments'] is not None
        if has_engagement:
            weighted_engagement = (latest['likes'] + 3*latest['comments'])/max(100,latest['views'])
            engagement = clamp(weighted_engagement/0.08)
        else:
            weighted_engagement = None
            engagement = .5
        freshness = math.exp(-age_h/72)
        follow_fit = clamp((int(v['follow_fit'])-1)/4)
        score = 100*(.28*velocity + .16*accel_value + .15*lift + .14*engagement
                     + .12*freshness + .15*follow_fit)
        confidence = .30 + (.24 if measured else 0) + (.14 if measured and len(h)>=3 else 0) \
                     + (.12 if has_baseline else 0) + (.12 if has_engagement else 0) \
                     + (.08 if v['duration_seconds'] is not None else 0)
        cards.append({**v, 'score':round(score,1), 'confidence':round(min(confidence,1),2),
                      'age_hours':round(age_h,1), 'views':latest['views'],
                      'likes':latest['likes'], 'comments':latest['comments'],
                      'shares':latest['shares'], 'vph':round(vph),
                      'method':'observed_delta' if measured else 'estimated_since_publication',
                      'accel':round(accel_value,2), 'lift_ratio':round(lift_ratio,2) if lift_ratio else None,
                      'engagement_ratio':round(weighted_engagement,4) if weighted_engagement is not None else None,
                      'snapshots':len(h), 'observed_hours':round(observed_hours,2),
                      'reuse_allowed':v['rights_status'] in ('owned','licensed'),
                      'create_original_only':v['rights_status']=='idea_only'})
    return sorted(cards, key=lambda r:(r['score']*r['confidence'],r['score']), reverse=True)
