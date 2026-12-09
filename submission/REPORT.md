# Báo cáo quyết định

## Điều kiện đo

| Mục | Ghi nhận |
|---|---|
| Mode và model thực dùng | `mock` từ dev đến release và rollback. Nhật ký ghi model cấu hình `qwen/qwen3-coder-30b-a3b-instruct` và provider `mock` cho toàn bộ lượt gọi. Các phản hồi được mô phỏng cục bộ. |
| Lý do chọn ngưỡng trước val | Dùng ngưỡng mẫu của lab. Tăng ròng ít nhất 4/40 cặp (+10 điểm phần trăm), tối đa 2 bài từ đạt thành trượt, 0 hồi quy protected và 0 lỗi nghiêm trọng. Giới hạn mức tăng token ở 20% và yêu cầu smoke 3/3. Báo p-value và khoảng tin cậy 90% để thể hiện độ bất định, với quyết định dựa trên các ngưỡng vận hành đã khóa. |
| Có dùng ứng viên mẫu hoặc sửa tay không | Proposer tạo ứng viên từ `submission/idea.json`. Không dùng ứng viên mẫu hoặc sửa tay snapshot. |

## Bảng từ bằng chứng

Chạy `python run.py report-tables` để sinh bảng sau. Không sửa tay.

<!-- tables:auto -->
| Chỉ số | Kết quả |
|---|---|
| Ứng viên | v1 |
| Tệp thay đổi | system_prompt.md |
| SHA-256 cấu hình v0 | 964ede15b100d6215f1234a16d2165c93deacaf6119de153417ed8f2e63e973c |
| SHA-256 cấu hình ứng viên | acea980f50b8ce69c2d09a00596e0bc58d6a9763a5103ce3b5afc5610f447d45 |
| Cụm dev | chunk:edge_empty (3), dedupe:edge_order (3), moving_average:edge_window (3) |
| Dự đoán Δpass | 5 pp |
| Dự đoán Δtoken | 5 % |
| Cùng đạt / cải thiện b / hồi quy c / cùng trượt | 19 / 10 / 1 / 10 |
| Hồi quy protected | 0 |
| Δpass | 22,50 pp |
| McNemar exact p | 0,0117 |
| Khoảng tin cậy 90 % | 10,00 đến 35,00 pp |
| Δtoken | 8,06 % |
| Quyết định | ACCEPT |
| Rollback | v0, smoke 3/3 |
<!-- /tables:auto -->

## Lập luận

