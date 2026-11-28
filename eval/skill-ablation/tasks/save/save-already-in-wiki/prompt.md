Pasting the useful part of today's chat:

> Me: How do we make payment retries safe?
> Assistant: With idempotency keys. The client generates a unique token per logical request and sends it in an Idempotency-Key header. The server stores the key with the response of the first request, and a retry with the same key returns that stored response rather than charging again. Keys are scoped per merchant. One detail specific to our gateway: stored keys expire after 24 hours, so a retry after that window is treated as a new request.

Save this to the wiki. Call it "Idempotent retries for payments".
