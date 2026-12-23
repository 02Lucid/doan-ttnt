"""So 5 cách trả lời trên cùng bộ câu hỏi. Dùng: python src/11_eval.py <tên model hoặc none> <nhãn> [A,B,E]
A: LLM trả lời thẳng | B: RAG (BM25 + LLM) | C: tra bảng, luôn lấy tên gần nhất, một mốc thời gian | D: từ điển + bộ luật | E: LLM tách khung + bộ luật | F: từ điển trước, LLM khi cần + bộ luật"""
import json, re, sys, time; from datetime import date; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from assistant import *; from engine import *
import engine; engine.TODAY = date(2026, 12, 22)          # cố định để chấm lại ra cùng kết quả
from rank_bm25 import BM25Okapi
model, tag = sys.argv[1], sys.argv[2]; which = (sys.argv[3] if len(sys.argv) > 3 else "C,D").split(",")
A = Assistant(); G = A.kg; Q = pd.read_csv(ROOT / f"data/eval/{sys.argv[5] if len(sys.argv) > 5 else 'questions'}.csv", sep="|", dtype=str).fillna("").to_dict("records")
LAB = {CAM: "C", RUIRO: "R", HOPLE: "H", THIEU: "T"}; llm = LLM(model) if model != "none" else None; tok = lambda s: re.findall(r"\w+", s.lower())
DEF = """Bạn kiểm tra thuốc bảo vệ thực vật cho nông sản. Hôm nay là 22/12/2026. Chọn MỘT kết luận:
C = thuốc bị cấm, hoặc không đăng ký cho cây (hay dịch hại) đó tại Việt Nam vào ngày phun
R = được đăng ký tại Việt Nam, nhưng mức dư lượng EU cho phép ở mức thấp nhất đo được (thường 0,01 mg/kg)
H = được đăng ký tại Việt Nam, và mức dư lượng EU cao hơn mức thấp nhất đo được
T = thiếu thông tin (thiếu cây, tên thuốc, nơi bán, ngày cần thiết), hoặc nơi bán không phải EU, hoặc không rõ mức EU
"""
def letter(o): m = re.search(r"\b([CRHT])\b", o); return m[1] if m else "?"

if "B" in which:
    docs = []
    for (t, c), e in G.e.groupby(["thuoc", "cay"]):
        r = e.iloc[0]; end = "" if r.den.year > 9000 else f", hết hạn dùng {r.den:%d/%m/%Y}"; ms = []
        for x in e.drop_duplicates("hoat_chat").itertuples():
            L = [h for h in G.h[c, int(x.eu_id)] if h[2]] if x.eu_id == x.eu_id else []
            ms.append(f"{x.hoat_chat}: " + ("; ".join(f"{h[2]}{' (thấp nhất đo được)' if h[3] else ''} từ {h[0]:%d/%m/%Y}" for h in L[-2:]) or ("0.01 (mặc định)" if x.loai_mrl == "mặc định" else "không rõ")))
        docs.append(f"Thuốc {re.sub(r'[®]', '', t)} | cây {c} | trị {', '.join(sorted(e.dich_hai.unique()))} | đăng ký từ {r.tu:%d/%m/%Y}{end} | mức EU (mg/kg): {' ; '.join(ms)}")
    docs.append("Danh mục cấm tại Việt Nam: " + ", ".join(sorted(BANNED))); bm = BM25Okapi([tok(d) for d in docs])

def table(raw):
    f, _ = A.resolve(raw, conformal=False); f["ngay_phun"] = f["ngay_eu"] = date(2026, 12, 22); return G.decide(f)

