"""Trợ lý: câu hỏi tiếng Việt -> khung -> nối tên -> bộ luật -> câu trả lời.
LLM (nếu dùng) chỉ CHÉP các cụm từ trong câu hỏi ra khung. Cụm nào không có trong câu hỏi thì bỏ, nên LLM không bịa được tên thuốc hay ngày."""
import json, os, re, sys, unicodedata
from datetime import date, timedelta
from pathlib import Path
import numpy as np
from rapidfuzz import fuzz, process
from engine import BANNED, LOAI, KG, ROOT, CROPS, THIEU, base, key, today_

strip = lambda s: re.sub(r"\s+", " ", unicodedata.normalize("NFKD", s.lower().replace("đ", "d")).encode("ascii", "ignore").decode()).strip()
vn = lambda x: x.split("|")
EU_VN = vn("eu|châu âu|liên minh châu âu|đức|pháp|hà lan|bỉ|ý|italia|tây ban nha|ba lan|síp|áo|đan mạch|thụy điển|phần lan|bồ đào nha|hy lạp|séc|ai len|ireland|rotterdam|hamburg|netherlands|germany|france"); EU = [strip(x) for x in EU_VN]
OTHER_VN = {"trung quốc": "Trung Quốc", "mỹ": "Mỹ", "hoa kỳ": "Mỹ", "nhật": "Nhật Bản", "nhật bản": "Nhật Bản", "hàn quốc": "Hàn Quốc", "anh": "Anh", "úc": "Úc", "đài loan": "Đài Loan", "thái lan": "Thái Lan"}; OTHER = {strip(k): v for k, v in OTHER_VN.items()}
HOME_VN = ["trong nước", "nội địa", "chợ đầu mối", "ngoài chợ"]; HOME = [strip(x) for x in HOME_VN]
CROP_VN = {"thanh long": "thanh long", "sầu riêng": "sầu riêng", "ớt": "ớt", "lúa": "lúa", "gạo": "lúa"}; CROP_ALIAS = {strip(k): v for k, v in CROP_VN.items()}
OUT_VN = vn("xoài|cà phê|hồ tiêu|cam|bưởi|nhãn|vải|chuối|dưa hấu|cà chua|chè|mít|chanh dây|chanh leo|bắp|ngô|đậu bắp"); OUT_CROP = [strip(x) for x in OUT_VN]
SYN_VN = {"cháy lá": "đạo ôn", "cháy lá lúa": "đạo ôn", "đốm vằn": "khô vằn", "cháy bìa lá": "bạc lá", "bù lạch": "bọ trĩ", "đốm trắng tắc kè": "đốm nâu", "tắc kè": "đốm nâu", "sâu cuốn lá": "sâu cuốn lá", "bù rầy nâu": "rầy nâu", "nổ trái": "thán thư", "lép hạt": "lem lép hạt", "ốc bưu vàng": "ốc bươu vàng", "ốc biêu vàng": "ốc bươu vàng", "ốc bươu": "ốc bươu vàng", "chảy mủ": "xì mủ"}; SYN = {strip(k): v for k, v in SYN_VN.items()}

def marks(w):
    """'đức' -> ('duc', dấu). Dùng để so chữ có dấu mà vẫn chấp nhận gõ thiếu dấu."""
    d = unicodedata.normalize("NFD", w.lower().replace("đ", "d\u0335")); base_, m, k = "", set(), -1
    for ch in d:
        if unicodedata.combining(ch): m.add((k, ch))
        else: base_ += ch; k += 1
    return base_, m

def find(q, phrase):
    """Vị trí cụm có dấu trong câu. Chữ gõ thiếu dấu thì nhận ('lua' = 'lúa'), chữ mang dấu KHÁC thì không ('lứa' khác 'lúa', 'đục' khác 'đức')."""
    W = [(m.start(), m.end(), marks(m[0])) for m in re.finditer(r"\w+", unicodedata.normalize("NFC", q))]; P = [marks(x) for x in re.findall(r"\w+", phrase)]
    for i in range(len(W) - len(P) + 1):
        if all(W[i + k][2][0] == b and W[i + k][2][1] <= m for k, (b, m) in enumerate(P)): return W[i][0], W[i + len(P) - 1][1]
    return None

