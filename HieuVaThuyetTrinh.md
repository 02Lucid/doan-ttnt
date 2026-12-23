# Hiểu đề tài và thuyết trình

Mục tiêu: đọc xong, bạn giải thích được từng phần mà không cần nhìn slide.

## 1. Đề tài trong 30 giây

Một thuốc trừ sâu được phép dùng ở Việt Nam vẫn có thể khiến lô hàng bị châu Âu trả về, vì EU cho phép dư lượng thấp hơn nhiều. Hệ thống nhận câu hỏi tiếng Việt, tra luật cả hai bên theo đúng ngày, trả lời kèm căn cứ, và hỏi lại khi chưa chắc.

**Tên đề tài:** Trợ lý neuro-symbolic kiểm tra thuốc bảo vệ thực vật cho nông sản xuất khẩu sang EU dựa trên đồ thị tri thức theo thời gian. Bị hỏi về tên thì giải thích: *neuro-symbolic* là LLM đọc câu hỏi, đồ thị và luật kết luận; *theo thời gian* là mỗi sự kiện trong đồ thị có ngày hiệu lực.

## 2. Ví dụ xuyên suốt

> "Lúa phun thuốc có clothianidin ngày 15/2/2026, xuất đi Đức thì sao?"

| | Hàng vào EU trước 7/3/2026 | Hàng vào EU từ 7/3/2026 |
|---|---|---|
| Ngưỡng EU cho gạo | 0,5 mg/kg | 0,01 mg/kg |
| Kết luận | Hợp lệ, MRL cao hơn ngưỡng | Hợp lệ trong nước, rủi ro xuất khẩu |

Cùng một lần phun, hai câu trả lời. Hệ thống phải biết **cả hai ngày**. Nếu thiếu ngày xuất, nó phải hỏi.

*Khi thuyết trình cần nói thêm:* Thông tư 75 có 7 thuốc chứa chất này đăng ký trên lúa; Thông tư có hiệu lực từ 10/02/2026. Điều 2 của Quy định (EU) 2023/334 ghi mức cũ vẫn áp dụng cho hàng đã nhập vào EU trước 7/3/2026: đây là căn cứ pháp lý của "mốc thứ hai". Nên chụp điều này đưa lên slide.

## 3. Từng khái niệm

**MRL.** Mức dư lượng tối đa, tính bằng mg thuốc trên kg nông sản. 0,01 mg/kg là 10 gam trong 1.000 tấn.

**Ngưỡng định lượng.** Mức thấp nhất phòng lab đo tin cậy được. MRL đặt ở mức này nghĩa là gần như đo thấy là vượt. Nó **không** có nghĩa là thuốc bị cấm.

**Đồ thị tri thức.** Các sự kiện nối với nhau: thuốc *chứa* hoạt chất, hoạt chất *có MRL* trên cây. Trả lời câu hỏi là đi theo đường nối, và đường đi chính là lời giải thích.

**Ontology (Rela-model của thầy).** Ba phần: khái niệm C, quan hệ R, và luật. File `data/ontology/rela_model.json` ghi 6 khái niệm, 5 quan hệ, 10 luật. Mỗi câu trả lời trên web hiện luật nào đã dùng. Bốn luật nên thuộc:

- **L1–L2:** hoạt chất bị cấm, hoặc thuốc không đăng ký cho cây vào *ngày phun* → không được dùng.
- **L5:** MRL vào *ngày tới EU* chỉ ở ngưỡng đo → rủi ro xuất khẩu.
- **L9:** chỉ biết tháng mà luật đổi giữa tháng → hỏi ngày.
- Thuốc trộn thì lấy hoạt chất rủi ro nhất.

**Khớp chuỗi.** Đếm số ký tự phải sửa để biến chữ này thành chữ kia. "anvin" gần "anvil" vì chỉ sửa một chữ.

**Mô hình nhúng (e5).** Mạng nơ-ron biến câu thành dãy số; câu cùng nghĩa nằm gần nhau. Nhờ vậy có cơ hội nối "cháy lá lúa" với "đạo ôn" dù không chung chữ nào. Nhóm **đã đo nhưng không dùng** trong hệ thống: chỉ đúng ngay 4/15 tên vùng miền.

**Conformal prediction.** Cách biến điểm số thành một *tập* đáp án có bảo đảm:

1. Lấy các câu đã biết đáp án, xem đáp án đúng thường có điểm thấp đến mức nào.
2. Đặt vạch sao cho 90% đáp án đúng nằm trên vạch.
3. Với câu mới, giữ mọi ứng viên trên vạch. Còn một thì trả lời, còn nhiều hoặc không còn thì hỏi.

90% là tỷ lệ tập **có chứa** đáp án đúng, tính trung bình trên nhiều câu. Nó không phải xác suất đúng của riêng một câu.

