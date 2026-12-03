"""Sinh dữ liệu: cho model (Ollama local) giải N task × k lượt, lưu MỌI lượt kèm kết quả chấm.

Ví dụ:
  python src/generate.py --tasks 10 --k 4 --out data/pilot.jsonl          # đo pass rate trước
  python src/generate.py --tasks 60 --k 4 --out data/raw.jsonl            # chạy thật

Chạy lại cùng lệnh thì bỏ qua các lượt đã có trong file (resume được khi bị ngắt).
Mỗi lượt có seed riêng = task_seed * 1000 + j, nên chạy lại cho kết quả giống nhau
(với cùng model, cùng phiên bản Ollama, cùng máy).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from env import reset, step

sys.stdout.reconfigure(encoding="utf-8")


def ask_ollama(host: str, model: str, prompt: str, temperature: float, seed: int, max_tokens: int) -> dict:
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "options": {"temperature": temperature, "seed": seed, "num_predict": max_tokens},
    }).encode()
    req = urllib.request.Request(f"{host}/api/chat", data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as resp:
        return json.loads(resp.read())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="qwen2.5:1.5b")
    ap.add_argument("--tasks", type=int, default=10, help="số task, seed từ --seed-start")
    ap.add_argument("--seed-start", type=int, default=0)
    ap.add_argument("--k", type=int, default=4, help="số lượt mỗi task")
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--max-tokens", type=int, default=400)
    ap.add_argument("--host", default="http://localhost:11434")
    ap.add_argument("--out", default="data/raw.jsonl")
    a = ap.parse_args()

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            done.add((r["model"], r["task"]["seed"], r["sample"]))

    total, n_pass, t0 = a.tasks * a.k, 0, time.time()
    i = 0
    with out.open("a", encoding="utf-8") as f:
        for seed in range(a.seed_start, a.seed_start + a.tasks):
            task = reset(seed)
            for j in range(a.k):
                i += 1
                if (a.model, seed, j) in done:
                    continue
                gen_seed = seed * 1000 + j
                t = time.time()
                try:
                    resp = ask_ollama(a.host, a.model, task.prompt, a.temperature, gen_seed, a.max_tokens)
                    text, err = resp["message"]["content"], None
                except Exception as e:  # lỗi mạng/Ollama: vẫn ghi lại, không bịa output
                    resp, text, err = {}, "", repr(e)
                result = step(task, text)
                rec = {
                    "model": a.model, "sample": j, "gen_seed": gen_seed,
                    "options": {"temperature": a.temperature, "max_tokens": a.max_tokens},
                    "task": task.to_dict(), "prompt": task.prompt, "response": text,
                    "verdict": result, "error": err,
                    "done_reason": resp.get("done_reason"), "eval_count": resp.get("eval_count"),
                    "latency_s": round(time.time() - t, 2),
                    "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                }
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                f.flush()
                n_pass += result["passed"]
                mark = "PASS" if result["passed"] else f"FAIL {result['reason']}"
                print(f"[{i}/{total}] seed {seed} L{task.level} {task.template:12} #{j}: {mark:28} "
                      f"({rec['latency_s']}s)" + (f" ERR {err}" if err else ""))
    print(f"Xong. Lượt mới trong lần chạy này: PASS {n_pass}. Thời gian {time.time() - t0:.0f}s. File: {out}")


if __name__ == "__main__":
    main()
