"""Ghép danh mục Việt Nam với MRL của EU thành các cạnh đồ thị có ngày hiệu lực."""
import json, re, unicodedata
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]; OUT = ROOT / "data/processed"
CROPS = ["thanh long", "sầu riêng", "ớt", "lúa"]
VN_FROM = {"TT75": "2026-02-10", "TT28": "2026-08-15"}

def key(s): return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", s.lower()))

def actives(txt):
    txt = re.sub(r"\([^)]*\)", " ", txt)
    txt = re.sub(r"\b(?:\d+\s*x?\s*)?10(?:[3-9]|1[0-2])\b(?!\s*(?:g|%|ml))|CFU/\w+|bào tử/\w+|\bPIB\b", " ", txt)
    out = []
    for part in txt.split("+"):
        name = re.split(r"\s\d+(?:[.,]\d+)?\s*(?:%|g|mg|w/w|x|CFU|IU)|,?\s*\d+(?:[.,]\d+)?\s*(?:%|g/)", " " + part)[0]
        name = re.sub(r"\s+", " ", name).strip(" ,.;:-")
        if len(name) > 2: out.append(name)
    return out

LABEL = re.compile(r"(?:\d+(?:[.,]\d+)?\s?%?\s?[A-Z]{2,3}\s*,?\s*)+:")
items = lambda t: [x for x in (re.sub(r"\s+", " ", p).strip(" .:") for p in t.split(",")) if x]
VOCAB = Counter()                                        # tên cây, học từ các cụm chỉ có đúng một dấu "/"

def learn_crops(txt):
    for seg in LABEL.sub(";", SPACED.sub(";", txt)).split(";"):
        if seg.count("/") == 1: VOCAB.update(x.lower() for x in items(seg.split("/")[1]))

squash = lambda x: re.sub(r"\s", "", x.lower())
SPACED = re.compile(r"(?:(?<=\s)|^)(?:\d\s?)+(?:[.,]\s?\d\s?)?(?:[A-Za-z]\s?){2,3}\s*:")     # '5 0 W P :' do PDF giãn chữ

def canon(names):
    """PDF giãn chữ làm vỡ từ ('s â u c uốn lá'). Gộp các cách viết trùng nhau khi bỏ khoảng trắng, giữ cách phổ biến nhất."""
    best = {}
    for n, c in Counter(names).items():
        lone = sum(len(w) == 1 and w.isalpha() for w in n.split()); k = squash(n)
        if k not in best or (lone, -c) < best[k][0]: best[k] = ((lone, -c), n)
    return {n: best[squash(n)][1] for n in names}

def is_crop(x):
    x = x.lower(); return VOCAB[x] >= 2 or any(x == c or x.startswith(c + " ") for c in CROPS)

def uses(txt):
    """'đốm nâu, thán thư/thanh long, ớt; rầy/lúa' -> [(dịch hại, cây)].
    Thông tư đôi khi dùng ',' thay ';' giữa hai nhóm ('bạc lá/lúa, thán thư/thanh long') nên phải tách cây khỏi dịch hại bằng từ vựng cây."""
    out = []
    for seg in LABEL.sub(";", SPACED.sub(";", txt)).split(";"):
        if "/" not in seg: continue
        part = [items(x) for x in seg.split("/")]; pests = part[0]
        for i, mid in enumerate(part[1:], 1):
            if i == len(part) - 1: crops, nxt = mid, []
            else:
                k = 0
                while k < len(mid) and is_crop(mid[k]): k += 1
                k = max(k, 1) if mid else 0
                crops, nxt = mid[:k], mid[k:]
            out += [(p.lower(), crop) for c in crops for crop in CROPS if c.lower() == crop or c.lower().startswith(crop + " ") or squash(c) == squash(crop) for p in pests]
            if nxt: pests = nxt
    return out

def eu_index():
    idx = defaultdict(set)
    for line in open(ROOT / "data/raw/eu/active_substances.json"):
        if not line.strip(): continue
        a = json.loads(line)
        for x in (a if isinstance(a, list) else [a]):
            r = (x.get("pesticide_residue_linked") or "").strip()
            if not r: continue
            n = x["substance_name"]
            m_id = re.search(r"pest_res_id_list=(\d+)", x.get("pest_res_mrl_webpage") or "")
            rid = int(m_id[1]) if m_id else None
            names = [re.sub(r"\(.*?\)", "", n)] + re.findall(r"aka ([^)]+)", n)
            for m in names:
                for z in re.split(r",|;", m): 
                    if len(key(z)) > 3: idx[key(z)].add((x["substance_name"], x["substance_status"], r, rid))
    return idx

