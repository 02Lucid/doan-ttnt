"""Hai đối chứng công bằng hơn, chạy trên GPU. Dùng: 17_agents.py <model> <G|B2|B1> . Chạy lại lệnh cũ là làm tiếp.
G : hai tác tử nối tiếp trên câu hỏi THẬT nửa test: tác tử 1 tách khung (đã lưu), tác tử 2 kiểm lại từng ô. Đúng một vòng rồi dừng.
B2: RAG được suy luận từng bước trước khi kết luận (60 câu tự soạn). B1: RAG chỉ trả lời một chữ cái, cùng tài liệu."""
import csv, json, re, sys, time; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); TEN, mode = sys.argv[1:3]
src = (Path(__file__).parent / "11_eval.py").read_text(); sys.argv = ["x", "none", "tam", "B"]
exec(src[:src.index("def table(raw)")].replace("__file__", repr(str(Path(__file__).parent / "11_eval.py"))))
OUT = ROOT / f"data/eval/tac_tu_{mode}.json"; R = json.loads(OUT.read_text()) if OUT.exists() else {}; llm = LLM(TEN)
KIEM = """Bạn là người kiểm tra. Một trợ lý khác đã trích thông tin từ câu hỏi của nông dân. Với TỪNG ô, kiểm xem có đúng không:
- cay: phải là cây trồng được hỏi
- thuoc: phải là TÊN thuốc bảo vệ thực vật hoặc hoạt chất. Chữ chung như "thuốc", "phân bón", "thuốc trị bệnh" KHÔNG phải tên thuốc, ghi null
- dich_hai: phải là tên sâu, bệnh, cỏ
- thi_truong: chỉ ghi khi câu hỏi nói rõ bán hoặc xuất đi đâu. Địa chỉ người hỏi KHÔNG phải nơi bán, ghi null
- ngay_phun, ngay_eu: chỉ ghi khi có ngày tháng
Ô sai thì sửa bằng cụm chép nguyên văn từ câu hỏi, hoặc ghi null. Chỉ trả lời JSON đủ 6 khóa.

Câu hỏi: %s
Bản trích: %s
"""
if mode == "G":
    items = [r for r in csv.DictReader(open(ROOT / "data/eval/cau_hoi_that.csv"), delimiter="|") if r["tap"] == "test"]; F = json.loads((ROOT / "data/eval/that_qwen3_4b.json").read_text())
else: items = Q
for q in items:
    if q["id"] in R: continue
    t, s = time.time(), q["cau_hoi"]
    if mode == "G":
        raw = llm(KIEM % (s, json.dumps({k: F[q["id"]].get(k) for k in SLOTS}, ensure_ascii=False))); m = re.search(r"\{.*?\}", raw, re.S)
        try: j = json.loads(m[0]); o = {k: str(j[k]) if j.get(k) and str(j[k]).lower() not in ("null", "none") and strip(str(j[k])) in strip(s) else None for k in SLOTS}
        except Exception: o = {k: F[q["id"]].get(k) for k in SLOTS} | {"hong": 1}      # tác tử 2 trả lời hỏng thì giữ bản của tác tử 1
    else:
        ctx = "\n".join("- " + docs[i] for i in np.argsort(-bm.get_scores(tok(s)))[:5]); head = DEF + f"\nTài liệu tìm được:\n{ctx}\n\nCâu hỏi: {s}\n"
        if mode == "B1": x = llm(head + "Chỉ trả lời một chữ cái C, R, H hoặc T.", 6); o = dict(kq=letter(x))
        else:
            x = llm(head + "Suy luận ngắn gọn theo thứ tự: (1) câu hỏi có đủ cây, thuốc, nơi bán không; (2) thuốc có đăng ký cho cây và bệnh đó vào ngày phun không; (3) mức EU vào ngày hàng tới có phải mức thấp nhất đo được không. Dòng cuối ghi đúng dạng: KẾT LUẬN: <C, R, H hoặc T>", 320)
            m = re.findall(r"KẾT LUẬN\W*([CRHT])\b", x); o = dict(kq=m[-1] if m else "?", loi_giai=x)
    R[q["id"]] = o | {"s": round(time.time() - t, 2)}; OUT.write_text(json.dumps(R, ensure_ascii=False, indent=0))
if mode == "G": print("tác tử kiểm tra trả lời hỏng:", sum("hong" in x for x in R.values()), "/", len(R))
else:
    y = [(R[q["id"]]["kq"], q["nhan"]) for q in Q]; print(mode, "đúng", sum(a == b for a, b in y), "/", len(y), "| sai mà không hỏi", sum(a != b and a != "T" for a, b in y), "| cho qua nhầm", sum(a == "H" and b in "CR" for a, b in y), "| không ra chữ cái", sum(a == "?" for a, _ in y))
print("giây/câu", sorted(x["s"] for x in R.values())[len(R) // 2])
