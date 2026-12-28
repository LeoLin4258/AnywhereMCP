"""Like-for-like gateway comparison on one runner. Best-effort adapters.

Same upstream server (tests/echo_server.py in the eval-upstream container,
Streamable HTTP), same client, same payloads, three trials. Products that
cannot be started or configured are recorded as blocked with the reason and a
reproduction procedure; no number is invented for them. Image digests and
runner specs are recorded for every run.
"""

import json
import os
import platform
import re
import statistics
import subprocess
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter

import httpx

HERE = Path(__file__).resolve().parent
TOKEN = "eval-compare-token"
TRIALS = 3


def run(*args, **kw):
    return subprocess.run(args, capture_output=True, text=True, **kw)


def docker(*args):
    return run("docker", *args)


def digest(image):
    pull = docker("pull", "-q", image)
    if pull.returncode != 0:
        raise Blocked(f"cannot pull {image}: {pull.stderr.strip()[:200]}")
    inspect = docker("inspect", "--format", "{{index .RepoDigests 0}}", image)
    return inspect.stdout.strip() or image


class Blocked(Exception):
    pass


def wait_http(url, headers=None, seconds=60):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            reply = httpx.get(url, headers=headers or {}, timeout=2, trust_env=False)
            if reply.status_code < 500:
                return
        except httpx.HTTPError:
            pass
        time.sleep(1)
    raise Blocked(f"{url} never became ready")


UPSTREAM = "eval-upstream"
NETWORK = "eval-net"
UPSTREAM_URL = f"http://{UPSTREAM}:8810/mcp"


def logs_tail(name):
    got = docker("logs", "--tail", "30", name)
    return (got.stdout + got.stderr).strip()[-600:]


def start_upstream():
    built = docker(
        "build", "-q", "-t", UPSTREAM,
        "-f", str(HERE / "Dockerfile.upstream"), str(HERE),
    )
    if built.returncode != 0:
        raise Blocked(f"upstream build failed: {built.stderr.strip()[:200]}")
    docker("network", "create", NETWORK)
    docker("rm", "-f", UPSTREAM)
    started = docker(
        "run", "-d", "--name", UPSTREAM, "--network", NETWORK,
        "-p", "8810:8810", UPSTREAM,
    )
    if started.returncode != 0:
        raise Blocked(f"upstream start failed: {started.stderr.strip()[:200]}")
    wait_http("http://127.0.0.1:8810/mcp")


def container_rss_kib(name):
    stats = docker("stats", "--no-stream", "--format", "{{.MemUsage}}", name)
    if stats.returncode != 0:
        return None
    value = stats.stdout.split("/")[0].strip()
    match = re.match(r"([\d.]+)\s*([A-Za-z]+)", value)
    if not match:
        return None
    number, unit = match.groups()
    factor = {"KiB": 1, "MiB": 1024, "GiB": 1024 * 1024, "kB": 1, "MB": 1024, "GB": 1024 * 1024, "B": 1 / 1024}
    return round(float(number) * factor.get(unit, 1))


def start_docker_gateway():
    image = "docker/mcp-gateway:v0.44.3"
    reference = digest(image)
    catalog = HERE / "competitive-docker.yaml"
    catalog.write_text(
        "registry:\n"
        "  eval:\n"
        "    remote:\n"
        f'      url: "{UPSTREAM_URL}"\n'
        "      transport_type: http\n"
    )
    name = "eval-docker-gw"
    docker("rm", "-f", name)
    started = docker(
        "run", "-d", "--name", name, "--network", NETWORK, "-p", "8811:8811",
        "-v", f"{catalog}:/root/.docker/mcp/catalogs/eval.yaml:ro",
        "-v", "/var/run/docker.sock:/var/run/docker.sock",
        "-e", f"MCP_GATEWAY_AUTH_TOKEN={TOKEN}",
        "-e", "DOCKER_MCP_ALLOW_INSECURE_REMOTE_URLS=true",
        image,
        "--catalog=/root/.docker/mcp/catalogs/eval.yaml", "--servers=eval",
        "--transport=streaming", "--port=8811", "--verbose",
    )
    if started.returncode != 0:
        raise Blocked(f"docker gateway start failed: {started.stderr.strip()[:200]}")
    try:
        wait_http("http://127.0.0.1:8811/health")
    except Blocked as exc:
        raise Blocked(f"{exc}; logs: {logs_tail(name)}") from exc
    return name, "http://127.0.0.1:8811/mcp", {"Authorization": f"Bearer {TOKEN}"}, reference


