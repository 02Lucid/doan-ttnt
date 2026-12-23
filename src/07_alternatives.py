"""Mỗi (cây, dịch hại) có bao nhiêu thuốc đăng ký, bao nhiêu có đường thoát rủi ro thấp hơn cho EU?"""
import re
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
df = pd.read_csv(ROOT / "data/processed/kg_edges.csv")
R = {"MRL riêng": 0, "không đặt số": 1, "chưa nối được": 1, "miễn": 0, "không tìm thấy": 1, "ngưỡng định lượng": 2, "mặc định": 2}
p = df.assign(r=df.loai_mrl.map(R)).groupby(["cay", "dich_hai", "thuoc"]).r.max().reset_index()   # thuốc phối trộn: lấy thành phần rủi ro nhất
print("Thuốc theo mức rủi ro (0 có MRL riêng, 1 chưa rõ, 2 ở ngưỡng/mặc định)")
u = p.groupby(["cay", "thuoc"]).r.max().reset_index(); print(pd.crosstab(u.cay, u.r, margins=True).to_string())
g = p.groupby(["cay", "dich_hai"]).r.agg(so_thuoc="size", tot=lambda s: (s == 0).sum(), chua_ro=lambda s: (s == 1).sum(), rui_ro=lambda s: (s == 2).sum()).reset_index()
print("\nCặp cây-dịch hại có thuốc rủi ro:"); h = g[g.rui_ro > 0]
print(h.groupby("cay").apply(lambda x: pd.Series({"số cặp": len(x), "có thay thế MRL riêng": (x.tot > 0).sum(), "chỉ có loại chưa rõ": ((x.tot == 0) & (x.chua_ro > 0)).sum(), "không có thay thế": ((x.tot == 0) & (x.chua_ro == 0)).sum()}), include_groups=False).to_string())
print(g[g.cay.isin(["thanh long", "sầu riêng"])].sort_values("so_thuoc", ascending=False).head(14).to_string(index=False)); g.to_csv(ROOT / "data/processed/alternatives.csv", index=False)
F = []
for f in sorted((ROOT / "data/raw/rasff").glob("*.csv")):
    F.append(pd.read_csv(f))
r = pd.concat(F); r = r[r.hazards.astype(str).str.contains("pesticide residues")]
print("\nRASFF dư lượng thuốc BVTV 2021-2026:", len(r), "| theo năm", r.date.str[:4].value_counts().sort_index().to_dict())
k = r[r.subject.str.contains("dragon|pitaya|pitahaya|durian|chil|pepper|rice", case=False)]; print("trong 4 cây:", len(k)); print(k[["reference", "subject", "hazards"]].to_string(index=False, max_colwidth=75)[:3800])
