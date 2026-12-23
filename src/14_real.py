"""Đo khâu hiểu câu hỏi trên 174 câu THẬT. Dùng: 14_real.py <model|none> <nhãn> [giây tối đa] [dev|test|all]. Chạy lại lệnh cũ là làm tiếp."""
import csv, json, sys, time; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from assistant import *
import engine; engine.TODAY = date(2026, 12, 22)          # cố định để chấm lại ra cùng kết quả
model, tag = sys.argv[1:3]; LIMIT = float(sys.argv[3]) if len(sys.argv) > 3 else 1e9; part = sys.argv[4] if len(sys.argv) > 4 else "all"
Q = [r for r in csv.DictReader(open(ROOT / "data/eval/cau_hoi_that.csv"), delimiter="|") if part in ("all", r["tap"])]
OUT = ROOT / f"data/eval/that_{tag}.json"; R = json.loads(OUT.read_text()) if OUT.exists() and model != "none" else {}
A = Assistant(); llm = LLM(model) if model != "none" else None; T0 = time.time()
for q in Q:
    if q["id"] in R: continue
    if time.time() - T0 > LIMIT: break
    t = time.time(); raw = llm_extract(q["cau_hoi"], llm)[0] if llm else rule_extract(q["cau_hoi"], A.link)
    R[q["id"]] = raw | {"s": round(time.time() - t, 2)}; OUT.write_text(json.dumps(R, ensure_ascii=False, indent=0))
def score(q, raw):
    f, _ = A.resolve({k: raw.get(k) for k in SLOTS}); o = {}; g = q["cay"]
    if g != "?": p = f.get("cay") if f.get("cay") in CROPS else ""; o["cay"] = p in g.split(",") if g else not p
    for k in ("dich_hai", "thuoc"):
        g, p = q[k], strip(raw.get(k) or "")
        if g != "?": o[k] = any(strip(x) in p or p and p in strip(x) or k == "dich_hai" and SYN.get(p) and strip(SYN[p]) == strip(x) for x in g.split(",")) if g else not p
    o["thi_truong"] = not raw.get("thi_truong"); return o
for tap in ("dev", "test"):
    S = [(q, score(q, R[q["id"]])) for q in Q if q["tap"] == tap and q["id"] in R]
    if not S: continue
    f = lambda k, c=lambda q: True: (lambda v: f"{sum(v)}/{len(v)}")([s[k] for q, s in S if k in s and c(q)])
    print(f"{tag} {tap} ({len(S)} câu) | cây {f('cay')} | có nêu tên bệnh, nhận đúng {f('dich_hai', lambda q: q['dich_hai'])} | có nêu thuốc, nhận đúng {f('thuoc', lambda q: q['thuoc'])} | không nêu thuốc, không bịa {f('thuoc', lambda q: not q['thuoc'])} | không nêu nơi bán, không bịa {f('thi_truong')} | {np.median([R[q['id']]['s'] for q, _ in S]):.2f}s/câu")
    if tap == "dev" and "loi" in sys.argv:
        for q, s in S:
            b = [k for k, v in s.items() if not v]
            if b: print("  ", q["id"], {k: (q[k], R[q["id"]].get(k)) for k in b}, "|", q["cau_hoi"][:130])
if len(R) < len(Q): print(f"mới {len(R)}/{len(Q)} câu")
