"""Kiểm định ngoài: với mỗi ca RASFF, hoạt chất bị chặn có đăng ký cho cây đó ở VN không, và luật có gắn cờ rủi ro không?
Chỉ đo được độ nhạy (mọi ca đều là ca xấu), KHÔNG đo được báo động nhầm. MRL dùng là mức hiện hành."""
import json, re
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]; key = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
df = pd.read_csv(ROOT / "data/processed/kg_edges.csv"); eu = json.loads((ROOT / "data/raw/eu/mrl.json").read_text())
r = pd.concat(pd.read_csv(f) for f in sorted((ROOT / "data/raw/rasff").glob("*.csv"))); r = r[r.hazards.astype(str).str.contains("pesticide residues")]
def crop(s):
    s = s.lower()
    if re.search("dragon|pita[hy]", s): return "thanh long"
    if "durian" in s: return "sầu riêng"
    if re.search("chil|capsicum|peppers", s) and "black" not in s: return "ớt"
    if re.search(r"\brice\b", s) and not re.search("noodle|paper|cracker|vermicelli", s): return "lúa"
FIX = {"procymidon": "procymidone", "acetamipride": "acetamiprid", "thiamethoxame": "thiamethoxam", "carbendazime": "carbendazim"}
reg = {c: {key(x) for x in g.hoat_chat} | {key(re.split(r"[(,]", str(x))[0]) for x in g.eu_nhom_du_luong.dropna()} for c, g in df.groupby("cay")}
lim = {c: {key(re.split(r"[(,/]", v["PESTICIDE_RESIDUE_NAME"])[0]): (v["MRL_VALUE"], v["MRL_LOD"]) for v in eu[f"now_{c}"]} for c in reg}
rows = []
for x in r.itertuples():
    c = crop(x.subject)
    if not c: continue
    for h in x.hazards.split(";"):
        if "pesticide" not in h: continue
        a = key(re.split(r"\s{2,}|unauthorised|too high| - ", h.strip())[0]); a = FIX.get(a, a)
        v, l = lim[c].get(a, (None, None)); reg_ = any(a == z or (len(a) > 6 and z.startswith(a)) for z in reg[c])
        rows.append(dict(ma=x.reference, cay=c, hoat_chat=a, dang_ky_VN=reg_, mrl=v, nhan="ngưỡng" if l == "*" else ("MRL riêng" if v else "không có trong bảng (mặc định 0,01)")))
d = pd.DataFrame(rows); d.to_csv(ROOT / "data/processed/rasff_check.csv", index=False)
print("số ca:", d.ma.nunique(), "| cặp ca-hoạt chất:", len(d)); print(d.groupby("cay").ma.nunique().to_string())
print(pd.crosstab([d.cay, d.dang_ky_VN], d.nhan, margins=True).to_string())
print(d.groupby(["dang_ky_VN", "hoat_chat"]).size().sort_values(ascending=False).head(22).to_string())