**Tác tử (agent).** LLM được phép chọn công cụ để gọi. Nhiều tác tử không tự động tốt hơn; nhóm đã đo ở mục 4.

**Khoảng tin cậy.** 13/15 không có nghĩa là "87%" chắc chắn; với 15 câu, số thật có thể từ 62% đến 96%. Mẫu càng nhỏ khoảng càng rộng.

**McNemar.** Hai cách chấm trên cùng bộ câu: chỉ đếm những câu mà một cách đúng, cách kia sai. p nhỏ hơn 0,05 thì mới nói "hơn thật".

## 4. Vì sao chọn từng thứ

| Bị hỏi | Trả lời ngắn |
|---|---|
| Sao không dùng PhoBERT? | Đã đo: 25% ở tên thuốc, khớp chuỗi 85%. Tên thuốc là từ bịa ra, mô hình ngôn ngữ chưa từng học |
| Sao không để LLM trả lời luôn? | Đã đo với Qwen3-4B: đúng 22/60. Cho thêm tài liệu (RAG) được 21/60; cho RAG suy luận từng bước được 33/60 nhưng có 6 câu cho qua nhầm, ví dụ thuốc trộn hai chất mà LLM chỉ xét một. Hệ thống của nhóm: 57/60, không câu nào cho qua nhầm (trên 60 câu tự soạn này) |
| Sao dùng cả từ điển lẫn LLM? | Từ điển nhanh và chịu được chữ không dấu. Trên câu hỏi thật, LLM 1.7B một mình nhận đúng cây ở 29/83 câu, từ điển 83/83. LLM 4B hiểu tốt hơn nhưng bịa tên thuốc ở 19/74 câu. LLM 1.7B bù phần từ điển bỏ sót, có đồ thị kiểm lại: cả câu đúng từ 73 lên 77/87. Chênh 4 câu, p = 0,12, nên chỉ nói "có xu hướng tốt hơn" |
| Sao không dùng nhiều tác tử? | Đã đo: thêm một tác tử 4B kiểm lại bản trích thì đúng 49/87, so với 50/87 khi không có (nhãn gán lại: 57 so với 55, vẫn chưa khác rõ), mà tốn thêm khoảng 4,5 giây mỗi câu. Kiểm bằng đồ thị vừa nhanh vừa hiệu quả hơn |
| Sao không huấn luyện mô hình? | Mô hình tách câu hỏi tiếng Việt cần khoảng 4.500 câu có nhãn, nhóm có 174 câu thật |
| Sao không dùng GNN? | GNN đoán cạnh còn thiếu. Thuốc có đăng ký hay không là sự kiện pháp lý, đoán là sai |
| Sao không dự báo lô nào bị chặn? | Chỉ có 61 ca, đều là ca bị chặn, không biết tổng số lô |
| Vậy AI ở đâu, chỉ là tra bảng? | Bảng không hiểu tên viết sai, tên vùng miền, câu thiếu thông tin. Tra bảng là cấu hình C: đúng 51/60, nhưng 6 câu kết luận sai mà không hỏi; hệ thống của nhóm 57/60 và 0 câu như vậy (chênh về số câu đúng chưa đủ chắc, p = 0,07) |

## 5. Câu hỏi khó và cách trả lời thật

**"Điểm mới là gì?"** Nói theo thứ tự mạnh đến yếu:

1. Xét **hai ngày với hai hệ luật** trong một câu hỏi. Có căn cứ pháp lý, và bỏ đi thì sai thêm.
2. Dùng conformal để biết **khi nào phải hỏi lại** tên thuốc gõ sai. Ý tưởng "conformal rồi hỏi lại" đã có người làm: KnowNo cho robot, CICC cho hội thoại. Phần của nhóm là dùng cho tên thuốc, và đo ra rằng hiệu chỉnh bằng lỗi giả lập thì không giữ được 90%.
3. **Đồ thị kiểm lại LLM**: tên bệnh LLM trích ra phải có trên đồ thị cho đúng cây đó. Có kiểm 77/87 câu đúng, không kiểm 68/87 (p = 0,004); với bộ nhãn gán lại thì 71 so với 66 (p = 0,06), nên nói "có tác dụng cùng chiều", đừng nói "đã chứng minh". Ý tưởng kiểm bằng ontology đã có người làm; nhóm áp dụng và đo tác dụng.
4. Gợi ý thuốc theo bệnh, xếp theo mức EU. Đây là ứng dụng, không phải thuật toán mới.

Nhóm chưa tìm thấy công trình nào làm đủ các điểm này cho Việt Nam và EU. Đừng nói "đầu tiên trên thế giới". Từng kỹ thuật riêng lẻ đã có từ trước.

