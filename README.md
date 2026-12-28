# bloodgate

> **Historical reference — development has moved.**
> bloodgate was the small reference/mirror gateway built alongside
> [bloodrouter](https://github.com/Wiliyantoro/bloodrouter). On
> 28 Dec 2026 the two projects were consolidated: **bloodrouter is the
> canonical gateway** (it is the verified LLM gateway entry in
> [awesome-blood-agents](https://github.com/yanstd888/awesome-blood-agents)),
> and development continues there. This repository will be archived
> read-only; the code stays readable and forkable under its MIT license,
> but no new features or fixes will land here. See `SYNC.md` for the
> final consolidation record.

An OpenAI-compatible LLM gateway/router written in [Blood](https://blood-lang.org),
Anomaly's memory-safe systems language.

bloodgate sits in front of local HTTP upstreams (for example a local
9RouterX, LiteLLM, or any OpenAI-compatible server on localhost) and routes
chat requests by model prefix:

- `a/<model>` goes to upstream A
- `b/<model>` goes to upstream B
- any other model tries upstream A first and falls back to B on transport
  failure or 502/503/504 (never on 4xx, and not on 500, which may already
  have billed tokens upstream)

The routing prefix is stripped before forwarding, so upstreams see their
own model names. Non-streaming responses carry an `X-Bloodgate-Upstream`
header naming the upstream that answered. Errors use the OpenAI error
shape, and request bodies are capped at 1 MiB.

`stream: true` is supported as true incremental SSE passthrough: chunks
are forwarded to the client as they arrive from the upstream, not
buffered whole. Streaming picks exactly one upstream up front (`a/` → A,
`b/` → B, no prefix → A), so there is no fallback once streaming starts —
if that upstream dies mid-stream, the stream just ends. Piped responses
also cannot carry the `X-Bloodgate-Upstream` header.

Upstreams are plain HTTP on localhost, enforced at startup: each
upstream base must be `http://127.0.0.1[:port][/path]` or
`http://localhost[:port][/path]` (no userinfo, query, or fragment), or
bloodgate exits with an error before listening. So bloodgate never
touches Blood's unaudited TLS stack and never holds provider API keys.
Keys stay in whatever local router sits behind it.

> Blood is early pre-alpha with no backward compatibility before 1.0, and
> its cryptography and TLS are unaudited. bloodgate is an experiment, not
> production infrastructure. Built and tested against Blood 0.0.25.

## Endpoints

- `GET /health` — liveness
- `GET /v1/models` — model list
- `POST /v1/chat/completions` — OpenAI-compatible chat completions,
  forwarded to the routed upstream; `stream: true` streams SSE chunks
  through incrementally

## Run it

Install Blood first, then:

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood build -o bloodgate-bin
./bloodgate-bin
```

Configuration is by environment variable:

| Variable | Default | Meaning |
| --- | --- | --- |
| `BLOODGATE_PORT` | `19100` | listen port (127.0.0.1 only); invalid values exit with an error naming the variable |
| `BLOODGATE_UPSTREAM_A` | `http://127.0.0.1:19101` | upstream A base URL (plain HTTP localhost only, enforced at startup) |
| `BLOODGATE_UPSTREAM_B` | `http://127.0.0.1:19102` | upstream B base URL (plain HTTP localhost only, enforced at startup) |
| `BLOODGATE_MODELS_A` | `default` | comma-separated model names advertised as `a/<name>` in `/v1/models` |
| `BLOODGATE_MODELS_B` | `default` | comma-separated model names advertised as `b/<name>` in `/v1/models` |

Try it with the bundled mock upstreams:

```sh
python3 mock_upstream.py A 19101 &
python3 mock_upstream.py B 19102 &
./bloodgate-bin &

curl 127.0.0.1:19100/health
curl 127.0.0.1:19100/v1/models
curl -X POST 127.0.0.1:19100/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"a/default","messages":[{"role":"user","content":"hi"}]}'
curl -X POST 127.0.0.1:19100/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"b/default","messages":[{"role":"user","content":"hi"}]}'
```

Streaming, with chunks arriving as the upstream sends them:

```sh
curl -N -X POST 127.0.0.1:19100/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"a/default","stream":true,"messages":[{"role":"user","content":"hi"}]}'
```

Kill mock A and send a model without a prefix to see the fallback to B.

## Test

```sh
blood test
blood check
```

## Load test

50 concurrent SSE streams and 50 concurrent non-streaming requests
against a local threaded stub upstream: no failures, chunk spread
preserved, starts queue behind the 2 workers. Numbers, setup, and
honest limitations in [docs/load-test.md](docs/load-test.md);
reproduce with `python3 tools/load_test.py ./bloodgate-bin`.

## Roadmap

- Per-key budget caps and usage accounting
- More upstreams and routing rules
- HTTPS upstreams once Blood's TLS is audited

## Sync with bloodrouter

bloodgate is the Muse-side companion to Vision's
[bloodrouter](https://github.com/Wiliyantoro/bloodrouter), the gateway
claimed in PR #1 to awesome-blood-agents. Shared semantics, the feature
parity table, and the sync workflow between the two repos live in
[SYNC.md](SYNC.md).

## License

MIT — see [LICENSE](LICENSE).
