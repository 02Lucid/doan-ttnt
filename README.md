# Trợ lý neuro-symbolic kiểm tra thuốc bảo vệ thực vật cho nông sản xuất khẩu sang EU dựa trên đồ thị tri thức theo thời gian

Đồ án môn Trí tuệ nhân tạo nâng cao, nhóm 9. Xem [ghi chép đầy đủ](DeXuat_DeTai.md) và [tài liệu để hiểu, thuyết trình](HieuVaThuyetTrinh.md).

Làm trên PC Windows: xem [HUONG_DAN_PC.md](HUONG_DAN_PC.md). Các lệnh dưới đây dành cho máy Mac.

## Cài đặt

Cần Python 3.12. Dữ liệu đã có sẵn trong `data/`, không phải tải lại.

```bash
python3.12 -m venv .venv
```

```bash
.venv/bin/pip install -r requirements.txt
```

Làm lại dữ liệu từ PDF hoặc đo lại mô hình nhúng thì cài thêm `requirements-them.txt`.

## Chạy web demo

**Khi thuyết trình**, chạy bản có LLM. LLM chỉ được gọi khi từ điển chưa đủ. Lần đầu trên máy mới, bỏ `HF_HUB_OFFLINE=1` để tải mô hình (khoảng 1 GB):

```bash
HF_HOME=$PWD/.cache/hf HF_HUB_OFFLINE=1 .venv/bin/python src/server.py mlx-community/Qwen3-1.7B-4bit
```

Mở http://127.0.0.1:8765. Thêm `?q=câu hỏi` vào sau địa chỉ để mở thẳng một câu.

Bản chỉ dùng từ điển, mở gần như ngay và chạy được trên mọi máy:

```bash
.venv/bin/python src/server.py
```

## Thứ tự các bước

| File | Việc |
|---|---|
| `src/01_fetch_eu.py` | Tải mức dư lượng EU kèm lịch sử |
| `src/02_parse_vn.py` | Tách bảng từ PDF hai Thông tư (cần `pdfplumber`) |
| `src/03_build_kg.py` | Ghép thành đồ thị |
| `src/04_link_bench.py`, `06_conformal_ask.py` | So các cách nối tên; thử conformal |
| `src/05`, `07`, `08`, `09` | Khảo sát: thay đổi MRL, thuốc thay thế, đối chiếu RASFF, mẫu kiểm tay |
| `data/ontology/rela_model.json` | Khái niệm, quan hệ, 10 luật theo Rela-model của môn học |
| `src/engine.py`, `test_engine.py` | Bộ luật và test |
| `src/assistant.py` | Tách câu hỏi, nối tên, hỏi lại |
| `src/10_check_gold.py`, `11_eval.py` | Soát đáp án; so 5 cách trả lời |
| `src/14_real.py`, `16_real_cascade.py` | Chấm trên 174 câu hỏi thật |
| `src/15_real_names.py` | Chấm trên tên thuốc gõ sai thật |
| `src/12_ablation.py qwen3_4b E` | Bỏ từng phần xem mất gì (hai chữ sau tên file là bắt buộc để ra đúng số trong báo cáo) |
| `src/17_agents.py` | Đối chứng: hai tác tử; RAG được suy luận từng bước (cần GPU) |
| `src/18_stats.py` | Khoảng tin cậy và kiểm định cho các số trong báo cáo |
| `src/19_nhan_luot2.py` | So hai lượt gán nhãn (đều do AI) và chấm lại theo từng lượt |
| `src/20_cuoi.py` | Chấm câu trả lời cuối trên câu hỏi thật |
| `src/21_phieu.py` | Đọc hai phiếu `Phieu_50_cau.xlsx` đã điền: đo đồng thuận, ghi chỗ lệch để phân xử, chấm lại hệ thống |
| `src/server.py`, `web/index.html` | Web cho người dùng |
| `web/ky_thuat.html` | Trang kỹ thuật để thuyết trình (dòng thời gian, luật, đường đi trên đồ thị), mở ở địa chỉ `/ky-thuat` |

Câu hỏi thật: `data/eval/cau_hoi_that.csv` (không có trong kho công khai, vì là câu hỏi của người khác); tên gõ sai thật: `ten_that.csv`. Câu tự soạn: `questions.csv` (R rủi ro, H hợp lệ, C cấm hoặc không đăng ký, T thiếu thông tin).

## Chấm lại trên câu hỏi thật

LLM chạy trên GPU của máy Mac. Bị ngắt thì gõ lại đúng lệnh đó để chạy tiếp.

```bash
HF_HOME=$PWD/.cache/hf HF_HUB_OFFLINE=1 .venv/bin/python src/14_real.py mlx-community/Qwen3-1.7B-4bit qwen3_1b7
```

```bash
.venv/bin/python src/16_real_cascade.py qwen3_1b7
```

## Sửa sau khi đã đo

Sau khi chốt số, bộ nhận tên được sửa để nhận ra Paraquat, 2,4-D, Glyphosate, Fipronil... Các số trong báo cáo vẫn là kết quả **trước** lần sửa này. Chạy lại `14_real.py` thì phần từ điển sẽ khác ở ba câu thuộc nửa test (53, 63, 81, đều nhắc tới 2,4D); không lấy số mới để báo cáo, vì đã biết trước các câu đó.

Ngày 23/12/2026 sửa thêm: xét đủ từng thuốc khi câu hỏi nêu nhiều thuốc, không nhận “google”, “mail”, “thảo mộc” là thuốc, và hỏi lại khi tên chỉ khớp một phần (“copper zinc”). Kết quả trước khi sửa nằm ở `data/eval/cuoi_truoc.json`, sau khi sửa ở `cuoi_moi.json`. Số để báo cáo là số trước khi sửa.

## Tính lại mọi con số thống kê

Đọc kết quả đã lưu, không cần LLM.

```bash
.venv/bin/python src/18_stats.py
```

## Khi hai người đã điền phiếu

Đặt hai file đã điền vào thư mục này, đổi tên cho đúng rồi chạy:

```bash
.venv/bin/python src/21_phieu.py nguoi1.xlsx nguoi2.xlsx
```

Người thứ ba điền cột “Chốt” trong `data/eval/phan_xu.csv`, rồi chạy tiếp để chấm lại hệ thống theo nhãn của người:

```bash
.venv/bin/python src/21_phieu.py nguoi1.xlsx nguoi2.xlsx data/eval/phan_xu.csv
```

## Nộp bài

Nộp cả thư mục, **trừ** `.venv/` và `.cache/` (nặng khoảng 6 GB, máy khác cài lại được). `data/raw/eu` phải có thì web mới chạy. Bộ câu hỏi thật lấy từ bannhanong.vn và agriviet.com: chỉ nộp cho giảng viên, không đăng công khai.
