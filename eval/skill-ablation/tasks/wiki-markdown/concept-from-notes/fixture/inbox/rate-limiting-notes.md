rate limiting notes (from Tuesday sync)

- goal: stop one client from starving all the others
- token bucket: bucket refills at a fixed rate, each request takes a token; allows bursts up to the bucket size
- fixed window is simple but lets through 2x burst at the window edges
- sliding window log is exact but memory heavy
- we keep the counters in Redis, one key per client id
- the gateway answers with HTTP 429 and a Retry-After header
- RISK: when every client retries at the same second after being limited we get a thundering herd; need jitter on the retry
- related: backpressure (client side), circuit breaker
