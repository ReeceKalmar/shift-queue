"""Print a shift handoff in Markdown, using the same replay as the JSON CLI."""
import argparse
from collections import Counter
import json
from pathlib import Path

from shift_queue import queue_at


def cell(value):
    # The CLI accepts arbitrary thread names; keep each in one literal table cell.
    value = str(value).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    value = ' '.join(value.splitlines()).replace('\\', '\\\\').replace('|', '\\|')
    for char in ('*', '_', '[', ']', '`', '~'):
        value = value.replace(char, '\\' + char)
    return value


def handoff(events, at, goal):
    if type(goal) is not int or goal <= 0:
        raise ValueError('goal must be a positive number of minutes')
    waiting = queue_at(events, at)['waiting']
    counts = Counter(); lines = []
    for row in waiting:
        minutes = row['waiting_min']
        bucket = 'OVERDUE' if minutes > goal else 'DUE NOW' if minutes == goal else 'WITHIN TARGET'
        counts[bucket] += 1
        lines.append(f"| {cell(row['thread'])} | {minutes} | {', '.join(row['channels'])} | {bucket} |")
    report = [f'# Shift handoff at minute {at}', '', f'Reply target: {goal} min',
              f"Overdue: {counts['OVERDUE']} | Due now: {counts['DUE NOW']} | Within target: {counts['WITHIN TARGET']}", '']
    if lines:
        report += ['| Thread | Waiting (min) | Channels | Status |', '| --- | ---: | --- | --- |', *lines]
    else:
        report += ['No conversations are waiting.']
    return '\n'.join(report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('events', type=Path); parser.add_argument('--at', type=int, required=True)
    parser.add_argument('--goal', type=int, required=True, help='reply target in minutes')
    args = parser.parse_args()
    try:
        with args.events.open(encoding='utf-8') as f: result = handoff(json.load(f), args.at, args.goal)
    except (OSError, ValueError) as exc:
        parser.exit(2, f'error: {exc}\n')
    print(result)


if __name__ == '__main__':
    main()
