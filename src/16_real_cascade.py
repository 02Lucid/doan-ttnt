"""Trên câu hỏi thật: ghép từ điển với LLM bằng khung đã lưu. LLM chỉ được BÙ ô từ điển bỏ trống, và phải qua kiểm tra."""
import csv, json, sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from assistant import *
import engine; engine.TODAY = date(2026, 12, 22)          # cố định để chấm lại ra cùng kết quả
import importlib.util; sp = importlib.util.spec_from_file_location("r", ROOT / "src/14_real.py"); A = Assistant()
src = (ROOT / "src/14_real.py").read_text(); exec(src[src.index("def score"):src.index("for tap in")])
Q = list(csv.DictReader(open(ROOT / "data/eval/cau_hoi_that.csv"), delimiter="|")); D = json.loads((ROOT / "data/eval/that_luat2.json").read_text())
for tag in sys.argv[1:]:
    L = json.loads((ROOT / f"data/eval/that_{tag}.json").read_text())
    for ten, f in (("chỉ LLM", lambda q, d, l: l), ("từ điển + LLM có kiểm", lambda q, d, l: merge(q, d, l, A.link))):
        for tap in ("dev", "test"):
            S = [(q, score(q, f(q["cau_hoi"], D[q["id"]], L[q["id"]]))) for q in Q if q["tap"] == tap and q["id"] in L]
            if not S: continue
            c = lambda k, w=lambda q: True: (lambda v: f"{sum(v)}/{len(v)}")([s[k] for q, s in S if k in s and w(q)])
            print(f"{tag:10} {ten:22} {tap:4} ({len(S)}) | cây {c('cay')} | bệnh {c('dich_hai', lambda q: q['dich_hai'])} | thuốc {c('thuoc', lambda q: q['thuoc'])} | không bịa thuốc {c('thuoc', lambda q: not q['thuoc'])} | không bịa nơi bán {c('thi_truong')}")
