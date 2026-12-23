"""Tải MRL của EU (toàn bộ lịch sử phiên bản) cho các cây trong phạm vi, qua API chính thức."""
import json, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
API = "https://api.datalake.sante.service.ec.europa.eu/sante/pesticides/"
CROPS = {"thanh long": 69, "sầu riêng": 83, "ớt": 117, "lúa": 237}

def get(url):
    for _ in range(3):
        out = subprocess.run(["curl", "-sg", "-m", "20", url], capture_output=True, text=True).stdout
        try:
            return json.loads(out)
        except ValueError:
            continue
    sys.exit(f"API không trả JSON: {url[:120]}")

def fetch(path, query=""):
    url, rows = f"{API}{path}?{query}&format=json&api-version=v3.0", []
    while url:
        page = get(url)
        rows += page["value"]
        url = (page.get("nextLink") or "").replace(" ", "%20")
    return rows

jobs = {f"hist_{k}": ("pesticide-residues-mrls", f"product_id={v}") for k, v in CROPS.items()}
jobs |= {f"now_{k}": ("product-current-mrl-all-residues", f"PRODUCT_ID={v}") for k, v in CROPS.items()}
jobs["residues"] = ("pesticide-residues", "")
with ThreadPoolExecutor(5) as ex:
    res = dict(zip(jobs, ex.map(lambda j: fetch(*j), jobs.values())))
(ROOT / "data/raw/eu/mrl.json").write_text(json.dumps(res, ensure_ascii=False))
(ROOT / "data/raw/eu/ngay_tai.txt").write_text(__import__("datetime").date.today().strftime("%d/%m/%Y"))     # trang web ghi ngày này cho người dùng
for k, v in res.items():
    print(k, len(v))
print(json.dumps(res["residues"][:1])[:900])
