"""Local persistence for metadata and user-supplied, licensed observations only."""
from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone, timedelta
from pathlib import Path
from dotenv import load_dotenv

HOME = Path(__file__).resolve().parent
load_dotenv(HOME / '.env')
DB_PATH = Path(os.getenv('DB_PATH', str(HOME / 'viral_hunter.db')))
VN_TIME = timezone(timedelta(hours=7))


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec='microseconds')


def normalize_time(value, assume_tz=VN_TIME):
    if not value:
        return utc_now()
    dt = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=assume_tz)
    return dt.astimezone(timezone.utc).isoformat(timespec='seconds')


def connect(path=None):
    db = sqlite3.connect(str(path or DB_PATH), timeout=20)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    db.execute('PRAGMA busy_timeout=20000')
    return db


def initialize(db):
    db.executescript('''
    CREATE TABLE IF NOT EXISTS videos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        platform TEXT NOT NULL CHECK(platform IN ('youtube','facebook')),
        external_id TEXT NOT NULL,
        url TEXT NOT NULL,
        title TEXT NOT NULL,
        channel_id TEXT NOT NULL DEFAULT '',
        channel_title TEXT NOT NULL DEFAULT '',
        published_at TEXT NOT NULL,
        duration_seconds INTEGER,
        format_label TEXT NOT NULL DEFAULT 'unverified',
        discovered_at TEXT NOT NULL,
        rights_status TEXT NOT NULL DEFAULT 'unknown',
        rights_evidence TEXT NOT NULL DEFAULT '',
        tiktok_status TEXT NOT NULL DEFAULT 'not_checked',
        tiktok_match_url TEXT NOT NULL DEFAULT '',
        follow_fit INTEGER NOT NULL DEFAULT 3 CHECK(follow_fit BETWEEN 1 AND 5),
        topic TEXT NOT NULL DEFAULT 'general',
        notes TEXT NOT NULL DEFAULT '',
        UNIQUE(platform, external_id)
    );
    CREATE TABLE IF NOT EXISTS snapshots (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        video_id INTEGER NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
        observed_at TEXT NOT NULL,
        views INTEGER NOT NULL CHECK(views >= 0),
        likes INTEGER,
        comments INTEGER,
        shares INTEGER,
        UNIQUE(video_id, observed_at)
    );
    CREATE INDEX IF NOT EXISTS snapshots_video_time ON snapshots(video_id, observed_at);
    CREATE INDEX IF NOT EXISTS videos_published ON videos(published_at);
    ''')
    db.commit()


def upsert_video(db, *, platform, external_id, url, title, channel_id='', channel_title='',
                 published_at=None, duration_seconds=None, format_label='unverified', topic='general'):
    published_at = normalize_time(published_at)
    db.execute('''
      INSERT INTO videos(platform,external_id,url,title,channel_id,channel_title,published_at,
      duration_seconds,format_label,discovered_at,topic)
      VALUES (?,?,?,?,?,?,?,?,?,?,?)
      ON CONFLICT(platform,external_id) DO UPDATE SET
      title=excluded.title,url=excluded.url,channel_id=excluded.channel_id,
      channel_title=excluded.channel_title,
      duration_seconds=COALESCE(excluded.duration_seconds,videos.duration_seconds),
      format_label=excluded.format_label
    ''', (platform, str(external_id), url, title, channel_id, channel_title, published_at,
          duration_seconds, format_label, utc_now(), topic))
    row = db.execute('SELECT id FROM videos WHERE platform=? AND external_id=?',
                     (platform, str(external_id))).fetchone()
    return row['id']


def add_snapshot(db, video_id, views, likes=None, comments=None, shares=None, observed_at=None):
    vals = (video_id, normalize_time(observed_at), int(views),
            None if likes in (None, '') else int(likes),
            None if comments in (None, '') else int(comments),
            None if shares in (None, '') else int(shares))
    db.execute('''INSERT INTO snapshots(video_id,observed_at,views,likes,comments,shares)
                  VALUES(?,?,?,?,?,?) ON CONFLICT(video_id,observed_at) DO UPDATE SET
                  views=excluded.views, likes=excluded.likes,
                  comments=excluded.comments, shares=excluded.shares''', vals)


def update_review(db, video_id, rights_status, rights_evidence, tiktok_status,
                  tiktok_match_url, follow_fit, notes, topic):
    safe_rights = {'unknown', 'requested', 'licensed', 'owned', 'denied', 'idea_only'}
    safe_tiktok = {'not_checked', 'no_match_found', 'possible_match', 'match_found'}
    if rights_status not in safe_rights or tiktok_status not in safe_tiktok:
        raise ValueError('Invalid status')
    if rights_status in {'licensed', 'owned'} and not rights_evidence.strip():
        raise ValueError('Provide permission or ownership evidence before approving reuse.')
    if not 1 <= int(follow_fit) <= 5:
        raise ValueError('follow_fit must be 1..5')
    db.execute('''UPDATE videos SET rights_status=?,rights_evidence=?,tiktok_status=?,
              tiktok_match_url=?,follow_fit=?,notes=?,topic=? WHERE id=?''',
              (rights_status, rights_evidence, tiktok_status, tiktok_match_url,
               int(follow_fit), notes, topic, int(video_id)))
    db.commit()