def start_bifrost():
    image = "maximhq/bifrost:v2.9.2"
    reference = digest(image)
    vk = f"sk-bf-{TOKEN}"
    config = HERE / "competitive-bifrost.json"
    config.write_text(json.dumps({
        "client": {"port": 8080, "host": "0.0.0.0", "enforce_auth_on_inference": True},
        "governance": {"virtual_keys": [{
            "id": "vk-eval", "name": "eval", "value": vk, "is_active": True,
            "mcp_configs": [{"mcp_client_name": "eval", "tools_to_execute": ["*"]}],
        }]},
        "mcp": {"client_configs": [{
            "name": "eval", "connection_type": "http",
            "connection_string": UPSTREAM_URL, "tools_to_execute": ["*"],
        }]},
    }))
    name = "eval-bifrost"
    docker("rm", "-f", name)
    started = docker(
        "run", "-d", "--name", name, "--network", NETWORK, "-p", "8080:8080",
        "-v", f"{config}:/app/data/config.json:ro",
        image,
    )
    if started.returncode != 0:
        raise Blocked(f"bifrost start failed: {started.stderr.strip()[:200]}")
    try:
        wait_http("http://127.0.0.1:8080/health")
    except Blocked as exc:
        raise Blocked(f"{exc}; logs: {logs_tail(name)}") from exc
    return name, "http://127.0.0.1:8080/mcp", {"x-bf-vk": vk}, reference


def start_obot():
    image = "ghcr.io/obot-platform/obot:v0.30.0"
    reference = digest(image)
    name = "eval-obot"
    docker("rm", "-f", name)
    started = docker(
        "run", "-d", "--name", name, "-p", "8080:8080",
        "-v", "obot-eval-data:/data",
        "-v", "/var/run/docker.sock:/var/run/docker.sock",
        "-e", "OBOT_SERVER_ENABLE_AUTHENTICATION=true",
        "-e", f"OBOT_BOOTSTRAP_TOKEN={TOKEN}",
        image,
    )
    if started.returncode != 0:
        raise Blocked(f"obot start failed: {started.stderr.strip()[:200]}")
    wait_http("http://127.0.0.1:8080/api/healthz")
    raise Blocked(
        "Obot requires IdP/local-provider setup plus vMCP and server registration "
        "through its API before an MCP endpoint exists; automated configuration is "
        "not implemented here. Procedure: docs.obot.ai/v0.30.0 installation + "
        "mcp-gateway connect-clients, then point the same client at /mcp-connect/{id}."
    )


PRODUCTS = {
    "docker-mcp-gateway": start_docker_gateway,
    "bifrost": start_bifrost,
    "obot": start_obot,
}


def parse_reply(reply):
    if reply.status_code != 200:
        raise Blocked(f"HTTP {reply.status_code}: {reply.text[:200]}")
    if "text/event-stream" in reply.headers.get("content-type", ""):
        for line in reply.text.splitlines():
            if line.startswith("data:"):
                return json.loads(line[5:].strip())
        raise Blocked("SSE response without a data line")
    return reply.json()


def echo_tool_name(client, base):
    try:
        reply = client.post(base, json={"jsonrpc": "2.0", "id": 4, "method": "tools/list"})
    except httpx.HTTPError as exc:
        raise Blocked(f"tools/list failed: {exc!r}") from exc
    body = parse_reply(reply)
    if "result" not in body:
        raise Blocked(f"tools/list rejected: {reply.text[:200]}")
    names = [tool.get("name", "") for tool in body["result"].get("tools", [])]
    if not names:
        raise Blocked("gateway listed no tools from the upstream server")
    for name in names:
        if name == "echo" or name.endswith("-echo") or name.endswith("_echo"):
            return name
    raise Blocked(f"no echo tool in tools/list: {names[:10]}")


