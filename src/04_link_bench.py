"""So sánh cách liên kết thực thể: tên thuốc viết sai (Bài 1) và tên bệnh vùng miền (Bài 2). LƯU Ý: lỗi ở Bài 1 là lỗi mô phỏng."""
import json, random, re, sys, time, unicodedata
from pathlib import Path
import numpy as np, pandas as pd
from rapidfuzz import process, fuzz
from sklearn.feature_extraction.text import TfidfVectorizer
ROOT = Path(__file__).resolve().parents[1]; rnd = random.Random(42)
strip = lambda s: unicodedata.normalize("NFKD", s.replace("đ", "d").replace("Đ", "D")).encode("ascii", "ignore").decode()
def base(t):
    t = re.sub(r"[^\w\s\-&.]", " ", t)
    t = re.split(r"\s\d+(?:[.,]\d+)?\s?(?:[A-Z]{2,3}|x|%)", t + " ")[0]
    return re.sub(r"\s+", " ", t).strip(" -.").lower()
df = pd.read_csv(ROOT / "data/processed/kg_edges.csv")
allp = [base(p["trade"]) for d in ("TT75", "TT28") for p in json.loads((ROOT / f"data/processed/{d}.json").read_text())["products"]]
C = sorted({x for x in allp + [h.lower() for h in df.hoat_chat.unique()] if 4 <= len(x) <= 40})
tgt = sorted(({base(t) for t in df.thuoc} | {h.lower() for h in df.hoat_chat.unique()}) & set(C)); rnd.shuffle(tgt)
PH = [("ph", "f"), ("c", "k"), ("x", "s"), ("y", "i"), ("z", "d"), ("th", "t"), ("ck", "c"), ("r", "l"), ("ole", "ôn"), ("ine", "in"), ("in", "inh"), ("b", "p"), ("ll", "l"), ("w", "v")]
def typo(s):
    for _ in range(1 + (len(s) > 8)):
        i = rnd.randrange(len(s)); op = rnd.choice("dsit")
        s = {"d": s[:i] + s[i+1:], "s": s[:i] + rnd.choice("aeiounhtgcm") + s[i+1:], "i": s[:i] + rnd.choice("aeiounhtgcm") + s[i:], "t": s[:i] + s[i+1:i+2] + s[i:i+1] + s[i+2:]}[op]
    return s
def phon(s):
    for a, b in rnd.sample([p for p in PH if p[0] in s], k=min(2, sum(p[0] in s for p in PH))): s = s.replace(a, b, 1)
    return s
def split(s):
    v = [i for i in range(2, len(s) - 2) if s[i-1] in "aeiou"]
    for i in sorted(rnd.sample(v, min(2, len(v))), reverse=True): s = s[:i] + " " + s[i:]
    return s
Q1 = [(f(t), t, n) for t in tgt[:700] for n, f in (("gõ nhầm", typo), ("viết theo âm", phon), ("tách âm + theo âm", lambda s: split(phon(s))))]
Q1 = [q for q in Q1 if q[0] != q[1]]
P = sorted(df.dich_hai[~df.dich_hai.str.contains(r"\d")].unique())
SYN = [("cháy lá lúa", "đạo ôn"), ("đốm vằn", "khô vằn"), ("cháy bìa lá", "bạc lá"), ("bù lạch", "bọ trĩ"), ("đốm trắng tắc kè", "đốm nâu"), ("sâu cuộn lá", "sâu cuốn lá"), ("bù rầy nâu", "rầy nâu"), ("lép hạt", "lem lép hạt"), ("bệnh nổ trái ớt", "thán thư"), ("nhện nhỏ màu đỏ", "nhện đỏ"), ("sâu ăn tạp", "sâu khoang"), ("rệp bột trắng", "rệp sáp"), ("ốc biêu", "ốc bươu vàng"), ("xì mủ", "chảy gôm"), ("sâu nách", "sâu đục thân")]
SYN = [(q, g) for q, g in SYN if g in P]
def ranks(S, gold, cand):
    pos = {c: i for i, c in enumerate(cand)}
    # hòa điểm thì tính là THUA (hạng bi quan) để không thổi phồng phương pháp có điểm rời rạc như khớp chuỗi
    return np.array([(S[i] >= S[i, pos[g]]).sum() for i, g in enumerate(gold)])
