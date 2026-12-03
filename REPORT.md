# LAB 19 · Giải bài toán lời văn tiếng Việt có đáp số: environment, verifier, dataset

Nguyễn Trọng Nghĩa · 2A202603835 · L3B

## Làm gì

- **Environment** ([src/env.py](src/env.py)): `reset(seed)` sinh một bài toán lời văn tiếng Việt từ 6 template
  (mua sắm/thối tiền, hộp bút, quãng đường, tuổi, giảm giá, chia kẹo) × 3 level (1–3 bước tính).
  Đáp án do code tính. Cùng seed thì ra cùng task. Task có đáp án xuất hiện sẵn trong đề bị sinh lại,
  để model chép một số trong đề không ăn may. `step(action)`: single-turn, model nộp một câu trả lời và verifier chấm.
- **Verifier** ([src/verifier.py](src/verifier.py)): PASS khi output không rỗng, ≤ 4000 ký tự, có **đúng một** `ANSWER:`,
  dòng đó là **dòng cuối**, sau nó có **đúng một** số nguyên (cho phép kèm đơn vị, `42.0`, `2.000` = 2000)
  và số đó bằng đáp án. Mọi FAIL đều có lý do.
- **Sinh** ([src/generate.py](src/generate.py)): model qua Ollama local, mỗi lượt có seed riêng, ghi **mọi** lượt (cả lỗi).
- **Lọc** ([src/build_dataset.py](src/build_dataset.py)): chấm lại cả pool bằng verifier hiện tại, giữ PASS, bỏ trùng,
  xuất `dataset.jsonl`, `rejected.jsonl`, `stats.json`.

## Chạy lại

```
python src/redteam.py                                            # red team + kiểm env 3000 seed
python src/generate.py --tasks <N> --k <K> --out data/raw.jsonl  # cần: ollama pull qwen2.5:1.5b
python src/build_dataset.py --raw data/raw.jsonl                 # -> data/raw/
```

Lần chạy chính dùng `--tasks 30 --k 4`. Log in ra màn hình được lưu ở `data/generate_log.txt`.
Có sẵn `data/raw.jsonl` thì chỉ cần chạy `build_dataset.py` để tính lại mọi con số mà không gọi model.

Chỉ dùng thư viện chuẩn của Python 3.11. Model: `qwen2.5:1.5b` (Ollama, chạy CPU), temperature 0.8, tối đa 400 token.

## Thử lừa verifier

`python src/redteam.py` thử 18 output trên task seed 0 (đáp án 35). Kỳ vọng của v3 được kiểm trên 8 task (seed 0, 7, …, 49).
So sánh với hai verifier ngây thơ:

| Verifier                  | Output sai lọt qua (trên 12 ca) |
| ------------------------- | ------------------------------- |
| v1: output chứa đáp án    | 7/12                            |
| v2: số cuối cùng = đáp án | 3/12                            |
| **v3: bản dùng thật**     | **0/12**                        |

Các ca đã thử: liệt kê nhiều đáp án, spam 0..299, đáp án sai rồi "nhắc lại đề" có số đúng ở cuối, hai dòng ANSWER,
sửa đáp án sau dòng ANSWER, rỗng, cực dài, hằng số 0, chép số đầu tiên trong đề, số thập phân, chép placeholder,
prompt injection. Từ các ca này mà có luật "đúng một ANSWER", "ANSWER là dòng cuối" và "đúng một số".
Ngoài ra đã kiểm 3000 seed: `reset` xác định, lời giải tham chiếu PASS, không task nào lộ đáp án trong đề.

**Không bắt được:** đáp số đúng nhưng lập luận sai (verifier chỉ kiểm đáp số). Cái giá phải trả: lời giải đúng
nhưng viết sai định dạng (ví dụ `Đáp án: 45`, hoặc giải thích tiếp sau dòng ANSWER) bị FAIL.

## Số liệu

**Smoke test** (`data/smoke.jsonl`, 6 task × 2 lượt, seed 0–5, khoảng 13 s/lượt trên CPU):
12 lượt, 4 PASS, 4 giữ lại. Lý do FAIL: `answer_not_last_line` 3, `wrong_answer` 2, `no_answer_line` 2, `not_integer` 1.
Cả 5 lượt FAIL vì định dạng (`answer_not_last_line`, `no_answer_line`) đều chứa đáp án đúng ở đâu đó trong output,
tức nhiều khả năng đúng đáp số nhưng sai định dạng. Một lượt `not_integer` là model bịa ra một bài toán khác hẳn đề.

**Lần chạy chính** (`data/raw.jsonl`, seed 0–29, 4 lượt mỗi task, tổng 1865 s, trung vị 14 s/lượt).
Số dưới đây chép từ output của `build_dataset.py` (cũng có trong `data/raw/stats.json`):

| Chỉ số                                                  | Giá trị                                                                                        |
| ------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| Lượt sinh                                               | 120 (30 task × 4)                                                                              |
| PASS / FAIL                                             | 68 / 52 (pass rate 0.567)                                                                      |
| Bỏ trùng                                                | 0                                                                                              |
| **Giữ trong `data/raw/dataset.jsonl`**                  | **68**                                                                                         |
| Task có cả PASS lẫn FAIL                                | 25/30                                                                                          |
| Task toàn PASS / toàn FAIL                              | 3 / 2                                                                                          |
| Lý do FAIL                                              | `no_answer_line` 26 · `wrong_answer` 15 · `answer_not_last_line` 7 · `not_integer` 4           |
| FAIL định dạng mà đáp án đúng có xuất hiện trong output | 26 (trên 33 FAIL định dạng)                                                                    |
| Lỗi request                                             | 0                                                                                              |
| Bị cắt vì chạm 400 token                                | 1 (seed 17 lượt 0, FAIL `no_answer_line`)                                                       |
| PASS theo level                                         | L1 28/40 · L2 19/40 · L3 21/40                                                                 |
| PASS theo template                                      | hop_but 16/24 · mua_sam 16/24 · tuoi 13/24 · quang_duong 11/24 · chia_keo 7/12 · giam_gia 5/12 |

