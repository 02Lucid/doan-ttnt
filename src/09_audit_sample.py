"""Rút mẫu ngẫu nhiên các dòng đã tách, in cạnh chữ gốc của trang PDF để người đọc đối chiếu."""
import random, re, json
from pathlib import Path
import pandas as pd, pypdfium2 as pdfium
ROOT = Path(__file__).resolve().parents[1]
df = pd.read_csv(ROOT / "data/processed/kg_edges.csv")
g = df.groupby(["doc", "thuoc", "cay", "trang"]).agg(hc=("hoat_chat", lambda s: " + ".join(sorted(set(s)))), dh=("dich_hai", lambda s: ", ".join(sorted(set(s))))).reset_index()
s = pd.concat([x.sample(min(len(x), 7), random_state=7) for _, x in g.groupby("cay")])
P = {"TT75": pdfium.PdfDocument(ROOT / "data/raw/vn/tt75_2025_pl1.pdf"), "TT28": pdfium.PdfDocument(ROOT / "data/raw/vn/congbao_400_2026.pdf")}
for i, r in enumerate(s.itertuples(), 1):
    t = re.sub(r"\s+", " ", P[r.doc][r.trang - 1].get_textpage().get_text_range())
    k = t.find(re.split(r"[^\w\s\-]", r.thuoc)[0].strip()[:12])
    print(f"{i}. [{r.doc} tr.{r.trang}] {r.thuoc} | {r.cay} | HC: {r.hc} | DH: {r.dh}\n     GỐC: …{t[max(0,k-90):k+190] if k>=0 else '(không thấy)'}")
s.to_csv(ROOT / "data/processed/audit_sample.csv", index=False)