# Tên trong danh mục Việt Nam -> tên phía EU. Lập tay, mỗi dòng một lý do; tên EU phải có thật trong dữ liệu tải về (main kiểm lại).
ALIAS = {
    # sai chính tả trong chính văn bản
    "pemethrin": "permethrin", "imidaclorpid": "imidacloprid", "fosetyl- alumilium": "fosetyl", "metaflumizole": "metaflumizone", "zinc sulfate": None,
    # muối, este, đồng phân: EU gộp chung một định nghĩa dư lượng
    "fosetyl-aluminium": "fosetyl", "phosphorous acid": "phosphonic acid and its salts expressed as phosphonic acid", "fluazifop-p-butyl": "fluazifop-p", "propamocarb.hcl": "propamocarb",
    "prochloraz-manganese complex": "prochloraz", "mepiquat chloride": "mepiquat", "bensulfuron-methyl": "bensulfuron-methyl", "diniconazole": "diniconazole",
    # các hợp chất đồng: dư lượng tính theo tổng đồng
    **{x: "total copper" for x in ("copper hydroxide", "copper oxychloride", "copper sulfate", "copper sulfate pentahydrate", "cuprous oxide", "oxine copper", "copper citrate", "copper acetate", "copper abietate")},
    # auxin
    "ana, 1- naa": "1-naphthylacetamide and 1-naphthylacetic acid", "\uf061-naphthalene acetic acid": "1-naphthylacetamide and 1-naphthylacetic acid", "\uf061-naphthyl acetic acid": "1-naphthylacetamide and 1-naphthylacetic acid",
    "β- naphtoxy acetic acid": "2-naphthyloxyacetic acid", "sulfur": "sulphur", "gibberellic": "gibberellic acid", "gibberellic acid - ga3": "gibberellic acid", "gibberellic acid a4, a7": "gibberellins",
}
# Hoạt chất HÓA HỌC không có trong cơ sở dữ liệu EU: Điều 18(1)(b) Quy định 396/2005 áp mặc định 0,01 mg/kg. Vi sinh, dịch chiết, dinh dưỡng thì vẫn để "chưa rõ".
NOT_IN_EU = {"pyrazosulfuron-ethyl", "niclosamide", "niclosamide-olamine", "fenoxanil", "bismerthiazol", "pyribenzoxim", "oxolinic acid", "cyhalodiamide", "flufiprole", "thiodiazole zinc", "thiodiazole copper", "zinc thiazole",
             "spiropidion", "fthalide", "tecloftalam", "triafamone", "isocycloseram", "monosultap", "saisentong", "thifluzamide", "tetraniliprole", "tefuryltrione", "pyriminobac-methyl", "oxaziclomefone", "metazosulfuron",
             "ipfencarbazone", "ferimzone", "fenaminstrobin", "flometoquin", "fufenozide", "cyetpyrafen", "cyclobutrifluram", "chlorimuron-ethyl", "carpropamid", "bromothalonil", "benzpyrimoxan", "bemystrobin", "paichongding", "moroxydine hydrochloride", "albendazole"}

SALT = re.compile(r"\b(hydrochloride|benzoate|aluminium|aluminum|sulfate|sodium|potassium|complex|salt)\b", re.I)

def link(name, idx):
    for how, k in (("trùng tên", key(name)), ("bỏ gốc muối", key(SALT.sub("", name)))):
        if k in idx: return how, sorted(idx[k], key=lambda t: ("Default" in t[2], str(t)))[0]
    return None, None

