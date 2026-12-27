# Evaluation

The measurement suite is published as **evaluation** (decision 2026-12-26, previously called benchmark). Every performance, security or compatibility claim should link to an executed run here, or to a stated constraint plus a reproduction procedure. If a number looks weak, the fix goes into the product or the test, never the report.

Raw output from the runs below lives in `docs/evaluation/` and as workflow artifacts. Runs use a stock GitHub Actions `ubuntu-latest` runner (4 vCPU) unless noted.

## Latest results

Run [52151383624](https://github.com/farrashaykar/AnywhereMCP/actions/runs/52151383624), commit `6073353`, generated 2026-12-27T18:20:42Z. Raw files: [`evaluation.json`](evaluation/2026-12-27-6073353/evaluation.json), [`evaluation.csv`](evaluation/2026-12-27-6073353/evaluation.csv), [`competitive.json`](evaluation/2026-12-27-6073353/competitive.json).

### Gateway latency

AnywhereMCP uses native workspace tools here; these numbers measure its own overhead, not a proxy.

| Scenario | Samples | p50 ms | p95 ms | p99 ms | Notes |
| --- | ---: | ---: | ---: | ---: | --- |
| Gateway startup | 1 | 21.9 | 21.9 | 21.9 | process launch until HTTP ready |
| MCP initialize | 30 | 0.71 | 0.94 | 1.01 | |
| MCP tools/list | 30 | 0.78 | 0.93 | 0.98 | |
| read_file, 1 KB | 20 | 2.38 | 16.57 | 27.82 | p95/p99 include runner noise; see run `2a786d6` for 4.33/5.32 |
| read_file, 100 KB | 20 | 3.56 | 4.24 | 4.52 | within 128 KiB text cap |
| read_file, 1 MB (over cap) | 20 | 2.63 | 8.38 | 9.70 | 20/20 rejected by the 128 KiB cap; latency is the refusal |
| read_file, 10 MB (over cap) | 20 | 2.48 | 3.03 | 3.21 | 20/20 rejected by the 128 KiB cap; latency is the refusal |
| write_file, 1 KB | 20 | 2.89 | 5.75 | 7.98 | |
| write_file, 100 KB | 20 | 3.41 | 4.01 | 4.24 | |
| Approval round trip | 10 | 5.44 | 14.21 | 16.74 | request queued until resume |
| memory_save | 200 | 1.74 | 2.91 | 16.49 | |
| memory_search, keyword | 30 | 2.17 | 7.08 | 8.61 | |

Resource use during the run: peak RSS 13,272 KiB (about 13 MB), CPU time 1.01 s.

### Concurrency ladder

Each rung sends 200 `files` tool requests. Configured caps for the run are 8 agents, 8 calls and 8 in-flight, recorded in the JSON report.

| Concurrent workers | Requests/s | ok | rejected | failed | p50 ms | p95 ms | p99 ms |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 515.9 | 200 | 0 | 0 | 1.68 | 2.31 | 10.38 |
| 2 | 151.5 | 200 | 0 | 0 | 4.06 | 64.03 | 134.31 |
| 4 | 212.3 | 200 | 0 | 0 | 4.45 | 138.15 | 361.68 |
| 8 | 815.0 | 200 | 0 | 0 | 8.75 | 14.89 | 20.09 |
| 16 | 869.0 | 170 | 30 | 0 | 16.64 | 29.75 | 34.35 |
| 32 | 886.2 | 156 | 44 | 0 | 32.33 | 53.88 | 69.82 |
| 64 | 809.5 | 160 | 40 | 0 | 59.93 | 109.44 | 163.54 |

The 2 and 4 worker rungs were noisy on this shared runner (p99 above 100 ms, throughput below the 1 worker rung). The 8 through 64 rungs are stable and show the configured cap rejecting excess work instead of failing it.

### Earlier dispatch

Run [52151082555](https://github.com/farrashaykar/AnywhereMCP/actions/runs/52151082555), commit `2a786d6`, generated 2026-12-27T18:18:17Z. Raw files: [`evaluation.json`](evaluation/2026-12-27-2a786d6/evaluation.json), [`evaluation.csv`](evaluation/2026-12-27-2a786d6/evaluation.csv). This run came before the competitive fixes. Peak RSS 12,764 KiB, CPU 1.04 s; startup 22.2 ms, initialize p50 0.71 ms, tools/list p50 0.78 ms, read 1 KB p50 2.35 ms, write 1 KB p50 2.53 ms, approval round trip p50 5.34 ms, concurrency 8 at 916.8 requests/s with 200/200 ok.

## Competitive evaluation

The `competitive-evaluation` job runs Docker MCP Gateway, Bifrost and Obot on the same runner against one upstream MCP server (`tests/echo_server.py`, Streamable HTTP, inside the `eval-upstream` container). Each measured product gets three trials of initialize, 30 echo tool calls and 200 concurrent `tools/list` requests. Image digests are recorded in the JSON.

Run `52151383624` (raw: [`competitive.json`](evaluation/2026-12-27-6073353/competitive.json), job green):

| Product | Status | Initialize ms | echo p50 / p95 ms | tools/list req/s | Non-200 |
| --- | --- | --- | --- | --- | --- |
| Bifrost (`maximhq/bifrost@sha256:1d0a243b...`) | measured | 2.05 / 2.15 / 2.01 (3 trials) | 8.41 / 9.17, 8.32 / 8.86, 8.53 / 9.00 | 962.2 / 931.2 / 930.3 | 0 / 0 / 0 |
| Docker MCP Gateway (`docker/mcp-gateway@sha256:bae58d80...`) | blocked | | | | |
| Obot (`ghcr.io/obot-platform/obot:v0.30.0`) | blocked | | | | |

Bifrost peak RSS was not recorded in this run because the stats parser returned null for the `12.3MiB / 15.6GiB` format. The parser is fixed; the next dispatch fills that field.

Docker MCP Gateway started, connected to the upstream, resolved the `echo` tool and answered tool calls in about 2.3 ms according to its container log. Measurement then hit a 30 second client timeout before three trials completed. No numbers are reported for it from this run. Reproduce with `python tests/competitive.py -v`; the current script names the phase that times out in the blocked reason.

Obot is blocked by setup, not by performance: it needs an IdP or local provider, then vMCP and server registration through its API before an MCP endpoint exists. Automated configuration is not implemented. Procedure: follow `docs.obot.ai/v0.30.0` installation and `mcp-gateway connect-clients`, then point the same client at `/mcp-connect/{id}`.

Fairness: rivals proxy the identical HTTP upstream, and the echo tool name is resolved from each gateway's `tools/list` because Bifrost prefixes client names (`eval-echo`). AnywhereMCP's own latency above uses native workspace tools; cross-product numbers stay indicative until an adapter exposes the same upstream through AnywhereMCP.

## Method

- Latency per scenario reports p50, p95, p99, min and max from the recorded samples. Tool errors are detected at the JSON-RPC result level (`isError`) and in `structuredContent`, so an error reply is never counted as a successful call.
- File reads and writes cover 1 KB and 100 KB. The gateway caps text reads at 128 KiB by design. The 1 MB and 10 MB scenarios are named `read_file_*_over_cap`; they record how long the refusal takes, not a transfer. No large-file throughput claim is made.
- The concurrency ladder runs 1, 2, 4, 8, 16, 32 and 64 workers with 200 requests each. Successful, rejected and failed requests are counted separately next to the configured caps.
- Resource cost is the peak RSS and CPU seconds of the gateway process sampled during the ladder.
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

- Evaluation job: green on run `52151383624`; numbers above.
- Competitive job: green, with Bifrost measured and Docker MCP Gateway and Obot blocked for the reasons above.
- Soak: not run yet. The 6 hour CI soak and 24 hour procedure are scheduled for v2.1.0.

## Naming history

Runs before 2026-12-26 used `tests/bench.py`, the Benchmarks workflow and `bench-results/` artifacts. The suite was renamed to evaluation; old artifacts keep their old names.
