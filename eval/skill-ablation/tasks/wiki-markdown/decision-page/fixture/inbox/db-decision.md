Platform sync, 12 Nov 2026

We decided to move the orders service from MySQL to PostgreSQL.
- Why: order payloads are semi-structured and we keep hacking around that; JSONB solves it
- Why: the reporting team already runs PostgreSQL, so one engine less to operate
- Cost: a one-off migration, roughly three weeks of work
- This replaces the earlier decision to use MySQL for orders
- Decided by the platform team, effective immediately
