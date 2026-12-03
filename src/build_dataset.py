"""Lọc: chấm lại toàn bộ pool bằng verifier hiện tại, giữ PASS (bỏ trùng), xuất số liệu.

  python src/build_dataset.py --raw data/raw.jsonl

Đầu ra (thư mục data/<tên file raw>/, ví dụ data/raw/):
  dataset.jsonl   mẫu PASS đã bỏ trùng (prompt, response, answer, metadata)
  rejected.jsonl  mọi lượt FAIL kèm lý do
  stats.json      số liệu; cũng in bảng markdown để dán vào README

Chấm lại (thay vì tin verdict lúc sinh) để khi vá verifier thì cả pool được chấm theo bản mới.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from verifier import verify

sys.stdout.reconfigure(encoding="utf-8")


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw.jsonl")
    a = ap.parse_args()
    raw = Path(a.raw)
    recs = [json.loads(l) for l in raw.read_text(encoding="utf-8").splitlines() if l.strip()]

    reasons = Counter()
    per_task = defaultdict(list)
    per_level = defaultdict(lambda: [0, 0])
    per_tmpl = defaultdict(lambda: [0, 0])
    kept, rejected, seen = [], [], set()
    n_dup = n_err = n_changed = n_fmt_has_gold = 0
    FORMAT = {"no_answer_line", "answer_not_last_line", "multiple_answer_lines", "no_number", "too_long"}

    for r in recs:
        t = r["task"]
        v = verify(r["response"], t["answer"])
        if v["passed"] != r["verdict"]["passed"]:
            n_changed += 1
        if r.get("error"):
            n_err += 1
        reasons[v["reason"]] += 1
        per_task[t["seed"]].append(v["passed"])
        per_level[t["level"]][0] += v["passed"]; per_level[t["level"]][1] += 1
        per_tmpl[t["template"]][0] += v["passed"]; per_tmpl[t["template"]][1] += 1
        if v["passed"]:
            key = (t["seed"], norm(r["response"]))
            if key in seen:
                n_dup += 1
                continue
            seen.add(key)
            kept.append({"prompt": r["prompt"], "response": r["response"], "answer": t["answer"],
                         "seed": t["seed"], "template": t["template"], "level": t["level"],
                         "model": r["model"], "gen_seed": r["gen_seed"]})
        else:
            if v["reason"] in FORMAT and str(t["answer"]) in re.findall(r"-?\d+", r["response"]):
                n_fmt_has_gold += 1  # có thể đúng đáp số nhưng sai định dạng: ước lượng false negative
            rejected.append({"seed": t["seed"], "template": t["template"], "level": t["level"],
                             "answer": t["answer"], "reason": v["reason"], "got": v.get("got"),
                             "response": r["response"], "error": r.get("error")})

    n = len(recs)
    n_pass = reasons["ok"]
    tasks = list(per_task.values())
    stats = {
        "raw_file": str(raw), "models": sorted({r["model"] for r in recs}),
        "runs": n, "tasks": len(tasks), "pass": n_pass, "fail": n - n_pass,
        "pass_rate": round(n_pass / n, 4) if n else None,
        "kept_after_dedupe": len(kept), "duplicates_removed": n_dup,
        "request_errors": n_err, "verdict_changed_on_rescore": n_changed,
        "format_fail_but_gold_number_in_text": n_fmt_has_gold,
        "fail_reasons": {k: c for k, c in reasons.most_common() if k != "ok"},
        "tasks_with_any_pass": sum(any(x) for x in tasks),
        "tasks_mixed_pass_fail": sum(any(x) and not all(x) for x in tasks),
        "tasks_all_pass": sum(all(x) for x in tasks),
        "tasks_all_fail": sum(not any(x) for x in tasks),
        "pass_by_level": {f"L{k}": f"{p}/{m}" for k, (p, m) in sorted(per_level.items())},
        "pass_by_template": {k: f"{p}/{m}" for k, (p, m) in sorted(per_tmpl.items())},
    }

    d = raw.parent / raw.stem
    d.mkdir(parents=True, exist_ok=True)
    (d / "dataset.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in kept), encoding="utf-8")
    (d / "rejected.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rejected), encoding="utf-8")
    (d / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"| Chỉ số | Giá trị |\n|---|---|")
    for k in ["models", "tasks", "runs", "pass", "fail", "pass_rate", "duplicates_removed", "kept_after_dedupe",
              "tasks_with_any_pass", "tasks_mixed_pass_fail", "tasks_all_pass", "tasks_all_fail",
              "request_errors", "verdict_changed_on_rescore", "fail_reasons", "format_fail_but_gold_number_in_text", "pass_by_level", "pass_by_template"]:
        print(f"| {k} | {stats[k]} |")
    print(f"\nĐã ghi {d / 'dataset.jsonl'}, {d / 'rejected.jsonl'}, {d / 'stats.json'}")


if __name__ == "__main__":
    main()
