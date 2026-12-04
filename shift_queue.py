"""Replay a fictional shift; no network or persistent state."""
import argparse
import json
import sqlite3
import sys
from contextlib import closing


FIELDS = ('id', 'thread', 'channel', 'kind', 'minute')


def store_event(db, row, index):
    if not isinstance(row, dict) or set(row) != set(FIELDS):
        raise ValueError(f'row {index}: expected fields {", ".join(FIELDS)}')
    for key in ('id', 'thread'):
        if not isinstance(row[key], str) or not row[key].strip():
            raise ValueError(f'row {index}: {key} must be a nonempty string')
    for key, choices in [('channel', ('sms', 'webchat')), ('kind', ('inbound', 'reply'))]:
        if row[key] not in choices:
            raise ValueError(f'row {index}: {key} must be one of {choices}')
    if type(row['minute']) is not int or row['minute'] < 0:
        raise ValueError(f'row {index}: minute must be a nonnegative integer')
    values = (row['id'], row['thread'], row['channel'], row['kind'], str(row['minute']))
    inserted = db.execute('INSERT INTO events VALUES (?,?,?,?,?) ON CONFLICT(id) DO NOTHING', values)
    if not inserted.rowcount:
        prior = db.execute('SELECT * FROM events WHERE id=?', (row['id'],)).fetchone()
        if prior != values:
            raise ValueError(f"conflicting ID: {row['id']}")


def queue_at(events, at):
    if type(at) is not int or at < 0:
        raise ValueError('cutoff must be a nonnegative integer')
    if not isinstance(events, list):
        raise ValueError('expected an array of events')
    with closing(sqlite3.connect(':memory:')) as db:
        db.execute('CREATE TABLE events (id TEXT PRIMARY KEY, thread TEXT, channel TEXT, kind TEXT, minute TEXT)')
        for index, row in enumerate(events, 1):
            store_event(db, row, index)
        pending = {}
        # Decimal strings ordered by length then digits avoid SQLite integer overflow.
        for thread, channel, kind, minute in db.execute('''SELECT thread,channel,kind,minute FROM events
                ORDER BY length(minute), minute, (kind='inbound'), id'''):
            start = int(minute)
            if start > at:
                break
            if kind == 'reply':
                pending.pop(thread, None)
            else:
                pending.setdefault(thread, (start, set()))[1].add(channel)
        rows = [{'thread': thread, 'waiting_min': at - start, 'channels': sorted(channels)}
                for thread, (start, channels) in pending.items()]
        return {'at': at, 'waiting': sorted(rows, key=lambda r: (-r['waiting_min'], r['thread']))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('events', help='JSON file or - for stdin')
    parser.add_argument('--at', type=int, required=True)
    args = parser.parse_args()
    try:
        if args.events == '-':
            events = json.load(sys.stdin)
        else:
            with open(args.events, encoding='utf-8') as stream:
                events = json.load(stream)
        report = queue_at(events, args.at)
    except (ValueError, OSError) as exc:
        parser.exit(2, f'error: {exc}\n')
    print(json.dumps(report, separators=(',', ':')))


if __name__ == '__main__':
    main()