def has(text, w): return re.search(rf"(?<!\w){re.escape(w)}(?!\w)", text) is not None

def parse_date(s, end=False, today=None):
    if not s: return None
    s = strip(s); today = today or today_()
    if re.search("hom nay|bay gio|dang phun|vua phun|vua xit|moi phun", s): return today
    if m := re.search(r"(\d{1,2})\s?[/\-.]\s?(\d{1,2})\s?[/\-.]\s?(\d{4})", s): d, mo, y = map(int, m.groups())
    elif m := re.search(r"ngay (\d{1,2}) thang (\d{1,2})(?: nam (\d{4}))?", s): d, mo, y = int(m[1]), int(m[2]), int(m[3] or today.year)
    elif m := re.search(r"(?:thang|t)\s?(\d{1,2})\s?(?:[/\-]|nam)?\s?(\d{4})?", s): d, mo, y = 15, int(m[1]), int(m[2] or today.year)
    else: return None
    try: return date(y, mo, d)
    except ValueError: return None

def month_only(s):
    """'tháng 3/2026' không nói ngày nào -> (ngày đầu, ngày cuối tháng), để kiểm xem luật có đổi giữa tháng không"""
    if not s or re.search(r"\d{1,2}\s?[/\-.]\s?\d{1,2}\s?[/\-.]\s?\d{4}|ngay|hom ", strip(s)): return None
    d = parse_date(s); return d and (d.replace(day=1), (d.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1))

def sound(s):
    """Đưa về cách đọc gần đúng: 'ridomyl' và 'ridomil' thành một."""
    s = strip(s)
    for a, b in (("ph", "f"), ("th", "t"), ("y", "i"), ("ck", "k"), ("c", "k"), ("z", "s"), ("x", "s"), ("w", "v"), ("qu", "k")): s = s.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", s)

class Linker:
    """Nối tên thuốc. Điểm = độ giống mặt chữ (cả tên và tên gọi tắt) + độ giống cách đọc + độ phổ biến trong câu hỏi thật.
    Conformal prediction, hiệu chỉnh trên lỗi gõ THẬT của nông dân, quyết định khi nào phải hỏi lại."""
    T = 0.03
    def __init__(self, kg, alpha=0.10):
        self.C = sorted({n for n in list(kg.names) + list(kg.actives) if 3 <= len(n) <= 40}); self.kg = kg
        brand = [c.split()[0] if " " in c and c in kg.names and len(c.split()[0]) >= 5 and c.split()[0] != "super" else c for c in self.C]
        pop = json.loads((ROOT / "data/processed/name_pop.json").read_text()); self.pop = 0.08 * np.array([np.log1p(min(pop.get(c, 0), 20)) / np.log(21) for c in self.C])
        self.B, self.SC, self.SB = brand, [sound(c) for c in self.C], [sound(b) for b in brand]; self.idx = {c: i for i, c in enumerate(self.C)}
        self.goc_chat = {a.split()[0] for a in kg.actives if " " in a} - {a.split()[0] for a in kg.actives if " " not in a}
        self.ngan = {}                                      # "By 90 40EC" bỏ số còn "by", quá ngắn để dò gần giống: chỉ nhận khi ghi đúng cả số
        for n in kg.names:
            for t in kg.names[n] if len(n) < 3 else ():
                self.ngan[key(t)] = n; k = key(re.sub(r"\s\d+\s?[A-Za-z]{2}$", "", t))
                if len(k) >= 4: self.ngan[k] = n
        self.cal = self._calib(); n = len(self.cal); self.q = float(np.quantile(self.cal, min(1, np.ceil((n + 1) * (1 - alpha)) / n), method="higher"))
    def score(self, t):
        r = lambda x, C: process.cdist([x], C, scorer=fuzz.ratio)[0].astype(np.float64) / 100
        a = np.maximum(r(t, self.C), .99 * r(t, self.B)); p = sound(t); b = np.maximum(r(p, self.SC), .99 * r(p, self.SB)); return .5 * a + .5 * b, .5 * a + .5 * b + self.pop
    def _p(self, S): P = np.exp((S - S.max()) / self.T); return P / P.sum()
    @staticmethod
    def same(x, g): return x == g or x.startswith(g + " ") or g.startswith(x + " ")
    def _calib(self):
        import csv
        out = []; self.cal_names = []
        for r in csv.DictReader(open(ROOT / "data/eval/ten_that.csv"), delimiter="|"):
            k = [i for i, c in enumerate(self.C) if self.same(c, r["y_dinh"])]
            if k: out.append(1 - self._p(self.score(base(r["go"]) or r["go"])[1])[k].max()); self.cal_names.append(r["go"])
        return np.array(out)
    def __call__(self, text, conformal=True, q=None):
        if key(text) in self.ngan: return [self.ngan[key(text)]], 1.0
        t = base(text) or text.lower().strip()
        if t in self.idx: return [t], 1.0
        same = [c for c, b in zip(self.C, self.B) if b == t and c != b and t not in self.goc_chat]     # "copper" là đầu tên nhiều hoạt chất, không phải tên gọi tắt của "copper gold"
        if len(same) == 1: return same, 1.0                # tên gọi tắt duy nhất: "ridomil" là "ridomil gold"
        raw, S = self.score(t); top = float(raw.max())
        if not conformal: return [self.C[int(S.argmax())]], top
        if top < 0.6: return [], top                      # quá xa mọi tên trong danh mục
        p = self._p(S); o = np.argsort(-p); k = [i for i in o if 1 - p[i] <= (self.q if q is None else q)]
        return [self.C[i] for i in k][:4] or [self.C[i] for i in o[:3]] + [""], top

