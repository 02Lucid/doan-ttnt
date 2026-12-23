"""Khoảng tin cậy và kiểm định cho mọi con số đưa vào báo cáo. Đọc kết quả đã lưu, không chạy lại LLM.
Wilson 95% cho tỷ lệ; McNemar chính xác (hai phía) khi hai cách chấm trên cùng bộ câu."""
import csv, json, sys; from math import comb, sqrt; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from assistant import *
import engine; engine.TODAY = date(2026, 12, 22)          # cố định để chấm lại ra cùng kết quả
A = Assistant(); E = ROOT / "data/eval"; J = lambda f: json.loads((E / f).read_text())
def ci(k, n, z=1.96): p = k / n; d = 1 + z * z / n; m = (p + z * z / 2 / n) / d; h = z * sqrt(p * (1 - p) / n + z * z / 4 / n / n) / d; return f"{k}/{n} = {p:.0%} [{max(0, m - h):.0%}–{min(1, m + h):.0%}]"
def mcnemar(a, b): x = sum(i and not j for i, j in zip(a, b)); y = sum(j and not i for i, j in zip(a, b)); n = x + y; p = min(1, 2 * sum(comb(n, i) for i in range(min(x, y) + 1)) / 2 ** n) if n else 1; return f"{x} câu chỉ cách sau sai, {y} câu chỉ cách trước sai, p = {p:.2g}"
src = (ROOT / "src/14_real.py").read_text(); exec(src[src.index("def score"):src.index("for tap in")])
Q = [q for q in csv.DictReader(open(E / "cau_hoi_that.csv"), delimiter="|") if q["tap"] == "test"]
D0, D, L1, L4 = J("that_luat_truoc.json"), J("that_luat2.json"), J("that_qwen3_1b7.json"), J("that_qwen3_4b.json"); G = J("tac_tu_G.json") if (E / "tac_tu_G.json").exists() else {}
cach = {"Từ điển, bản đầu": lambda q: D0[q["id"]], "Từ điển, đã sửa": lambda q: D[q["id"]], "Chỉ LLM 1.7B": lambda q: L1[q["id"]], "Chỉ LLM 4B": lambda q: L4[q["id"]],
        "Hai tác tử 4B": lambda q: G[q["id"]], "Ghép, không kiểm": lambda q: merge(q["cau_hoi"], D[q["id"]], L1[q["id"]], A.link, kiem=False), "Từ điển + 1.7B": lambda q: merge(q["cau_hoi"], D[q["id"]], L1[q["id"]], A.link), "Từ điển + 4B": lambda q: merge(q["cau_hoi"], D[q["id"]], L4[q["id"]], A.link)}
