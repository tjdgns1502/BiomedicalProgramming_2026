"""Replay the Week 9 requests and summarize vLLM's reported usage."""
import argparse
import csv
import hashlib
import http.client
import json
from pathlib import Path
import secrets
import socket
from statistics import median
from time import perf_counter

HERE = Path(__file__).resolve().parent
QUALITY = tuple(f"q{i}-{variant}" for i in range(1, 4)
                for variant in (("adapted", "common") if i == 2 else ("common", "adapted")))
CASES = ("cold", "cross_week", "same_week")


class UnixHTTP(http.client.HTTPConnection):
    def __init__(self, path):
        super().__init__("localhost", timeout=120)
        self.path = path

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self.path)


def read_prompts():
    hashes = json.loads((HERE / "prompt-hashes.json").read_text(encoding="utf-8"))
    prompts = {}
    for label in (*QUALITY, "timing", "prime8", "prime9"):
        data = (HERE / "prompts" / f"{label}.txt").read_bytes()
        if hashlib.sha256(data).hexdigest() != hashes[label]:
            raise ValueError(f"Prompt SHA-256 mismatch: {label}")
        prompts[label] = data.decode("utf-8")
    return prompts, hashes


def request(socket_path, prompt, namespace, limit, fixed):
    payload = {
        "model": "paper-review",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "max_tokens": limit,
        "cache_salt": namespace,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    if fixed:
        payload.update(min_tokens=limit, ignore_eos=True)
    connection = UnixHTTP(socket_path)
    parts = []
    first = usage = finish = None
    done = False
    start = perf_counter()
    try:
        connection.request("POST", "/v1/chat/completions", json.dumps(payload).encode(),
                           {"Content-Type": "application/json"})
        with connection.getresponse() as response:
            if response.status != 200:
                raise RuntimeError(f"vLLM HTTP {response.status}: {response.read().decode(errors='replace')}")
            for line in response:
                if not line.startswith(b"data:"):
                    continue
                data = line[5:].strip()
                if data == b"[DONE]":
                    done = True
                    break
                event = json.loads(data)
                if event.get("error"):
                    raise RuntimeError(event["error"])
                usage = event.get("usage") or usage
                for choice in event.get("choices", []):
                    finish = choice.get("finish_reason") or finish
                    content = choice.get("delta", {}).get("content")
                    if content:
                        if first is None:
                            first = perf_counter() - start
                        parts.append(content)
    finally:
        connection.close()
    total = perf_counter() - start
    if not done or first is None or usage is None or finish is None:
        raise RuntimeError("Incomplete vLLM response or missing usage")
    if fixed and usage["completion_tokens"] != limit:
        raise RuntimeError("Fixed-length request did not produce the required number of tokens")
    return first, total, usage, finish, "".join(parts)


def run(mode, socket_path, output, repeats):
    prompts, hashes = read_prompts()
    include_quality = mode in {"on", "quality"}
    mode = "on" if mode == "on-cache" else mode
    with (output / f"events-{mode}.jsonl").open("x", encoding="utf-8") as log:
        def record(kind, case, label, pair, salt, limit, fixed):
            first, total, usage, finish, answer = request(socket_path, prompts[label], salt, limit, fixed)
            details = usage.get("prompt_tokens_details") or {}
            if "cached_tokens" not in details and mode != "off":
                raise RuntimeError("No cached_tokens in vLLM usage; check server flags")
            cached = details.get("cached_tokens") or 0
            if mode == "off" or kind in {"quality", "setup", "prime"} or case == "cold":
                if cached != 0:
                    raise RuntimeError(f"Unexpected cache hit: {mode}/{kind}/{case}")
            row = dict(mode=mode, kind=kind, case=case, label=label, pair=pair,
                       prompt_sha256=hashes[label], usage=usage, cached_tokens=cached,
                       first_s=first, total_s=total, finish_reason=finish,
                       answer=answer if kind == "quality" else None)
            log.write(json.dumps(row, ensure_ascii=False) + "\n")
            log.flush()
            print(f"{mode}/{kind}/{case} [{pair}] cached={cached} finish={finish}", flush=True)

        if mode != "quality":
            record("setup", "warmup", "prime9", 0, secrets.token_hex(32), 16, True)
            cases = CASES if mode == "on" else ("cold",)
            for i in range(repeats):
                shift = i % len(cases)
                for case in cases[shift:] + cases[:shift]:
                    namespace = secrets.token_hex(32)
                    if case != "cold":
                        prime = "prime8" if case == "cross_week" else "prime9"
                        record("prime", case, prime, i + 1, namespace, 16, True)
                    record("timing", case, "timing", i + 1, namespace, 128, True)
        if include_quality:
            for label in QUALITY:
                record("quality", label, label, int(label[1]), secrets.token_hex(32), 700, False)


def summary(output):
    rows = [json.loads(line) for file in sorted(output.glob("events-*.jsonl"))
            for line in file.read_text(encoding="utf-8").splitlines()]
    timing = {}
    for mode, case in sorted({(r["mode"], r["case"]) for r in rows if r["kind"] == "timing"}):
        group = [r for r in rows if (r["mode"], r["case"], r["kind"]) == (mode, case, "timing")]
        hits = [r["cached_tokens"] for r in group]
        prompt_tokens = [r["usage"]["prompt_tokens"] for r in group]
        timing[f"{mode}/{case}"] = dict(
            n=len(group), prompt_tokens=prompt_tokens, cached_tokens=hits,
            hit_percent=round(100 * sum(hits) / sum(prompt_tokens), 2),
            output_tokens=128,
            median_first_ms=round(1000 * median(r["first_s"] for r in group), 3),
            median_total_s=round(median(r["total_s"] for r in group), 6),
            min_total_s=round(min(r["total_s"] for r in group), 6),
            max_total_s=round(max(r["total_s"] for r in group), 6),
        )
    quality = [{k: r[k] for k in ("label", "prompt_sha256", "usage", "finish_reason")}
               for r in rows if r["kind"] == "quality"]
    gpu = {}
    for phase in ("off", "on", "quality"):
        samples = output / f"gpu-{phase}-samples.csv"
        if samples.is_file():
            with samples.open(encoding="utf-8", newline="") as file:
                values = [int(row[1]) for row in csv.reader(file)]
            before = int((output / f"gpu-{phase}-before.txt").read_text())
            after = int((output / f"gpu-{phase}-after.txt").read_text())
            gpu[phase] = dict(before_mib=before, peak_mib=max(values), after_mib=after,
                              peak_above_baseline_mib=max(values) - before, samples=len(values))
    result = json.dumps(dict(timing=timing, quality=quality, gpu_memory=gpu), ensure_ascii=False, indent=2)
    (output / "summary.json").write_text(result + "\n", encoding="utf-8")
    print(result)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("off", "on", "on-cache", "quality", "summarize", "verify"))
    parser.add_argument("--socket")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--repeats", type=int, default=6)
    args = parser.parse_args()
    if args.mode == "verify":
        prompts, _ = read_prompts()
        print(f"Verified SHA-256 for {len(prompts)} prompts")
    elif args.output is None:
        parser.error("--output is required")
    elif args.mode == "summarize":
        summary(args.output)
    elif args.repeats < 1 or not args.socket:
        parser.error("--socket and a positive --repeats are required")
    else:
        run(args.mode, args.socket, args.output, args.repeats)


if __name__ == "__main__":
    main()
