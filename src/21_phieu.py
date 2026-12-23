"""Đọc hai phiếu 50 câu do hai người điền độc lập.
  python src/21_phieu.py nguoi1.xlsx nguoi2.xlsx                  đo độ đồng thuận, ghi chỗ lệch ra data/eval/phan_xu.csv
  python src/21_phieu.py nguoi1.xlsx nguoi2.xlsx phan_xu.csv      sau khi đã điền cột "Chốt": chấm lại hệ thống theo nhãn của người
50 câu gồm cả 29 câu mà hai lượt AI lệch nhau (khó) và 21 câu rút ngẫu nhiên từ 58 câu còn lại, nên tỷ lệ chung phải tính có trọng số."""
import contextlib, csv, io, json, re, sys, zipfile; import xml.etree.ElementTree as ET; from collections import Counter; from pathlib import Path
R = Path(__file__).parent; E = R.parent / "data/eval"; sys.path.insert(0, str(R)); from assistant import strip
N = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"; O = ("cay", "dich_hai", "thuoc"); TEN = dict(cay="Cây", dich_hai="Sâu bệnh", thuoc="Thuốc"); M = json.loads((E / "phieu_50_cau.json").read_text())

def doc(f):                                                             # đọc .xlsx bằng thư viện chuẩn, kể cả file xuất từ Google Sheets
    z = zipfile.ZipFile(f); chu = lambda e: "".join(t.text or "" for t in e.iter(N + "t")); ss = [chu(s) for s in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(N + "si")] if "xl/sharedStrings.xml" in z.namelist() else []
    for t in sorted(n for n in z.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml$", n)):
        D = {}
        for c in ET.fromstring(z.read(t)).iter(N + "c"):
            v = c.find(N + "v"); D[c.get("r")] = (ss[int(v.text)] if c.get("t") == "s" else v.text) if v is not None and v.text else chu(c)
        if D.get("A2", "").strip() == "STT": break
    else: sys.exit(f"{f}: không thấy trang Phiếu")
    g = lambda c, r: " ".join(D.get(f"{c}{r}", "").split()); A, thieu = {}, []
    for r in range(3, 200):
        if not g("I", r): continue
        i, c, b, tb, t, tt = str(int(float(g("I", r)))), g("C", r), g("D", r), g("E", r), g("F", r), g("G", r)
        if not (c and b and t) or b == "Có tên" and not tb or t == "Có tên" and not tt: thieu.append(g("A", r).split(".")[0])
        A[i] = dict(cay="?" if c in ("", "Không chắc") else "" if c in ("Cây khác", "Không hỏi về cây") else ",".join(sorted(x.strip().lower() for x in c.split(","))),
                    dich_hai=(tb or "?") if b == "Có tên" else "" if b == "Không nhắc" else "?", thuoc=(tt or "?") if t == "Có tên" else "" if t == "Không có tên" else "?")
    if set(A) != set(M["lech"] + M["ngau_nhien"]): sys.exit(f"{f}: thiếu hoặc thừa câu, có {len(A)}/50")
    print(f"{g('C', 1) or f}: " + (f"còn thiếu ở câu {', '.join(thieu)}" if thieu else "đã điền đủ 50 câu")); return A, thieu

loai = lambda k, v: ",".join(sorted(strip(x) for x in v.split(","))) if k == "cay" else "không nêu" if not v else "không rõ" if v == "?" else "có tên"
bo = lambda v: {strip(t) for t in v.split(",") if t.strip()}
w = {i: 1 for i in M["lech"]} | {i: 58 / 21 for i in M["ngau_nhien"]}
def dongthuan(a, b, k):                                                 # tỷ lệ trùng và kappa có trọng số, quy về cả 87 câu
    T = sum(w.values()); x, y = {i: loai(k, a[i][k]) for i in w}, {i: loai(k, b[i][k]) for i in w}; p = sum(w[i] for i in w if x[i] == y[i]) / T; c, d = Counter(), Counter()
    for i in w: c[x[i]] += w[i]; d[y[i]] += w[i]
    e = sum(c[v] * d[v] for v in c) / T / T; return sum(x[i] == y[i] for i in w), p, (p - e) / (1 - e) if e < 1 else 1

(a, t1), (b, t2) = doc(sys.argv[1]), doc(sys.argv[2])
if t1 or t2: sys.exit("Điền nốt các câu còn thiếu rồi chạy lại.")
Q = {q["id"]: q for q in csv.DictReader(open(E / "cau_hoi_that.csv"), delimiter="|") if q["tap"] == "test"}
print("\n== HAI NGƯỜI SO VỚI NHAU")
for k in O: n, p, kp = dongthuan(a, b, k); print(f"{TEN[k]:9} trùng {n}/50 câu trong phiếu | quy về cả 87 câu {p:.0%}, kappa {kp:.2f}")
lech = [(i, k) for i in w for k in O if bo(a[i][k]) != bo(b[i][k])]; hien = lambda v: "không nêu" if not v else "không rõ" if v == "?" else v
if len(sys.argv) < 4:
    f = E / "phan_xu.csv"
    if f.exists(): sys.exit(f"\n{f} đã có. Đổi tên hoặc xóa file đó nếu muốn tạo lại.")
    with open(f, "w", newline="", encoding="utf-8-sig") as h:
        c = csv.writer(h); c.writerow(["Mã", "Ô", "Câu hỏi", "Người 1", "Người 2", "Chốt"]); c.writerows([i, TEN[k], Q[i]["cau_hoi"], hien(a[i][k]), hien(b[i][k]), ""] for i, k in lech)
    sys.exit(f"\n{len(lech)} ô lệch, đã ghi vào {f}. Người thứ ba điền cột Chốt (chép một trong hai đáp án, hoặc ghi tên khác, “không nêu”, “không rõ”).")
chot = {(r["Mã"], r["Ô"]): r["Chốt"].strip() for r in csv.DictReader(io.StringIO(Path(sys.argv[3]).read_text("utf-8-sig")), delimiter=";" if ";" in Path(sys.argv[3]).read_text("utf-8-sig").split("\n")[0] else ",")}
con = [i for i, k in lech if not chot.get((i, TEN[k]))]
if con: sys.exit(f"Còn {len(con)} ô chưa chốt, ở mã câu {', '.join(sorted(set(con), key=int))}")
G = {i: dict(a[i]) for i in w}
for i, k in lech: v = chot[(i, TEN[k])]; G[i][k] = {"không nêu": "", "không rõ": "?"}.get(v.lower(), v.lower() if k == "cay" else v)
with open(E / "nhan_nguoi.csv", "w") as h: c = csv.writer(h, delimiter="|", lineterminator="\n"); c.writerow(["id", *O]); c.writerows([i, *(G[i][k] for k in O)] for i in sorted(G, key=int))
print("\n== NHÃN CỦA NGƯỜI SO VỚI NHÃN AI LƯỢT MỘT")
for k in O: n, p, kp = dongthuan(G, Q, k); print(f"{TEN[k]:9} trùng {n}/50 câu trong phiếu | quy về cả 87 câu {p:.0%}, kappa {kp:.2f}")
src = (R / "18_stats.py").read_text(); src = src[:src.index("nhom = [")].replace("__file__", repr(str(R / "18_stats.py"))); sys.argv = ["x"]; ns = {"__name__": "x"}
with contextlib.redirect_stdout(io.StringIO()): exec(src, ns)
print("\n== CẢ CÂU ĐÚNG MỌI Ô, chấm theo nhãn của người"); KQ = {}
for c, f in ns["cach"].items():
    d = KQ[c] = {i: all(ns["score"](Q[i] | G[i], f(Q[i])).values()) for i in w}; print(f"{c:18} {sum(d.values())}/50 câu trong phiếu | quy về cả 87 câu {sum(w[i] for i in w if d[i]) / sum(w.values()):.0%}")
L = lambda c: [KQ[c][i] for i in w]
for x, y in (("Từ điển + 1.7B", "Ghép, không kiểm"), ("Từ điển + 1.7B", "Từ điển, đã sửa"), ("Từ điển + 1.7B", "Chỉ LLM 4B")): print(f"  {x} so với {y}: {ns['mcnemar'](L(x), L(y))}")
