# Load test — 28 Dec 2026

Concurrency and SSE behaviour measured locally with
[`tools/load_test.py`](../tools/load_test.py) against Blood 0.0.25.

## Setup (honest scope)

- Upstreams: two **threaded Python SSE stubs** started by the script
  itself (a distinct implementation from the bundled single-threaded
  `mock_upstream.py`). This is still a local stub, **not a real
  provider and not 9RouterX**; no provider API keys were used.
- Each stream: 6 `chat.completion.chunk` events, 0.15 s apart
  upstream, then `data: [DONE]` (ideal spread ≈ 0.9 s).
- Gateway: `bloodgate-bin` on 127.0.0.1, default 2 workers,
  max 64 connections / 64 in flight.
- Clients: Python threads, one HTTP connection per request, all
  requests fired at once.

## Results

| Batch | OK | Wall | Chunk spread (first→last) | Total per request |
| --- | --- | --- | --- | --- |
| stream ×20 | 20/20 | 1.94 s | 0.900–0.903 s | 0.908–1.916 s |
| stream ×50 | 50/50 | 2.40 s | 0.894–0.903 s | 0.907–2.377 s |
| non-stream ×50 | 50/50 | 2.60 s | — | 0.055–2.568 s |

Gateway RSS: 4,440 KiB before, 5,176 KiB after all batches.

## Reading the numbers

- **No failures** at 20 or 50 concurrent streams; every stream
  delivered all 6 chunks plus `[DONE]`.
- **Incremental passthrough holds under load**: once a stream
  starts, its chunks keep the upstream's ~0.9 s spread instead of
  arriving buffered in one burst.
- **Starts queue**: time-to-first-byte reached ~1.0 s (×20) and
  ~1.5 s (×50), and the slowest total was ~2.4 s against a 0.9 s
  ideal. With 2 workers, concurrent requests wait for a worker
  before their stream begins; they are delayed, not dropped.
  Non-streaming shows the same queueing (50 requests, 2.6 s wall
  against a 0.05 s upstream delay).
- Memory stayed small (~5 MiB RSS) across 120 requests.

## Limitations

- Local stub upstream only; a real provider/9RouterX upstream adds
  its own latency, TLS, and rate limits, none of which this measures.
- One machine, loopback, small bodies; no soak test, no mid-stream
  upstream death, no slow-client backpressure test.
- Worker count is fixed at 2 in code; raising it is the obvious
  knob if start queueing matters, untested here.

Reproduce:

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood build -o bloodgate-bin
python3 tools/load_test.py ./bloodgate-bin
```
