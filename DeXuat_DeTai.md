# Đề tài cuối kỳ, nhóm 9 (bản 5, 23/12/2026)

Tài liệu đi kèm: [HieuVaThuyetTrinh.md](HieuVaThuyetTrinh.md) giải thích từng phần bằng lời thường và câu hỏi phản biện.

## 1. Tên đề tài

**Trợ lý neuro-symbolic kiểm tra thuốc bảo vệ thực vật cho nông sản xuất khẩu sang EU dựa trên đồ thị tri thức theo thời gian**

*Neuro-symbolic*: mạng nơ-ron (LLM) đọc câu hỏi, còn đồ thị và luật đưa ra kết luận. *Đồ thị tri thức theo thời gian* (temporal knowledge graph): mỗi sự kiện có ngày hiệu lực, nhờ vậy xét được luật Việt Nam tại ngày phun và mức EU tại ngày hàng vào EU.

Câu hỏi hệ thống phải trả lời, ví dụ: *"Thanh long bị đốm nâu, phun thuốc X được không? Vườn này bán đi Hà Lan."*

Bốn nhãn kết luận, kèm căn cứ:

| Nhãn | Ý nghĩa |
|---|---|
| CẤM / KHÔNG ĐĂNG KÝ | Hoạt chất bị cấm, hoặc thuốc không đăng ký cho cây đó tại Việt Nam |
| HỢP LỆ TRONG NƯỚC, RỦI RO XUẤT KHẨU | Được đăng ký, nhưng MRL của EU nằm ở ngưỡng định lượng |
| HỢP LỆ, MRL CAO HƠN NGƯỠNG | Được đăng ký và EU có MRL cao hơn ngưỡng định lượng, hoặc EU miễn MRL (Phụ lục IV) |
| KHÔNG ĐỦ THÔNG TIN | Hệ thống phải hỏi lại hoặc từ chối |

MRL là mức dư lượng tối đa cho phép (mg/kg). Hệ thống không bao giờ kết luận "an toàn".

## 2. Bằng chứng bài toán có thật