if len(G) < len(Q): cach.pop("Hai tác tử 4B")
S = {c: [score(q, f(q)) for q in Q] for c, f in cach.items()}
nhom = [("cây", "cay", lambda q: True), ("bệnh", "dich_hai", lambda q: q["dich_hai"]), ("không bịa bệnh", "dich_hai", lambda q: not q["dich_hai"]), ("thuốc", "thuoc", lambda q: q["thuoc"]), ("không bịa thuốc", "thuoc", lambda q: not q["thuoc"]), ("không bịa nơi bán", "thi_truong", lambda q: True)]
v = lambda c, k, w: [s[k] for q, s in zip(Q, S[c]) if k in s and w(q)]
print("== CÂU THẬT, NỬA TEST (Wilson 95%)")
for c in S: print(f"{c:18}", " | ".join(f"{t}: {ci(sum(v(c, k, w)), len(v(c, k, w)))}" for t, k, w in nhom))
tron = lambda c: [all(s.values()) for s in S[c]]            # cả câu đúng hết mọi ô
print("\n== CẢ CÂU ĐÚNG MỌI Ô")
for c in S: print(f"{c:18}", ci(sum(tron(c)), len(Q)))
for a, b in (("Từ điển, đã sửa", "Từ điển, bản đầu"), ("Từ điển + 1.7B", "Ghép, không kiểm"), ("Từ điển + 1.7B", "Từ điển, đã sửa"), ("Từ điển + 1.7B", "Chỉ LLM 4B"), ("Từ điển + 4B", "Từ điển + 1.7B")) + ((("Hai tác tử 4B", "Chỉ LLM 4B"), ("Từ điển + 1.7B", "Hai tác tử 4B")) if "Hai tác tử 4B" in S else ()): print(f"McNemar {a} so với {b}: {mcnemar(tron(a), tron(b))}")
R4 = {r["id"]: r for r in J("ket_qua_qwen3_4b.json")}; R0 = {r["id"]: r for r in J("ket_qua_luat2.json")}; gold = {r["id"]: r["nhan"] for r in csv.DictReader(open(E / "questions.csv"), delimiter="|")}; ids = list(gold)
LAB = {engine.CAM: "C", engine.RUIRO: "R", engine.HOPLE: "H", engine.THIEU: "T"}
P = {"A. LLM trả lời thẳng": {i: R4[i]["A"] for i in ids}} | {f"B. RAG, {n}": {i: x["kq"] for i, x in J(f"tac_tu_{m}.json").items()} for m, n in (("B1", "một chữ cái"), ("B2", "suy luận từng bước")) if (E / f"tac_tu_{m}.json").exists() and len(J(f"tac_tu_{m}.json")) == 60}
P |= {"C. Tra bảng": {i: R0[i]["C"] for i in ids}, "D. Từ điển + luật": {i: R0[i]["D"] for i in ids}, "E. LLM 4B + luật": {i: LAB[A.answer(R4[i]["E_khung"])["nhan"]] for i in ids}}
P["F. Từ điển, LLM bù + luật"] = {i: LAB[A.answer(merge("", R0[i]["D_khung"], R4[i]["E_khung"], A.link))["nhan"]] if R0[i]["D"] == "T" and not (R0[i]["D_khung"]["thuoc"] and R0[i]["D_khung"]["dich_hai"]) else R0[i]["D"] for i in ids}
print("\n== 60 CÂU TỰ SOẠN")
for c, x in P.items(): print(f"{c:30} đúng {ci(sum(x[i] == gold[i] for i in ids), 60)} | sai mà không hỏi {sum(x[i] != gold[i] and x[i] != 'T' for i in ids)} | cho qua nhầm {sum(x[i] == 'H' and gold[i] in 'CR' for i in ids)} | macro-F1 {np.mean([2 * sum(x[i] == k == gold[i] for i in ids) / max(1, sum(x[i] == k for i in ids) + sum(gold[i] == k for i in ids)) for k in 'CRHT']):.2f}")
ok = lambda c: [P[c][i] == gold[i] for i in ids]; z = "F. Từ điển, LLM bù + luật"
for c in P:
    if c != z: print(f"McNemar F so với {c}: {mcnemar(ok(z), ok(c))}")
# tên gõ sai: chọn cách chấm điểm BÊN TRONG mỗi vòng (nested leave-one-out), để không chọn trên chính câu đang chấm
L = A.link; T = [r for r in csv.DictReader(open(E / "ten_that.csv"), delimiter="|") if r["go"] in L.cal_names]; ngoai = [r for r in csv.DictReader(open(E / "ten_that.csv"), delimiter="|") if r["go"] not in L.cal_names]
def diem(t):
    r = lambda x, C: process.cdist([x], C, scorer=fuzz.ratio)[0].astype(np.float64) / 100; a0 = r(t, L.C); a = np.maximum(a0, .99 * r(t, L.B)); p = sound(t); b = np.maximum(r(p, L.SC), .99 * r(p, L.SB))
    return {"chuỗi": a0, "+tên tắt": a, "+âm": .5 * a + .5 * b, "+phổ biến": .5 * a + .5 * b + L.pop}
X = [diem(base(r["go"]) or r["go"]) for r in T]; Y = [{i for i, c in enumerate(L.C) if L.same(c, r["y_dinh"])} for r in T]; hit = {k: [int(int(x[k].argmax()) in y) for x, y in zip(X, Y)] for k in X[0]}
print("\n== TÊN GÕ SAI THẬT,", len(T), "tên"); [print(f"{k:12} ứng viên đầu đúng {ci(sum(h), len(h))}") for k, h in hit.items()]
for bo in ((), ("+phổ biến",)):
    ks = [k for k in X[0] if k not in bo]; top1 = phu = tu = tud = 0
    for i in range(len(T)):
        tr = [j for j in range(len(T)) if j != i]; k = max(ks, key=lambda k: sum(hit[k][j] for j in tr)); s = [1 - L._p(X[j][k])[list(Y[j])].max() for j in tr]; n = len(s)
        q = np.quantile(s, min(1, np.ceil((n + 1) * .9) / n), method="higher"); p = L._p(X[i][k]); c = [int(j) for j in np.argsort(-p) if 1 - p[j] <= q][:4] or [int(j) for j in np.argsort(-p)[:3]] + [-1]
        top1 += hit[k][i]; phu += bool(set(c) & Y[i]); 
        if len(c) == 1: tu += 1; tud += c[0] in Y[i]
    print(f"nested, {'bỏ độ phổ biến' if bo else 'đủ bốn cách'}: ứng viên đầu đúng {ci(top1, len(T))} | có đáp án trong lựa chọn {ci(phu, len(T))} | tự nối {tu}, đúng {tud}")
