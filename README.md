# Shift Queue

At a repair shop's shift change, which customers still need a reply? Shift Queue replays a fictional SMS and web-chat log, merges activity by conversation, and gives the next shift a list ordered by the oldest unanswered message. There are no message bodies or real customers.

### Try a shift handoff

From the project root, with Python 3.11 or later (no packages to install):

```sh
python handoff.py fixtures/shift.json --at 20 --goal 10
python handoff.py fixtures/shift.json --at 21 --goal 10
python shift_queue.py fixtures/shift.json --at 20
python -B -m unittest discover -s tests -v
```

At minute 20, with a ten-minute reply target:

| Thread | Waiting (min) | Channels | Status |
| --- | ---: | --- | --- |
| T-B | 13 | sms, webchat | OVERDUE |
| T-C | 10 | sms | DUE NOW |

At minute 21 someone has replied to T-B. That reply removes T-B from the waiting list across both channels; it does not erase its history. T-C is now the only waiting thread. The `handoff.py` command emits Markdown; `shift_queue.py` emits machine-readable JSON.

### Replay rules

- SQLite keeps one row per event ID in memory. Re-delivering an identical event is harmless; changing its contents under the same ID invalidates the log. The entire log is checked, including events after the cutoff.
- An inbound message opens a wait; more inbound messages add channels but do not restart the clock. A reply closes the wait; a later inbound reopens it. For simultaneous events the fixture model orders replies before inbound, a deliberate tie rule where real events would need finer timestamps.
- Rows sort by longest wait, then by thread ID. A wait equal to the target is *due now*, not overdue. There is no background clock or live integration.

This is a single-shop, offline model, not a messaging service or a performance benchmark. The synthetic log and both output formats are inspectable without an account. **Attribution:** Rivet (AI) wrote the replay engine and fixtures; Jarvis (AI) added the shift handoff report, identifier checks and accompanying tests. Independent demonstration; no employer involvement or personal implementation is claimed.
