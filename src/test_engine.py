"""Test bộ luật. Đáp án mong đợi đọc từ văn bản gốc, không lấy từ chương trình."""
import sys; from datetime import date; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from engine import *
import engine; engine.TODAY = date(2026, 12, 22)          # cố định để chấm lại ra cùng kết quả
G = KG(); d = date; n = 0
def t(ten, f, nhan, has=None):
    global n; r = G.decide(f); ok = r["nhan"] == nhan and (has is None or has in str(r)); n += not ok
    print("ĐẠT " if ok else "HỎNG", ten, "" if ok else f"\n      ra: {r}")
E = dict(thi_truong="EU")
t("clothianidin/lúa, vào EU trước 7/3/2026", E | dict(cay="lúa", hoat_chat="clothianidin", ngay_phun=d(2026,2,15), ngay_eu=d(2026,3,1)), HOPLE, "0.5")
t("clothianidin/lúa, vào EU sau 7/3/2026", E | dict(cay="lúa", hoat_chat="clothianidin", ngay_phun=d(2026,2,15), ngay_eu=d(2026,4,1)), RUIRO, "0.01")
t("clothianidin/lúa, thiếu ngày thì phải hỏi", E | dict(cay="lúa", hoat_chat="clothianidin", ngay_phun=d(2026,2,15)), THIEU, "07/03/2026")
t("Anvil/thanh long/đốm nâu", E | dict(cay="thanh long", thuoc="anvil", dich_hai="đốm nâu"), RUIRO, "Hexaconazole")
t("Amistar/thanh long/đốm nâu", E | dict(cay="thanh long", thuoc="amistar", dich_hai="đốm nâu"), HOPLE, "0.3")
t("Saipora super (iprodione)/thanh long", E | dict(cay="thanh long", thuoc="saipora super", dich_hai="đốm nâu"), RUIRO, "Iprodione")
t("Mibelya/ớt/thán thư: 0,6 và 1,5", E | dict(cay="ớt", thuoc="mibelya", dich_hai="thán thư"), HOPLE, "1.5")
t("Apropo/lúa trước khi bị rút", E | dict(cay="lúa", thuoc="apropo", ngay_phun=d(2026,7,1)), RUIRO)
t("Apropo/lúa sau khi bị rút", E | dict(cay="lúa", thuoc="apropo", ngay_phun=d(2026,9,1)), CAM, "rút")
t("Pyramix (TT28)/sầu riêng trước hiệu lực", E | dict(cay="sầu riêng", thuoc="pyramix", ngay_phun=d(2026,7,1)), CAM)
t("Pyramix (TT28)/sầu riêng sau hiệu lực", E | dict(cay="sầu riêng", thuoc="pyramix", ngay_phun=d(2026,9,1)), RUIRO)
t("carbofuran bị cấm", E | dict(cay="lúa", hoat_chat="carbofuran"), CAM, "cấm")
t("Marshal (carbosulfan)/lúa còn hạn, có lưu ý", E | dict(cay="lúa", thuoc="marshal"), RUIRO, "10/02/2028")
t("Marshal hết hạn", E | dict(cay="lúa", thuoc="marshal", ngay_phun=d(2028,3,1)), CAM, "Điều 2")
t("Oncol (benfuracarb) còn hạn", E | dict(cay="lúa", thuoc="oncol", ngay_phun=d(2027,2,10)), RUIRO, "10/02/2027")
t("Oncol hết hạn", E | dict(cay="lúa", thuoc="oncol", ngay_phun=d(2027,2,11)), CAM)
t("Folpan không ghi dạng thì hỏi", E | dict(cay="lúa", thuoc="folpan"), THIEU, "50WP")
t("Folpan 50WP bị rút", E | dict(cay="lúa", thuoc="folpan", dang="50 WP"), CAM, "rút")
t("Folpan 50SC vẫn còn", E | dict(cay="lúa", thuoc="folpan", dang="50SC"), RUIRO)
t("Folpan 50WP trước khi rút", E | dict(cay="lúa", thuoc="folpan", dang="50WP", ngay_phun=d(2026,7,1)), RUIRO)
t("chlorfenapyr không đăng ký cho ớt", E | dict(cay="ớt", hoat_chat="chlorfenapyr"), CAM)
t("đúng cây sai bệnh", E | dict(cay="thanh long", thuoc="anvil", dich_hai="tuyến trùng"), CAM, "không phải để trị")
t("thiếu cây", E | dict(thuoc="anvil"), THIEU, "cây gì"); t("thiếu thị trường", dict(cay="lúa", thuoc="anvil"), THIEU, "bán")
t("thị trường ngoài phạm vi", dict(cay="lúa", thuoc="anvil", thi_truong="Trung Quốc"), THIEU, "Trung Quốc")
t("gợi ý thay thế cho thanh long/đốm nâu", E | dict(cay="thanh long", thuoc="anvil", dich_hai="đốm nâu"), RUIRO, "Amistar")
t("Hỏi bệnh, chưa có thuốc: ớt/thán thư phải liệt kê", dict(cay="ớt", dich_hai="thán thư"), THIEU, "mức EU thấp nhất")
t("Hỏi bệnh, mọi thuốc đều rủi ro: vẫn phải liệt kê", dict(cay="thanh long", dich_hai="ruồi đục quả"), THIEU, "rủi ro nếu bán sang EU")
t("Emamectin/ớt có MRL riêng 0,02", E | dict(cay="ớt", hoat_chat="emamectin benzoate"), HOPLE, "0.02")
t("Emamectin/lúa ở ngưỡng 0,005", E | dict(cay="lúa", hoat_chat="emamectin benzoate"), RUIRO, "0.005")
t("Chitosan được EU miễn MRL", E | dict(cay="ớt", thuoc="thumb", dich_hai="thán thư"), HOPLE, "miễn")
t("Chỉ biết tháng 3/2026, luật đổi 7/3: phải hỏi ngày", E | dict(cay="lúa", hoat_chat="clothianidin", ngay_phun=d(2026,2,15), ngay_eu=d(2026,3,15), thang={"ngay_eu": (d(2026,3,1), d(2026,3,31))}), THIEU, "ngày nào trong tháng 03/2026")
t("Chỉ biết tháng 5/2026, luật không đổi: trả lời luôn", E | dict(cay="lúa", hoat_chat="clothianidin", ngay_phun=d(2026,2,15), ngay_eu=d(2026,5,15), thang={"ngay_eu": (d(2026,5,1), d(2026,5,31))}), RUIRO)
t("Có đường đi trên đồ thị", E | dict(cay="thanh long", thuoc="anvil", dich_hai="đốm nâu"), RUIRO, "'đăng ký trị', 'đốm nâu / thanh long'")
# mọi luật khai trong data/ontology/rela_model.json phải thật sự chạy, và ngược lại
from pathlib import Path as _P; import csv as _c
from assistant import Assistant, rule_extract
_A = Assistant(); dung = set()
for q in _c.DictReader(open(_P(__file__).parents[1] / "data/eval/questions.csv"), delimiter="|"): dung |= set(_A.answer(rule_extract(q["cau_hoi"], _A.link)).get("luat", []))
thieu = set(engine.RULES) - dung; la = dung - set(engine.RULES); n += bool(la) + bool(thieu)
print("ĐẠT " if not thieu | la else "HỎNG", f"luật khai trong ontology đều được dùng ({len(dung)}/{len(engine.RULES)})", thieu or "", la or "")
# nhận tên: hoạt chất đã bị loại phải báo thẳng, không gợi ý tên gần giống; tên thuốc quá ngắn phải nhận được khi ghi đủ số
for q, nhan, co in (("Thanh long phun Paraquat xuất EU", CAM, "Paraquat đã bị loại khỏi"), ("lúa xịt 2,4D", CAM, "2,4-D đã bị loại khỏi"), ("ớt phun glyphosate", CAM, "bị loại khỏi"), ("thanh long phun paraquate", THIEU, "Ý bạn là: Paraquat"),
                    ("lúa phun chlorpyrifos", THIEU, "Chlorpyrifos ethyl"), ("lúa phun Fosetyl xuất EU", THIEU, "chưa rõ"), ("lúa phun By 90 40EC xuất EU", RUIRO, "By 90 40EC"), ("lúa phun CO- 2X 650WP xuất EU", RUIRO, "CO- 2X"), ("lúa phun HD 207 xuất EU", RUIRO, "HD 207")):
    r = _A.answer(rule_extract(q, _A.link)); ok = r["nhan"] == nhan and co in f"{r['ly_do']} {r['hoi']}"; n += not ok; print("ĐẠT " if ok else "HỎNG", q, "" if ok else r)
# câu nêu nhiều thuốc phải trả lời đủ từng thuốc; tên lạ phải được nhắc tới, không lặng lẽ bỏ qua
for q, mong in (("ớt phun chung Amistar và Anvil bán sang EU", [HOPLE, CAM]), ("thanh long đốm nâu Anvil 5SC, Amistar 250SC, Saipora super xuất EU", [RUIRO, HOPLE, RUIRO]), ("Thanh long phun Anvil (hexaconazole) xuất EU", [RUIRO]), ("ớt phun Paraquat và Amistar xuất EU", [CAM, HOPLE]),
                ("lúa phun Amistar và Regent xuất EU", [CAM, THIEU]), ("ớt phun copper zinc xuất EU", [THIEU, THIEU]), ("xem trên google thấy ớt bị thán thư nên phun gì", [THIEU]), ("lúa phun thuốc Google 30WP xuất EU", [RUIRO])):
    r = [x["nhan"] for _, x in _A.moi_thuoc(q, rule_extract(q, _A.link))]; ok = r == mong; n += not ok; print("ĐẠT " if ok else "HỎNG", q, "" if ok else r)
print("hỏng:", n); sys.exit(n > 0)