def measure(base, headers):
    client = httpx.Client(trust_env=False, timeout=30, headers={
        **headers, "Accept": "application/json, text/event-stream",
    })
    payload = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
        "protocolVersion": "2025-06-18", "capabilities": {},
        "clientInfo": {"name": "evaluation", "version": "1"},
    }}
    began = perf_counter()
    try:
        reply = client.post(base, json=payload)
    except httpx.HTTPError as exc:
        raise Blocked(f"initialize failed: {exc!r}") from exc
    init_ms = 1000 * (perf_counter() - began)
    if "result" not in parse_reply(reply):
        raise Blocked(f"initialize rejected: {reply.text[:200]}")
    session = reply.headers.get("mcp-session-id")
    if session:
        client.headers["mcp-session-id"] = session
    tool = echo_tool_name(client, base)
    lat = []
    for _ in range(30):
        began = perf_counter()
        try:
            call = client.post(base, json={"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                                           "params": {"name": tool, "arguments": {"text": "ping"}}})
        except httpx.HTTPError as exc:
            raise Blocked(f"tools/call failed: {exc!r}") from exc
        lat.append(1000 * (perf_counter() - began))
        body = parse_reply(call)
        if "result" not in body or body["result"].get("isError"):
            raise Blocked(f"tools/call rejected or errored: {call.text[:200]}")
    with ThreadPoolExecutor(8) as pool:
        began = perf_counter()
        try:
            codes = list(pool.map(lambda _: client.post(base, json={
                "jsonrpc": "2.0", "id": 3, "method": "tools/list",
            }).status_code, range(200)))
        except httpx.HTTPError as exc:
            raise Blocked(f"concurrent tools/list failed: {exc!r}") from exc
        elapsed = perf_counter() - began
    client.close()
    bad = {code: codes.count(code) for code in sorted(set(codes)) if code != 200}
    if bad:
        raise Blocked(f"concurrent tools/list returned non-200 status counts: {bad}")
    return {
        "initialize_ms": round(init_ms, 3),
        "tool_call": {
            "p50_ms": round(statistics.median(lat), 3),
            "p95_ms": round(sorted(lat)[int(0.95 * (len(lat) - 1))], 3),
            "max_ms": round(max(lat), 3),
        },
        "tools_list_rps": round(200 / elapsed, 1),
        "tools_list_non200": sum(c != 200 for c in codes),
    }


class Competitive(unittest.TestCase):
    def test_compare(self):
        results = {}
        try:
            start_upstream()
        except Blocked as exc:
            for product in PRODUCTS:
                results[product] = {
                    "product": product, "trials": [],
                    "status": "blocked", "reason": f"upstream: {exc}",
                }
        else:
            for product, starter in PRODUCTS.items():
                entry = {"product": product, "trials": []}
                name = None
                try:
                    name, base, headers, reference = starter()
                    entry["image"] = reference
                    entry["idle_rss_kib"] = container_rss_kib(name)
                    for _ in range(TRIALS):
                        try:
                            trial = measure(base, headers)
                        except (httpx.HTTPError, ValueError, KeyError) as exc:
                            raise Blocked(f"measurement failed: {exc}") from exc
                        trial["post_trial_rss_kib"] = container_rss_kib(name)
                        entry["trials"].append(trial)
                    entry["status"] = "measured"
                except Blocked as exc:
                    entry["status"] = "blocked"
                    entry["reason"] = str(exc) + (f"; logs: {logs_tail(name)}" if name else "")
                finally:
                    if name:
                        docker("rm", "-f", name)
                results[product] = entry
        finally:
            docker("rm", "-f", UPSTREAM)
            docker("network", "rm", NETWORK)
        out = Path(os.environ.get("AMCP_EVAL_COMPARE_OUT", "evaluation-results/competitive"))
        out.mkdir(parents=True, exist_ok=True)
        report = {
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "platform": platform.platform(),
            "cpu_count": os.cpu_count(),
            "upstream": "tests/echo_server.py in the eval-upstream container (identical Streamable HTTP upstream for every product)",
            "transport": "Streamable HTTP",
            "trials": TRIALS,
            "fairness": "Competitors proxy the identical upstream; the echo tool is resolved from each gateway's tools/list because Bifrost prefixes client names (eval-echo). AnywhereMCP's own overhead is measured separately in evaluation.py with native workspace tools; cross-product figures are indicative until an adapter exposes the same upstream through AnywhereMCP.",
            "memory_sampling": "idle_rss_kib and post_trial_rss_kib are Docker stats --no-stream readings, not peak values",
            "products": results,
        }
        (out / "competitive.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps({k: v["status"] for k, v in results.items()}))
        self.assertTrue(any(v["status"] == "measured" for v in results.values()),
                        "no product could be measured; see reasons in competitive.json")


if __name__ == "__main__":
    unittest.main()
