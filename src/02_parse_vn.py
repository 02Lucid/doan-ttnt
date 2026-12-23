"""Tách danh mục thuốc BVTV (PDF có lớp chữ) thành bảng: mục hoạt chất -> thuốc -> dịch hại/cây.

Ý tưởng: cột được nhận bằng tọa độ x, dòng được nhận bằng đường kẻ ngang.
Kiểm lỗi: so số mục và số tên thương phẩm mỗi nhóm với con số Thông tư tự công bố.
"""
import json, re, sys
from collections import Counter, OrderedDict
from multiprocessing import Pool
from pathlib import Path
import pdfplumber
ROOT = Path(__file__).resolve().parents[1]
DOCS = {"TT75": (ROOT / "data/raw/vn/tt75_2025_pl1.pdf", 0), "TT28": (ROOT / "data/raw/vn/congbao_400_2026.pdf", 2)}
SEC = re.compile(r"^(?:[IVX]+|\d{1,2}|[a-zđ])[.)]\s*((?:Thuốc|Chất|THUỐC|CHẤT).{3,70})$")

def near(edges, lo, hi, default):
    c = Counter(round(x) for x in edges if lo <= x <= hi)
    return c.most_common(1)[0][0] if c else default

def text(ws):
    """Ghép chữ thành dòng theo tâm chữ, không làm tròn tọa độ: ký hiệu ® hay chữ đậm lệch vài điểm vẫn nằm đúng dòng."""
    lines = []
    for w in sorted(ws, key=lambda w: w["top"] + w["bottom"]):
        c = (w["top"] + w["bottom"]) / 2
        if lines and c - lines[-1][0] < 5: lines[-1][1].append(w)
        else: lines.append((c, [w]))
    return " ".join(w["text"] for _, l in lines for w in sorted(l, key=lambda w: w["x0"]))

def page_items(args):
    doc, path, lo, hi = args
    out = []
    with pdfplumber.open(path) as pdf:
        for n in range(lo, hi):
            P = pdf.pages[n]
            V = [e["x0"] for e in P.edges if e["orientation"] == "v"]
            if doc == "TT75":
                b = [near(V, 98, 110, 103), near(V, 248, 262, 252), near(V, 380, 394, 387), near(V, 636, 654, 646)]
            else:
                b = [near(V, 60, 70, 64), near(V, 236, 282, 241), near(V, 392, 444, 397), near(V, 608, 630, 614)]
            mid = (b[2] + b[3]) / 2
            ys = sorted(e["top"] for e in P.edges if e["orientation"] == "h" and e["x0"] <= mid <= e["x1"])
            cuts = []
            for y in ys:
                if not cuts or y - cuts[-1] > 7:
                    cuts.append(y)
            words = [w for w in P.extract_words(use_text_flow=False) if w["top"] > (52 if doc == "TT75" else 60)]
            if not cuts:
                continue
            words = [w for w in words if w["top"] >= cuts[0] - 40]
            col = lambda w: sum((w["x0"] + 1) >= x - 2 for x in b)
            # tiêu đề nhóm: dòng chạy ngang, bắt đầu ở mép trái
            byline = {}
            for w in words:
                byline.setdefault(round(w["top"] / 4), []).append(w)
            heads = []
            for ws in byline.values():
                ws.sort(key=lambda w: w["x0"])
                m = SEC.match(" ".join(w["text"] for w in ws))
                if m:
                    heads.append((ws[0]["top"], m[1].strip(" :.")))
                    for w in ws: w["skip"] = True
            words = [w for w in words if not w.get("skip")]
            for y, h in heads:
                out.append(dict(page=n + 1, y=y, kind="head", text=h))
            for w in words:
                if col(w) == 0 and re.fullmatch(r"\d{1,4}\.?", w["text"]):
                    out.append(dict(page=n + 1, y=w["top"], kind="num", num=int(w["text"].strip("."))))
            amid = (b[0] + b[1]) / 2          # đường kẻ ngang trong cột hoạt chất = ranh giới mục không đánh số
            ay = sorted(e["top"] for e in P.edges if e["orientation"] == "h" and e["x0"] <= amid <= e["x1"])
            for y in ay:
                if y - cuts[0] > 7:
                    out.append(dict(page=n + 1, y=y - 1, kind="acut"))
            for w in words:
                if col(w) == 1:
                    out.append(dict(page=n + 1, y=w["top"], x=w["x0"], kind="act", text=w["text"]))
            for y0, y1 in zip(cuts, cuts[1:] + [P.height]):
                inside = [w for w in words if y0 - 2 <= (w["top"] + w["bottom"]) / 2 < y1 - 1]
                c = {k: text([w for w in inside if col(w) == k]) for k in (2, 3, 4)}
                if c[2] or c[3]:
                    out.append(dict(page=n + 1, y=y0, kind="row", trade=c[2], use=c[3], org=c[4]))
    return doc, lo, out

