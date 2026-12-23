"""Bỏ từng phần rồi chấm lại, dùng khung mà LLM đã tách sẵn (không chạy lại LLM)."""
import json, sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from assistant import *; from engine import *
import engine; engine.TODAY = date(2026, 12, 22)          # cố định để chấm lại ra cùng kết quả
A = Assistant(); LAB = {CAM: "C", RUIRO: "R", HOPLE: "H", THIEU: "T"}; R = json.loads((ROOT / f"data/eval/ket_qua_{sys.argv[1]}.json").read_text()); K = sys.argv[2]; today = date(2026, 12, 22)
def full(r): return LAB[A.answer(r)["nhan"]]
def one_clock(r): f, a = A.resolve(r); f["ngay_phun"] = f["ngay_eu"] = today; return "T" if a else LAB[A.kg.decide(f)["nhan"]]
def spray_only(r): f, a = A.resolve(r); f["ngay_eu"] = f["ngay_phun"] or today; return "T" if a else LAB[A.kg.decide(f)["nhan"]]
def no_ask(r): return LAB[A.answer(r, conformal=False)["nhan"]]
def no_ctx(r): o = A.context; A.context = lambda c, *a: c; x = full(r); A.context = o; return x
for n, fn in (("đầy đủ", full), ("chỉ xét hôm nay", one_clock), ("chỉ xét ngày phun", spray_only), ("không bao giờ hỏi lại tên", no_ask), ("hỏi lại nhưng không dùng đồ thị", no_ctx)):
    p = [(r["id"], r["vang"], fn(r[K + "_khung"])) for r in R]; wrong = [x for x in p if x[1] != x[2]]
    print(f"{n:34} đúng {60 - len(wrong)}/60 | sai mà không hỏi {sum(x[2] != 'T' for x in wrong)} | cho qua nhầm {sum(x[2] == 'H' and x[1] in 'CR' for x in wrong)} | {[(i, v + '→' + o) for i, v, o in wrong]}")
