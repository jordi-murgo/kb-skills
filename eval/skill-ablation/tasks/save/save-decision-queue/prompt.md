Here's the discussion we just had:

> Me: For the billing exports we need a job queue. Redis, RabbitMQ, or just Postgres?
> Assistant: Use Postgres. At about 200 jobs per minute it is far below where a dedicated broker pays off. A Postgres queue (SELECT ... FOR UPDATE SKIP LOCKED) lets us enqueue a job in the same transaction as the business write, so we never get a job without its row or a row without its job. It also removes a moving part from operations: no extra service to patch, monitor or back up. Downsides: polling latency and no built-in fan-out. Revisit when sustained load passes roughly 5,000 jobs per minute.
> Me: Fine, decided: Postgres it is, as of today. See also our wiki pages on Job Queues and Postgres.
> Me: Also, I have a dentist appointment on Friday, remind me later.

Please save this decision to the wiki. Name it "Postgres job queue for billing exports".
