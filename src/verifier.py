"""Verifier: PASS/FAIL kèm lý do. Chỉ dùng code, không dùng model.

Luật (v3):
  1. output không rỗng, tối đa MAX_CHARS ký tự
  2. có đúng MỘT chỗ "ANSWER:" (không phân biệt hoa thường, bỏ qua ** và `)
  3. dòng ANSWER là dòng không rỗng cuối cùng (không được "sửa lại" sau đó)
  4. sau "ANSWER:" có đúng MỘT số; được phép kèm đơn vị ("42 cây")
  5. số đó là số nguyên ("42", "42.0", "1.200" = 1200, "2.000" = 2000) và bằng đáp án

Giới hạn đã biết: chỉ kiểm đáp số, không kiểm lập luận.
"""
from __future__ import annotations

import re

MAX_CHARS = 4000
ANSWER_TAG = re.compile(r"answer\s*[:：]", re.I)
NUMBER = re.compile(r"-?\d+(?:[.,]\d+)*")
THOUSANDS = re.compile(r"-?\d{1,3}(?:[.,]\d{3})+")
INT_WITH_ZERO_DEC = re.compile(r"(-?\d+)(?:[.,]0+)?")


def parse_int(tok: str) -> int | None:
    # Ngữ cảnh tiếng Việt: nhóm 3 chữ số là phân cách hàng nghìn ("2.000" = 2000).
    # "42.0" / "42,00" là số thập phân bằng 0 -> 42. Số lẻ thật ("3,5") -> None.
    if THOUSANDS.fullmatch(tok):
        return int(re.sub(r"[.,]", "", tok))
    m = INT_WITH_ZERO_DEC.fullmatch(tok)
    return int(m.group(1)) if m else None


def _fail(reason: str, **kw) -> dict:
    return {"passed": False, "reason": reason, **kw}


def verify(output: str, answer: int) -> dict:
    if output is None or not output.strip():
        return _fail("empty")
    if len(output) > MAX_CHARS:
        return _fail("too_long")

    clean = output.replace("*", "").replace("`", "")
    tags = ANSWER_TAG.findall(clean)
    if not tags:
        return _fail("no_answer_line")
    if len(tags) > 1:
        return _fail("multiple_answer_lines")

    lines = [l.strip() for l in clean.splitlines() if l.strip()]
    if not ANSWER_TAG.search(lines[-1]):
        return _fail("answer_not_last_line")

    after = ANSWER_TAG.split(lines[-1], maxsplit=1)[1]
    nums = NUMBER.findall(after)
    if not nums:
        return _fail("no_number")
    if len(nums) > 1:
        return _fail("multiple_numbers", got=nums)
    got = parse_int(nums[0])
    if got is None:
        return _fail("not_integer", got=nums[0])
    if got != answer:
        return _fail("wrong_answer", got=got)
    return {"passed": True, "reason": "ok", "got": got}
