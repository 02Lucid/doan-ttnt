"""Web demo: python src/server.py [tên model]. Không ghi tên model thì chỉ dùng từ điển; có model thì LLM chỉ chạy khi từ điển chưa đủ."""
import functools, json, re, sys, threading, unicodedata; from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from assistant import *; from engine import CAM, HOPLE, RUIRO, RULES, TT75_FROM, TT28_FROM
A = Assistant(); M = sys.argv[1] if len(sys.argv) > 1 else None; llm = LLM(M) if M else None; lock = threading.Lock()
E = A.kg.e; INFO = dict(eu_tai=(ROOT / "data/raw/eu/ngay_tai.txt").read_text().strip(), thuoc=int(E.thuoc.nunique()), hoat_chat=int(E.hoat_chat.nunique()), canh=len(E), luat=len(RULES), llm=M, dich_hai={c: E[E.cay == c].groupby("dich_hai").thuoc.nunique().sort_values(ascending=False, kind="stable").index.tolist() for c in CROPS}, ten={c: sorted(E.thuoc[E.cay == c].unique(), key=str.lower) for c in CROPS})

def timeline(f, r):
    """Hai mốc thời gian để vẽ: ngày phun xét luật Việt Nam, ngày hàng vào EU xét mức EU. Chỉ đọc lại đồ thị, không tự kết luận."""
    if not r["mrl"] and r.get("luat") != ["L9"] or f.get("cay") not in CROPS: return None
    dv, de, lan = f.get("ngay_phun") or today_(), f.get("ngay_eu"), []
    for x in A.kg.rows(f["cay"], dv, f.get("thuoc"), f.get("hoat_chat")).drop_duplicates("hoat_chat").itertuples():
        moc = sorted({h[0] for h in A.kg.h[f["cay"], int(x.eu_id)]}) if x.eu_id == x.eu_id and x.loai_mrl not in ("miễn", "mặc định") else []
        lan.append(dict(hoat_chat=x.hoat_chat, doan=[dict(tu=str(d) if d else None, gia_tri=(m := A.kg.mrl(f["cay"], x, d or dv))[0], loai=m[1]) for d in moc or [None]]))
    return dict(phun=str(dv), co_phun=bool(f.get("ngay_phun")), eu=str(de or max(dv, today_())) if de or r["mrl"] else None, co_eu=bool(de), tt75=str(TT75_FROM), tt28=str(TT28_FROM), lan=lan)

XEP = [CAM, RUIRO, THIEU, HOPLE]                          # câu có nhiều thuốc: thuốc đáng lo nhất đứng đầu
def nhac(q, raw, them):
    """Những phần của câu hỏi mà trang không trả lời: phải nói ra, không lặng lẽ bỏ qua."""
    ra, khac = [], [] if "cay" in them else sorted({c for w, c in CROP_VN.items() if find(q, w)} - {(A.resolve(raw | {"thuoc": None})[0].get("cay"))})
    if khac and raw.get("cay"): ra.append(f"Bạn có nhắc cả {' và '.join(khac)}. Kết quả này chỉ tính cho {raw['cay'].lower()}, bấm tên cây trong câu hỏi để đổi.")
    co = {strip(m) for m in find_markets(q)}; them_nuoc = {strip(k) for k in OTHER_VN if (z := find(q, k)) and re.search(r"(?:và|hoặc|hay|,)\s*$", unicodedata.normalize("NFC", q)[:z[0]].lower())}      # "sang EU và Nhật"
    if "thi_truong" not in them and co & set(EU) and (t := sorted({OTHER[m] for m in co | them_nuoc if m in OTHER})): ra.append(f"Trang này chưa có mức dư lượng của {', '.join(t)}. Kết quả chỉ tính cho EU.")
    if re.search(r"cach ly|lieu (luong|dung)|may ngay (thi|moi|sau)|pha (bao nhieu|may)|bao nhieu (ngay|ml|gam|lit|gr)", strip(q)): ra.append("Trang này không có liều pha và ngày cách ly. Hai mục đó ghi trên nhãn thuốc.")
    return ra

@functools.lru_cache(200)
def hieu(q): return A.cascade(q, llm)[1]                 # bấm chọn tiếp trên cùng một câu thì không gọi lại LLM

def reply(q, them, eu=False):
    """them: các ô người dùng bấm chọn khi được hỏi lại, ghi đè lên khung. eu: trang người dùng chỉ nói về EU nên câu không nêu nơi bán thì tính cho EU, và ghi rõ điều đó để người dùng đổi"""
    with lock: raw = dict(hieu(q))
    if any(strip(m) in EU for m in find_markets(q)): raw["thi_truong"] = "EU"      # nêu cả EU và nước khác: xét EU, phần còn lại nhắc riêng
    if eu and not raw.get("thi_truong"): raw["thi_truong"] = "EU"
    raw |= {k: str(v or "")[:80].strip() or None for k, v in them.items() if k in SLOTS}
    L = A.moi_thuoc(q, raw) if "thuoc" not in them else [(raw, A.answer(raw))]; ds = [mot(x, r) for x, r in L]; o = ds[0]
    if len(ds) > 1:
        o = o | {"ten_cac": [d["ten"] for d in ds]}
        if len({d["hoi"] for d in ds}) > 1 or not ds[0]["hoi"]: o["nhieu"] = sorted(ds, key=lambda d: XEP.index(d["nhan"]))      # mọi thuốc cùng thiếu một điều (cây, nơi bán) thì hỏi điều đó trước
    return o | {"nhac": nhac(q, raw, them)}