if __name__ == "__main__":
    idx, eu = eu_index(), json.loads((ROOT / "data/raw/eu/mrl.json").read_text())
    mrl = {c: {re.sub(r"\s+", " ", v["PESTICIDE_RESIDUE_NAME"]).strip(): v for v in eu[f"now_{c}"]} for c in CROPS}
    by_id = {c: {int(v["PEST_RES_ID"]): v for v in eu[f"now_{c}"]} for c in CROPS}
    annex4 = set()
    for line in open(ROOT / "data/raw/eu/active_substances.json"):
        if line.strip():
            a = json.loads(line); annex4 |= {key(x["substance_name"]) for x in (a if isinstance(a, list) else [a]) if x.get("pest_res_linked_annex") == "Annex IV"}
    every = {key(re.split(r"\(", v["PESTICIDE_RESIDUE_NAME"])[0]) for c in CROPS for v in eu[f"now_{c}"]}
    clash = [n for n in NOT_IN_EU if key(n) in every or key(n) in idx or key(SALT.sub("", n)) in idx]; assert not clash, clash
    def direct(target, crop):
        """tên EU chỉ định sẵn -> (giá trị, loại, id)"""
        if key(target) in annex4: return None, "miễn", None
        c = [v for v in eu[f"now_{crop}"] if key(re.split(r"\(", v["PESTICIDE_RESIDUE_NAME"])[0]) == key(target)]
        if not c: return None, "không tìm thấy", None
        return value(c[0], crop)
    def value(v, crop):
        if v["MRL_VALUE"] is None:
            n = str(v["MRL_FOOTNOTE"] or "")
            if "phosphonic acid applies" in n: return direct("phosphonic acid and its salts expressed as phosphonic acid", crop)
            if re.search(r"default value of 0[.,]01|Article 18\(1\)\(b\)", n): return 0.01, "mặc định", None
            return None, "không đặt số", int(v["PEST_RES_ID"])
        return float(v["MRL_VALUE"]), "ngưỡng định lượng" if v["MRL_LOD"] == "*" else "MRL riêng", int(v["PEST_RES_ID"])
    names = {c: defaultdict(list) for c in CROPS}
    for c in CROPS:
        for v in eu[f"now_{c}"]:
            names[c][key(re.split(r"[(,/]", v["PESTICIDE_RESIDUE_NAME"])[0])].append(v)
    def limit(e, crop):
        name, _, res, rid = e
        if res.startswith("Default"): return 0.01, "mặc định", None
        v = by_id[crop].get(rid)
        if v is None:                                    # nhóm đã đổi phiên bản: tìm theo tên gốc, chỉ nhận khi duy nhất
            for k in (key(re.split(r"[(,/]", res)[0]), key(re.sub(r"\(.*?\)", "", name))):
                c = names[crop].get(k, [])
                if len(c) == 1: v = c[0]; break
        if v is None and "emamectin" in key(res): return direct("emamectin b1a and its salts, expressed as emamectin b1a", crop)
        if v is None and "copper" in key(res): return direct("total copper", crop)
        if v is None and key(name) in annex4: return None, "miễn", None
        return value(v, crop) if v else (None, "không tìm thấy", None)
    for doc in ("TT75", "TT28"):
        for p in json.loads((OUT / f"{doc}.json").read_text())["products"]: learn_crops(p["use"])
    rows = []
    for doc in ("TT75", "TT28"):
        d = json.loads((OUT / f"{doc}.json").read_text()); ent = {e["id"]: e for e in d["entries"]}
        for p in d["products"]:
            if doc == "TT28" and not p["section"]: continue      # Phụ lục I: đổi thông tin / rút, xử lý riêng
            for pest, crop in set(uses(p["use"])):
                for a in actives(ent[p["entry"]]["active"]):
                    how, e = link(a, idx)
                    val, kind, rid = limit(e, crop) if e else (None, "chưa nối được", None)
                    if kind not in ("MRL riêng", "ngưỡng định lượng", "mặc định"):
                        t = ALIAS.get(a.lower())
                        if t: val, kind, rid = direct(t, crop); how = "bảng tên lập tay"
                        elif a.lower() in NOT_IN_EU: val, kind, rid, how = 0.01, "mặc định", None, "không có trong dữ liệu EU"
                    rows.append(dict(doc=doc, tu_ngay=VN_FROM[doc], nhom=p["section"], thuoc=p["trade"], hoat_chat=a, dich_hai=pest, cay=crop,
                                     eu_ten=e and e[0], eu_trang_thai=e and e[1], eu_nhom_du_luong=e and e[2], cach_noi=how, eu_id=rid, mrl=val, loai_mrl=kind, trang=p["page"]))
    df = pd.DataFrame(rows); df["dich_hai"] = df.dich_hai.map(canon(list(df.dich_hai))); df["hoat_chat"] = df.hoat_chat.map(canon(list(df.hoat_chat))); df = df.drop_duplicates(["doc", "thuoc", "hoat_chat", "dich_hai", "cay"]); df.to_csv(OUT / "kg_edges.csv", index=False)
    print("cạnh:", len(df), "| thuốc:", df.thuoc.nunique(), "| hoạt chất:", df.hoat_chat.nunique(), "| dịch hại:", df.dich_hai.nunique())
    u = df.drop_duplicates(["cay", "hoat_chat"])
    print(pd.crosstab(u.cay, u.loai_mrl).to_string())
    print("chưa nối:", Counter(df[df.cach_noi.isna()].drop_duplicates("hoat_chat").hoat_chat).__len__(), sorted(df[df.cach_noi.isna()].hoat_chat.unique())[:70])
    print("không tìm thấy MRL:", df[df.loai_mrl == "không tìm thấy"].eu_nhom_du_luong.unique()[:12])
    print("còn vỡ chữ:", [x for x in df.dich_hai.unique() if sum(len(w) == 1 and w.isalpha() for w in x.split()) > 1])
    left = sorted(p for p in df.dich_hai.unique() if is_crop(p)); print("tên cây còn lọt vào cột dịch hại:", left)
    x = df[(df.cay == "thanh long") & df.dich_hai.str.contains("đốm nâu")]
    risk = {"MRL riêng": 0, "không đặt số": 1, "ngưỡng định lượng": 2, "mặc định": 2, "chưa nối được": 1, "không tìm thấy": 1, "miễn": 0}
    g = x.assign(r=x.loai_mrl.map(risk)).groupby("thuoc").agg(hc=("hoat_chat", lambda s: " + ".join(sorted(set(s)))), r=("r", "max"), mrl=("mrl", "min"), loai=("loai_mrl", lambda s: ", ".join(sorted(set(s))))).sort_values(["r", "mrl"], ascending=[True, False])
    print("\nThanh long / đốm nâu:", len(g), "thuốc\n", g.to_string()[:3500])
