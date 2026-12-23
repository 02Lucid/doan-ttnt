"""Nối tên thuốc GÕ SAI THẬT (tên lấy từ câu hỏi nông dân) với toàn danh mục. Bỏ-một-ra: ngưỡng hỏi lại tính trên các tên còn lại."""
import csv, sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from assistant import *
import engine; engine.TODAY = date(2026, 12, 22)          # cố định để chấm lại ra cùng kết quả
A = Assistant(); L = A.link; rows = list(csv.DictReader(open(ROOT / "data/eval/ten_that.csv"), delimiter="|"))
co = [r for r in rows if r["go"] in L.cal_names]; ngoai = [r for r in rows if r["go"] not in L.cal_names]
def bao_cao(ten, goi):
    d1 = tu = tud = hoi = hoid = 0
    for i, r in enumerate(co):
        c, dau = goi(r["go"], i); d1 += L.same(dau, r["y_dinh"])
        if len(c) == 1: tu += 1; tud += L.same(c[0], r["y_dinh"])
        else: hoi += 1; hoid += any(L.same(x, r["y_dinh"]) for x in c if x)
    n = sum(len(goi(r["go"], None)[0]) == 1 for r in ngoai)
    print(f"{ten:34} | ứng viên đầu đúng {d1}/{len(co)} | tự nối {tu}, đúng {tud} | hỏi lại {hoi}, có đáp án đúng {hoid} | tên không có trong danh mục: nối nhầm {n}/{len(ngoai)}")
def cu(t, i):          # cách cũ: chỉ so mặt chữ, ngưỡng từ lỗi giả lập
    z = np.load(ROOT / "data/processed/link_scores.npz"); P = lambda S: (lambda E: E / E.sum(-1, keepdims=True))(np.exp((S - S.max(-1, keepdims=True)) / .03))
    if not hasattr(cu, "q"): s = 1 - P(z["R"].astype(np.float32))[np.arange(len(z["gold"])), z["gold"]]; n = len(s); cu.q = np.quantile(s, np.ceil((n + 1) * .9) / n, method="higher")
    S = process.cdist([base(t) or t], L.C, scorer=fuzz.ratio)[0].astype(np.float64) / 100; p = P(S); o = np.argsort(-p); k = [L.C[j] for j in o[:20] if 1 - p[j] <= cu.q][:4]
    return k or [L.C[j] for j in o[:3]] + [""], L.C[int(S.argmax())]
def moi(alpha):
    def f(t, i):
        c = np.delete(L.cal, i) if i is not None else L.cal; n = len(c); q = float(np.quantile(c, min(1, np.ceil((n + 1) * (1 - alpha)) / n), method="higher"))
        return L(t, q=q)[0], L(t, conformal=False)[0][0]
    return f
bao_cao("Cũ: mặt chữ, hiệu chỉnh giả lập", cu)
for a in (.20, .10, .05): bao_cao(f"Mới, hiệu chỉnh lỗi thật, {1 - a:.0%}", moi(a))
