# Làm tiếp trên PC (Windows, card NVIDIA)

Các lệnh dưới đây gõ trong PowerShell. Cần cài sẵn [Git](https://git-scm.com) và [Python 3.12](https://www.python.org/downloads/).

## 1. Lấy mã về

```powershell
git clone https://github.com/02Lucid/doan-ttnt.git
```

```powershell
cd doan-ttnt
```

### Chép thêm phần riêng

Kho này công khai nên không có báo cáo, slide, bài giảng, bộ 174 câu hỏi thật và phiếu 50 câu. Chép file `rieng_tu_cho_pc.zip` từ máy Mac sang (USB hoặc Google Drive), đặt vào thư mục `doan-ttnt` rồi giải nén tại chỗ:

```powershell
Expand-Archive rieng_tu_cho_pc.zip -DestinationPath . -Force
```

Git đã được dặn bỏ qua các file này, nên `git add -A` không đưa chúng lên mạng. Thiếu chúng thì web vẫn chạy; chỉ không chấm lại được trên câu hỏi thật.

## 2. Bật UTF-8 cho Python (làm một lần)

Windows mặc định không đọc file bằng UTF-8 nên chữ Việt sẽ lỗi. Gõ lệnh này rồi **đóng PowerShell, mở lại**:

```powershell
setx PYTHONUTF8 1
```

## 3. Cài thư viện

```powershell
py -3.12 -m venv .venv
```

```powershell
.venv\Scripts\python -m pip install -r requirements.txt
```

Kiểm tra bộ luật, phải ra `hỏng: 0`:

```powershell
.venv\Scripts\python src\test_engine.py
```

## 4. Mở web

Bản chỉ dùng từ điển, không cần card đồ họa:

```powershell
.\chay_web.bat
```

Mở http://127.0.0.1:8765. Trang kỹ thuật để thuyết trình ở http://127.0.0.1:8765/ky-thuat.

## 5. Mở web kèm LLM trên card NVIDIA

Cài PyTorch bản CUDA trước, rồi tới `transformers`:

```powershell
.venv\Scripts\python -m pip install torch==2.16.0 --index-url https://download.pytorch.org/whl/cu132
```

```powershell
.venv\Scripts\python -m pip install -r requirements-pc.txt
```

Lệnh này phải in ra `True`. Nếu ra `False` thì cập nhật driver NVIDIA:

```powershell
.venv\Scripts\python -c "import torch; print(torch.cuda.is_available())"
```

Lần đầu chạy sẽ tải mô hình về `.cache\hf`:

```powershell
.\chay_web.bat Qwen/Qwen3-1.7B
```

Cửa sổ phải hiện `LLM chạy trên cuda`.

## Khác gì so với máy Mac

- **Số trong báo cáo đo trên Mac**, bằng bản nén 4-bit `mlx-community/Qwen3-1.7B-4bit`. PC chạy bản gốc `Qwen/Qwen3-1.7B` nên câu trả lời của LLM có thể khác vài câu. Đừng trộn số của hai máy. Muốn đo lại trên PC thì đặt tên kết quả khác, ví dụ `qwen3_1b7_pc`, để không ghi đè số cũ.
- Phần từ điển, đồ thị, bộ luật và `src/18_stats.py` không dùng LLM nên cho kết quả như nhau.
- Phần chạy LLM trên card NVIDIA **chưa được thử trên PC thật**, mới thử cùng đoạn mã đó trên GPU của Mac với mô hình nhỏ hơn.

## Sửa báo cáo, slide, phiếu

| Thư mục | Việc |
|---|---|
| `cong_cu/bao_cao` | `noidung.py` là chữ của báo cáo, `dung.py <file.docx>` dựng ra Word. Sửa thẳng trong Word cũng được, nhưng đừng dựng lại sau đó vì sẽ mất phần sửa tay |
| `cong_cu/slide` | Bản chép các trang slide. Bản đang dùng nằm trên claude.ai |
| `cong_cu/phieu` | `tao.py` tạo ra `Phieu_50_cau.xlsx` (cần cài `openpyxl`) |

## Lưu việc lên GitHub

```powershell
git add -A
```

```powershell
git commit -m "Mô tả việc vừa làm"
```

```powershell
git push
```