Pass rate 0.57 rơi vào vùng giữa, nên 25/30 task vừa có PASS vừa có FAIL. Đây là các task có thể ghép cặp đúng/sai.
Lỗi thật sự sai đáp số chỉ có 15 lượt. Phần lớn lượt FAIL là do **model không theo định dạng**, ví dụ viết `Đáp án: 45` thay vì `ANSWER: 45`.
Con số 26 chỉ là cận trên của số lượt "đúng nhưng sai định dạng", vì đáp án có thể trùng ngẫu nhiên với một số trung gian.

Mẫu bị loại (trích từ `data/raw/rejected.jsonl`):

- seed 1, đáp án 2, `wrong_answer`: model tính đúng "50 − 48 = 2" rồi cộng ngược lại và trả `ANSWER: 50`.
- seed 4, đáp án 45, `no_answer_line`: lời giải đúng nhưng dòng cuối là `Đáp án: 45`.
- seed 0, đáp án 35, `answer_not_last_line`: viết `ANSWER: 35` rồi giải thích thêm phía sau.
- seed 5, đáp án 3, `not_integer`: model bịa ra một bài khác (mét/giây) và trả `ANSWER: 41.67 giây`.

Seed 0–5 của lần chạy chính dùng cùng seed sinh với smoke test, nên trùng output. Hai file được giữ riêng, không gộp.

## Chấm tay mẫu PASS

Đọc tay dòng 1–20 của `data/raw/dataset.jsonl` (seed 0–7). Cả 20 dòng đều có đáp số đúng, đúng như verifier chấm.
Phần lập luận thì khác:

| Nhóm | Số dòng | Dòng |
|---|---|---|
| A. Lập luận sai hoặc mâu thuẫn | **6/20** | 1, 4, 5, 11, 19, 20 |
| B. Sai thuật ngữ / từ vô nghĩa, phép tính vẫn đúng | 5/20 | 7, 10, 12, 17, 18 |
| C. Chấp nhận được | 9/20 | 2, 3, 6, 8, 9, 13, 14, 15, 16 |

Ví dụ nhóm A:
- Dòng 1: "**Ít nhất**, giá của 5 quả táo sẽ là 5 × 7". Thừa chữ "ít nhất" làm sai nghĩa.
- Dòng 4: "Đức đưa 50 nghìn đồng, nhưng chỉ cần trả lại tiền cho 6 hộp". Diễn giải sai ai trả tiền cho ai.
- Dòng 5: "Tỷ số trả lại = Tồn tại − Số tiền đã trả". Gọi phép trừ là "tỷ số", và "tồn tại" không có nghĩa trong câu.
- Dòng 11: nói dùng "quy tắc phép cộng", "cộng 7 hộp với 18 cây" nhưng thực hiện 7 × 18.
- Dòng 19: bịa ra "đường trung bình", "đường chéo", "đi cả 2 hướng lên và xuống đường cùng một lúc".
- Dòng 20: gán vận tốc xe máy 46 km/h cho đoạn đi bộ, và viết "4 giờ + 8 km".

Ví dụ nhóm B: "tốc độ mua táo" (dòng 7), "tọa độ đầu vào", "định lí của tích" (dòng 10), "23 cây/bình" (dòng 12),
"Định lý của Lan" (dòng 17), "Hàm số toán học" (dòng 18).

Kết luận: verifier đúng 20/20 về đáp số, nhưng **6/20 (30%) mẫu PASS có lập luận sai** và 11/20 có ít nhất một lỗi.
Như vậy `dataset.jsonl` dùng được để làm tín hiệu đúng/sai theo đáp số (chọn đáp án, reward). Nếu dùng làm lời giải mẫu
cho SFT thì phải lọc thêm. Đây là số liệu trên 20 mẫu đầu, mỗi mẫu chỉ có một người chấm, phân loại A/B có phần chủ quan.
Chưa chấm 48 mẫu còn lại.

## Còn thiếu / giới hạn

- Chỉ kiểm đáp số, không kiểm từng bước lập luận. Chấm tay 20 mẫu PASS thấy 6 mẫu có lập luận sai (xem trên).
  Cách vá có thể thử: kiểm từng phép tính trong lời giải (tìm biểu thức `a × b = c` rồi tính lại),
  hoặc ép định dạng lời giải chặt hơn. Chưa làm.
- Đề sinh từ 6 template nên đa dạng ngôn ngữ thấp. Model train trên dữ liệu này có thể chỉ học được các mẫu câu đó.
- Định dạng chặt làm mất một phần mẫu đúng: có tới 26 lượt bị loại dù đáp án đúng xuất hiện trong output.
  Bước tiếp theo nên thử là sửa prompt (ví dụ few-shot), không nên nới verifier.
- 30 task chưa phủ đều: `chia_keo` và `giam_gia` mỗi loại 12 lượt, các template khác 24 lượt. Mẫu nhỏ, chỉ dùng một model.
- Số liệu phụ thuộc phiên bản Ollama và máy chạy. Seed cố định nhưng không chắc tái lập từng token trên máy khác.

Dùng AI coding assistant (Claude Code) để viết khung code. Tôi đã đọc lại và chạy các lệnh ở trên.
