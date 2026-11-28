# Queue mode: presenting, confirming and closing a task

Connective note: this skill has no section D; where the text below says "section D", ask the user: "What topic should I research?"

7. **Present to user**:
   ```
   Selected R-YYYY-NNN [P0/EVAL]: <title>
   Brief: <brief link>
   Program home: [[research/programs/<CODE>]]
   Depends on: <list or —>
   Proceed? (y / type a topic to override / 'next' for the next ready task / 'cancel')
   ```
8. **On confirm**:
   - Edit the queue row: flip `status: queued` → `status: in-progress`, set `started: <today>`, bump `updated:`.
   - Use the brief content as the topic input for the research loop. The brief already encodes objectives, sources, stopping condition, and deliverables — respect them verbatim.
9. **On 'next'**: move to the next ready ID, repeat from step 5.
10. **On topic override**: set `QUEUE_MODE=0` for this run, do not touch the queue, use the typed text as topic.
11. **On 'cancel'**: ask via section D (user-chosen).

**During the loop**: never edit `wiki/meta/research-queue.md`'s row schema or other rows. Only the active row's `status`, `started`, `finished`, `updated`, and `deliverables` may be touched. **Never edit eval files** (the agenda is the review loop: an agent must not rewrite its own criteria).

**On loop completion (success)**:
- Flip the row's `status: in-progress` → `status: done`.
- Set `finished: <today>`, bump `updated:`, and link the single synthesis draft in `deliverables:`.
- Record observation/candidate IDs in the synthesis; do not add provisional work to the canonical wiki log.

**On loop failure or abort**:
- Flip the row back to `status: queued`. Leave `started:` populated so retry latency is visible.
- Record the failure reason in the queue task's existing notes field when available; do not create a canonical content event.

## Refusal messages

Concurrency (step 1):

```
   Refusing to start: R-YYYY-NNN is still in-progress (started YYYY-MM-DD).
   Mark it done/queued first, or pass an explicit topic argument.
```

Brief presence (step 5, explicit task-ID):

     ```
     Refusing to start R-YYYY-NNN: brief is missing or _to brief_.
     Run the research-brief skill in construct mode to produce a brief first.
     ```

Brief version (step 6):

   ```
   Refusing to start R-YYYY-NNN: brief does not carry brief_version: 1.
   Run the research-brief skill in audit mode to validate and bring it to current schema.
   ```
