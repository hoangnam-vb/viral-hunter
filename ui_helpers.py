"""Presentation-safe filtering and analytics for the local Streamlit dashboard.

Pure functions live here to keep UI state and input validation testable without
starting Streamlit or connecting to external services.
"""
from __future__ import annotations

import unicodedata
from urllib.parse import urlsplit

import pandas as pd

RIGHTS_LABELS = {
    'unknown': 'Chưa xác minh',
    'requested': 'Đã xin phép',
    'licensed': 'Đã cấp phép',
    'owned': 'Tự sở hữu',
    'denied': 'Không được phép',
    'idea_only': 'Chỉ tham khảo ý tưởng',
}
TIKTOK_LABELS = {
    'not_checked': 'Chưa đối chiếu',
    'no_match_found': 'Chưa tìm thấy',
    'possible_match': 'Nghi trùng',
    'match_found': 'Có bản trùng',
}
PLATFORM_LABELS = {'youtube': 'YouTube', 'facebook': 'Facebook'}


def normalized_search(text: object) -> str:
    """Case- and accent-insensitive search for Vietnamese titles/creators."""
    normalized = unicodedata.normalize('NFKD', str(text or '')).casefold()
    return ''.join(ch for ch in normalized if not unicodedata.combining(ch)).replace('đ', 'd')


def filter_candidates(cards, *, keyword='', platform='all', rights='all',
                      confidence='all', min_score=0):
    """Filter without changing upstream score order or mutating cards."""
    needle = normalized_search(keyword).strip()
    filtered = []
    for card in cards:
        if card['score'] < min_score:
            continue
        if platform != 'all' and card['platform'] != platform:
            continue
        if rights != 'all' and card['rights_status'] != rights:
            continue
        if confidence == 'measured' and card['method'] != 'observed_delta':
            continue
        if confidence == 'high' and card['confidence'] < .7:
            continue
        fields = ' '.join(str(card.get(key, '')) for key in ('title', 'channel_title', 'topic', 'external_id'))
        if needle and needle not in normalized_search(fields):
            continue
        filtered.append(card)
    return filtered


def candidate_rows(cards):
    """Conservative, compact listing; avoid implying rights or TikTok clearance."""
    return [{
        'ID': card['id'],
        'Điểm': card['score'],
        'Nguồn': PLATFORM_LABELS.get(card['platform'], card['platform']),
        'Tiêu đề': card['title'],
        'Kênh': card['channel_title'],
        'Lượt xem': card['views'],
        'View/giờ': card['vph'],
        'Tin cậy (%)': round(card['confidence'] * 100),
        'Mẫu đo': card['snapshots'],
        'Quyền sử dụng': RIGHTS_LABELS.get(card['rights_status'], 'Không rõ'),
        'TikTok': TIKTOK_LABELS.get(card['tiktok_status'], 'Không rõ'),
        'URL': card['url'],
    } for card in cards]


def summary_counts(cards):
    return {
        'total': len(cards),
        'promising': sum(1 for c in cards if c['score'] >= 65),
        'measured': sum(1 for c in cards if c['method'] == 'observed_delta'),
        'rights_pending': sum(1 for c in cards if c['rights_status'] in ('unknown', 'requested')),
    }


def validated_link(url: str, allowed_hosts: tuple[str, ...] = ()) -> str | None:
    """Allow only absolute http(s) links, optionally restricted to host suffixes."""
    try:
        parsed = urlsplit(url.strip())
        if parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username or parsed.password:
            return None
        host = parsed.hostname.lower()
        if allowed_hosts and not any(host == domain or host.endswith('.' + domain) for domain in allowed_hosts):
            return None
        return url.strip()
    except (TypeError, ValueError, AttributeError):
        return None


def performance_report(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, float]:
    """Validate user-supplied TikTok metrics; report follower conversion by topic."""
    needed = {'video_url', 'topic', 'views', 'new_follows', 'profile_visits'}
    missing = sorted(needed - set(frame.columns))
    if missing:
        raise ValueError('CSV thiếu cột: ' + ', '.join(missing))
    if frame.empty:
        raise ValueError('CSV không có dữ liệu video.')
    result = frame.copy()
    result['topic'] = result['topic'].fillna('').astype(str).str.strip().replace('', 'Chưa phân loại')
    for col in ('views', 'new_follows', 'profile_visits'):
        parsed = pd.to_numeric(result[col], errors='coerce')
        if parsed.isna().any() or (parsed < 0).any():
            raise ValueError(f'Cột {col} phải chứa số không âm, không được để trống.')
        result[col] = parsed
    result['follows_per_1000_views'] = (1000 * result['new_follows'] /
                                      result['views'].where(result['views'] > 0)).fillna(0).round(2)
    summary = result.groupby('topic', dropna=False, as_index=False)[
        ['views', 'new_follows', 'profile_visits']].sum()
    summary['follows_per_1000_views'] = (1000 * summary['new_follows'] /
                                        summary['views'].where(summary['views'] > 0)).fillna(0).round(2)
    summary = summary.sort_values('follows_per_1000_views', ascending=False)
    overall = round(1000 * result['new_follows'].sum() / max(1, result['views'].sum()), 2)
    return result, summary, overall
