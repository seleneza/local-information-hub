"""Offline collection and evidence-preserving correlation. Standard library only."""
import argparse
import csv
import hashlib
import json
import re
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from itertools import combinations

EPOCH = datetime(2001, 1, 1, tzinfo=timezone.utc)

def read_only(path):
    connection = sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True)
    connection.row_factory = sqlite3.Row
    connection.execute('PRAGMA query_only=ON')
    return connection

def apple_time(value, scale=1):
    if value is None:
        return None
    return (EPOCH + timedelta(seconds=value / scale)).isoformat()

def collect_sqlite(path, source, instance, allowed):
    """Text-only subset of inspected desktop schemas; no default live paths."""
    if not allowed:
        return []
    c = read_only(path)
    try:
        marks = ','.join('?' for _ in allowed)
        if source == 'imessage':
            query = f'''SELECT m.guid AS id, c.guid AS channel, m.date AS timestamp,
              m.text AS text FROM message m JOIN chat_message_join j ON j.message_id=m.ROWID
              JOIN chat c ON c.ROWID=j.chat_id WHERE c.guid IN ({marks})'''
            scale = 1000000000
        elif source == 'whatsapp':
            query = f'''SELECT m.ZSTANZAID AS id, c.ZCONTACTJID AS channel,
              m.ZMESSAGEDATE AS timestamp, m.ZTEXT AS text FROM ZWAMESSAGE m
              JOIN ZWACHATSESSION c ON c.Z_PK=m.ZCHATSESSION
              WHERE c.ZCONTACTJID IN ({marks})'''
            scale = 1
        else:
            raise ValueError('unsupported SQLite source')
        return [dict(source=source, instance=instance, source_id=r['id'], channel=r['channel'],
                     timestamp=apple_time(r['timestamp'], scale), text=r['text'] or '',
                     quality='text_available' if r['text'] else 'missing_text', subject='')
                for r in c.execute(query, allowed)]
    finally:
        c.close()

def collect_csv(path, source, instance, allowed):
    if source not in ('email', 'slack'):
        raise ValueError('unsupported export source')
    with Path(path).open(newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    required = {'id', 'channel', 'timestamp', 'text', 'subject'}
    if any(not required.issubset(r) for r in rows):
        raise ValueError('export schema mismatch')
    return [dict(source=source, instance=instance, source_id=r['id'], channel=r['channel'],
                 timestamp=r['timestamp'] or None, text=r['text'], subject=r['subject'],
                 quality='text_available' if r['text'] else 'missing_text')
            for r in rows if r['channel'] in allowed]

def normalise(row):
    if any(not row.get(k) for k in ('source','instance','source_id','channel')):
        raise ValueError('missing identity')
    row = dict(row)
    if row.get('timestamp'):
        dt = datetime.fromisoformat(row['timestamp'].replace('Z', '+00:00'))
        if dt.tzinfo is None:
            raise ValueError('timezone required')
        row['timestamp'] = dt.astimezone(timezone.utc).isoformat()
    identity = [row[k] for k in ('source','instance','channel','source_id')]
    row['id'] = hashlib.sha256(json.dumps(identity).encode()).hexdigest()
    return row

def ingest(db, rows):
    db.execute('CREATE TABLE IF NOT EXISTS messages (id TEXT PRIMARY KEY, payload TEXT NOT NULL)')
    counts = dict(inserted=0, updated=0, unchanged=0)
    with db:
        for raw in rows:
            row = normalise(raw)
            payload = json.dumps(row, sort_keys=True)
            previous = db.execute('SELECT payload FROM messages WHERE id=?', (row['id'],)).fetchone()
            state = 'inserted' if previous is None else ('unchanged' if previous[0] == payload else 'updated')
            counts[state] += 1
            if state != 'unchanged':
                db.execute('INSERT INTO messages VALUES (?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload', (row['id'], payload))
    return counts

def correlate(rows):
    """Candidate links, not semantic merges; retain all source evidence."""
    links = []
    for a,b in combinations(rows,2):
        if a['source'] == b['source']:
            continue
        refs_a = set(re.findall(r'\bCASE-\d+\b', a['text']+' '+a['subject']))
        refs_b = set(re.findall(r'\bCASE-\d+\b', b['text']+' '+b['subject']))
        shared = sorted(refs_a & refs_b)
        if shared:
            links.append(dict(left=a['id'], right=b['id'], reason='shared_explicit_reference', references=shared, review_required=True))
    return links

def export(db, directory):
    directory = Path(directory); directory.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(r[0]) for r in db.execute('SELECT payload FROM messages ORDER BY id')]
    links = correlate(rows)
    (directory/'bundle.json').write_text(json.dumps(dict(schema_version=1,messages=rows,candidate_links=links),indent=2)+'\n')
    fields = ['id','date','source','site','channel','sender','subject','text','thread_id','topic_hint','category','url']
    with (directory/'records.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for r in rows:
            w.writerow(dict(id=r['id'],date=r['timestamp'] or '',source=r['source'],channel=r['channel'],subject=r['subject'],text=r['text']))
    return dict(messages=len(rows),candidate_links=len(links))

def run(config_file, output):
    config_file=Path(config_file); cfg=json.loads(config_file.read_text()); rows=[]
    for s in cfg['sources']:
        path=config_file.parent/s['path']
        fn=collect_sqlite if s['source'] in ('imessage','whatsapp') else collect_csv
        rows.extend(fn(path,s['source'],s['instance'],s['allow']))
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(output/'hub.sqlite') as db:
        stats=ingest(db,rows);stats.update(export(db,output))
    return stats

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--config',required=True);p.add_argument('--output',required=True)
    args=p.parse_args();print(json.dumps(run(args.config,args.output),sort_keys=True))