SLOTS = ["cay", "thuoc", "dich_hai", "thi_truong", "ngay_phun", "ngay_eu"]

ONSET = "ngh|ng|nh|gh|gi|kh|ph|th|tr|ch|qu|b|c|d|g|h|k|l|m|n|p|r|s|t|v|x|"
RIME = "a|ac|ach|ai|am|an|ang|anh|ao|ap|at|au|ay|e|ec|em|en|eng|eo|ep|et|eu|ech|enh|i|ia|ich|iec|iem|ien|ieng|iep|iet|ieu|im|in|inh|ip|it|iu|o|oa|oac|oai|oam|oan|oang|oanh|oat|oay|oach|oc|oe|oen|oet|oi|om|on|ong|oong|op|ot|u|ua|uan|uat|uay|uc|ue|uech|uenh|ui|um|un|ung|uo|uoc|uoi|uom|uon|uong|uop|uot|uou|up|ut|uu|uy|uya|uych|uyen|uyet|uynh|uyt|uyu|uang|y|yem|yen|yet|yeu|ye"
VIET = re.compile(f"^({ONSET})({RIME})$")               # một âm tiết tiếng Việt (đã bỏ dấu)
NOT_DRUG = set("dc ko hok hong kg ha cm mm ml npk ure kali led bonsai email gmail video link web www com vitamin canxi inbox help please ace super gram trog cug cafe admin bazan google mail facebook zalo youtube tiktok web".split())
CUE = "thuốc|phun|xịt|xit|sịt|xài|dùng|hoạt chất|chai|gói|gốc|pha|loại|thuoc|dung|xai"

def find_markets(q):
    """Mọi nơi bán nêu trong câu, tên dài trước. Tên nước phải có từ dẫn (xuất, bán, sang...) đứng ngay trước."""
    ra = []
    for w in sorted(EU_VN + list(OTHER_VN) + HOME_VN, key=len, reverse=True):
        for m in re.finditer(r"\w+", q):
            z = find(q[m.start():], w)
            if not z or z[0]: continue
            left = strip(q[max(0, m.start() - 24):m.start()]).split()[-3:]
            if w in ("eu", "châu âu", "liên minh châu âu") + tuple(HOME_VN) or set(left[-2:]) & {"xuat", "ban", "di", "sang", "qua", "giao", "toi", "khau", "vao"} and "hieu" not in left: ra.append(q[m.start():m.start() + z[1]]); break
    return ra