**"Việt Nam có người làm rồi mà?"** Có: [chatbot bảo vệ thực vật](https://journal.vnuf.edu.vn/en/article/view/2057) (2026), chẩn đoán bệnh và hướng dẫn thuốc, thử với 30 nông dân. Họ hơn nhóm ở chỗ có người dùng thật. Trong bài không thấy xét dư lượng EU, ngày hiệu lực hay hỏi lại tên thuốc.

**"Cục Bảo vệ thực vật đã có app tra thuốc rồi, nhóm khác gì?"** Có: [app Thuốc BVTV](https://play.google.com/store/apps/details?id=eha.sv.ecofarm&hl=vi). App đó rộng hơn: đủ mọi cây, có ô liều lượng và thời gian cách ly. App trả lời "thuốc này là thuốc gì". Nhóm trả lời "thuốc này phun cho cây này, bán sang EU thì sao", xét luật Việt Nam ngày phun và mức EU ngày hàng vào, rồi gợi ý thuốc khác. Phần giới thiệu app (xem ngày 22/12/2026) không nhắc tới EU. *Việc phải làm trước: một người cài app, tra thử Anvil và Paraquat, chụp màn hình. Chưa làm thì chỉ nói "phần giới thiệu không nhắc tới", đừng nói "app không có".* Đừng chê app: nhóm dùng cùng nguồn danh mục.

**"CICC làm rồi mà, có gì khác?"** [CICC](https://arxiv.org/abs/2403.18973) (NAACL Findings 2024) hỏi lại để chọn đúng *ý định* trong một danh sách có sẵn. Nhóm hỏi lại để chọn đúng *tên thuốc* gõ sai trong 6.321 tên. Nhận thẳng là cùng ý tưởng; cái nhóm thêm là bài học về dữ liệu hiệu chỉnh: lỗi giả lập đạt 81%, lỗi gõ thật đạt 93%.

**"Hỏi hai thuốc một lúc thì sao?"** Hệ thống xét từng thuốc và đưa thuốc đáng lo lên đầu. Nên kể thật: bản trước chỉ xét thuốc đầu tiên mà không báo. Nhóm tìm ra khi chấm câu trả lời cuối trên câu hỏi thật, vì 60 câu tự soạn không có câu nào nêu hai thuốc.

**"Bài về chè của Trung Quốc làm rồi còn gì?"** Bài đó kiểm tra kết quả phòng lab theo một bộ chuẩn, đầu vào là số liệu có cấu trúc. Nhóm nhận câu hỏi tự nhiên, xét hai hệ luật và hai ngày. Tác giả bài đó ghi việc nối với EU là hướng tương lai.

**"Dữ liệu câu hỏi lấy ở đâu?"** 174 câu nông dân hỏi thật trên bannhanong.vn và agriviet.com, có link từng câu, đã bỏ thông tin cá nhân. Nửa để sửa, nửa để chấm.

**"Ai gán nhãn?"** Trả lời đúng sự thật: trợ lý AI gán hai lượt, trùng 82–95% tùy ô, kappa 0,72–0,94. Đó là độ ổn định của AI, không phải đồng thuận giữa hai người. Khi nhóm đã tự chọn 29 câu lệch và gán lại 50 câu thì nói thêm phần đó.

**"Hệ thống đúng bao nhiêu phần trăm?"** Không có một con số chung. Trên 87 câu thật để chấm: đúng mọi ô ở 77/87 câu (89%, khoảng tin cậy 80–94%), và 71/87 (82%) nếu dùng bộ nhãn gán lại; nhận đúng cây 83/83, bệnh 13/15, thuốc 5/8, không bịa thuốc 69/74. Đây là khâu **hiểu câu hỏi**. Chấm tới câu trả lời cuối thì đúng hướng 43/47 câu có nhãn rõ (91%, khoảng tin cậy 80–97%), và 3/87 câu kết luận nhầm thuốc; các lỗi này đã sửa sau khi đo. Cả hai đều chưa phải độ có ích của lời khuyên. Bản đầu tiên đạt 56/60 trên câu nhóm tự soạn nhưng bịa thuốc ở 46/74 câu thật, nên nhóm không dùng con số tự soạn để khoe.

**"Số nào nhóm tự đo, số nào lấy của người khác?"** Mọi số về hệ thống đều tự đo, chạy lại được bằng file trong `src/`. Số trong bảng paper là của tác giả. Danh mục thuốc và mức EU lấy từ Thông tư và API của EU. Mã ca RASFF lấy qua trang trung gian; hai ca nêu trên slide đã đối chiếu trên RASFF Window. Bảng đầy đủ ở mục 7 của đề xuất.

**"Có lỗi nào nhóm tự tìm ra không?"** Có, và nên kể: emamectin benzoate, có trong 168 thuốc, ban đầu không nối được mức EU vì phía EU đổi tên định nghĩa dư lượng. Kiểm lại mới thấy, sửa xong ba câu trong bộ 60 phải đổi đáp án.

**"Nông dân có hỏi về EU không?"** Không, 0/174 câu nói nơi bán. Vì vậy hệ thống phải tự nêu rủi ro EU khi liệt kê thuốc.

**"Bỏ hai mốc thời gian đi thì sao?"** Đủ hai mốc: 58/60 (LLM 4B tách câu hỏi). Chỉ xét hôm nay: 51/60. Chỉ xét ngày phun: 55/60 và có 2 câu bị cho qua nhầm, tức là lỗi nguy hiểm nhất. Bộ 60 câu này do nhóm soạn, có cố ý đặt câu về ngày.

**"Conformal bảo đảm 90%, có thật không?"** Chỉ khi dữ liệu hiệu chỉnh giống thực tế. Hiệu chỉnh bằng lỗi giả lập thì chỉ đạt 35/43 (81%) trên tên gõ sai thật. Hiệu chỉnh lại bằng lỗi thật thì đạt 40/43 (93%). Số 40/43 vẫn giữ khi chấm chặt (chọn cách chấm mà không nhìn tên đang chấm). Mẫu nhỏ nên khoảng tin cậy rộng: 81–98%.

**"Ai xác nhận câu trả lời đúng?"** Nhãn hiện do trợ lý AI gán trước khi chạy hệ thống. Hai thành viên phải gán lại độc lập ít nhất 50 câu và đo độ đồng thuận *(làm trước ngày thuyết trình)*. Nhóm không có chuyên gia nông nghiệp, nên chỉ hỏi những điều văn bản trả lời được.

**"Hệ thống nói được thì nông dân phun có sao không?"** Hệ thống không bao giờ nói "an toàn". Dư lượng còn phụ thuộc liều, thời gian cách ly và thời tiết; các dữ liệu đó nằm ngoài phạm vi.

**"139/139 ca RASFF khớp, tức chính xác 100%?"** Không. Tất cả đều là ca xấu nên chỉ đo được độ nhạy. Với thanh long, gần như mọi chất đều ở ngưỡng nên khớp là hiển nhiên. Chỉ ở ớt con số này mới có ý nghĩa.

## 6. Khung thuyết trình 12 phút

| Phút | Nội dung | Hình cần có |
|---|---|---|
| 0–1 | Lô thanh long bị Hà Lan chặn 8/5/2026 | Ảnh cảnh báo RASFF gốc |
| 1–3 | Hai hệ luật lệch nhau: thanh long 1/43 chất có MRL cao hơn ngưỡng, ớt 22/47 | Biểu đồ cột |
| 3–4 | Paper đi trước dừng ở đâu | Bảng khoảng trống |
| 4–7 | Điểm mới 1 đến 3, dùng ví dụ clothianidin | Hình "Hai ngày, hai bộ luật" ở trang http://127.0.0.1:8765/ky-thuat |
| 7–8 | Câu tự soạn 56/60 nhưng câu thật bịa thuốc 46/74, và cách sửa | Bảng trước và sau khi sửa |
| 8–10 | Demo: "ớt bị thán thư phun thuốc gì", một câu phải hỏi lại, một câu hai thuốc | Web hoặc video |
| 10–11 | RAG 33/60 so với 57/60; bỏ từng phần thì mất gì | Biểu đồ có khoảng tin cậy |
| 11–12 | Hạn chế và hướng tiếp | Một slide |

"1/43" và "22/47" tính trên số chất đã có số MRL, bỏ nhóm chưa rõ và nhóm được EU miễn (thanh long 7 chất, ớt 5 chất).

## 7. Tự kiểm tra

Bạn hiểu đề tài khi trả lời được mà không nhìn tài liệu:

1. Vì sao một câu hỏi cần hai ngày?
2. Tập conformal có 3 tên thì hệ thống làm gì? Có 0 tên thì sao?
3. Vì sao khớp chuỗi thắng ở tên thuốc nhưng thua ở tên bệnh?
4. Thuốc trộn hai hoạt chất, một chất MRL 3,0 và một chất 0,01: nhãn gì?
5. Vì sao tỷ lệ "cho qua nhầm" quan trọng hơn accuracy?

<details><summary>Đáp án</summary>

1. Luật Việt Nam xét lúc phun, EU xét lúc hàng vào thị trường; luật có thể đổi ở giữa.
2. Ba tên thì hỏi người dùng chọn. Không tên nào thì yêu cầu ghi rõ lại.
3. Tên thuốc sai chỉ lệch vài chữ. Tên bệnh vùng miền khác hẳn chữ nhưng cùng nghĩa.
4. Hợp lệ trong nước, rủi ro xuất khẩu, vì lấy chất rủi ro nhất (nếu thuốc có đăng ký cho cây đó).
5. Báo nhầm rủi ro thì tốn công kiểm tra lại. Cho qua nhầm thì mất cả lô hàng.

</details>