viet = lambda n: " ".join(w.upper() if w[:1].isdigit() else w[:1].upper() + w[1:] for w in n.split())      # "amistar top" thành "Amistar Top"

def mot(raw, r):
    """Kết quả cho một thuốc, dạng trang web cần"""
    f = r.pop("khung"); chon = []; r["moc"] = timeline(f, r); N = A.kg.names.get(f.get("thuoc")) or ({"2,4-D"} if f.get("hoat_chat") == "2,4-d" else ())
    r["ten"] = next(iter(N)) if len(N) == 1 else raw.get("thuoc") and raw["thuoc"][:1].upper() + raw["thuoc"][1:]     # nhiều dạng cùng tên thì giữ chữ người dùng ghi
    if m := re.search(r"EU: (\d+) thuốc .*?, (\d+) thuốc rủi ro .*?, (\d+) thuốc chưa rõ", r["ly_do"]): r["dem"] = [int(x) for x in m.groups()]
    if r["hoi"] and f.get("ung_vien") and "chưa rõ" in r["hoi"]: chon = [["thuoc", n, viet(n)] for n in f["ung_vien"]]
    elif r["hoi"] and "cây gì" in r["hoi"]: chon = [["cay", c, c.capitalize()] for c in CROPS]
    elif r["hoi"] and "xuất đi EU" in r["hoi"]: chon = [["thi_truong", "EU", "Xuất đi EU"], ["thi_truong", "trong nước", "Bán trong nước"]]
    elif r["hoi"] and (m := re.search(r"trước hay từ ngày (\d\d/\d\d/\d{4})", r["hoi"])):
        d = parse_date(m[1]); chon = [["ngay_eu", f"{d - timedelta(days=1):%d/%m/%Y}", f"Trước {m[1]}"], ["ngay_eu", m[1], f"Từ {m[1]}"]]
    elif r["hoi"] and "50WP" in r["hoi"]: chon = [["thuoc", "Folpan 50WP", "50WP"], ["thuoc", "Folpan 50SC", "50SC"]]
    r["luat"] = [f"{x}. {RULES[x]['Name']}: nếu {RULES[x]['Neu']} thì {re.sub(chr(92) + 'b(eu|mrl)' + chr(92) + 'b', lambda m: m[0].upper(), RULES[x]['Thi'].lower())}" for x in r.get("luat", [])]
    r["mrl"] = [dict(hoat_chat=m[0], gia_tri=m[1], loai=m[2], quy_dinh=m[3], tu=f"{m[4]:%d/%m/%Y}" if m[4] else None) for m in r["mrl"]]
    return r | {"khung": {k: (f"{v:%d/%m/%Y}" if hasattr(v, "year") else v) for k, v in f.items() if v and k in ("cay", "thuoc", "hoat_chat", "dich_hai", "thi_truong", "ngay_phun", "ngay_eu")}, "raw_thuoc": raw.get("thuoc"), "chon": chon}

TRANG = {"/": "index.html", "/ky-thuat": "ky_thuat.html"}     # trang cho người dùng; trang giải thích cách hệ thống kết luận, để thuyết trình
class H(BaseHTTPRequestHandler):
    def _s(self, b, t, c=200): self.send_response(c); self.send_header("Content-Type", t + "; charset=utf-8"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self): self._s((ROOT / "web" / TRANG[p]).read_bytes(), "text/html") if (p := self.path.split("?")[0]) in TRANG else self._s(json.dumps(INFO, ensure_ascii=False).encode(), "application/json") if self.path == "/thong_tin" else self._s(b"", "text/plain", 404)
    def do_POST(self):
        try:
            j = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 20000))); q = str(j.get("q", "")).strip()[:500]
            self._s(json.dumps(reply(q, j.get("them") or {}, bool(j.get("eu"))) if q else {"loi": "Bạn chưa gõ gì cả."}, ensure_ascii=False).encode(), "application/json")
        except Exception as e: print("LỖI", repr(e), flush=True); self._s(json.dumps({"loi": "Câu này làm trang bị lỗi. Hãy thử viết ngắn hơn."}, ensure_ascii=False).encode(), "application/json", 500)
    def log_message(self, *a): pass

if __name__ == "__main__": print("http://127.0.0.1:8765", "| tách câu hỏi:", M or "từ điển", flush=True); ThreadingHTTPServer(("127.0.0.1", 8765), H).serve_forever()
