"""Environment: Sinh bài toán lời văn tiếng Việt có đáp số nguyên.

Bốn phần:
  reset(seed)   -> Task (cùng seed -> cùng task; đáp án tính bằng code)
  action        -> một chuỗi văn bản model trả lời
  step(action)  -> chấm bằng verifier, kết thúc episode (single-turn)
  verify        -> xem verifier.py

Độ khó: level 1..3 = số bước tính. Template và level xoay vòng theo seed
(seed % 3 -> level, (seed // 3) % 6 -> template) để 18 tổ hợp được phủ đều.
"""
from __future__ import annotations

import random
import re
from dataclasses import dataclass, asdict

from verifier import verify

NAMES = ["Lan", "Minh", "Hùng", "Mai", "Tuấn", "Hoa", "Nam", "Linh", "Phương", "Đức"]
ITEMS = ["quyển vở", "cây bút", "hộp sữa", "cái bánh", "quả táo"]

PROMPT = (
    "Giải bài toán sau. Trình bày ngắn gọn từng bước.\n"
    "Dòng cuối cùng phải có đúng định dạng:\n"
    "ANSWER: <một số nguyên>\n\n"
    "Bài toán: {question}"
)


@dataclass
class Task:
    seed: int
    template: str
    level: int
    question: str
    answer: int

    @property
    def prompt(self) -> str:
        return PROMPT.format(question=self.question)

    def to_dict(self) -> dict:
        return asdict(self)


# ---------------------------------------------------------------- templates
# Mỗi template: (rng, level) -> (question, answer). Đáp án luôn là số nguyên.

