"""Import observations a user is permitted to access. No Meta scraping."""
import diagnostics as diag
import argparse
import csv
from urllib.parse import urlparse
from core import connect, initialize, upsert_video, add_snapshot

REQUIRED={'id','url','title','creator','published_at','views'}


def import_rows(db, records):
    successes=0
    failures=[]
    for idx, row in enumerate(records, start=2):
        try:
            missing=[field for field in REQUIRED if not str(row.get(field,'')).strip()]
            if missing:raise ValueError('Missing: '+','.join(sorted(missing)))
            url=row['url'].strip()
            parsed=urlparse(url)
            host=(parsed.hostname or '').lower()
            if parsed.scheme != 'https' or not (host=='facebook.com' or host.endswith('.facebook.com') or host=='fb.watch'):
                raise ValueError('Expected an https Facebook or fb.watch URL')
            vid=upsert_video(db,platform='facebook',external_id=row['id'].strip(),
                url=url,title=row['title'].strip(),channel_id=row['creator'].strip(),
                channel_title=row['creator'].strip(),published_at=row['published_at'].strip(),
                format_label='reel_manual',topic=row.get('topic','general').strip() or 'general')
            add_snapshot(db,vid,row['views'],row.get('likes'),row.get('comments'),row.get('shares'),
                         row.get('observed_at') or None)
            successes+=1
        except (ValueError,TypeError,KeyError) as exc:
            if not failures:
                diag.capture('Facebook CSV')
            failures.append(f'CSV row {idx}: {exc}')
    db.commit()
    return successes,failures


def main():
    p=argparse.ArgumentParser(description='Import manually collected permitted Facebook Reels metrics.')
    p.add_argument('csv_path')
    args=p.parse_args()
    db=connect();initialize(db)
    with open(args.csv_path,encoding='utf-8-sig',newline='') as f:
        successes,failures=import_rows(db,csv.DictReader(f))
    print(f'Imported {successes} snapshots')
    for error in failures:print(error)

if __name__ == '__main__':
    with diag.monitor('import_reels'):
        main()
