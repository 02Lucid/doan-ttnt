"""Đồng hồ thứ hai: MRL của EU đổi theo ngày áp dụng. Liệt kê thay đổi đụng tới hoạt chất đang đăng ký ở VN."""
import json, re
from collections import defaultdict
from datetime import datetime
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
key = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
eu = json.loads((ROOT / "data/raw/eu/mrl.json").read_text()); df = pd.read_csv(ROOT / "data/processed/kg_edges.csv")
name = {r["pesticide_residue_id"]: re.sub(r"\s+", " ", r["pesticide_residue_name"]).strip() for r in eu["residues"] if r["pesticide_residue_lg"] == "EN"}
short = lambda n: key(re.split(r"[(,/]", n)[0])
day = lambda s: datetime.strptime(s, "%d/%m/%Y").date().isoformat() if s else None
out = []
for crop in ["thanh long", "sầu riêng", "ớt", "lúa"]:
    vn = {short(str(g)): h for g, h in df[(df.cay == crop) & df.eu_nhom_du_luong.notna() & ~df.eu_nhom_du_luong.astype(str).str.startswith("Default")][["eu_nhom_du_luong", "hoat_chat"]].itertuples(index=False)}
    H = defaultdict(list)
    for v in eu[f"hist_{crop}"]:
        n = name.get(v["pesticide_residue_id"])
        if n and short(n) in vn and v["application_date"]: H[short(n)].append((day(v["application_date"]), v["mrl_value"], v["applicability_text"], n))
    for k, L in H.items():
        L = sorted(set(L), key=str)
        for a, b in zip(L, L[1:]):
            if a[1] != b[1]: out.append(dict(cay=crop, hoat_chat=vn[k], tu=a[1], den=b[1], ngay_ap_dung=b[0], trang_thai=b[2]))
d = pd.DataFrame(out).sort_values("ngay_ap_dung"); d.to_csv(ROOT / "data/processed/mrl_changes.csv", index=False)
print("tổng lần đổi:", len(d)); r = d[d.ngay_ap_dung >= "2025-06-01"]; print("từ 6/2025:", len(r)); print(r.to_string(index=False)[:5000])
