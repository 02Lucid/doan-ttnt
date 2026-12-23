"""So hai lượt gán nhãn trên nửa test. CẢ HAI lượt do trợ lý AI gán: chỉ đo độ ổn định, KHÔNG thay cho người gán độc lập."""
import csv, sys; from collections import Counter; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from assistant import strip, ROOT
E = ROOT / "data/eval"; R = lambda f: {r["id"]: r for r in csv.DictReader(open(E / f), delimiter="|")}
file2 = sys.argv[1] if len(sys.argv) > 1 else "nhan_luot2.csv"; a = {i: q for i, q in R("cau_hoi_that.csv").items() if q["tap"] == "test"}; b = R(file2); assert set(a) == set(b), set(a) ^ set(b)
loai = lambda k, v: strip(v) if k == "cay" else "không nêu" if not v else "không rõ" if v == "?" else "có nêu tên"
def kappa(x, y): n = len(x); p = sum(i == j for i, j in zip(x, y)) / n; c, d = Counter(x), Counter(y); e = sum(c[k] * d[k] for k in c) / n / n; return p, (p - e) / (1 - e)
for k in ("cay", "dich_hai", "thuoc"):
    x, y = [loai(k, a[i][k]) for i in a], [loai(k, b[i][k]) for i in a]; p, kp = kappa(x, y); print(f"{k:9} trùng {sum(i == j for i, j in zip(x, y))}/{len(x)} = {p:.0%}, kappa {kp:.2f}")
bo = lambda v: {strip(t) for t in v.split(",") if t}
for i in a:
    d = {k: (a[i][k], b[i][k]) for k in ("cay", "dich_hai", "thuoc") if bo(a[i][k]) != bo(b[i][k])}
    if d: print(i, d, "|", a[i]["cau_hoi"][:120])

# chấm lại theo từng bộ nhãn: kết luận có phụ thuộc cách gán không?
src = (Path(__file__).parent / "18_stats.py").read_text(); sys.argv = ["x"]
src = src[:src.index("nhom = [")].replace("__file__", repr(str(Path(__file__).parent / "18_stats.py")))
exec(src); Q1 = Q; Q2 = [q | {k: b[q["id"]][k] for k in ("cay", "dich_hai", "thuoc")} for q in Q]
for ten, QQ in (("LƯỢT 1", Q1), ("LƯỢT 2", Q2)):
    T = {c: [all(score(q, f(q)).values()) for q in QQ] for c, f in cach.items()}; print("\n== Nhãn", ten)
    for c, v in T.items(): print(f"{c:18} cả câu đúng {ci(sum(v), len(v))}")
    for x, y in (("Từ điển + 1.7B", "Ghép, không kiểm"), ("Từ điển + 1.7B", "Từ điển, đã sửa"), ("Từ điển + 1.7B", "Chỉ LLM 4B"), ("Hai tác tử 4B", "Chỉ LLM 4B")): print(f"  {x} so với {y}: {mcnemar(T[x], T[y])}")
    S1 = [score(q, cach["Từ điển + 1.7B"](q)) for q in QQ]; g = lambda k, w: (lambda v: f"{sum(v)}/{len(v)}")([z[k] for q, z in zip(QQ, S1) if k in z and w(q)])
    print("  hệ thống:", "cây", g("cay", lambda q: 1), "| có nêu bệnh", g("dich_hai", lambda q: q["dich_hai"]), "| không bịa bệnh", g("dich_hai", lambda q: not q["dich_hai"]), "| có nêu thuốc", g("thuoc", lambda q: q["thuoc"]), "| không bịa thuốc", g("thuoc", lambda q: not q["thuoc"]))
