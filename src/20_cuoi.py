"""Chấm CÂU TRẢ LỜI CUỐI trên 174 câu hỏi thật, không chỉ khâu hiểu câu. Dùng: 20_cuoi.py [nhãn] [loi]
Đáp án mong đợi: đưa các ô gán nhãn (cây, bệnh, thuốc) qua đúng bộ luật. Vậy phép đo này cho biết hiểu sai câu hỏi làm hỏng câu trả lời tới đâu;
bộ luật đã có test riêng. LLM 1.7B lấy từ khung đã lưu, không chạy lại. Câu có ô nhãn "?" (đọc cũng không rõ, đa số là tả triệu chứng) thì không chấm "đúng hướng",
nhưng vẫn đếm lỗi kết luận sai thuốc và bỏ sót thuốc."""
import csv, itertools, json, sys; from math import sqrt; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from assistant import *
import engine; engine.TODAY = date(2026, 12, 22)          # cố định để chấm lại ra cùng kết quả
R = lambda f: list(csv.DictReader(open(ROOT / f"data/eval/{f}", encoding="utf-8-sig"), delimiter="|"))
A = Assistant(); L1 = json.loads((ROOT / "data/eval/that_qwen3_1b7.json").read_text()); YD = {strip(r["go"]): r["y_dinh"] for r in R("ten_that.csv")}
nhieu = lambda q, raw: A.moi_thuoc(q, raw) if hasattr(A, "moi_thuoc") else [(raw, A.answer(raw))]     # bản cũ chỉ xét một thuốc

def he_thong(q, llm):
    """Như lúc chạy thật: từ điển trước, chỉ dùng LLM khi từ điển chưa đủ"""
    raw = rule_extract(q["cau_hoi"], A.link); r = A.answer(raw)
    if llm and r["nhan"] == THIEU and not r.get("goi_y") and not (raw["thuoc"] and raw["dich_hai"]): raw = merge(q["cau_hoi"], raw, L1[q["id"]], A.link)
    return nhieu(q["cau_hoi"], raw)

ten_goc = lambda s: re.split(r"(?<!2),|,(?!4)", s)                   # "2,4d" là một tên
def dang(ds):
    """Tóm một câu trả lời: kiểu trả lời, cây, bệnh, và {thuốc: nhãn}"""
    x, r = ds[0]; f = r["khung"]; cay = f.get("cay") if f.get("cay") in CROPS else None
    if x["thuoc"]: return "thuốc", cay, None, {strip(y["thuoc"]): (z["nhan"], z["khung"].get("thuoc") or z["khung"].get("hoat_chat")) for y, z in ds}
    if r.get("goi_y"): return "liệt kê", cay, f.get("dich_hai"), {}
    return ("hỏi thêm" if r["hoi"] else "từ chối"), cay, None, {}

def cham(q, ds):
    """-> (đúng?, kết luận chắc mà sai?, số thuốc người hỏi nêu mà câu trả lời không nhắc tới)"""
    kieu, cay, benh, T = dang(ds); G = [strip(t) for t in ten_goc(q["thuoc"]) if t and t != "?"]; khop = lambda g, t: g in t or t in g
    chac = {t: v for t, v in T.items() if v[0] != THIEU}; sot = sum(not any(khop(g, t) for t in T) for g in G)
    def nham(t, v):                                         # kết luận chắc cho một tên không ai hỏi, hoặc nối sang thuốc khác
        g = next((g for g in G if khop(g, t) or khop(t, g.split()[0])), None); y = YD.get(g, g)
        return g is None or not (Linker.same(v[1] or "", base(y) or y) or key(sound(v[1] or "")) == key(sound(y)))
    sai = q["thuoc"] != "?" and any(nham(t, v) for t, v in T.items() if v[0] != THIEU)
    mong = []
    for c, b in itertools.product(q["cay"].split(","), q["dich_hai"].split(",")): mong.append(dang([(k := dict.fromkeys(SLOTS) | dict(cay=c or None, dich_hai=b or None, thuoc=G[0] if G else None), A.answer(k))]))
    dung = not sot and not sai and any(kieu == m[0] and (cay == m[1] or m[1] is None and not cay) and benh == m[2] for m in mong) and (not G or len(T) <= len(G) + 1)
    return dung, sai, sot

def ci(k, n, z=1.96): p = k / n; d = 1 + z * z / n; m = (p + z * z / 2 / n) / d; h = z * sqrt(p * (1 - p) / n + z * z / 4 / n / n) / d; return f"{k}/{n} = {p:.0%} [{max(0, m - h):.0%}–{min(1, m + h):.0%}]"
if __name__ == "__main__":
    luu = {}
    for tap in ("dev", "test"):
        Q = [q for q in R("cau_hoi_that.csv") if q["tap"] == tap]
        for ten, llm in (("từ điển", 0), ("từ điển + LLM 1.7B", 1)):
            S = [(q, d := he_thong(q, llm), cham(q, d)) for q in Q]; luu[f"{tap} {ten}"] = {q["id"]: s for q, _, s in S}
            ro = [s for q, _, s in S if "?" not in (q["cay"], q["dich_hai"], q["thuoc"])]; co = [s for q, _, s in S if q["thuoc"] not in ("", "?")]; n = sum(len(ten_goc(q["thuoc"])) for q in Q if q["thuoc"] not in ("", "?"))
            print(f"{tap:4} {ten:19} đúng hướng {ci(sum(s[0] for s in ro), len(ro))} | {len(S)} câu, kết luận chắc mà sai thuốc {sum(s[1] for *_, s in S)} | {len(co)} câu có nêu thuốc, bỏ sót {sum(s[2] for s in co)}/{n} thuốc")
            if tap == "dev" and llm and "loi" in sys.argv:
                for q, d, s in S:
                    if s[1] or s[2] or not s[0] and "?" not in (q["cay"], q["dich_hai"], q["thuoc"]): print("  ", q["id"], s, dang(d), "| nhãn:", q["cay"], "/", q["dich_hai"], "/", q["thuoc"], "|", q["cau_hoi"][:120])
    if len(sys.argv) > 1 and sys.argv[1] != "loi": (ROOT / f"data/eval/cuoi_{sys.argv[1]}.json").write_text(json.dumps(luu, ensure_ascii=False))