def alien(b):
    """Chữ lạ: có chữ cái mà không phải âm tiết tiếng Việt, nên có thể là tên thuốc"""
    return bool(re.search("[a-z]", b)) and not all(VIET.match(x) for x in re.split(r"[\-.\d]+", b) if x) and b not in NOT_DRUG

def find_drug(q, linker):
    """Tên thuốc rõ nhất trong câu, hoặc None"""
    q = unicodedata.normalize("NFC", q); s = strip(q)
    W = [(m.start(), m[0]) for m in re.finditer(r"[\w®]+(?:[\-.][\w®]+)*", q)]; best = (0, None)
    for n in (3, 2, 1):
        for i in range(len(W) - n + 1):
            g = q[W[i][0]:W[i + n - 1][0] + len(W[i + n - 1][1])]
            if re.search(r"[,;:!?()\n+]|\. ", g): continue
            t = base(g) or g.lower(); b = strip(t); cue = bool(re.search(rf"(?:{CUE})(?: (?:thuốc|loại|con|chai|gói|hoạt chất|gốc|chất))*\s*$", q[:W[i][0]].lower())); exact = t in linker.idx or b in BANNED or len(b) > 4 and key(b) in linker.kg.ngoai
            if len(b) < 3 or any(find(g, c) for c in CROP_VN) or not exact and set(strip(g).split()) & {"phun", "xit", "dung", "xai", "tri", "bi", "cho", "di", "xuat", "ban", "thuoc", "duoc", "khong", "roi", "ma"}: continue
            if not alien(strip(W[i][1])): 
                if not (exact and cue and len(b) >= 4 and not find("trong giống thành công vườn đất phân nước sâu bệnh nấm rầy cỏ", b) and b != "thao moc"): continue
            r = 100 if exact else 100 * linker.score(t)[0].max() if len(b) >= 4 else 0
            near = cue or bool(re.search(r"\d\s?(?:ec|wp|sc|wg|sl|od|se|ew|gr|nd)(?!\w)", q[W[i][0]:W[i][0] + len(g) + 8].lower()))
            if r >= (68 if near else 80) and r + n + 6 * near > best[0]: best = (r + n + 6 * near, g)
    ra = best[1]
    if not ra:                                       # tên có dấu phẩy hoặc chỉ gồm chữ ngắn và số, vòng dò ở trên không ghép được
        m = re.search(r"(?<![\w,.])2\s?[,.]\s?4\s?-?\s?D(?!\w)", q, re.I) or next((m for t in sorted(linker.ngan, key=len, reverse=True) if (m := re.search(r"(?<!\w)" + r"[\s\-.]*".join(t) + r"(?!\w)", q, re.I))), None)
        ra = m and m[0]
    return ra

def other_drugs(q, first, linker, n=5):
    """Các tên thuốc còn lại: che tên vừa tìm được rồi dò tiếp, để câu hỏi về hai thuốc không bị trả lời cho một thuốc."""
    q, ra, t = unicodedata.normalize("NFC", q), [], first
    while t and len(ra) < n:
        q = re.sub(rf"(?<!\w){re.escape(t)}(?!\w)", " ; ", q, flags=re.I) if re.search(rf"(?<!\w){re.escape(t)}(?!\w)", q, re.I) else q.replace(t, " ; ")
        t = find_drug(q, linker)
        if t: ra.append(t)
    # tên lạ đứng sau "và", "với", "+" hoặc ngay sau một tên thuốc (đã che bằng dấu ";"): không có trong danh mục cũng phải nhắc tới, không được lặng lẽ bỏ qua
    for m in re.finditer(r"(?:(?<!\w)(?:và|với|kèm|hoặc|hay|cùng|cộng)\s|;[\s,.]*|\+)\s*(?:thuốc\s+)?([A-Za-z][\w\-]{3,})", q, re.I) if first else ():
        if alien(strip(m[1])) and m[1] not in ra and len(ra) < n: ra.append(m[1])
    return ra