def assemble(items):
    order = {"acut": -1, "head": 0, "num": 1, "act": 2, "row": 3}
    items.sort(key=lambda i: (i["page"], i["y"] + (6 if i["kind"] == "row" else 0), order[i["kind"]], i.get("x", 0)))
    sec, ent, entries, prods = "", None, [], []
    cut = False
    for i in items:
        if i["kind"] == "acut":
            cut = True
        elif i["kind"] == "head":
            sec = i["text"]
        elif i["kind"] == "num":
            ent = dict(id=len(entries), section=sec, num=i["num"], active="", page=i["page"]); entries.append(ent); cut = False
        elif i["kind"] == "act" and ent:
            if cut and ent["active"] and not re.search(r"[+,]$", ent["active"]) and re.match(r"[A-Z][a-z]{3}", i["text"]):
                ent = dict(id=len(entries), section=sec, num=None, active="", page=i["page"]); entries.append(ent)
            cut = False
            ent["active"] = (ent["active"] + " " + i["text"]).strip()
        elif i["kind"] == "row" and ent:
            if re.search(r"TRADE NAME|TÊN THƯƠNG|PEST", i["trade"] + i["use"]):
                continue
            if not i["trade"] or (prods and not re.search(r"[A-ZĐ]", i["trade"][:3]) and not i["org"]):
                if prods:
                    prods[-1]["use"] += " " + i["use"]; prods[-1]["trade"] += (" " + i["trade"] if i["trade"] else "")
                continue
            if prods and prods[-1]["entry"] == ent["id"] and re.fullmatch(r"(?:\d+(?:[.,]\d+)?\s?[A-Z]{2,3}[,\s]*)+", i["trade"]):   # chỉ có dạng thuốc: phần tràn của ô trước
                prods[-1]["trade"] += " " + i["trade"]; prods[-1]["use"] += " " + i["use"]; continue
            prods.append(dict(entry=ent["id"], section=sec, trade=i["trade"], use=i["use"], org=i["org"], page=i["page"]))
    return entries, prods

if __name__ == "__main__":
    jobs = []
    for d, (p, start) in DOCS.items():
        with pdfplumber.open(p) as pdf: n = len(pdf.pages)
        jobs += [(d, str(p), a, min(a + 30, n)) for a in range(start, n, 30)]
    with Pool(3) as pool:
        res = pool.map(page_items, jobs, chunksize=1)
    for d in DOCS:
        items = [i for dd, _, o in res if dd == d for i in o]
        e, p = assemble(items)
        (ROOT / f"data/processed/{d}.json").write_text(json.dumps(dict(entries=e, products=p), ensure_ascii=False, indent=0))
        print("\n==", d, sum(x["num"] is not None for x in e), "mục đánh số,", sum(x["num"] is None for x in e), "mục phụ,", len(p), "thuốc")
        ce, cp = Counter(x["section"] for x in e if x["num"] is not None), Counter(x["section"] for x in p)
        for s in ce: print(f"  {s[:45]:45} mục {ce[s]:4}  thuốc {cp[s]:5}")