| Mục | Phân tích |
|---|---|
| Mỗi câu thêm vào dựa trên bằng chứng dev nào (task_id, bạn thấy gì) | `dev-chunk-50ce085b3a`, `dev-chunk-5a0b7d48d0` và `dev-chunk-f227677edf` đều yêu cầu từ chối danh sách rỗng và kích thước lô không dương, đồng thời giữ lô lẻ cuối. Ba trace đều qua test công khai nhưng trượt evaluator với nhãn `edge_empty`, nên câu thêm vào nhấn mạnh kiểm tra đầu vào trước khi chia lô. |
| Quyết định là gì, mỗi lý do ứng với ngưỡng nào | `ACCEPT`. Tăng ròng 9 bài (ngưỡng tối thiểu 4), có 1 bài trượt lại (tối đa 2), 0 hồi quy protected, 0 lỗi nghiêm trọng và token tăng 8,06% (tối đa 20%). Gate báo p = 0,0117 và khoảng tin cậy 90% từ +10 đến +35 điểm phần trăm để diễn giải kết quả. Theo PREREG, quyết định dựa trên các ngưỡng vận hành. Phát hành qua smoke 3/3. Diễn tập đưa `ACTIVE` về `v0`, khớp checksum state và chặn snapshot không tương thích. |
| Δpass và Δtoken: dự đoán so với đo thật | Dự đoán tăng 5 điểm phần trăm. Kết quả `v0` đạt 20/40 và `v1` đạt 29/40, tăng 22,5 điểm phần trăm, cao hơn dự đoán 17,5 điểm phần trăm. Token trung bình tăng từ 466,55 lên 504,15 mỗi bài, tương đương 8,06%, cao hơn dự đoán 5% khoảng 3,06 điểm phần trăm. |
| Bài nào đổi đạt/trượt, thuộc nhóm lỗi nào. Nêu ít nhất một bài bị làm hỏng (c), nếu không có ghi c = 0 | 5 bài `chunk` từ trượt thành đạt. Mỗi nhóm `merge_config`, `normalize_name`, `paginate`, `parse_ts` và `round_money` có thêm 1 bài đạt. `val-round-money-5f2bccfabe` từ đạt thành trượt với nhãn `edge_rounding` và không thuộc nhóm protected. Cải thiện ở các nhóm ngoài `chunk` và hồi quy về làm tròn là các quan sát cần kiểm lại trên dữ liệu độc lập. |
| Val còn hạn chế gì (ít mẫu, thiên lệch khi chọn ứng viên) | 40 cặp chỉ có 11 cặp đổi kết quả, nên vài bài đổi chiều có thể làm mức tăng ròng thay đổi đáng kể. Dữ liệu tổng hợp và phản hồi mock giới hạn khả năng suy rộng. Ứng viên được chọn để xử lý một cụm nổi bật trên dev. Nếu thử nhiều ứng viên rồi lấy bản có điểm val cao nhất, ước lượng val sẽ thiên về bản gặp may trên tập này. |
| Held-out so với val, chưa có thì ghi CHƯA ĐO | **CHƯA ĐO**. Giảng viên có thể chạy cả `v0` và ứng viên đã khóa theo `results/FREEZE.json`, rồi so mức tăng ròng, hồi quy và token với val. |
| Bước tiếp theo và cách kiểm chứng | Giữ nguyên ứng viên đã khóa để đo held-out theo cùng cách ghép cặp. Kiểm xem lợi ích ở `chunk` và hồi quy `edge_rounding` có lặp lại hay không. Nếu một vòng sau trả `REJECT`, giữ `v0`, ghi ngưỡng bị vi phạm và mở thí nghiệm mới với ngưỡng chốt trước cùng tập kiểm chứng độc lập. |

## Tái lập và phần mở rộng

CP0 chạy đạt trong container Linux với Python 3.12.16. Kết quả, cờ lỗi và nhãn lỗi của cả 20 bài dev khớp lượt Windows ban đầu. Chạy lại hai nhánh val từ cache trong bản sao cho cùng kết quả, cờ lỗi và nhãn lỗi ở cả 80 dòng, với 0 token và cùng quyết định `ACCEPT`. Báo cáo gate và trace core vẫn là số liệu của lượt mock gốc.

- **S1.** Lượt đầu giữ nguyên 2/6 trước và sau TTL. Trong lượt khảo sát thêm với lời nhắc nền yêu cầu bám sát đề, hai bài về đầu vào rỗng đổi từ trượt thành đạt sau khi ghi nhớ hết hạn, nâng kết quả từ 3/6 lên 5/6. [Bằng chứng S1](../results/s1_memory.json)
- **S2.** Chọn bản tốt nhất trong 5 lời nhắc theo `val`. Bản được chọn đạt 27/40 trên `val` và 14/20 trên `val_b`, cùng tập mà `v0` đạt 7/20. Lượt thực nghiệm này không có sụt điểm. Mô phỏng riêng với năm ứng viên có cùng tỷ lệ thật 60% cho tỷ lệ cao nhất trung bình 69,01%. [Bằng chứng S2](../results/s2_search.json)
- **S5.** Docker và subprocess cùng qua fixture và khớp trạng thái đạt, timeout và lỗi. [Bằng chứng S5](../results/s5_sandbox.json)
- **S6.** Ba lượt mock với cache mới đều đạt 29/40. `pass@3` và `pass^3` cùng bằng 72,5%. Chuỗi minh họa phát cảnh báo tuần 3 và 4 tại ngưỡng 85%. [Bằng chứng S6](../results/s6_reliability.json)
