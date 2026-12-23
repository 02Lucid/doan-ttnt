"""Bộ luật: từ khung câu hỏi (cây, thuốc, dịch hại, thị trường, ngày phun, ngày vào EU) ra một trong bốn nhãn kèm căn cứ.
Không có LLM trong file này. Mọi con số lấy từ đồ thị."""
import json, re
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
import pandas as pd; from rapidfuzz import fuzz, process

ROOT = Path(__file__).resolve().parents[1]
CROPS = ["thanh long", "sầu riêng", "ớt", "lúa"]
CAM, RUIRO, HOPLE, THIEU = "CẤM / KHÔNG ĐĂNG KÝ", "HỢP LỆ TRONG NƯỚC, RỦI RO XUẤT KHẨU", "HỢP LỆ, MRL CAO HƠN NGƯỠNG", "KHÔNG ĐỦ THÔNG TIN"
TT75_FROM, TT28_FROM = date(2026, 2, 10), date(2026, 8, 15)
TODAY = None                                                      # None = ngày thật; các file chấm điểm đặt cố định để tái lập
today_ = lambda: TODAY or date.today()
RULES = {r["id"]: r for r in json.loads((ROOT / "data/ontology/rela_model.json").read_text())["Rules"]}
BANNED = {  # Phụ lục II, Thông tư 75/2025
    "aldrin", "bhc", "lindane", "cadmium", "carbofuran", "chlordane", "chlordimeform", "ddt", "dieldrin", "endosulfan", "endrin", "heptachlor", "isobenzan",
    "isodrin", "lead", "methamidophos", "methylparathion", "monocrotophos", "parathionethyl", "sodiumpentachlorophenate", "pentachlorophenol", "phosphamidon",
    "polychlorocamphene", "trichlorfon", "chlorophos", "arsenic", "captan", "captafol", "hexachlorobenzene", "mercury", "selenium", "245t"}
# Hoạt chất từng được dùng, đã bị loại khỏi danh mục bằng quyết định riêng nên KHÔNG nằm trong Phụ lục II. Số quyết định lấy qua tin của cơ quan nhà nước và báo, chưa đối chiếu bản gốc
LOAI = {"paraquat": "Quyết định 278/QĐ-BNN-BVTV năm 2017", "2,4-d": "Quyết định 278/QĐ-BNN-BVTV năm 2017", "glyphosate": "Quyết định 1186/QĐ-BNN-BVTV năm 2019",
        "fipronil": "Quyết định 501/QĐ-BNN-BVTV năm 2019", "chlorpyrifos ethyl": "Quyết định 501/QĐ-BNN-BVTV năm 2019"}
PHASEOUT = {"carbosulfan": date(2028, 2, 10), "benfuracarb": date(2027, 2, 10)}   # Điều 2, Thông tư 75/2025
WITHDRAWN = [("apropo", "lúa"), ("prize", "lúa"), ("mirage", "lúa")]     # TT28, Phụ lục I mục 3. Cormoran chỉ đăng ký cho cà phê nên ngoài phạm vi
WITHDRAWN_FORM = {"folpan": "50WP"}                                       # chỉ rút một dạng, dạng 50SC vẫn còn
key = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())

def base(t):
    """'Anvil® 5SC' -> 'anvil'"""
    t = re.sub(r"[^\w\s\-&.]", " ", t); t = re.split(r"\s\d+(?:[.,/ ]\d+)*\s?(?:[A-Z]{2,3}\b|x|%)", t + " ", flags=re.I)[0]
    return re.sub(r"\s+", " ", t).strip(" -.").lower()