def sims(cand, qs):
    yield "Khớp chuỗi (RapidFuzz)", lambda: process.cdist(qs, cand, scorer=fuzz.ratio, workers=4)
    def tf():
        v = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), preprocessor=strip).fit(cand); return (v.transform(qs) @ v.transform(cand).T).toarray()
    yield "TF-IDF ký tự 2-4", tf
    from sentence_transformers import SentenceTransformer, models
    for name, m, pre in (("multilingual-e5-small", "intfloat/multilingual-e5-small", "query: "), ("SapBERT đa ngữ (XLM-R)", "cambridgeltl/SapBERT-UMLS-2020AB-all-lang-from-XLMR", ""), ("PhoBERT-SimCSE", "VoVanPhuc/sup-SimCSE-VietNamese-phobert-base", "")):
        def f(m=m, pre=pre):
            if "SapBERT" in m:
                t = models.Transformer(m, max_seq_length=32); M = SentenceTransformer(modules=[t, models.Pooling(t.get_word_embedding_dimension(), "cls")], device="mps")
            elif "phobert" in m:                       # PhoBERT không có tokenizer nhanh: nạp thẳng, lấy trung bình các token
                import torch
                from transformers import AutoModel, PhobertTokenizer
                tk, net = PhobertTokenizer.from_pretrained(m), AutoModel.from_pretrained(m).to("mps").eval()
                def e(x):
                    o = []
                    for i in range(0, len(x), 128):
                        b = tk(x[i:i+128], padding=True, truncation=True, max_length=32, return_tensors="pt").to("mps")
                        with torch.no_grad(): h = net(input_ids=b["input_ids"], attention_mask=b["attention_mask"]).last_hidden_state
                        w = b["attention_mask"][..., None]; v = (h * w).sum(1) / w.sum(1); o.append(torch.nn.functional.normalize(v, dim=1).cpu().numpy())
                    return np.concatenate(o)
                return e(qs) @ e(cand).T
            else: M = SentenceTransformer(m, device="mps"); M.max_seq_length = 32
            e = lambda x: M.encode([pre + s for s in x], batch_size=128, normalize_embeddings=True); return e(qs) @ e(cand).T
        yield name, f
if __name__ == "__main__":
    q1, g1 = [q[0] for q in Q1], [q[1] for q in Q1]; print("Bài 1:", len(q1), "truy vấn,", len(C), "ứng viên | Bài 2:", len(SYN), "truy vấn,", len(P), "ứng viên"); print(Q1[:6])
    out, keep = [], {}
    for (n, f), (_, h) in zip(sims(C, q1), sims(P, [s[0] for s in SYN])):
        t = time.time(); S = np.asarray(f(), dtype=np.float32); dt = time.time() - t; r = ranks(S, g1, C); keep[n] = S
        r2 = ranks(np.asarray(h()), [s[1] for s in SYN], P)
        row = {"cách": n, "B1 Acc@1": (r == 1).mean(), "B1 @5": (r <= 5).mean(), **{k: (r[[q[2] == k for q in Q1]] == 1).mean() for k in ("gõ nhầm", "viết theo âm", "tách âm + theo âm")}, "B2 đúng@1": f"{(r2 == 1).sum()}/{len(r2)}", "B2 đúng@5": f"{(r2 <= 5).sum()}/{len(r2)}", "giây": dt}
        out.append(row); print(row, flush=True)
        if len(keep) == 2:
            a, b = keep["Khớp chuỗi (RapidFuzz)"] / 100, keep["TF-IDF ký tự 2-4"]
            F = (a + b) / 2; r = ranks(F, g1, C); out.append({"cách": "Lai: khớp chuỗi + TF-IDF", "B1 Acc@1": (r == 1).mean(), "B1 @5": (r <= 5).mean()})
            np.savez_compressed(ROOT / "data/processed/link_scores.npz", F=F.astype(np.float16), R=a.astype(np.float16), gold=[C.index(g) for g in g1], group=[tgt.index(g) for g in g1])
    d = pd.DataFrame(out).round(3); d.to_csv(ROOT / "data/processed/link_bench.csv", index=False); print(d.to_string())