def rule_extract(q, linker):
    """Tách bằng từ điển, không dùng LLM. Bản 2: sửa theo lỗi trên câu hỏi thật (so có dấu, nơi bán phải có từ dẫn, tên thuốc phải là chữ lạ)."""
    q = unicodedata.normalize("NFC", q); s, f = strip(q), dict.fromkeys(SLOTS)
    hit = lambda words: next((q[m[0]:m[1]] for w in sorted(words, key=len, reverse=True) if (m := find(q, w))), None)
    f["cay"] = hit(CROP_VN) or hit(OUT_VN)
    f["thi_truong"] = next(iter(find_markets(q)), None)
    D = r"(?:ngay )?\d{1,2}\s?[/\-]\s?\d{1,2}\s?[/\-]\s?\d{4}|ngay \d{1,2} thang \d{1,2}(?: nam \d{4})?|(?:thang|(?<!\w)t)\s?\d{1,2}(?:\s?[/\-]\s?\d{4})?|hom nay|hom qua"
    for m in re.finditer(D, s):
        left = s[max(0, m.start() - 32):m.start()]; eu = max((left.rfind(w) for w in ("xuat", "ban", "giao", "cap", "toi", "sang", "vao", "den noi", "hang")), default=-1); vn_ = max((left.rfind(w) for w in ("phun", "xit", "dung", "xai", "xu ly")), default=-1)
        k = "ngay_eu" if eu > vn_ else "ngay_phun"
        f[k] = f[k] or m[0]
    f["dich_hai"] = next((q[m[0]:m[1]] for p in sorted(set(linker.kg.e.dich_hai) | set(SYN_VN), key=lambda p: (-len(p), p)) if len(p) > 2 and p != "kiến" and (m := find(q, p))), None)
    f["dich_hai"] = f["dich_hai"] or next((p for p in sorted(set(linker.kg.e.dich_hai) | set(SYN_VN), key=lambda p: (-len(p), p)) if len(p.split()) > 1 and len(p) > 5 and has(s, strip(p))), None)   # gõ sai dấu: "bọ trỉ", "cuốn là"
    f["thuoc"] = find_drug(q, linker)
    return f

PROMPT = """Trích thông tin từ câu hỏi của nông dân thành JSON. Chỉ CHÉP NGUYÊN VĂN cụm từ có trong câu hỏi. Không có thì ghi null. Không tự suy ra.
Các khóa:
- cay: cây trồng hoặc nông sản
- thuoc: tên thuốc hoặc hoạt chất, kèm số và dạng nếu có
- dich_hai: sâu, bệnh, cỏ cần trị
- thi_truong: nơi bán hàng
- ngay_phun: ngày phun thuốc
- ngay_eu: ngày hàng xuất đi hoặc tới nơi bán

Câu hỏi: Tháng 5/2026 tui xịt Ridomil 68WG trị sương mai cho nho, tháng 7/2026 giao sang Pháp ổn không?
{"cay": "nho", "thuoc": "Ridomil 68WG", "dich_hai": "sương mai", "thi_truong": "Pháp", "ngay_phun": "Tháng 5/2026", "ngay_eu": "tháng 7/2026"}
Câu hỏi: vuon xoai bi ray, xai thuoc gi duoc
{"cay": "xoai", "thuoc": null, "dich_hai": "ray", "thi_truong": null, "ngay_phun": null, "ngay_eu": null}
Câu hỏi: %s
"""

