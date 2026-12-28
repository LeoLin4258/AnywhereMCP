# Evaluation

The measurement suite is published as **evaluation** (decision 2026-12-26, previously called benchmark). Every performance, security or compatibility claim should link to an executed run here, or to a stated constraint plus a reproduction procedure. If a number looks weak, the fix goes into the product or the test, never the report.

Raw output from the runs below lives in `docs/evaluation/` and as workflow artifacts. Runs use a stock GitHub Actions `ubuntu-latest` runner (4 vCPU) unless noted.

## Latest results

Run [52163507518](https://github.com/farrashaykar/AnywhereMCP/actions/runs/52163507518), commit `b56a73c`, generated 2026-12-27T20:01:09Z. Raw files: [`evaluation.json`](evaluation/2026-12-27-b56a73c/evaluation.json), [`evaluation.csv`](evaluation/2026-12-27-b56a73c/evaluation.csv), [`competitive.json`](evaluation/2026-12-27-b56a73c/competitive.json).

### Gateway latency

AnywhereMCP uses native workspace tools here; these numbers measure its own overhead, not a proxy.

| Scenario | Samples | p50 ms | p95 ms | p99 ms | Notes |
| --- | ---: | ---: | ---: | ---: | --- |
| Gateway startup | 1 | 21.8 | 21.8 | 21.8 | process launch until HTTP ready |
| MCP initialize | 30 | 0.63 | 0.86 | 0.94 | |
| MCP tools/list | 30 | 0.69 | 0.86 | 0.90 | |
| read_file, 1 KB | 20 | 2.35 | 6.22 | 9.30 | |
| read_file, 100 KB | 20 | 3.51 | 4.15 | 4.25 | within 128 KiB text cap |
| read_file, 1 MB (over cap) | 20 | 2.48 | 11.04 | 17.64 | 20/20 rejected by the 128 KiB cap; latency is the refusal |
| read_file, 10 MB (over cap) | 20 | 2.80 | 3.96 | 3.99 | 20/20 rejected by the 128 KiB cap; latency is the refusal |
| write_file, 1 KB | 20 | 2.95 | 5.14 | 5.92 | |
| write_file, 100 KB | 20 | 3.89 | 4.19 | 4.20 | |
| Approval round trip | 10 | 5.97 | 6.28 | 6.34 | request queued until resume |
| memory_save | 200 | 1.74 | 2.97 | 4.39 | |
| memory_search, keyword | 30 | 1.96 | 3.06 | 5.65 | |

Resource use during the run: peak RSS 12,944 KiB (about 12.6 MiB), CPU time 1.13 s.

### Concurrency ladder

Each rung sends 200 `list_files` tool requests. Configured caps for the run are 8 agents, 8 calls and 8 in-flight, recorded in the JSON report.

| Concurrent workers | Requests/s | ok | rejected | failed | p50 ms | p95 ms | p99 ms |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 500.5 | 200 | 0 | 0 | 1.89 | 2.52 | 4.65 |
| 2 | 571.5 | 200 | 0 | 0 | 3.38 | 5.05 | 7.70 |
| 4 | 725.0 | 200 | 0 | 0 | 5.21 | 7.47 | 8.87 |
| 8 | 696.3 | 200 | 0 | 0 | 11.05 | 13.99 | 15.14 |
| 16 | 946.3 | 122 | 78 | 0 | 16.77 | 25.14 | 28.55 |
| 32 | 880.1 | 119 | 81 | 0 | 31.28 | 53.50 | 63.85 |
| 64 | 831.5 | 128 | 72 | 0 | 59.42 | 115.45 | 140.40 |

Throughput runs from 500 to 946 requests/s across the ladder. From 16 workers up the cap rejects excess work and nothing fails. Rejection counts vary between runs with worker scheduling; the raw counts are recorded here and in the JSON.

### Competitive evaluation

The `competitive-evaluation` job runs Docker MCP Gateway, Bifrost and Obot on the same runner against one upstream MCP server (`tests/echo_server.py`, Streamable HTTP, inside the `eval-upstream` container). Each measured product gets three trials of initialize, 30 echo tool calls and 200 concurrent `tools/list` requests. Image digests and RSS are in the JSON.

| Product | Status | Initialize ms (3 trials) | echo p50 / p95 ms | tools/list req/s | Non-200 | Idle RSS |
| --- | --- | --- | --- | --- | --- | ---: |
| Bifrost (`maximhq/bifrost@sha256:1d0a243b...`) | measured | 1.81 / 1.61 / 1.65 | 5.25 / 5.66, 5.62 / 6.31, 5.60 / 6.22 | 1,530.0 / 1,586.1 / 1,584.1 | 0 / 0 / 0 | 204,083 KiB |
| Docker MCP Gateway (`docker/mcp-gateway@sha256:bae58d80...`) | blocked | | | | | 9,812 KiB |
| Obot (`ghcr.io/obot-platform/obot:v0.30.0`) | blocked | | | | | |

Docker `MemUsage` immediately after each Bifrost trial was 180,019 KiB for all three trials in this run, below the idle sample of 204,083 KiB. This earlier run recorded that post-trial reading as `peak_rss_kib`; raw values are kept as recorded. The harness now writes `post_trial_rss_kib` and states in the report that idle and post-trial readings are Docker `stats --no-stream` values, not peaks.

Docker MCP Gateway started, resolved the `echo` tool through the upstream and answered tool calls in 1.34 and 1.31 ms according to its container log. It is marked blocked because the concurrent `tools/list` step failed with a client `ReadTimeout`; no three-trial latency set exists for it yet. Reproduce with `python tests/competitive.py -v`.

Obot is blocked by setup, not by performance: it needs an IdP or local provider, then vMCP and server registration through its API before an MCP endpoint exists. Automated configuration is not implemented. Procedure: follow `docs.obot.ai/v0.30.0` installation and `mcp-gateway connect-clients`, then point the same client at `/mcp-connect/{id}`.

Fairness: rivals proxy the identical HTTP upstream, and the echo tool name is resolved from each gateway's `tools/list` because Bifrost prefixes client names (`eval-echo`). AnywhereMCP's own latency above uses native workspace tools; cross-product numbers stay indicative until an adapter exposes the same upstream through AnywhereMCP.

### Earlier dispatches

- Run [52161842541](https://github.com/farrashaykar/AnywhereMCP/actions/runs/52161842541), commit `ba3b854`, generated 2026-12-27T19:46:48Z. Raw files: [`evaluation.json`](evaluation/2026-12-27-ba3b854/evaluation.json), [`evaluation.csv`](evaluation/2026-12-27-ba3b854/evaluation.csv), [`competitive.json`](evaluation/2026-12-27-ba3b854/competitive.json). Runner pauses inflated tails on read, write and memory_save (p95 up to 304 ms while p50 stayed 1.7 to 2.9 ms); the next dispatch returned to normal ranges. Bifrost was also measured faster here than in the prior run (echo p50 5.16 to 5.70 ms, tools/list 1,509 to 1,736 req/s). Kept as evidence and not used for headline numbers.
- Run [52151803630](https://github.com/farrashaykar/AnywhereMCP/actions/runs/52151803630), commit `6030d1c`, generated 2026-12-27T18:24:12Z. Raw files: [`evaluation.json`](evaluation/2026-12-27-6030d1c/evaluation.json), [`evaluation.csv`](evaluation/2026-12-27-6030d1c/evaluation.csv), [`competitive.json`](evaluation/2026-12-27-6030d1c/competitive.json). Peak RSS 13,068 KiB, CPU 1.01 s; startup 21.8 ms, initialize p50 0.60 ms, tools/list p50 0.66 ms, read 1 KB p50 2.56 ms, write 1 KB p50 2.74 ms, approval round trip p50 5.70 ms, 8 workers at 881.0 requests/s with 200/200 ok. Bifrost measured across three trials (echo p50 about 8.7 ms, tools/list about 900 req/s, idle RSS about 213 MiB).
- Run [52151082555](https://github.com/farrashaykar/AnywhereMCP/actions/runs/52151082555), commit `2a786d6`, generated 2026-12-27T18:18:17Z. Raw files: [`evaluation.json`](evaluation/2026-12-27-2a786d6/evaluation.json), [`evaluation.csv`](evaluation/2026-12-27-2a786d6/evaluation.csv). Peak RSS 12,764 KiB, CPU 1.04 s; startup 22.2 ms, initialize p50 0.71 ms, tools/list p50 0.78 ms, read 1 KB p50 2.35 ms, write 1 KB p50 2.53 ms, approval round trip p50 5.34 ms, concurrency 8 at 916.8 requests/s with 200/200 ok.
- Run [52151383624](https://github.com/farrashaykar/AnywhereMCP/actions/runs/52151383624), commit `6073353`, generated 2026-12-27T18:20:42Z. Raw files: [`evaluation.json`](evaluation/2026-12-27-6073353/evaluation.json), [`evaluation.csv`](evaluation/2026-12-27-6073353/evaluation.csv), [`competitive.json`](evaluation/2026-12-27-6073353/competitive.json). Bifrost measured for the first time (echo p50 8.32 to 8.53 ms, tools/list 930 to 962 requests/s); Docker MCP Gateway blocked on a client timeout (phase not yet labelled); peak RSS for Bifrost not yet parsed.

## Method

- Latency per scenario reports p50, p95, p99, min and max from the recorded samples. p50 is the median; p95 and p99 use nearest-rank, so they stay within the sample range. Earlier runs used `statistics.quantiles` exclusive extrapolation, which could report p99 above the sample max. Tool errors are detected at the JSON-RPC result level (`isError`) and in `structuredContent`, so an error reply is never counted as a successful call.
- File reads and writes cover 1 KB and 100 KB. The gateway caps text reads at 128 KiB by design. The 1 MB and 10 MB scenarios are named `read_file_*_over_cap`; they record how long the refusal takes, not a transfer. No large-file throughput claim is made.
- The concurrency ladder runs 1, 2, 4, 8, 16, 32 and 64 workers with 200 requests each. Successful, rejected and failed requests are counted separately next to the configured caps.
- Resource cost is the peak RSS and CPU seconds of the gateway process sampled during the ladder. For containers it is Docker's `MemUsage` reading, converted to KiB.
- Every report carries commit, platform, machine, CPU count and Python version. Repeated trials mean dispatching the workflow again; each run's artifact is kept as evidence and the raw JSON/CSV for the runs above are committed under `docs/evaluation/`.
- Retrieval-quality metrics (Recall@5, Precision@5, MRR, NDCG@5 against ground-truth labels) are planned, not implemented. No such claim is made yet.

## Run it

```sh
AMCP_EVAL_OUT=evaluation-results/local python tests/evaluation.py -v
```

Or dispatch the **Evaluations** workflow on GitHub. Competitive evaluation needs Docker:

```sh
AMCP_EVAL_COMPARE_OUT=evaluation-results/competitive python tests/competitive.py -v
```

Soak testing is separate: dispatch the **Soak** workflow for the CI run (default 350 minutes inside GitHub's 360 minute job ceiling), or follow `RELIABILITY.md` for the 24 hour self-host procedure.

## Status (2026-12-28)

- Evaluation job: green on run `52163507518`; numbers above.
- Competitive job: green, with Bifrost measured and Docker MCP Gateway and Obot blocked for the reasons above.
- Soak: the first long CI soak, run [52165444543](https://github.com/farrashaykar/AnywhereMCP/actions/runs/52165444543) on commit `e17fa53`, failed after 2 minutes. The cause was a test bug: `tests/soak.py` issued a read-only token and then asserted that `write_file` succeeded. Fixed in `ab5c0d4` (issue the token with `--write`) and `1276a0b` (resume approvals through `structuredContent` and restore allow rules each cycle). A 1 minute validation run [52197387933](https://github.com/farrashaykar/AnywhereMCP/actions/runs/52197387933) on `1276a0b` passed: 106 cycles, 21 restarts, 6 hard kills, 106 RSS samples, peak RSS 11,892 KiB, raw file [`soak-1m.json`](evaluation/2026-12-28-1276a0b/soak-1m.json). Slope is reported for review only.
- The 360 minute CI run [52197806545](https://github.com/farrashaykar/AnywhereMCP/actions/runs/52197806545) on `1276a0b` started 2026-12-28T00:50:37Z and was cancelled at the 360 minute job ceiling before `tests/soak.py` wrote a report (the script started 54 seconds after the job, so its 360 minute deadline fell after the job limit). The workflow now defaults to 350 minutes, rejects inputs above 350 before the job starts, and `tests/soak.py` defaults to 350. A replacement 350 minute run [52243092379](https://github.com/farrashaykar/AnywhereMCP/actions/runs/52243092379) on `fe065b8` was dispatched 2026-12-28T06:53:13Z and is in progress; its result replaces this entry. The 24 hour procedure remains self-hosted.

## Naming history

Runs before 2026-12-26 used `tests/bench.py`, the Benchmarks workflow and `bench-results/` artifacts. The suite was renamed to evaluation; old artifacts keep their old names.
