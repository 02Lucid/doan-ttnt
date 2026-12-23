"""Soát đáp án soạn tay: chạy khung chuẩn qua bộ luật, chỗ nào lệch thì in chữ gốc PDF và mức EU để người đọc phân xử."""
import re, sys; from datetime import date; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from engine import *
import engine; engine.TODAY = date(2026, 12, 22)          # cố định để chấm lại ra cùng kết quả
L = {"R": RUIRO, "H": HOPLE, "C": CAM, "T": THIEU}; G = KG()
Q = pd.read_csv(ROOT / "data/eval/questions.csv", sep="|", dtype=str).fillna("")
def frame(r):
    f = dict(cay=r.cay, dich_hai=r.dich_hai, thi_truong=r.thi_truong, ngay_phun=date.fromisoformat(r.ngay_phun) if r.ngay_phun else None, ngay_eu=date.fromisoformat(r.ngay_eu) if r.ngay_eu else None)
    f = {k: v or None for k, v in f.items()}; m = re.search(r"\d+\s?(?:WP|SC)", r.cau_hoi, re.I); f["dang"] = m[0] if m else None
    if r.thuoc: f["thuoc" if r.thuoc in G.names else "hoat_chat"] = r.thuoc
    return f
if __name__ == "__main__":
    bad = 0
    for r in Q.itertuples():
        x = G.decide(frame(r)); ok = x["nhan"] == L[r.nhan]; bad += not ok
        print(r.id, "khớp" if ok else "LỆCH", r.nhan, "|", x["ly_do"][:230] if not ok or r.nhan in "RH" else "")
    print("lệch:", bad, "|", Q.groupby("tap").nhan.value_counts().unstack().to_string())