class LLM:
    """Tên bắt đầu bằng mlx-community: GPU của máy Mac (MLX), bản dùng để đo các số trong báo cáo. Tên khác, ví dụ Qwen/Qwen3-1.7B: transformers, trên card NVIDIA nếu có."""
    def __init__(self, name):
        self.mlx = name.startswith("mlx-community/")
        if self.mlx: import mlx_lm; self.L = mlx_lm; self.m, self.t = mlx_lm.load(name); return
        import torch, transformers
        self.d = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
        self.t = transformers.AutoTokenizer.from_pretrained(name)
        self.m = transformers.AutoModelForCausalLM.from_pretrained(name, dtype=torch.float32 if self.d == "cpu" else torch.float16).to(self.d).eval()
        print("LLM chạy trên", self.d, flush=True)
    def __call__(self, text, n=160):
        tin = [{"role": "user", "content": text}]
        if self.mlx: return self.L.generate(self.m, self.t, prompt=self.t.apply_chat_template(tin, add_generation_prompt=True, enable_thinking=False), max_tokens=n)
        x = self.t(self.t.apply_chat_template(tin, add_generation_prompt=True, enable_thinking=False, tokenize=False), return_tensors="pt", add_special_tokens=False).to(self.d)
        y = self.m.generate(**x, max_new_tokens=n, do_sample=False, temperature=None, top_p=None, top_k=None)      # luôn chọn từ có xác suất cao nhất, như bản MLX
        return self.t.decode(y[0, x["input_ids"].shape[1]:], skip_special_tokens=True)

def llm_extract(q, llm):
    raw = llm(PROMPT % q); f = dict.fromkeys(SLOTS); m = re.search(r"\{.*?\}", raw, re.S)
    try: j = json.loads(m[0])
    except Exception: return f, "json hỏng", 0
    drop = 0
    for k in SLOTS:
        v = j.get(k)
        if v is None or str(v).strip().lower() in ("", "null", "none"): continue
        if strip(str(v)) in strip(q): f[k] = str(v)
        else: drop += 1                                    # cụm LLM tự bịa
    return f, "ok", drop

def pest_link(kg, crop, text):
    """Tên bệnh trong câu hỏi -> dịch hại có trên đồ thị cho cây đó, hoặc None"""
    P = sorted(set(kg.e.dich_hai[kg.e.cay == crop])); s = re.sub(r"^(benh|bi|sau benh) ", "", strip(text)); S = {strip(p): p for p in P}
    hit = S.get(s) or (SYN.get(s) if SYN.get(s) in P else None) or next((S[p] for p in sorted(S, key=lambda p: (-len(p), p)) if len(p) > 3 and has(s, p)), None)
    if not hit and S:
        r = process.extractOne(s, list(S), scorer=fuzz.ratio); hit = S[r[0]] if r and r[1] >= 85 else None
    return hit

def merge(q, d, l, linker, kiem=True):
    """Từ điển trước; LLM chỉ bù ô thuốc và bệnh mà từ điển bỏ trống. Tên bệnh LLM nêu phải có trên đồ thị cho đúng cây đó (LLM hay chép triệu chứng thành tên bệnh). Tên thuốc LLM nêu phải có chữ lạ (không phải tiếng Việt thường) và đủ giống một tên trong danh mục."""
    o = {k: d.get(k) for k in SLOTS}
    if not o["dich_hai"] and l.get("dich_hai"):
        c = strip(o["cay"] or l.get("cay") or ""); crop = next((CROP_ALIAS[w] for w in sorted(CROP_ALIAS, key=len, reverse=True) if has(c, w)), None)
        if not kiem or crop and pest_link(linker.kg, crop, l["dich_hai"]): o["dich_hai"] = l["dich_hai"]
    t = l.get("thuoc")
    if not o["thuoc"] and t:
        w = [x for x in re.split(r"[\s\-.\d]+", strip(t)) if x]
        if w and any(not VIET.match(x) and x not in NOT_DRUG for x in w) and len(w) <= 4 and (linker(t)[1] >= 0.68 or key(t) in BANNED): o["thuoc"] = t
    return o