OUT = ROOT / f"data/eval/ket_qua_{tag}.json"; old = {r["id"]: r for r in json.loads(OUT.read_text())} if OUT.exists() and llm else {}
LIMIT, T0 = float(sys.argv[4]) if len(sys.argv) > 4 else 1e9, time.time()      # giây; hết giờ thì dừng, chạy lại lệnh cũ để làm tiếp
def save(): OUT.write_text(json.dumps(rows, ensure_ascii=False, indent=1, default=str))
rows = []
for q in Q:
    if q["id"] in old and all(k in old[q["id"]] for k in which): rows.append(old[q["id"]]); continue
    if time.time() - T0 > LIMIT: break
    o = dict(id=q["id"], tap=q["tap"], vang=q["nhan"]); s = q["cau_hoi"]
    if "A" in which: t = time.time(); o["A"] = letter(llm(DEF + f"\nCâu hỏi: {s}\nChỉ trả lời một chữ cái C, R, H hoặc T.", 6)); o["A_s"] = time.time() - t
    if "B" in which:
        t = time.time(); ctx = "\n".join("- " + docs[i] for i in np.argsort(-bm.get_scores(tok(s)))[:5])
        o["B"] = letter(llm(DEF + f"\nTài liệu tìm được:\n{ctx}\n\nCâu hỏi: {s}\nChỉ trả lời một chữ cái C, R, H hoặc T.", 6)); o["B_s"] = time.time() - t
    if "C" in which or "D" in which:
        t = time.time(); raw = rule_extract(s, A.link); o["C"] = LAB[table(raw)["nhan"]]; r = A.answer(raw); o["D"] = LAB[r["nhan"]]; o["D_hoi"] = r["hoi"]; o["D_khung"] = raw; o["D_s"] = time.time() - t
    if "E" in which:
        t = time.time(); raw, st, drop = llm_extract(s, llm); r = A.answer(raw); o |= dict(E=LAB[r["nhan"]], E_hoi=r["hoi"], E_khung=raw, E_json=st, E_bia=drop, E_s=time.time() - t)
    if "F" in which:
        t = time.time(); r, raw, called = A.cascade(s, llm); o |= dict(F=LAB[r["nhan"]], F_hoi=r["hoi"], F_khung=raw, F_goi=called, F_s=time.time() - t)
    rows.append(old.get(q["id"], {}) | o); save()
save()
if len(rows) < len(Q): print(f"mới xong {len(rows)}/{len(Q)} câu, {time.time() - T0:.0f}s"); sys.exit()

def slots(raw, q):
    """đúng khung: so sau khi nối, thuốc tính đúng nếu nằm trong ứng viên"""
    f, _ = A.resolve(raw); th = {f.get("thuoc"), f.get("hoat_chat"), *f.get("ung_vien", [])} - {None}
    return dict(cay=(f.get("cay") or "") == q["cay"], thuoc=(q["thuoc"] in th) if q["thuoc"] else not raw["thuoc"], dich_hai=(f.get("dich_hai") or "") == q["dich_hai"] or bool(f.get("dich_hai_la") and q["dich_hai"]), thi_truong=(f.get("thi_truong") or "") == q["thi_truong"], ngay_phun=str(f.get("ngay_phun") or "") == q["ngay_phun"], ngay_eu=str(f.get("ngay_eu") or "") == q["ngay_eu"])
D = pd.DataFrame(rows); bad = D.vang.isin(["C", "R"])
for tap in ("dev", "test"):
    m = D.tap == tap
    for c in "ABCDEF":
        if c not in D: continue
        x = D[m]; ok = x[c] == x.vang; sai = ~ok & (x[c] != "T"); passed = (x[c] == "H") & bad[m]
        line = f"{tap} {c}: đúng {ok.sum()}/{len(x)} | cho qua nhầm {passed.sum()}/{bad[m].sum()} | kết luận sai {sai.sum()} | hỏi/từ chối thừa {(~ok & (x[c] == 'T')).sum()}"
        if c + "_s" in D: line += f" | {D[c + '_s'].median():.1f}s/câu"
        if c + "_khung" in D: sl = pd.DataFrame([slots(r[c + "_khung"], q) for r, q in zip(rows, Q) if q["tap"] == tap]).mean().round(2).to_dict(); line += f" | khung đúng {sl}"
        print(line)
if "F" in D: print("F gọi LLM:", int(D.F_goi.sum()), "/", len(D))
if "E" in D: print("JSON hỏng:", (D.E_json != "ok").sum(), "| cụm bị loại vì không có trong câu hỏi:", D.E_bia.sum())
for r, q in zip(rows, Q):
    for c in "DEF":
        if c in r and r[c] != r["vang"] and q["tap"] == "dev": print(f"  [dev {q['id']} {c}] vàng {r['vang']} ra {r[c]} | {q['cau_hoi']} | {({k: v for k, v in r[c + '_khung'].items() if v})} | hỏi: {r[c + '_hoi']}")
