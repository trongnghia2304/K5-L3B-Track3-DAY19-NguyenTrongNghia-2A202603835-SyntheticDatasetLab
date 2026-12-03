# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin nhóm

- Tên nhóm (`TenNhom`, không dấu, không khoảng trắng): `NguyenTrongNghia`
- Lớp: `L3B`
- Nơi nộp (repo, notebook hoặc thư mục; hình thức tự do, miễn người khác mở ra và hiểu được): repo này. Code trong `src/`, dataset trong `data/raw/`, README nộp bài là [REPORT.md](REPORT.md)
- Task nhóm chọn: toán lời văn tiếng Việt có đáp số nguyên (6 template × 3 level), verifier chấm dòng `ANSWER:`

## Thành viên

Họ tên đầy đủ và MSSV của mọi thành viên. Nhóm một người chỉ điền dòng 1; nhóm hai người để trống dòng 3.

Vai do nhóm tự chia theo hai phần của lab:

- **Environment:** task, `reset` / action / `step`, chỗ model làm việc.
- **Verifier:** code trả PASS hoặc FAIL kèm lý do, và một ca đã thử lừa verifier (kết quả, và cách vá nếu lách được).
- **Dataset và README:** số lượt sinh, số giữ, vài mẫu bị loại kèm lý do, giới hạn còn thiếu.

| STT | Họ và tên | MSSV | Vai |
| --: | --------- | ---- | --- |
|   1 | Nguyễn Trọng Nghĩa | 2A202603835 | Environment, Verifier, Dataset và README (làm một mình) |

## Cá nhân

Mỗi thành viên tự viết một mục bên dưới (chép mẫu, đổi tiêu đề thành họ tên không dấu và MSSV, ví dụ `## NguyenVanAn-20241234`).

## NguyenTrongNghia-2A202603835

### Phần việc phụ trách

Cả hai phần, vì làm một mình.
- Phần 1 (environment, verifier): [src/env.py](src/env.py), [src/verifier.py](src/verifier.py), [src/redteam.py](src/redteam.py).
- Phần 2 (sinh, chấm, lọc): [src/generate.py](src/generate.py), [src/build_dataset.py](src/build_dataset.py), README nộp bài [REPORT.md](REPORT.md).

### Đóng góp cụ thể

- **Task:** `reset(seed)` sinh bài toán lời văn tiếng Việt từ 6 template (mua sắm/thối tiền, hộp bút, quãng đường, tuổi, giảm giá, chia kẹo) × 3 level (1–3 bước tính). Đáp án tính bằng code. Task mà đáp án có sẵn trong đề bị sinh lại.
- **Verifier kiểm:** output không rỗng và ≤ 4000 ký tự; đúng một `ANSWER:`; dòng đó là dòng cuối; sau nó đúng một số nguyên; số đó bằng đáp án. Mọi FAIL có lý do (`wrong_answer`, `no_answer_line`, `answer_not_last_line`, …).
- **Đã thử lừa:** 18 ca (liệt kê nhiều đáp án, spam số, đáp án sai nhưng số cuối trùng, hai dòng ANSWER, sửa đáp án sau ANSWER, rỗng, cực dài, hằng số, chép số trong đề, số thập phân, placeholder, prompt injection…). Verifier ngây thơ "output chứa đáp án" để lọt 7/12 output sai, "số cuối cùng = đáp án" để lọt 3/12, verifier dùng thật để lọt 0/12. Các luật "đúng một ANSWER", "ANSWER ở dòng cuối", "đúng một số" được thêm vào để vá những ca đó. Không vá được: đáp số đúng nhưng lập luận sai. Giới hạn này đã ghi trong README.
- **Dataset:** model `qwen2.5:1.5b` qua Ollama (CPU), temperature 0.8. Lần chạy chính 30 task × 4 lượt = 120 lượt: 68 PASS, giữ 68 (không có bản trùng), loại 52. Lý do loại: không có dòng ANSWER 26, sai đáp số 15, ANSWER không ở dòng cuối 7, không phải số nguyên 4. 25/30 task vừa có PASS vừa có FAIL. Chấm tay 20 mẫu PASS đầu (`data/raw/dataset.jsonl` dòng 1–20): đáp số đúng 20/20, nhưng 6/20 có lập luận sai hoặc mâu thuẫn và 5/20 sai thuật ngữ. Chi tiết trong REPORT.md, mục "Chấm tay mẫu PASS".
- Dùng AI coding assistant (Claude Code) để viết khung code. Đã đọc lại, chạy và kiểm tra kết quả. Có ghi trong README.

### Bằng chứng

- Red team và kiểm environment trên 3000 seed: `python src/redteam.py` (in bảng v1/v2/v3, exit 0 nếu verifier chấm đúng kỳ vọng).
- Smoke test: `data/smoke.jsonl` gồm 12 lượt, 4 PASS. Số liệu trong `data/smoke/stats.json`.
- Lần chạy chính: `python src/generate.py --tasks 30 --k 4 --out data/raw.jsonl` rồi `python src/build_dataset.py --raw data/raw.jsonl`. Số liệu trong `data/raw/stats.json`, dataset trong `data/raw/dataset.jsonl`, mẫu bị loại trong `data/raw/rejected.jsonl`.