class Assistant:
    def __init__(self): self.kg = KG(); self.link = Linker(self.kg)

    def context(self, c, text, crop, dang, margin=0.06):
        """Tên viết sai: thêm ứng viên gần bằng điểm mà ĐỒ THỊ cho biết có đăng ký cho cây này. Chỉ thêm để hỏi, không tự thay kết luận."""
        t = base(text) or text.lower(); reg = set(self.kg.e.goc[self.kg.e.cay == crop]); S = self.link.score(t)[1]; sc = lambda n: float(S[self.link.idx[n]]) if n in self.link.idx else 0.0; top = max(sc(x) for x in c if x)
        c = c + sorted((n for n in reg if n not in c and sc(n) >= top - margin), key=sc, reverse=True)[:3]
        d = strip(dang or "").replace(" ", ""); form = lambda n: bool(d) and any(d in strip(x).replace(" ", "") for x in self.kg.names.get(n, ()))
        return sorted(c, key=lambda n: (-(form(n) + (n in reg)), -sc(n) if n else 0))[:4]

    @staticmethod
    def lech(text, name):
        """'copper zinc' và 'copper gold': giống ở chữ đầu nhưng 'zinc' không giống chữ nào của tên kia, nên không được tự nối."""
        w = [sound(x) for x in re.findall(r"[^\W\d_]{3,}", base(text) or text.lower())]; n = [sound(x) for x in re.findall(r"[^\W\d_]+", name)]
        return len(w) > 1 and any(max((fuzz.ratio(x, y) for y in n + ["".join(n)]), default=0) < 50 for x in w)

    def resolve(self, raw, conformal=True):
        """Khung chữ thô -> khung đã nối. Trả về (khung, câu hỏi lại hoặc None)"""
        f, ask = {}, None
        if raw["cay"]:
            s = strip(raw["cay"]); f["cay"] = next((CROP_ALIAS[w] for w in sorted(CROP_ALIAS, key=len, reverse=True) if has(s, w)), raw["cay"].lower())
        if raw["thi_truong"]:
            s = strip(raw["thi_truong"]); f["thi_truong"] = "EU" if any(has(s, w) for w in EU) else next((v for k, v in OTHER.items() if has(s, k)), "trong nước" if any(has(s, w) for w in HOME) else raw["thi_truong"])
        f["ngay_phun"], f["ngay_eu"] = parse_date(raw["ngay_phun"]), parse_date(raw["ngay_eu"])
        f["thang"] = {k: month_only(raw[k]) for k in ("ngay_phun", "ngay_eu") if month_only(raw[k])}
        if raw["thuoc"]:
            m = re.search(r"\d+(?:[.,]\d+)?\s?[A-Za-z]{2}\b", raw["thuoc"]); f["dang"] = m[0] if m else None
            c, top = self.link(raw["thuoc"], conformal); known = [x for x in c if x]
            if conformal and top < 1 and c and f.get("cay") in CROPS: c = self.context(c, raw["thuoc"], f["cay"], f["dang"]); known = [x for x in c if x]
            if top < 1:                                      # gõ gần đúng tên một hoạt chất đã bị loại: đưa vào lựa chọn để hỏi, không tự kết luận
                t = key(base(raw["thuoc"]) or raw["thuoc"]); them = [a for a in LOAI if a != "2,4-d" and fuzz.ratio(t, key(a)) >= 80]; c = [x for x in them + c if x][:4] if them else c; known = [x for x in c if x]
            t = base(raw["thuoc"]) or raw["thuoc"].lower()
            if conformal and top < 1 and t in self.link.goc_chat:      # "copper": đầu tên của nhiều hoạt chất, phải hỏi là chất nào
                e = self.kg.e; h = sorted(set(e.hoat_chat[(e.cay == f.get("cay")) & e.hoat_chat.str.lower().str.startswith(t + " ")].str.lower())); c = (h + [x for x in c if x and x not in h])[:4] + [""]; known = [x for x in c if x]
            elif conformal and top < 1 and len(c) == 1 and self.lech(raw["thuoc"], c[0]): c = c + [""]
            n = next((self.kg.ngoai[k] for k in (key(raw["thuoc"]), key(base(raw["thuoc"]))) if k in self.kg.ngoai), None)
            if key(raw["thuoc"]) in BANNED: f["hoat_chat"] = raw["thuoc"].lower()
            elif n and top < 1: f["hoat_chat"] = n; known = []
            elif len(c) == 1: f["hoat_chat" if c[0] in self.kg.actives and c[0] not in self.kg.names else "thuoc"] = c[0]
            elif not c: ask = f"Không thấy thuốc nào tên gần giống \"{raw['thuoc']}\" trong danh mục. Bạn đọc lại tên hoặc hoạt chất trên nhãn giúp."
            else: ask = f"Tên \"{raw['thuoc']}\" chưa rõ. Ý bạn là: " + ", ".join(x.capitalize() for x in known) + "?"
            f["ung_vien"] = known
        if raw["dich_hai"] and f.get("cay") in CROPS:
            hit = pest_link(self.kg, f["cay"], raw["dich_hai"])
            f["dich_hai"] = hit; f["dich_hai_la"] = None if hit else raw["dich_hai"]
        return f, ask

    def answer(self, raw, conformal=True):
        f, ask = self.resolve(raw, conformal)
        r = dict(nhan=THIEU, ly_do="Chưa chắc bạn hỏi thuốc nào.", hoi=ask, mrl=[], thay_the=[], can_cu=[]) if ask else self.kg.decide(f)
        if f.get("dich_hai_la") and not ask: r["ly_do"] += f" (Không nhận ra \"{f['dich_hai_la']}\" nên chưa xét đúng bệnh.)"
        return r | {"khung": f}

    def cascade(self, q, llm=None):
        """Từ điển trước; chỉ gọi LLM khi từ điển chưa đủ để kết luận. Trả về (kết quả, khung thô, có gọi LLM không)"""
        raw = rule_extract(q, self.link); r = self.answer(raw)
        if llm is None or r["nhan"] != THIEU or r.get("goi_y") or raw["thuoc"] and raw["dich_hai"]: return r, raw, False
        raw2 = merge(q, raw, llm_extract(q, llm)[0], self.link); return self.answer(raw2), raw2, True

    def moi_thuoc(self, q, raw):
        """Câu nêu nhiều thuốc: xét riêng từng thuốc. Trả về [(khung thô, kết quả)], chỉ một phần tử nếu câu chỉ có một thuốc."""
        ra, thay = [], set()
        for t in [raw["thuoc"]] + (other_drugs(q, raw["thuoc"], self.link) if raw["thuoc"] else []):
            x = raw | {"thuoc": t}; r = self.answer(x); f = r["khung"]
            if ra and r["nhan"] != THIEU and (c := self.link(t))[1] < 0.9:      # tên phụ dò được nhờ che tên chính: bằng chứng yếu hơn nên khác nhiều chữ là phải hỏi
                r = dict(nhan=THIEU, ly_do="Chưa chắc bạn hỏi thuốc nào.", hoi=f"Tên \"{t}\" chưa rõ. Ý bạn là: {c[0][0].capitalize()}?", mrl=[], thay_the=[], can_cu=[], khung=f | {"ung_vien": c[0][:1]})
            ten = f.get("thuoc") or f.get("hoat_chat") or strip(t or "")
            if ten in thay: continue                         # nhắc lại cùng một thuốc, hoặc hoạt chất ghi trong ngoặc của thuốc đã xét
            thay |= {ten} | ({h.lower() for h in self.kg.e.hoat_chat[self.kg.e.goc == f["thuoc"]]} if f.get("thuoc") else set()); ra.append((x, r))
        if len(ra) > 1 and raw["dich_hai"]:                  # "Amistar trị thán thư, Regent trị sâu": thuốc nào xét theo bệnh mà nó có đăng ký
            B = [p for p in sorted(set(self.kg.e.dich_hai)) if len(p) > 3 and find(q, p)]
            for i, (x, r) in enumerate(ra):
                if r.get("luat") == ["L4"]: ra[i] = next(((y, z) for p in B if (z := self.answer(y := x | {"dich_hai": p})).get("luat") != ["L4"]), (x, r))
        return ra