class KG:
    def __init__(self):
        P = ROOT / "data/processed"; self.e = pd.read_csv(P / "kg_edges.csv")
        self.e["hoat_chat"] = self.e.hoat_chat.str.replace(r"^([A-Z]) ([a-z])", r"\1\2", regex=True).str.replace(r"^[^\w]*-(?=Naph)", "α-", regex=True)
        self.e["goc"] = self.e.thuoc.map(base); self.e["tu"] = self.e.doc.map({"TT75": TT75_FROM, "TT28": TT28_FROM}); self.e["den"] = date(9999, 1, 1)
        for name, crop in WITHDRAWN:
            m = self.e.thuoc.str.lower().str.startswith(name) & (self.e.cay == crop); self.e.loc[m, "den"] = TT28_FROM
        for a, end in PHASEOUT.items(): self.e.loc[self.e.thuoc.isin(self.e.thuoc[self.e.hoat_chat.str.lower() == a]), "den"] = end + timedelta(days=1)
        self.names = defaultdict(set)                      # mọi thuốc trong danh mục, kể cả ngoài 4 cây
        for d in ("TT75", "TT28"):
            for p in json.loads((P / f"{d}.json").read_text())["products"]: self.names[base(p["trade"])].add(re.sub(r"[\uf000-\uf8ff]", "", p["trade"]))
        self.actives = {}                                   # mọi hoạt chất trong danh mục, kể cả ngoài 4 cây: để còn nhận ra tên mà nói "không đăng ký cho cây này"
        for d in ("TT75", "TT28"):
            for x in json.loads((P / f"{d}.json").read_text())["entries"]:
                for h in re.sub(r"\([^)]*\)", " ", x["active"]).split("+"):
                    h = re.sub(r"\s+", " ", re.sub(r"\d[\d.,/x]*\s*(?:%|g/l|g/kg|w/w|cfu\S*|bào tử\S*|mg|kg|ml|g|l)?(?:/\w+)*", "", h.lower())).strip(" .,-*")
                    if 4 <= len(h) <= 40: self.actives[h] = h.capitalize()
        self.actives |= {h.lower(): h for h in self.e.hoat_chat}
        self.ngoai = self._ngoai()
        eu = json.loads((ROOT / "data/raw/eu/mrl.json").read_text()); D = lambda s: datetime.strptime(s, "%d/%m/%Y").date()
        self.h = defaultdict(list)
        for c in CROPS:
            for v in eu[f"hist_{c}"]:
                if v["application_date"]:
                    r = (D(v["application_date"]), v["applicability"] or 0, v["mrl_value_only"], v["mrl_lod"] == "*", v["regulation_number"])
                    for i in {v["pesticide_residue_id"], v["original_pesticide_residue_id"]} - {None}: self.h[c, int(i)].append(r)
        for L in self.h.values(): L.sort(key=lambda r: (r[0], r[1]))

    def mrl(self, crop, row, d):
        """MRL có hiệu lực tại ngày d -> (giá trị, loại, quy định, từ ngày)"""
        if row.loai_mrl == "miễn": return None, "miễn", "Phụ lục IV Quy định 396/2005", None
        if row.loai_mrl == "mặc định": return 0.01, "ngưỡng", "Điều 18(1)(b) Quy định 396/2005", None
        if pd.isna(row.eu_id): return None, "chưa rõ", None, None
        L = [r for r in self.h[crop, int(row.eu_id)] if r[0] <= d]
        if not L or L[-1][2] in (None, ""): return None, "chưa rõ", None, None
        r = L[-1]
        try: return float(r[2]), "ngưỡng" if r[3] else "riêng", r[4], r[0]
        except ValueError: return None, "chưa rõ", None, None

    def _ngoai(self):
        """Hoạt chất có thật (theo danh sách của EU) nhưng không có trong danh mục Việt Nam: nhận ra để nói thẳng, thay vì đoán sang tên gần giống.
        Tên gần giống hoặc là một phần của tên trong danh mục ('fosetyl' và 'fosetyl-aluminium') thì bỏ qua, vì có thể chỉ là cách viết khác."""
        raw, J, i, N = (ROOT / "data/raw/eu/active_substances.json").read_text(), json.JSONDecoder(), 0, set()
        while i < len(raw):
            if raw[i].isspace(): i += 1; continue
            x, i = J.raw_decode(raw, i); N.add(re.sub(r"\s*\(.*", "", x["substance_name"]).strip().lower())
        have = {key(a) for a in self.actives} | {key(n) for n in self.names}; assert not have & {key(a) for a in LOAI}
        ok = [n for n in N if 5 <= len(key(n)) <= 30 and key(n) not in have]; ok = [n for n in ok if not any(key(n) in h or len(h) >= 5 and h in key(n) for h in have)]
        S = process.cdist([key(n) for n in ok], sorted(have), scorer=fuzz.ratio).max(1); return {key(n): n for n, s in zip(ok, S) if s < 88} | {key(a): a for a in LOAI}

    def rows(self, crop, d, product=None, active=None, pest=None):
        e = self.e[(self.e.cay == crop) & (self.e.tu <= d) & (d < self.e.den)]
        if product: e = e[e.goc == product]
        if active: e = e[e.hoat_chat.str.lower() == active]
        if pest: e = e[e.dich_hai == pest]
        return e

    def risk(self, crop, e, d):
        out = [(r.hoat_chat, *self.mrl(crop, r, d)) for r in e.drop_duplicates("hoat_chat").itertuples()]
        k = {o[2] for o in out}
        return (RUIRO if "ngưỡng" in k else THIEU if "chưa rõ" in k or not out else HOPLE), out

    def alternatives(self, crop, pest, d_vn, d_eu, skip=None, n=3):
        res = []
        for t, e in self.rows(crop, d_vn, pest=pest).groupby("thuoc"):
            lab, m = self.risk(crop, e, d_eu)
            if lab == HOPLE and base(t) != skip: res.append((min((x[1] for x in m if x[1] is not None), default=float("inf")), t, m))
        return [dict(thuoc=t, mrl=None if v == float("inf") else v, hoat_chat=[x[0] for x in m]) for v, t, m in sorted(res, key=lambda r: (r[0] == float("inf"), -r[0], r[1]))[:n]]

    def suggest(self, crop, pest, dv, de, market, out):
        """Nông dân hỏi 'bệnh này dùng thuốc gì': liệt kê thuốc có đăng ký đúng cây, đúng bệnh; ưu tiên thuốc có mức EU cao hơn ngưỡng."""
        e = self.rows(crop, dv, pest=pest); n = e.thuoc.nunique()
        if not n: return out(THIEU, f"Danh mục hiện không có thuốc nào đăng ký để trị {pest} trên {crop}. Đừng tự dùng thuốc của cây khác; nên hỏi cán bộ bảo vệ thực vật.")
        L = {t: self.risk(crop, g, de) for t, g in e.groupby("thuoc")}; ok = self.alternatives(crop, pest, dv, de, n=10**6); src = [self.src(e)]
        rr, kr = [t for t, x in L.items() if x[0] == RUIRO], [t for t, x in L.items() if x[0] not in (HOPLE, RUIRO)]
        t = f"Có {n} thuốc đăng ký trị {pest} trên {crop} tại ngày {dv:%d/%m/%Y}. "
        if market not in (None, "EU"): return out(THIEU, t + (f"Hệ thống chưa có mức dư lượng của {market}." if market != "trong nước" else ""), goi_y=[dict(thuoc=x, nhom="có đăng ký") for x in sorted(L)], luat=["L10"], can_cu=src)
        t += f"Nếu bán sang EU: {len(ok)} thuốc có mức EU cao hơn ngưỡng đo hoặc được miễn, {len(rr)} thuốc rủi ro vì mức EU bằng ngưỡng đo, {len(kr)} thuốc chưa rõ mức EU (gồm cả chế phẩm vi sinh)."
        g = [x | {"nhom": f"mức EU thấp nhất {x['mrl']:g} mg/kg" if x["mrl"] is not None else "EU không đặt mức (được miễn)"} for x in sorted(ok, key=lambda x: x["mrl"] is None)] or [dict(thuoc=x, nhom="chưa rõ mức EU") for x in sorted(kr)] or [dict(thuoc=x, nhom="rủi ro nếu bán sang EU") for x in sorted(rr)]
        return out(THIEU, t, goi_y=g, luat=["L10"], can_cu=src)

    def _decide(self, f, today):
        """f: cay, thuoc | hoat_chat, dich_hai, thi_truong, ngay_phun, ngay_eu (date hoặc None)"""
        out = lambda nhan, ly_do, **k: dict(nhan=nhan, ly_do=ly_do, hoi=None, mrl=[], thay_the=[], can_cu=[], luat=["L8"]) | k
        crop, prod, act, pest = f.get("cay"), f.get("thuoc"), f.get("hoat_chat"), f.get("dich_hai"); dv, de = f.get("ngay_phun") or today, f.get("ngay_eu")
        if act and any(key(act).startswith(b) for b in BANNED if len(b) > 4) or act and key(act) in BANNED:
            return out(CAM, f"Hoạt chất {act} nằm trong danh mục cấm sử dụng tại Việt Nam.", luat=["L1"], can_cu=["Phụ lục II, Thông tư 75/2025/TT-BNNMT"])
        if act and key(act) in self.ngoai and dv >= TT75_FROM:
            a = self.ngoai[key(act)]; ten = a[:1].upper() + a[1:] if a != "2,4-d" else "2,4-D"
            return out(CAM, f"Hoạt chất {ten} " + ("đã bị loại khỏi" if a in LOAI else "không có trong") + " danh mục thuốc được phép dùng tại Việt Nam.", luat=["L2"], can_cu=["Phụ lục I, Thông tư 75/2025 và Thông tư 28/2026"] + ([LOAI[a]] if a in LOAI else []))
        if not (prod or act) and crop in CROPS and pest: return self.suggest(crop, pest, dv, de or max(dv, today), f.get("thi_truong"), out)
        if not (prod or act): return out(THIEU, "Chưa biết thuốc nào.", hoi="Bạn dùng thuốc tên gì, hoặc hoạt chất gì trên nhãn?")
        if not crop: return out(THIEU, "Chưa biết cây nào.", hoi="Bạn phun cho cây gì? (thanh long, sầu riêng, ớt hoặc lúa)")
        if crop not in CROPS: return out(THIEU, f"Hệ thống chưa có dữ liệu cho {crop}.")
        if dv < TT75_FROM: return out(THIEU, "Ngày phun trước khi Thông tư 75/2025 có hiệu lực; hệ thống chưa có danh mục cũ hơn.")
        e = self.rows(crop, dv, prod, act); ten = act or sorted(self.names.get(prod, {prod}))[0]
        if e.empty:
            gone = self.rows(crop, TT75_FROM, prod, act)
            why = (f"{ten} đã bị rút khỏi danh mục từ 15/08/2026." if gone.den.min() == TT28_FROM else f"{ten} hết thời hạn được dùng từ {gone.den.min():%d/%m/%Y}.") if len(gone) else f"{ten} không có trong danh mục được phép dùng cho {crop} tại ngày {dv:%d/%m/%Y}."
            return out(CAM, why, luat=["L3" if len(gone) else "L2"], can_cu=[("Thông tư 28/2026/TT-BNNMT" if gone.den.min() == TT28_FROM else "Điều 2, Thông tư 75/2025/TT-BNNMT") if len(gone) else "Phụ lục I, Thông tư 75/2025 và Thông tư 28/2026"])
        if prod in WITHDRAWN_FORM and dv >= TT28_FROM:
            w = WITHDRAWN_FORM[prod]; dang = re.sub(r"\s", "", f.get("dang") or "").upper()
            if not dang: return out(THIEU, f"{prod.capitalize()} dạng {w} đã bị rút từ 15/08/2026, dạng khác vẫn còn.", hoi=f"Trên nhãn ghi {w} hay dạng khác?", can_cu=["Phụ lục I mục 3, Thông tư 28/2026"])
            if dang == w: return out(CAM, f"{prod.capitalize()} {w} đã bị rút khỏi danh mục từ 15/08/2026.", luat=["L3"], can_cu=["Phụ lục I mục 3, Thông tư 28/2026"])
        if pest:
            ep = e[e.dich_hai == pest]
            if ep.empty: return out(CAM, f"{ten} có đăng ký cho {crop} nhưng không phải để trị {pest}. Đăng ký hiện có: {', '.join(sorted(e.dich_hai.unique())[:6])}.", luat=["L4"], can_cu=[self.src(e)])
            e = ep
        if not f.get("thi_truong"): return out(THIEU, f"{ten} có đăng ký cho {crop} tại Việt Nam. Chưa biết hàng bán đi đâu.", hoi="Hàng này bán trong nước hay xuất đi EU?", can_cu=[self.src(e)])
        if f["thi_truong"] != "EU": return out(THIEU, f"{ten} có đăng ký cho {crop} tại Việt Nam, nhưng hệ thống chỉ có mức dư lượng của EU, chưa có của {f['thi_truong']}.", can_cu=[self.src(e)])
        if act: e = e[e.hoat_chat.str.lower() == act.lower()]
        if de is None:      # chỉ hỏi ngày khi ngày làm đổi kết luận
            a, b = self.risk(crop, e, dv), self.risk(crop, e, dv + timedelta(days=365))
            if a[0] != b[0]:
                c = next(y for x, y in zip(a[1], b[1]) if x[1:3] != y[1:3])
                return out(THIEU, f"Mức EU cho {c[0]} trên {crop} đổi từ ngày {c[4]:%d/%m/%Y}, nên kết luận phụ thuộc ngày hàng vào EU.", hoi=f"Hàng vào EU trước hay từ ngày {c[4]:%d/%m/%Y}?", luat=["L9"], can_cu=[self.src(e)])
            de = max(dv, today)
        lab, m = self.risk(crop, e, de); pests = [pest] if pest else sorted(e.dich_hai.unique())
        txt = "; ".join(f"{h}: {'EU miễn, không đặt mức' if k == 'miễn' else 'chưa rõ mức EU' if v is None else f'{v:g} mg/kg' + (' (mức thấp nhất đo được hoặc mặc định)' if k == 'ngưỡng' else '')}" for h, v, k, _, _ in m)
        alt = self.alternatives(crop, pest, dv, de, prod) if pest and lab != HOPLE else []
        end = e.den.min(); note = f" Lưu ý: chỉ được dùng tại Việt Nam đến {end - timedelta(days=1):%d/%m/%Y}." if end.year < 9000 and end > dv else ""
        return out(lab, f"{ten} có đăng ký cho {crop} ({', '.join(pests[:4])}). Mức EU tại ngày {de:%d/%m/%Y}: {txt}.{note}", mrl=m, thay_the=alt, luat=({RUIRO: ["L5"], HOPLE: ["L7"]}.get(lab, ["L8"])) + (["L6"] if len(m) > 1 else []) + (["L10"] if alt else []), can_cu=[self.src(e)] + sorted({x[3] for x in m if x[3]}))

    def decide(self, f, today=None):
        """Kết luận + mã luật đã dùng + đường đi trên đồ thị (các bộ ba chủ thể, quan hệ, đối tượng)."""
        today = today or today_(); r = self._decide(f, today); crop, P = f.get("cay"), []
        for k, (a, b) in (f.get("thang") or {}).items():      # chỉ biết tháng: nếu đầu tháng và cuối tháng ra hai nhãn thì phải hỏi ngày
            x, y = self._decide(f | {k: a}, today), self._decide(f | {k: b}, today)
            if x["nhan"] != y["nhan"]:
                viec = "phun" if k == "ngay_phun" else "hàng vào EU"
                r = dict(nhan=THIEU, ly_do=f"Quy định đổi trong tháng {a:%m/%Y}: đầu tháng là \"{x['nhan'].lower()}\", cuối tháng là \"{y['nhan'].lower()}\".", hoi=f"Bạn {viec} ngày nào trong tháng {a:%m/%Y}?" if k == "ngay_phun" else f"Hàng vào EU ngày nào trong tháng {a:%m/%Y}?", mrl=[], thay_the=[], can_cu=x["can_cu"], luat=["L9"])
        ten = f.get("thuoc") and sorted(self.names.get(f["thuoc"], {f["thuoc"]}))[0]
        if ten and crop in CROPS and r["luat"][0] not in ("L2", "L3"):
            e = self.rows(crop, f.get("ngay_phun") or today, f["thuoc"])
            if len(e):
                ds = [f["dich_hai"]] if f.get("dich_hai") in set(e.dich_hai) else sorted(e.dich_hai.unique())[:3]
                P += [(ten, "chứa", h) for h in e.hoat_chat.unique()] + [(ten, "đăng ký trị", f"{d} / {crop}") for d in ds]
        if r["luat"] == ["L1"]: P.append((f["hoat_chat"], "bị cấm", "Phụ lục II, Thông tư 75/2025"))
        P += [(h, "có MRL", f"{'miễn' if k == 'miễn' else 'chưa rõ' if v is None else f'{v:g} mg/kg'} trên {crop}" + (f", từ {d:%d/%m/%Y}" if d else "")) for h, v, k, _, d in r["mrl"]]
        return r | {"duong_di": P}

    @staticmethod
    def src(e): r = e.iloc[0]; return f"{'Phụ lục I, Thông tư 75/2025' if r['doc'] == 'TT75' else 'Phụ lục II, Thông tư 28/2026'}, trang PDF {r.trang}"
