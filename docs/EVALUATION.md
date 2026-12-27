# Evaluation

The measurement suite is published as **evaluation** (decision 2026-12-26, previously called benchmark). Every performance, security or compatibility claim should link to an executed run here, or to a stated constraint plus a reproduction procedure. If a number looks weak, the fix goes into the product or the test, never the report.

Raw output from the runs below lives in `docs/evaluation/` and as workflow artifacts. Runs use a stock GitHub Actions `ubuntu-latest` runner (4 vCPU) unless noted.

## Latest results

Run [52151803630](https://github.com/farrashaykar/AnywhereMCP/actions/runs/52151803630), commit `6030d1c`, generated 2026-12-27T18:24:12Z. Raw files: [`evaluation.json`](evaluation/2026-12-27-6030d1c/evaluation.json), [`evaluation.csv`](evaluation/2026-12-27-6030d1c/evaluation.csv), [`competitive.json`](evaluation/2026-12-27-6030d1c/competitive.json).

### Gateway latency

AnywhereMCP uses native workspace tools here; these numbers measure its own overhead, not a proxy.

| Scenario | Samples | p50 ms | p95 ms | p99 ms | Notes |
| --- | ---: | ---: | ---: | ---: | --- |
| Gateway startup | 1 | 21.8 | 21.8 | 21.8 | process launch until HTTP ready |
| MCP initialize | 30 | 0.60 | 0.82 | 0.86 | |
| MCP tools/list | 30 | 0.66 | 0.90 | 0.92 | |
| read_file, 1 KB | 20 | 2.56 | 4.19 | 5.16 | |
| read_file, 100 KB | 20 | 3.51 | 5.88 | 7.58 | within 128 KiB text cap |
| read_file, 1 MB (over cap) | 20 | 2.63 | 2.87 | 2.90 | 20/20 rejected by the 128 KiB cap; latency is the refusal |
| read_file, 10 MB (over cap) | 20 | 2.46 | 5.55 | 7.52 | 20/20 rejected by the 128 KiB cap; latency is the refusal |
| write_file, 1 KB | 20 | 2.74 | 3.44 | 3.68 | |
| write_file, 100 KB | 20 | 3.60 | 5.71 | 7.21 | |
| Approval round trip | 10 | 5.70 | 22.99 | 25.41 | request queued until resume |
| memory_save | 200 | 1.95 | 20.58 | 139.02 | p99 includes a runner pause; p50 stays under 2 ms |
| memory_search, keyword | 30 | 2.00 | 2.25 | 2.25 | |

Resource use during the run: peak RSS 13,068 KiB (about 13 MB), CPU time 1.01 s.

### Concurrency ladder

Each rung sends 200 `files` tool requests. Configured caps for the run are 8 agents, 8 calls and 8 in-flight, recorded in the JSON report.

| Concurrent workers | Requests/s | ok | rejected | failed | p50 ms | p95 ms | p99 ms |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 545.3 | 200 | 0 | 0 | 1.68 | 2.14 | 8.16 |
| 2 | 625.3 | 200 | 0 | 0 | 2.99 | 4.47 | 9.98 |
| 4 | 895.6 | 200 | 0 | 0 | 4.05 | 7.11 | 7.91 |
| 8 | 881.0 | 200 | 0 | 0 | 8.63 | 12.65 | 16.23 |
| 16 | 896.9 | 172 | 28 | 0 | 16.20 | 27.91 | 40.45 |
| 32 | 861.4 | 192 | 8 | 0 | 27.65 | 62.41 | 76.61 |
| 64 | 825.1 | 183 | 17 | 0 | 56.81 | 129.86 | 170.01 |

Throughput stays near 545 to 897 requests/s across the ladder. From 16 workers up the cap rejects excess work and nothing fails.

### Competitive evaluation

The `competitive-evaluation` job runs Docker MCP Gateway, Bifrost and Obot on the same runner against one upstream MCP server (`tests/echo_server.py`, Streamable HTTP, inside the `eval-upstream` container). Each measured product gets three trials of initialize, 30 echo tool calls and 200 concurrent `tools/list` requests. Image digests and RSS are in the JSON.

| Product | Status | Initialize ms (3 trials) | echo p50 / p95 ms | tools/list req/s | Non-200 | Idle RSS |
| --- | --- | --- | --- | --- | --- | ---: |
| Bifrost (`maximhq/bifrost@sha256:1d0a243b...`) | measured | 1.90 / 1.81 / 1.85 | 8.69 / 9.17, 8.68 / 9.08, 8.73 / 9.50 | 908.6 / 891.1 / 911.6 | 0 / 0 / 0 | 217,907 KiB |
| Docker MCP Gateway (`docker/mcp-gateway@sha256:bae58d80...`) | blocked | | | | | 9,752 KiB |
| Obot (`ghcr.io/obot-platform/obot:v0.30.0`) | blocked | | | | | |

Bifrost peak RSS per trial was 218,010, 193,741 and 194,048 KiB (about 190 to 213 MiB).

Docker MCP Gateway started, resolved the `echo` tool through the upstream and answered tool calls in 2.56 and 3.39 ms according to its container log. It is marked blocked because the concurrent `tools/list` step failed with a client `ReadTimeout`; no three-trial latency set exists for it yet. Reproduce with `python tests/competitive.py -v`.

Obot is blocked by setup, not by performance: it needs an IdP or local provider, then vMCP and server registration through its API before an MCP endpoint exists. Automated configuration is not implemented. Procedure: follow `docs.obot.ai/v0.30.0` installation and `mcp-gateway connect-clients`, then point the same client at `/mcp-connect/{id}`.

Fairness: rivals proxy the identical HTTP upstream, and the echo tool name is resolved from each gateway's `tools/list` because Bifrost prefixes client names (`eval-echo`). AnywhereMCP's own latency above uses native workspace tools; cross-product numbers stay indicative until an adapter exposes the same upstream through AnywhereMCP.

### Earlier dispatches

- Run [52151082555](https://github.com/farrashaykar/AnywhereMCP/actions/runs/52151082555), commit `2a786d6`, generated 2026-12-27T18:18:17Z. Raw files: [`evaluation.json`](evaluation/2026-12-27-2a786d6/evaluation.json), [`evaluation.csv`](evaluation/2026-12-27-2a786d6/evaluation.csv). Peak RSS 12,764 KiB, CPU 1.04 s; startup 22.2 ms, initialize p50 0.71 ms, tools/list p50 0.78 ms, read 1 KB p50 2.35 ms, write 1 KB p50 2.53 ms, approval round trip p50 5.34 ms, concurrency 8 at 916.8 requests/s with 200/200 ok.
- Run [52151383624](https://github.com/farrashaykar/AnywhereMCP/actions/runs/52151383624), commit `6073353`, generated 2026-12-27T18:20:42Z. Raw files: [`evaluation.json`](evaluation/2026-12-27-6073353/evaluation.json), [`evaluation.csv`](evaluation/2026-12-27-6073353/evaluation.csv), [`competitive.json`](evaluation/2026-12-27-6073353/competitive.json). Bifrost measured for the first time (echo p50 8.32 to 8.53 ms, tools/list 930 to 962 requests/s); Docker MCP Gateway blocked on a client timeout (phase not yet labelled); peak RSS for Bifrost not yet parsed.

## Method

- Latency per scenario reports p50, p95, p99, min and max from the recorded samples. Tool errors are detected at the JSON-RPC result level (`isError`) and in `structuredContent`, so an error reply is never counted as a successful call.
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

Soak testing is separate: dispatch the **Soak** workflow for the 6 hour CI run, or follow `RELIABILITY.md` for the 24 hour self-host procedure.

## Status (2026-12-28)

- Evaluation job: green on run `52151803630`; numbers above.
- Competitive job: green, with Bifrost measured and Docker MCP Gateway and Obot blocked for the reasons above.
- Soak: not run yet. The 6 hour CI soak and 24 hour procedure are scheduled for v2.1.0.

## Naming history

Runs before 2026-12-26 used `tests/bench.py`, the Benchmarks workflow and `bench-results/` artifacts. The suite was renamed to evaluation; old artifacts keep their old names.