def t_mua_sam(r: random.Random, lv: int):
    n, item = r.choice(NAMES), r.choice(ITEMS)
    a, b = r.randint(2, 9), r.randint(3, 15)
    total = a * b
    q = f"{n} mua {a} {item}, mỗi {item.split()[0]} giá {b} nghìn đồng."
    if lv == 1:
        return q + " Hỏi tổng cộng hết bao nhiêu nghìn đồng?", total
    if lv == 3:
        d, e = r.randint(2, 6), r.randint(4, 12)
        total += d * e
        q += f" Bạn ấy mua thêm {d} gói kẹo, mỗi gói {e} nghìn đồng."
    paid = (total // 50 + 1) * 50 + r.choice([0, 50, 100])
    q += f" {n} đưa {paid} nghìn đồng. Hỏi được thối lại bao nhiêu nghìn đồng?"
    return q, paid - total


def t_hop_but(r, lv):
    n = r.choice(NAMES)
    a, b = r.randint(3, 9), r.randint(6, 24)
    total = a * b
    q = f"{n} có {a} hộp bút, mỗi hộp có {b} cây."
    if lv == 1:
        return q + " Hỏi có tất cả bao nhiêu cây bút?", total
    if lv == 2:
        c = r.randint(1, total - 1)
        return q + f" {n} cho bạn {c} cây. Hỏi còn lại bao nhiêu cây?", total - c
    k = r.randint(3, 6)
    c = r.randint(1, total - 2 * k)
    c += (total - c) % k  # số còn lại chia hết cho k
    q += (f" {n} cho bạn {c} cây, rồi chia đều số còn lại vào {k} túi."
          " Hỏi mỗi túi có bao nhiêu cây?")
    return q, (total - c) // k


def t_quang_duong(r, lv):
    n = r.choice(NAMES)
    v, t = r.randint(25, 60), r.randint(2, 5)
    q = f"{n} đi xe máy với vận tốc {v} km/h trong {t} giờ."
    if lv == 1:
        return q + " Hỏi đi được bao nhiêu km?", v * t
    w = r.randint(3, 15)
    q += f" Sau đó đi bộ thêm {w} km."
    if lv == 2:
        return q + " Hỏi tổng cộng đã đi bao nhiêu km?", v * t + w
    D = v * t + w + r.randint(20, 150)
    return (f"Quãng đường từ nhà {n} về quê dài {D} km. " + q +
            " Hỏi còn bao nhiêu km nữa thì về đến quê?", D - v * t - w)


def t_tuoi(r, lv):
    b, d = r.randint(4, 15), r.randint(22, 35)
    if lv == 1:
        return f"Năm nay con {b} tuổi, mẹ hơn con {d} tuổi. Hỏi mẹ bao nhiêu tuổi?", b + d
    if lv == 2:
        y = r.randint(2, 10)
        return (f"Năm nay con {b} tuổi, mẹ hơn con {d} tuổi. "
                f"Hỏi {y} năm nữa tổng số tuổi của hai mẹ con là bao nhiêu?", 2 * b + d + 2 * y)
    # sau x năm tuổi mẹ gấp k lần tuổi con: mẹ+x = k(con+x)
    k, x = r.choice([2, 3]), r.randint(2, 12)
    child = r.randint(3, 10)
    mom = k * (child + x) - x
    return (f"Năm nay mẹ {mom} tuổi, con {child} tuổi. "
            f"Hỏi sau bao nhiêu năm nữa thì tuổi mẹ gấp {k} lần tuổi con?", x)


def t_giam_gia(r, lv):
    n, item = r.choice(NAMES), r.choice(["cái áo", "đôi giày", "cái cặp", "quyển sách"])
    p, pct = 20 * r.randint(5, 25), r.choice([10, 20, 25, 50])
    unit = p * (100 - pct) // 100
    q = f"Một {item} giá {p} nghìn đồng, đang giảm giá {pct}%."
    if lv == 1:
        return q + " Hỏi giá sau khi giảm là bao nhiêu nghìn đồng?", unit
    m = r.randint(2, 5)
    q += f" {n} mua {m} {item.split()[0]}."
    if lv == 2:
        return q + " Hỏi phải trả bao nhiêu nghìn đồng?", unit * m
    s = r.choice([15, 20, 25, 30])
    return q + f" Phí giao hàng là {s} nghìn đồng. Hỏi phải trả tất cả bao nhiêu nghìn đồng?", unit * m + s


def t_chia_keo(r, lv):
    k = r.randint(3, 8)
    if lv == 1:
        m = r.randint(4, 15)
        return f"Có {k * m} cái kẹo chia đều cho {k} bạn. Hỏi mỗi bạn được mấy cái?", m
    m, rem = r.randint(4, 15), r.randint(1, k - 1)
    total = k * m + rem
    if lv == 2:
        return (f"Có {total} cái kẹo chia đều cho {k} bạn, mỗi bạn nhận số kẹo bằng nhau "
                "và nhiều nhất có thể. Hỏi còn thừa mấy cái?", rem)
    e = r.randint(1, m - 1)
    return (f"Có {total} cái kẹo chia đều cho {k} bạn, mỗi bạn nhận số kẹo bằng nhau và "
            f"nhiều nhất có thể, phần thừa để lại trong hộp. Mỗi bạn ăn {e} cái. "
            "Hỏi tổng số kẹo chưa ăn (của các bạn và trong hộp) là bao nhiêu?", k * (m - e) + rem)


TEMPLATES = {f.__name__[2:]: f for f in
             [t_mua_sam, t_hop_but, t_quang_duong, t_tuoi, t_giam_gia, t_chia_keo]}
NAMES_T = list(TEMPLATES)

_NUM = re.compile(r"\d+")


def reset(seed: int) -> Task:
    """Sinh task xác định từ seed. Bỏ task mà đáp án xuất hiện sẵn trong đề
    (model chép một số trong đề sẽ ăn may) bằng cách sinh lại với attempt khác."""
    level = seed % 3 + 1
    name = NAMES_T[(seed // 3) % len(NAMES_T)]
    for attempt in range(100):
        r = random.Random(f"{seed}-{attempt}")
        q, ans = TEMPLATES[name](r, level)
        if ans > 0 and str(ans) not in _NUM.findall(q):
            return Task(seed, name, level, q, ans)
    raise RuntimeError(f"seed {seed}: không sinh được task không lộ đáp án")


def reference_solution(task: Task) -> str:
    return f"Đáp án tính bằng code.\nANSWER: {task.answer}"


def step(task: Task, action: str) -> dict:
    """Single-turn: model nộp một câu trả lời, verifier chấm, episode kết thúc."""
    return {"done": True, **verify(action, task.answer)}


if __name__ == "__main__":
    for s in range(6):
        t = reset(s * 4)
        print(f"[seed {t.seed} · {t.template} · L{t.level}] {t.question}  -> {t.answer}")