Năm 2026 EU và Thụy Sĩ đã chặn các lô hàng Việt Nam sau (danh sách RASFF qua trang trung gian fruit-risk.com). Ngày 23/12/2026 đã đối chiếu hai ca đầu trên [RASFF Window](https://webgate.ec.europa.eu/rasff-window/screen/search): khớp mã, ngày, nước báo, mặt hàng, số đo và ngưỡng; chưa thấy ghi tên hoạt chất trong phần đọc được. Hai ca sau chưa đối chiếu:

| Mã | Ngày | Nước báo | Hàng | Hoạt chất | Đo được / ngưỡng (mg/kg) |
|---|---|---|---|---|---|
| 2026.4044 | 08/05/2026 | Hà Lan | Thanh long | iprodione | 0,024 / 0,01 |
| 2026.5882 | 02/07/2026 | Síp | Gạo sushi | tricyclazole | 0,11 / 0,01 |
| 2026.2938 | 07/04/2026 | Pháp | Đậu bắp đông lạnh | flonicamid | 0,21 / 0,03 |
| 2026.2534 | 24/03/2026 | Thụy Sĩ | Ớt | chlorfenapyr | 0,045 / 0,01 |

Đối chiếu với Phụ lục I Thông tư 75/2025/TT-BNNMT:

- Iprodione (dạng phối hợp với hexaconazole) **đang được đăng ký** trị đốm nâu trên thanh long.
- Tricyclazole nằm trong 137 mục hoạt chất có đăng ký trên lúa.
- Flonicamid không thấy đăng ký cho đậu bắp, chlorfenapyr không thấy đăng ký cho ớt.

Vậy có hai kiểu lỗi khác nhau: **đúng luật Việt Nam vẫn bị trả hàng**, và **dùng ngoài danh mục đăng ký**. Không suy ra được lô hàng bị chặn đã dùng sản phẩm cụ thể nào.

### Khảo sát trên dữ liệu thật (đã chạy, tái lập được bằng `src/01` đến `src/08`)

Mỗi cặp cây và hoạt chất đang đăng ký ở Việt Nam, xét MRL hiện hành của EU:

| Cây | Hoạt chất | MRL riêng, cao hơn ngưỡng | Được EU miễn | Ở ngưỡng hoặc mặc định 0,01 | Chưa rõ |
|---|---|---|---|---|---|
| Thanh long | 76 | 1 | 7 | 42 | 26 |
| Sầu riêng | 55 | 0 | 3 | 39 | 13 |
| Ớt | 86 | 22 | 5 | 25 | 34 |
| Lúa | 383 | 45 | 11 | 222 | 105 |

**Đính chính ở bản 4:** nhóm "chưa rõ" giảm từ 283 xuống 178 cặp. Lỗi nặng nhất: emamectin benzoate, có trong 168 thuốc, trước đây không nối được mức EU vì phía EU đã đổi tên định nghĩa dư lượng. Đã thêm bảng tên lập tay (mỗi dòng có lý do trong `src/03_build_kg.py`) và nhóm được miễn MRL. Phần "chưa rõ" còn lại chủ yếu là vi sinh, dịch chiết thực vật, kháng sinh và chất dinh dưỡng.

**Đối chiếu 61 ca RASFF 2021–2026 của 4 cây (139 cặp ca và hoạt chất):**

- 139/139 hoạt chất bị báo hiện có MRL ở ngưỡng hoặc mặc định. Với ớt con số này có ý nghĩa, vì 25/47 hoạt chất đăng ký có số MRL nằm ở mức đó. Với thanh long và sầu riêng thì không, vì gần như hoạt chất nào cũng ở ngưỡng.
- 102/139 cặp (73%) là hoạt chất không thấy đăng ký cho cây đó trong danh mục hiện hành; 45/61 ca có ít nhất một chất như vậy.
- Giới hạn: dùng danh mục và MRL hiện hành cho cả ca cũ; nguồn RASFF là trang trung gian; dư lượng cũng có thể bay sang từ ruộng bên. Toàn ca xấu nên **không đo được báo động nhầm**.

## 3. Vì sao hợp với môn học

| Slide của giảng viên nêu | Đề tài đáp ứng | Có trong mã chưa |
|---|---|---|
| RAG sai phiên bản văn bản | Mỗi cạnh có ngày hiệu lực; MRL có lịch sử, 168 lần đổi | Có, `engine.py` |
| RAG không hiểu quan hệ (bia → cồn) | Tên thương phẩm → hoạt chất → nhóm dư lượng EU | Có, đồ thị 7.043 cạnh |
| RAG không giải thích được căn cứ | Web hiện đường đi trên đồ thị, mã luật và trang văn bản | Có (thêm ở bản 4) |
| K = (C, R, Rules) + (Keyphrases, Rela) | 6 khái niệm, 5 quan hệ, 10 luật, ghi đúng khuôn Name, Meaning, Attrs, Keyphrases, Similar | Có, `data/ontology/rela_model.json`; test kiểm cả 10 luật đều chạy |
| "Đo trên dữ liệu nào, độ đo gì, so với baseline nào?" | 174 câu thật, 7 cách trả lời, khoảng tin cậy và kiểm định | Có, `src/18_stats.py` |
| So với RAG có suy luận, không chỉ RAG một chữ cái | RAG 33/60, hệ thống 57/60 | Có, `src/17_agents.py` |
| MAS: thử cách đơn giản trước, có ablation, có điều kiện dừng | So từ điển, một LLM, và hai tác tử nối tiếp dừng sau một vòng | Có, `src/17_agents.py` |
| Neural network | Transformer: Qwen3 tách câu hỏi; đã đo e5, SapBERT, PhoBERT cho việc nối tên | Có đo. **e5 không được dùng trong hệ thống chạy thật** |

**Định hướng: đúng môn học.** Tên đề tài khớp hướng "Knowledge Graph + Ontology (neuro-symbolic)" mà slide kết luận. Tài liệu môn học không ghi thang điểm, nên phần này dựa trên nội dung slide.

## 4. Paper nền và khoảng trống

| Paper | Nơi công bố | Kết quả chính | Yếu điểm mình khai thác |
|---|---|---|---|
| [OG-RAG](https://aclanthology.org/2025.emnlp-main.1674/) | EMNLP 2025 | Ontology giúp tăng 55% độ bao phủ sự kiện, 40% độ đúng câu trả lời | Dữ liệu nông nghiệp không công khai; cần ontology có sẵn |
| [When to use Graphs in RAG](https://arxiv.org/abs/2506.05690) | ICLR 2026 | Tra sự kiện đơn: RAG thường 60,92 so với 60,14. Suy luận phức tạp: đồ thị thắng 53,38 so với 42,93 | Buộc mình chứng minh đồ thị thật sự cần |
| [Crop GraphRAG](https://www.frontiersin.org/journals/plant-science/articles/10.3389/fpls.2025.1696872/full) | Frontiers in Plant Science, 2026 | Accuracy 89,4 so với RAG 72,6 | Không thấy xử lý phiên bản quy định, MRL; dùng tiếng Trung |
| [KG dư lượng thuốc trên chè](https://www.frontiersin.org/journals/sustainable-food-systems/articles/10.3389/fsufs.2026.1865601/full) | Frontiers in Sustainable Food Systems, 2026 | 110 hoạt chất, 847 thực thể, 2.156 quan hệ; khớp 500/500 với kết quả phòng lab | **Gần đề tài nhất.** Chỉ cây chè, chuẩn GB 2763. Nối với EU/Codex được ghi là việc tương lai. Không thấy hỏi đáp bằng LLM, hỏi lại, hay gợi ý thay thế |
| [SAT-Graph RAG](https://arxiv.org/abs/2505.00039) | JURIX 2025 | Mô hình phiên bản văn bản luật theo thời gian | Tác giả thừa nhận chưa có đánh giá định lượng |
| [Chatbot bảo vệ thực vật tiếng Việt](https://journal.vnuf.edu.vn/en/article/view/2057) | Tạp chí Khoa học và Công nghệ Lâm nghiệp, 5/2026 | 30 nông dân dùng thử, 431 câu hỏi; nhận đúng ý định 85% | **Công trình trong nước gần nhất, bản trước đã bỏ sót.** Yếu nhất ở câu thiếu dấu và từ địa phương. Không thấy xét MRL EU, ngày hiệu lực hay hỏi lại tên thuốc |
| [KG quy định thiết bị y tế](https://arxiv.org/abs/2606.28364) | Preprint 6/2026 | 120 ca: đồ thị + LLM 89,1%, chỉ LLM 79,5% | Không xét ngày hiệu lực, không khoảng tin cậy |
| [CICC](https://arxiv.org/abs/2403.18973) | NAACL Findings 2024 | Biến điểm của bộ phân loại ý định thành câu hỏi lại chắc chắn chứa ý định đúng ở mức tin cậy chọn trước; thử trên 7 bộ dữ liệu | **Gần nhất với phần hỏi lại, bản trước đã bỏ sót.** Chỉ chọn trong danh sách ý định có sẵn, không nối tên gõ sai với hàng nghìn tên thuốc |
| [MAST](https://arxiv.org/abs/2503.13657) | NeurIPS 2025 (theo slide môn học) | 14 kiểu lỗi, tỷ lệ thất bại 41–86,7% ở 7 hệ | Dùng làm khung phân tích lỗi |
| [Pezego-HITL](https://arxiv.org/abs/2607.13934) | Preprint 7/2026 | Tuân thủ chính sách 0,94 so với RAG vector 0,71 | Ca mô phỏng, điểm do LLM chấm |
| [KrishokChat](https://arxiv.org/abs/2606.29243) | Preprint 6/2026 | Câu hỏi nông dân thật: ảo giác 38–41% khi không có tài liệu | Tiếng Bengal, không thấy phiên bản hay MRL |

### Khoảng trống và phần nhóm phát triển thêm

| # | Các bài trên dừng ở đâu | Nhóm làm thêm | Bằng chứng | Mức mới |
|---|---|---|---|---|
| 1. **Hai mốc thời gian, hai hệ luật** | SAT-Graph RAG cho một phạm vi thời gian mỗi câu hỏi, không có đánh giá định lượng | Luật Việt Nam xét theo **ngày phun**, MRL EU xét theo **ngày hàng vào EU**; chỉ biết tháng mà luật đổi giữa tháng thì hỏi | Điều 2 [Quy định 2023/334](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A32023R0334): mức cũ còn áp dụng cho hàng nhập vào EU trước 7/3/2026. Bỏ một mốc: 58 còn 51 hoặc 55/60 | **Mạnh nhất** |
| 2. **Đồ thị và danh mục kiểm lại LLM** | Kiểm đầu ra LLM bằng ontology **đã có người làm**, để dựng đồ thị: [EMNLP Findings 2026](https://arxiv.org/abs/2605.29168), [SSW 2026](https://journals.sagepub.com/doi/10.3233/SSW260009) | LLM chỉ được bù ô trống, và tên bệnh nó nêu phải có trên đồ thị cho đúng cây đó | Không kiểm: 68/87 câu đúng; có kiểm: 77/87, p = 0,004 (nhãn lượt hai: 66 và 71, p = 0,06) | Ý tưởng không mới; phần của nhóm là dùng nó để hiểu câu hỏi nông dân, và đo tác dụng |
| 3. **Hỏi lại có cơ sở thống kê** | **Đã có người dùng conformal để hỏi lại:** [KnowNo](https://arxiv.org/abs/2307.01928) cho robot, [CICC](https://arxiv.org/abs/2403.18973) cho hội thoại. Chưa thấy bài nào dùng cho nối tên thuốc gõ sai | Hiệu chỉnh trên lỗi gõ thật; cho thấy hiệu chỉnh bằng lỗi giả lập không giữ được mức 90% | 40/43 có đáp án trong lựa chọn, so với 35/43 | **Hẹp:** ý tưởng "conformal rồi hỏi lại" không phải của nhóm. Phần của nhóm là áp dụng cho 6.321 tên thuốc và đo được rằng hiệu chỉnh bằng lỗi giả lập thì hỏng |
| 4. **Gợi ý thuốc theo bệnh, có xét EU** | KG chè chỉ kiểm tra, không gợi ý | Cùng cây, cùng dịch hại, còn hiệu lực, xếp theo mức EU | Dịch hại đang có thuốc rủi ro mà tìm được lối thoát: ớt 8/18, lúa 32/81, thanh long 3/16, sầu riêng 2/20 | Ứng dụng, không phải thuật toán mới |

Hỏi đáp thuốc BVTV bằng đồ thị **không còn là điểm mới**: đã có [một dự án mã nguồn mở](https://github.com/187815118/Pesticide-Knowledge-Graph-Agent) và chatbot tiếng Việt ở trên. Điểm mới chính là hai mốc thời gian. Phần hỏi lại là áp dụng một ý tưởng đã có vào chỗ mới, kèm bài học đo được về dữ liệu hiệu chỉnh.

### Công cụ đang có cho người dùng (xem ngày 22/12/2026)

| Công cụ | Làm được gì | So với đề tài |
|---|---|---|
| [App Thuốc BVTV](https://play.google.com/store/apps/details?id=eha.sv.ecofarm&hl=vi) của Cục Bảo vệ thực vật | Tra danh mục cả nước theo thuốc, hoạt chất, công ty; trang thuốc có ô liều lượng và thời gian cách ly. Google Play: hơn 10 nghìn lượt tải, 3,0 sao, 196 đánh giá, cập nhật lần cuối 11/4/2023 | **Rộng hơn nhóm:** đủ mọi cây, có liều lượng. Phần giới thiệu không nhắc mức dư lượng EU, ngày hiệu lực hay xử lý tên gõ sai |
| [Cơ sở dữ liệu thuốc của EU](https://ec.europa.eu/food/plant/pesticides/eu-pesticides-database/start/screen/mrls) | Mức dư lượng chính thức, có lịch sử | Nguồn dữ liệu của nhóm. Bằng tiếng Anh, tra theo hoạt chất, không biết tên thuốc bán ở Việt Nam |
| [Sẵn sàng xuất khẩu](https://sansangxuatkhau.ppd.gov.vn/) của Cục Trồng trọt và Bảo vệ thực vật | Tin tức, quy định các nước, mã vùng trồng, cơ sở đóng gói | Không thấy mục tra dư lượng theo tên thuốc trong menu |

Nhóm nối hai nguồn đầu: từ tên thuốc ghi trên nhãn ở Việt Nam sang mức dư lượng EU, đúng ngày. **Giới hạn của bảng này:** nhóm mới xem trang giới thiệu và ảnh chụp của app, chưa cài thử. Phải cài thử trước ngày thuyết trình rồi mới được nói "app chưa có".

### Học được gì từ cách họ làm

| Họ làm | Mình áp dụng |
|---|---|
| KG chè: hai người gán nhãn mù, người thứ ba phân xử, κ = 0,93 | **Còn thiếu.** Đây là việc số 1 của nhóm |
| Chatbot tiếng Việt: thử với 30 nông dân | Chưa có người dùng thử; ghi rõ là hạn chế |
| [Tư vấn nông nghiệp ở Ấn Độ](https://arxiv.org/abs/2603.03294): tách việc lấy sự kiện khỏi việc viết câu, chặn cứng thuốc cấm | Đã làm: LLM không viết số nào, thuốc cấm do luật L1 chặn |
| KnowNo: hiệu chỉnh trên 400 tình huống | Mình chỉ có 43 tên, nên khoảng tin cậy rộng |
| CICC: báo cả độ bao phủ lẫn độ dài câu hỏi lại | Đã áp dụng: báo tỷ lệ có đáp án trong lựa chọn (40/43), số lần phải hỏi (13/43), và chỉ đưa tối đa 4 tên |
| KG thiết bị y tế: không báo khoảng tin cậy | Mình báo khoảng tin cậy và McNemar cho từng so sánh |

Cách viết trong báo cáo: "chúng tôi chưa tìm thấy công trình nào…" (tìm ngày 22/12/2026), không viết "đầu tiên trên thế giới".

## 5. Dữ liệu (đã tải và tách)

| Nguồn | Đã có | Kiểm lỗi |
|---|---|---|
| Phụ lục I, Thông tư 75/2025 | 5.683 thuốc đã tách | Trừ sâu 2.210 so với 2.196 công bố, trừ bệnh 1.971 so với 1.957 (dư dưới 1%, chưa rõ nguyên nhân); trừ cỏ khớp đúng 996 |
| Thông tư 28/2026, bản Công báo | 136 + 149 + 53 thuốc bổ sung | Khớp đúng số công bố. Đã xử lý 5 tên bị rút (4 tên thuộc phạm vi) |
| Phụ lục II, Thông tư 75/2025 | 31 hoạt chất cấm, đã tải | Đã đưa vào bộ luật |
| API EU Pesticides v3.0 (CC BY 4.0) | MRL hiện hành và lịch sử của 4 cây | Lấy theo mã chính thức |
| RASFF 2021–2026 | 83 ca thuốc BVTV, 61 ca thuộc 4 cây | Nguồn trung gian. Đã đối chiếu 2 ca nêu trong báo cáo trên RASFF Window, còn lại chưa |

Đồ thị hiện có 7.043 cạnh. Kiểm tay ba mẫu, mỗi mẫu 28 dòng: hai mẫu đầu lộ 2 và 4 dòng sai, đã sửa bộ tách. Mẫu thứ ba, rút mới sau khi sửa, không có dòng sai nội dung và có 1 lỗi khoảng trắng. Lỗi đó hóa ra không nhỏ: khoảng 70 tên dịch hại bị vỡ chữ do PDF giãn ký tự, chỉ lộ ra khi viết test cho bộ luật, và nay đã gộp lại. Mẫu nhỏ, và chỉ kiểm được dòng tách sai chứ không kiểm được dòng bị bỏ sót.

**Ngày hiệu lực Thông tư 75: 10/02/2026**, nay đã xác nhận bằng [LuatVietnam](https://luatvietnam.vn/nong-nghiep/thong-tu-75-2025-tt-bnnmt-danh-muc-thuoc-bao-ve-thuc-vat-tai-viet-nam-422643-d1.html) và [Quản lý thị trường Gia Lai](https://gialai.dms.gov.vn/tin-chi-tiet/-/chi-tiet/danh-muc-thuoc-bao-ve-thuc-vat-duoc-phep-su-dung-va-danh-muc-thuoc-bao-ve-thuc-vat-cam-su-dung-tai-viet-nam-ke-tu-ngay-10022026-97693-807.html).

## 6. Chọn mô hình: bài toán nào dùng thuật toán nào

| Việc | Người ta thường dùng | Có tối ưu cho mình không | Quyết định |
|---|---|---|---|
| Nối tên thuốc viết sai | SapBERT, BeLink (LLM xếp hạng lại) | Không. Các mô hình này mạnh ở đồng nghĩa y sinh, còn tên thương mại là từ bịa ra | **Khớp chuỗi RapidFuzz** |
| Nối tên bệnh vùng miền | Mô hình nhúng câu | Một phần. Khớp chuỗi không thể biết "cháy lá" là "đạo ôn" | **Từ điển đồng nghĩa.** e5 đứng đầu ở nhóm "trong 5 ứng viên" (10/15) nhưng chỉ đúng ngay 4/15, nên chưa đưa vào hệ thống |
| Kết luận 4 nhãn | LLM hỏi thẳng, hoặc LLM + RAG | Không. [PolicyGuard](https://arxiv.org/abs/2606.32004): bộ luật 93,4% so với LLM 75,8% (preprint) | **Luật trên đồ thị** |
| Biết khi nào hỏi lại | Để LLM tự quyết, hoặc ngưỡng cố định | Không có bảo đảm | **Conformal prediction**, so với ngưỡng cố định |
| Đoán cạnh thiếu trong đồ thị | GNN, TransE | **Sai bài toán.** Đăng ký thuốc là sự kiện pháp lý, không được đoán | Không dùng |
| Dự báo lô hàng bị chặn | XGBoost, mạng nơ-ron | **Không đủ dữ liệu:** 61 ca, toàn ca xấu, không có mẫu số | Không dùng |
| Hiểu câu hỏi, viết câu trả lời | LLM | Phù hợp, miễn là không tự đưa ra số | **Từ điển trước, LLM nhỏ khi từ điển chưa đủ** (kết quả ở mục 6b) |
| Đa tác tử | 3 đến 5 tác tử | Thường không. MAST ghi nhận tỷ lệ thất bại 41–86,7% | Đã đo hai tác tử nối tiếp: 49/87 so với 50/87 của một LLM, thêm khoảng 4,5 giây mỗi câu. **Không dùng** |

### Kết quả đo thử trên MacBook Air M2

1.923 tên viết sai, 6.321 ứng viên; tên bệnh vùng miền 15 câu, 150 ứng viên. Hòa điểm tính là sai.

| Cách | Tên viết sai, đúng ngay | Đúng trong 5 ứng viên | Bệnh vùng miền, đúng ngay | Trong 5 ứng viên |
|---|---|---|---|---|
| **RapidFuzz** | **84,6%** | **96,0%** | 3/15 | 6/15 |
| Lai RapidFuzz + TF-IDF | 81,7% | 95,4% | – | – |
| TF-IDF ký tự | 64,1% | 83,0% | 3/15 | 5/15 |
| multilingual-e5-small | 59,8% | 76,6% | 4/15 | **10/15** |
| SapBERT đa ngữ | 49,1% | 65,4% | 3/15 | 8/15 |
| PhoBERT-SimCSE | 25,3% | 39,1% | 4/15 | 6/15 |

**Bản 1 đề xuất PhoBERT, và đó là lựa chọn sai.** Mô hình này kém nhất ở tên thuốc.

Giới hạn phải nói rõ: lỗi viết sai do chương trình sinh ra, kiểu lỗi đó vốn có lợi cho khớp chuỗi; 15 tên bệnh do tôi soạn, chưa ai kiểm; các mô hình nhúng chưa được tinh chỉnh. **Đã đo lại trên tên gõ sai thật, xem mục 6b.**

### Conformal prediction, thử trên cùng dữ liệu

| Mục tiêu bao phủ | Bao phủ thực tế | Phải hỏi lại | Đúng khi tự trả lời |
|---|---|---|---|
| Không dùng (luôn lấy tên đầu) | – | 0% | 87,6% |
| 90% | 90,0% | 11,7% | 93,1% |
| 95% | 95,2% | 34,4% | 97,4% |

87,6% cao hơn 84,6% ở bảng trên vì ở đây hòa điểm được tính là bốc ngẫu nhiên. Bảo đảm chỉ đúng khi câu hỏi thật giống dữ liệu hiệu chỉnh.

### Luồng xử lý

1. Từ điển tách câu hỏi; nếu chưa đủ để kết luận mới gọi LLM. Khung gồm: cây, dịch hại, thuốc, thị trường, ngày phun, ngày xuất.
2. Nối tên với nút trên đồ thị. Conformal quyết định đi tiếp hay hỏi lại.
3. Luật xét hai mốc thời gian, ra một trong bốn nhãn kèm đường đi trên đồ thị.
4. Nếu rủi ro, tìm thuốc thay thế.
5. Câu trả lời ghép từ câu mẫu và số trong đồ thị. LLM không viết con số nào, nên bỏ được bước đối chiếu số.

## 6b. Kết quả trên câu hỏi thật (22/12/2026)

### Bộ dữ liệu

174 câu hỏi thật của nông dân, 87 câu từ [bannhanong.vn](https://bannhanong.vn), 87 câu từ [agriviet.com](https://agriviet.com), về lúa, ớt, sầu riêng, thanh long. Mỗi câu có link gốc trong `data/eval/cau_hoi_that.csv`. Chia đôi: nửa **dev** (87 câu) để tìm và sửa lỗi, nửa **test** (87 câu) chỉ để chấm.

- Đáp án được gán **trước** khi chạy hệ thống, nhưng chỉ do **một người gán (trợ lý AI)**. Nhóm phải gán lại độc lập ít nhất 50 câu rồi tính độ đồng thuận.
- Đã bỏ tên người hỏi, số điện thoại, email. Không đăng lại bộ này công khai, vì bản quyền thuộc hai trang.
- Các bộ nông nghiệp tiếng Việt xem trên Hugging Face không dùng được: câu sinh theo mẫu hoặc văn sách giáo khoa.

**Người ta thật sự hỏi gì:**

| Kiểu câu hỏi | Số câu |
|---|---|
| Chỉ tả triệu chứng, chưa biết bệnh gì | 62 |
| Biết tên bệnh, hỏi dùng thuốc gì | 31 |
| Hỏi về một thuốc cụ thể | 8 |
| Khác: phân bón, giống, kỹ thuật | 73 |
| Có nói hàng bán đi đâu | **0** |

Hai hệ quả. Thứ nhất, đề tài ban đầu chỉ trả lời "thuốc X được không", tức 8 câu. Vì vậy hệ thống có thêm phần **"bệnh này dùng thuốc gì"**. Thứ hai, không ai tự nói nơi bán, nên hệ thống phải là bên nêu ra rủi ro EU.

### Hiểu câu hỏi, chấm trên nửa test

| Cách | **Cả câu đúng mọi ô** | Cây | Bệnh | Không bịa bệnh | Thuốc | Không bịa thuốc |
|---|---|---|---|---|---|---|
| Từ điển, bản đầu | 21/87 (24%) | 74/83 | 10/15 | 38/38 | 3/8 | **28/74** |
| Từ điển, đã sửa | 73/87 (84%) | 83/83 | 11/15 | 38/38 | 3/8 | 69/74 |
| Chỉ LLM 1.7B | 20/87 (23%) | 29/83 | 5/15 | 28/38 | 2/8 | 73/74 |
| Chỉ LLM 4B | 50/87 (57%) | 79/83 | 14/15 | 29/38 | 7/8 | 55/74 |
| Hai tác tử 4B (trích, rồi kiểm) | 49/87 (56%) | 80/83 | 14/15 | 27/38 | 7/8 | 55/74 |
| Từ điển + LLM 1.7B, **không** kiểm tên bệnh | 68/87 (78%) | 83/83 | 13/15 | 28/38 | 5/8 | 69/74 |
| **Từ điển + LLM 1.7B, kiểm bằng đồ thị** | **77/87 (89%)** | 83/83 | 13/15 | 38/38 | 5/8 | 69/74 |
| Từ điển + LLM 4B, kiểm bằng đồ thị | 76/87 (87%) | 83/83 | 13/15 | 38/38 | 6/8 | 67/74 |

**Đính chính ở bản 4.** Bảng cũ thiếu cột "không bịa bệnh" nên kết luận sai rằng LLM giúp ích ngay. Thật ra bản cũ còn thua từ điển một mình (68 so với 73), vì LLM chép triệu chứng thành tên bệnh. Tổng điểm nửa test cho thấy có vấn đề; nguyên nhân được tìm và sửa bằng các câu ở nửa dev, trong lần sửa này không đọc câu nào ở nửa test.

**Khoảng tin cậy 95% và kiểm định McNemar (cả câu đúng mọi ô):**

- Sửa từ điển: từ 24% [16–34%] lên 84% [75–90%], p < 0,001. Đây là cải thiện chắc chắn.
- Bước kiểm tên bệnh bằng đồ thị: thêm 9 câu đúng, không làm sai câu nào, p = 0,004. Với bộ nhãn lượt hai: thêm 5 câu, không làm sai câu nào, p = 0,06. **Cùng chiều, nhưng mức chắc chắn còn tùy cách gán nhãn.**
- Thêm LLM có kiểm: 89% [80–94%], hơn từ điển 4 câu, p = 0,12. **Chưa đủ để nói LLM có ích**, chỉ là xu hướng tốt.
- Hơn hẳn LLM 4B một mình: p < 0,001.
- Nửa test đã được xem nhiều lần qua các bản, nên số này hơi lạc quan.

**Kết quả có phụ thuộc cách gán nhãn không?** Trợ lý AI gán lại 87 câu, không xem đáp án cũ, rồi chấm lại (`src/19_nhan_luot2.py`). Giữ lượt một làm kết quả chính vì có trước; lượt hai chỉ để kiểm độ bền.

| Cả câu đúng | Nhãn lượt một | Nhãn lượt hai |
|---|---|---|
| Từ điển, đã sửa | 73/87 | 68/87 |
| Chỉ LLM 4B | 50/87 | 55/87 |
| Hai tác tử 4B | 49/87 | 57/87 |
| Từ điển + LLM 1.7B, không kiểm | 68/87 | 66/87 |
| **Từ điển + LLM 1.7B, có kiểm** | **77/87 (89%)** | **71/87 (82%)** |

Hai lượt trùng về cây 95% (kappa 0,94), về bệnh 82% (0,72), về thuốc 94% (0,80); có 29 câu lệch ít nhất một ô. Với bệnh và thuốc, tỷ lệ này chỉ so loại nhãn: có nêu tên, không nêu, hay không rõ. Chỗ lệch chủ yếu là quy ước: cỏ dại và kiến có tính là dịch hại không, câu chỉ tả triệu chứng thì ghi gì. **Đây không phải kappa giữa hai người**: cả hai lượt đều do AI, và lượt hai cũng không hoàn toàn độc lập vì AI đã biết hệ thống. Kết luận đứng vững ở cả hai lượt: cách ghép có kiểm có điểm cao nhất hoặc đồng hạng cao nhất, hơn LLM 4B một mình (p = 0,005 ở lượt hai); LLM bù và thêm tác tử đều chưa đủ bằng chứng.

Các nhận xét còn lại:

- **Thêm tác tử kiểm tra không giúp gì:** 49/87 so với 50/87, p = 1. Cùng một mô hình tự kiểm mình thì vẫn bịa thuốc ở 19 câu như cũ; qua từ điển và danh mục thì còn 7 câu. Chỉ mới thử một câu lệnh và một mô hình 4B, nên không kết luận cho đa tác tử nói chung.
- Bản đầu đạt 56/60 trên câu tự soạn nhưng **bịa tên thuốc ở 46/74 câu thật**. Lỗi điển hình: "lứa" thành lúa, "biện pháp" thành nước Pháp, "đục" thành nước Đức. Đây là lý do phải đo trên câu thật.
- Qwen3-4B chỉ được đo trên nửa test, không dùng để chỉnh gì.
- Cách sửa chính: so chữ có xét dấu, nơi bán phải có từ dẫn ("xuất", "bán", "đi"), tên thuốc phải là chữ lạ với tiếng Việt.
- Lỗi còn lại trên test: nhận nhầm "google", "thanks", "mail" là thuốc; bỏ sót "2,4D". **Các số trong bảng trên đo trước khi sửa những lỗi này.** Bản đang chạy đã sửa "google", "mail" và "2,4D", nên không được lấy số chạy lại của nửa test làm kết quả chính.
- **LLM lớn hơn hiểu tốt hơn nhưng bịa nhiều hơn:** 4B một mình nhận đúng 7/8 tên thuốc, nhưng bịa thuốc ở 19/74 câu. Khi chỉ cho bù ô trống và phải qua kiểm tra, bản 4B và 1.7B chỉ lệch nhau 1 câu, nên chọn 1.7B vì nhanh hơn hơn hai lần.
- Nhóm "có nêu thuốc" chỉ có 8 câu, nên 3/8 và 5/8 chưa đủ để kết luận mạnh.

### Câu trả lời cuối trên câu hỏi thật (thêm ở bản 5)

Bảng trên chỉ chấm khâu hiểu câu hỏi. Bảng này chấm **câu trả lời người dùng nhận được** (`src/20_cuoi.py`). Đáp án mong đợi là kết quả khi đưa các ô đã gán nhãn qua đúng bộ luật, nên phép đo cho biết hiểu sai câu hỏi làm hỏng câu trả lời tới đâu. Nó không kiểm bộ luật (bộ luật có 52 test riêng) và không đo lời khuyên có ích cho nông dân hay không.

| Từ điển + LLM 1.7B | Trả lời đúng hướng | Kết luận chắc nhưng cho sai thuốc | Thuốc người hỏi nêu mà bị bỏ sót |
|---|---|---|---|
| Nửa dev, trước khi sửa | 46/50 | 1/87 | 4/11 |
| **Nửa test, trước khi sửa (số để báo cáo)** | **43/47 = 91% [80–97%]** | **3/87** | **3/9** |
| Nửa dev, bản đang chạy | 49/50 | 0/87 | 0/11 |
| Nửa test, bản đang chạy (không còn mù) | 44/47 | 0/87 | 1/9 |

- "Đúng hướng" nghĩa là đúng kiểu trả lời (liệt kê thuốc, hỏi thêm, hay kết luận), đúng cây và đúng bệnh. Chỉ chấm được 97/174 câu có nhãn rõ ở mọi ô; phần còn lại đa số chỉ tả triệu chứng.
- **Lỗi nặng nhất tìm ra ở bước này:** câu nêu hai, ba thuốc thì hệ thống chỉ xét thuốc đầu và không báo gì. Ví dụ "ớt phun chung Amistar và Anvil bán sang EU" ra kết luận ổn vì chỉ xét Amistar, trong khi Anvil không đăng ký cho ớt. Bộ 60 câu tự soạn không có câu nào nêu hai thuốc nên không lộ ra.
- **Đã sửa:** xét từng thuốc và xếp thuốc đáng lo lên đầu; tên lạ cũng được nhắc tới; "copper zinc" không còn bị nối thẳng sang "Copper Gold" mà phải hỏi; câu có nhắc nước khác, cây khác, liều pha hay ngày cách ly thì trang nói rõ phần nào chưa trả lời.
- Lỗi nhiều thuốc và "copper zinc" thấy ở nửa dev. Lỗi "google", "mail" và "thảo mộc" thấy ở nửa test, nên hai dòng cuối chỉ cho biết lỗi đã hết, không dùng để khoe.
- Sửa xong đã chạy lại: mọi số ở bảng 60 câu, bảng tên gõ sai và bảng bỏ từng phần giữ nguyên.

### Tên thuốc gõ sai thật

43 tên gõ sai thật có trong danh mục, 5 tên không có. Ngưỡng hỏi lại tính kiểu bỏ-một-ra.

| Cách | Ứng viên đầu đúng | Tự nối, đúng | Hỏi lại, có đáp án đúng | Tên ngoài danh mục bị nối nhầm |
|---|---|---|---|---|
| Khớp chuỗi, ngưỡng tính từ lỗi giả lập | 33/43 | 31/37 | 4/6 | 2/5 |
| **Mới, ngưỡng tính từ lỗi thật, mức 90%** | **39/43** | **28/30** | **12/13** | **0/5** |

- **Conformal chỉ bảo đảm khi dữ liệu hiệu chỉnh giống dữ liệu thật.** Ngưỡng từ lỗi giả lập hứa 90%, thực tế 35/43 (81%). Tính lại trên lỗi thật thì 40/43 (93%).
- Bản mới cộng ba điểm: giống mặt chữ (cả tên gọi tắt), giống cách đọc ("ridomyl" và "ridomil"), độ phổ biến trong câu hỏi thật.
- **Chấm chặt hơn** (chọn cách chấm điểm bên trong từng vòng, không nhìn tên đang chấm): ứng viên đầu đúng 37/43 = 86% [73–93%], có đáp án trong lựa chọn 40/43 = 93% [81–98%]. **Nên dùng số này trong báo cáo**, thay cho 39/43.
- Độ phổ biến không giúp gì khi chấm chặt (bỏ đi còn được 38/43), nên không nêu là đóng góp.

### Câu tự soạn: dùng để kiểm bộ luật

60 câu tự soạn có đủ thuốc, ngày, nơi bán, nên dùng để kiểm phần kết luận mà câu thật không chạm tới.

| Cách trả lời | Đúng, có dấu | Macro-F1 | Kết luận sai mà không hỏi |
|---|---|---|---|
| A. Hỏi thẳng LLM (Qwen3-4B) | 22/60 (37%) | 0,20 | 36 |
| B1. RAG, trả lời một chữ cái | 21/60 (35%) | 0,22 | 36 |
| B2. RAG, được suy luận từng bước | 33/60 (55%) | 0,51 | 20, trong đó **6 câu cho qua nhầm** |
| C. Tra bảng, một mốc thời gian | 51/60 (85%) | 0,86 | 6 |
| D. Từ điển + bộ luật | 56/60 (93%) | 0,94 | 0 |
| E. LLM 4B tách câu hỏi + bộ luật | 58/60 (97%) | 0,97 | 0 |
| **F. Từ điển, LLM bù + bộ luật** | **57/60 (95%)** | 0,95 | **0** |

Trong 36 câu sai của A có 2 câu, và trong 36 câu sai của B1 có 7 câu, là do LLM không đưa ra được nhãn nào. Khi gõ không dấu: D 56/60, E chỉ còn 39/60. So F với B2, p < 0,001: hơn rõ. So F với C, p = 0,07: **chưa đủ mẫu để khẳng định hơn tra bảng về số câu đúng**; khác biệt rõ là F không có câu nào kết luận sai mà không hỏi, C có 6. **Con số 0 này chỉ đúng trên 60 câu tự soạn;** trên 87 câu thật có 3 câu kết luận nhầm thuốc (xem bảng "Câu trả lời cuối").

Ba câu (14, 17, 27) đổi đáp án từ T sang R, H, R ở bản 4, vì trước đó dữ liệu EU của ba hoạt chất bị thiếu.

Ba câu F sai đều là hỏi lại thay vì trả lời. F tăng từ 56 lên 57 vì từ điển nay nhận ra "**vào** Đức" là nơi bán; lỗi này lộ ra khi thử web demo.

**Đối chứng RAG công bằng hơn (bản 4).** Bản trước chỉ cho RAG trả lời một chữ cái, nên so sánh chưa công bằng. Cho suy luận từng bước thì RAG tăng từ 21 lên 33/60, nhưng mất khoảng 12 giây mỗi câu và bắt đầu có 6 câu cho qua nhầm, là lỗi nguy hiểm nhất. BM25 lấy đúng tài liệu ở 32/35 câu mà kết luận dựa vào một thuốc cụ thể; trong 32 câu đó B2 chỉ đúng 24, nên một phần lỗi nằm ở khâu quyết định. Đọc sáu câu cho qua nhầm:

- Ba câu là thuốc trộn, LLM chỉ xét một hoạt chất và bỏ sót chất ở ngưỡng (câu 30, 31, 40).
- Một câu dùng mức EU 0,02 có ghi "thấp nhất đo được" nhưng vẫn kết luận là không phải (câu 25).
- Một câu không biết thuốc đã bị rút (câu 41), một câu lấy đăng ký của cây lúa cho thanh long (câu 48).

Đó đúng là những việc luật L2, L3, L5, L6 xử lý. Giới hạn: chỉ thử một mô hình 4B, một câu lệnh, một cách tìm; LLM lớn có thể làm tốt hơn.
[PolicyGuard](https://arxiv.org/abs/2606.32004) (preprint) gặp hiện tượng tương tự trên hợp đồng: RAG đạt F1 42,5, LLM trích và luật quyết đạt 73,7.

**Bỏ từng phần (khung do LLM 4B tách, có dấu):**

| Bản | Đúng | Sai mà không hỏi | Cho qua nhầm |
|---|---|---|---|
| Đầy đủ | 58/60 | 0 | 0 |
| Chỉ xét luật hôm nay | 51/60 | 7 | 0 |
| Chỉ xét ngày phun | 55/60 | 3 | **2** |
| Không hỏi lại tên thuốc | 58/60 | 0 | 0 |
| Hỏi lại nhưng không dùng đồ thị | 58/60 | 0 | 0 |

Hai mốc thời gian có tác dụng rõ. **Phần hỏi lại không còn tạo khác biệt trên 60 câu này**; bằng chứng cho nó nằm ở bảng tên gõ sai thật. Phần dùng đồ thị để thu hẹp tên **chưa có bằng chứng**, đừng nêu là đóng góp. Bộ câu cố ý chứa nhiều ca đổi luật, nên tác dụng thực tế của hai mốc thời gian sẽ nhỏ hơn.

### Vì sao không huấn luyện mô hình riêng

| Phương án | Bằng chứng | Hợp với nhóm? |
|---|---|---|
| Tinh chỉnh PhoBERT hoặc XLM-R để tách khung | [PhoATIS](https://arxiv.org/abs/2104.02021): Slot F1 khoảng 95, nhưng cần 4.478 câu huấn luyện có nhãn | Không. Nhóm có 174 câu thật |
| Tinh chỉnh GLiNER với 100 câu mỗi lĩnh vực | [ACL Findings 2026](https://aclanthology.org/2026.findings-acl.1431.pdf), CrossNER: F1 77,2 | Có thể, để dành |
| LLM với hàng trăm ví dụ trong câu lệnh | Cùng bài trên: F1 79,4, không cần huấn luyện | **Hướng nâng cấp tốt nhất** và nhóm đã có 174 câu thật để thử. Số này đo trên LLM lớn, chưa chắc đúng với 4B |

### Chạy LLM ở đâu

Chạy trên GPU của MacBook Air M2 bằng MLX, không cần Colab. Trên câu hỏi thật, Qwen3-1.7B mất khoảng 2 giây mỗi câu, Qwen3-4B khoảng 4,8 giây. LLM phải chạy ở 136/174 câu thật, vì phần lớn câu thật thiếu tên thuốc hoặc tên bệnh.

## 7. Nguồn gốc các con số

| Loại | Con số | Kiểm bằng gì |
|---|---|---|
| **Tự đo** | Mọi bảng ở mục 2, 6, 6b | Đã chạy lại ngày 22/12/2026, trừ hai thứ: bảng mô hình nhúng (lấy từ kết quả đã lưu), và câu trả lời của LLM (chấm lại từ bản đã lưu, không hỏi lại LLM) |
| **Lấy từ văn bản, dữ liệu gốc** | Danh mục thuốc, mức EU, ngày hiệu lực | PDF Thông tư, API EU Pesticides |
| **Kế thừa từ nguồn khác** | 2.196 và 1.957 thuốc (số Bộ công bố), mã ca RASFF, mọi số trong bảng paper | Link đi kèm; RASFF qua trang trung gian, mới đối chiếu 2 ca (2026.4044 và 2026.5882) trên RASFF Window |
| **Do trợ lý AI gán hoặc soạn** | Đáp án của 174 câu thật, 48 tên gõ sai, 60 câu tự soạn, 15 tên bệnh vùng miền | **Chưa ai kiểm.** Nhóm phải gán lại |
| **Chưa đo** | Độ hữu ích với nông dân, độ đúng của danh mục dịch hại theo chuyên gia | Ghi là hạn chế |

Các mô hình nhúng (e5, SapBERT, PhoBERT) đo trên lỗi giả lập, chưa đo lại trên tên thật.

## 8. Yếu điểm và cách xử lý

| Yếu điểm | Mức | Cách xử lý |
|---|---|---|
| "Chỉ cần tra bảng, cần gì AI?" | Cao | Đưa tra bảng vào làm đối chứng (C). Nếu C thắng ở câu dễ thì báo cáo đúng như vậy; giá trị của AI nằm ở câu nói tự nhiên, thiếu thông tin, nhiều bước |
| MRL thấp không đồng nghĩa cấm dùng; dư lượng còn phụ thuộc liều và thời gian cách ly | Cao | Nhãn là "rủi ro", không phải "vi phạm". Phụ lục không có liều và thời gian cách ly nên ghi rõ ngoài phạm vi |
| 62/174 câu chỉ tả triệu chứng, hệ thống chưa giúp được | Cao | Hướng mở rộng tốt nhất: trang bannhanong có phần chuyên gia trả lời, có thể dùng làm nhãn triệu chứng → bệnh |
| Mẫu nhỏ: 8 câu có tên thuốc, 43 tên gõ sai | Cao | Đã kèm khoảng tin cậy; đừng nói "chứng minh" với các số này |
| Bộ câu hỏi chỉ do AI gán nhãn, chưa có người kiểm | Cao | AI đã gán hai lượt, 29/87 câu lệch: hai người điền độc lập phiếu 50 câu (`Phieu_50_cau.xlsx`), gồm đủ 29 câu lệch và 21 câu rút ngẫu nhiên; `src/21_phieu.py` đo độ đồng thuận và chấm lại. **Không có chuyên gia nông nghiệp**: ghi vào phần hạn chế, và chỉ hỏi điều văn bản trả lời được, không hỏi kỹ thuật canh tác |
| Tách bảng PDF có lỗi | Trung bình | Đã kiểm 3 mẫu 28 dòng; làm thêm 1 mẫu 100 dòng, hai người kiểm |
| MRL mới có điều khoản chuyển tiếp cho hàng nhập trước ngày áp dụng | Thấp | Đã đọc Điều 2 trong [bản gốc Quy định 2023/334](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A32023R0334) ngày 23/12/2026: mức cũ tiếp tục áp dụng cho hàng sản xuất trong EU hoặc nhập vào EU trước 7/3/2026, đúng như hệ thống làm. Quy định khác có thể có điều khoản khác |
| MRL trong bảng áp cho nông sản thô; hàng chế biến cần cách tính riêng | Trung bình | Chỉ nhận nông sản tươi hoặc thô |
| Ít ca RASFF (61 ca cho 4 cây) | Trung bình | Không huấn luyện mô hình dự báo trên RASFF |
| Có dự thảo danh mục mới tháng 10/2026 | Thấp | Thêm làm phiên bản thứ ba nếu được ban hành |

**Phạm vi khóa lại:** 4 cây (thanh long, sầu riêng, ớt, lúa), 1 thị trường (EU), mọi nhóm thuốc trong Phụ lục I có đăng ký cho 4 cây này.

## 9. Kế hoạch 10 ngày cho 3 người

Mỗi ngày kết thúc bằng 15 phút người làm giải thích lại cho hai người kia.

Phần đã xong: dữ liệu, đồ thị, bộ luật, hỏi lại, gợi ý thuốc, web demo, 7 cấu hình so sánh, ablation, thống kê.

| Ngày | A | B | C |
|---|---|---|---|
| 1–2 | Đọc `engine.py`, `rela_model.json`; giải thích lại cho nhóm | Đọc `assistant.py`; giải thích conformal bằng ví dụ | Đọc 4 paper chính |
| 3–4 | **Gán lại 50 câu thật, độc lập** | **Gán lại 50 câu thật, độc lập** | Soát 48 tên gõ sai; phân xử chỗ hai người lệch, tính kappa |
| 5 | Kiểm tay 100 dòng danh mục | Chạy lại `18_stats.py` với nhãn mới | Đối chiếu 10 ca RASFF trên trang gốc |
| 6–7 | Báo cáo: dữ liệu, bộ luật | Báo cáo: phương pháp, thí nghiệm | Báo cáo: mở đầu, gap, hạn chế |
| 8–9 | Slide và tập nói | Slide và tập nói | Quay video demo dự phòng |
| 10 | Dự phòng | | |

**Nếu trễ, cắt theo thứ tự:** kiểm tay 100 dòng, đối chiếu RASFF. Không cắt: gán nhãn hai người, tập nói.

## 10. Mô tả đang có trên sheet của lớp (cập nhật 23/12/2026)

Vấn đề: Thuốc bảo vệ thực vật hợp lệ tại Việt Nam vẫn có thể khiến nông sản bị EU trả về. Ngày 8/5/2026 Hà Lan chặn một lô thanh long Việt Nam vì iprodione 0,024 mg/kg (ngưỡng 0,01), trong khi hoạt chất này vẫn có trong thuốc đăng ký cho thanh long. Danh mục trong nước và mức dư lượng EU nằm ở hai hệ thống, khác tên gọi và thay đổi theo thời gian.

Mục tiêu: Người dùng hỏi bằng tiếng Việt (cây, bệnh, thuốc, nơi bán); hệ thống trả về một trong bốn kết luận kèm căn cứ, hỏi lại khi thiếu thông tin và gợi ý thuốc khác ít rủi ro hơn.

Điểm mới: xét luật Việt Nam theo ngày phun và mức EU theo ngày hàng vào EU trong cùng một câu trả lời; dùng conformal prediction để biết khi nào phải hỏi lại tên thuốc gõ sai; dùng đồ thị kiểm lại điều LLM trích ra.

Dữ liệu: Thông tư 75/2025 và 28/2026/TT-BNNMT; API EU Pesticides (mức dư lượng có lịch sử thay đổi); cảnh báo RASFF; 174 câu hỏi thật của nông dân. Phạm vi: thanh long, sầu riêng, ớt, lúa.

Phương pháp: Đồ thị tri thức theo Rela-model; nối tên thuốc bằng khớp chuỗi và cách đọc; luật suy diễn quyết định kết luận, còn từ điển và LLM nhỏ chỉ dùng để hiểu câu hỏi.

Đánh giá: So với LLM hỏi thẳng, RAG, tra bảng và hai tác tử; có ablation, khoảng tin cậy, McNemar.

Sản phẩm: Web demo, đồ thị tri thức, mã nguồn và báo cáo (chỉ để tham khảo).
