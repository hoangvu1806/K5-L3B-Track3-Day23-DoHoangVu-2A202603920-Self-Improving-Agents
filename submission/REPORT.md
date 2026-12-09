# Báo cáo quyết định

## Điều kiện đo

| Mục | Ghi nhận |
|---|---|
| Mode và model thực dùng | _(điền)_ |
| Lý do chọn ngưỡng trước val | Dùng ngưỡng mẫu của lab. Tăng ròng ít nhất 4/40 cặp (+10 điểm phần trăm), tối đa 2 bài từ đạt thành trượt, 0 hồi quy protected và 0 lỗi nghiêm trọng. Giới hạn mức tăng token ở 20% và yêu cầu smoke 3/3. Báo p-value và khoảng tin cậy 90% để thể hiện độ bất định, với quyết định dựa trên các ngưỡng vận hành đã khóa. |
| Có dùng ứng viên mẫu hoặc sửa tay không | Proposer tạo ứng viên từ `submission/idea.json`. Không dùng ứng viên mẫu hoặc sửa tay snapshot. |

## Bảng từ bằng chứng

Chạy `python run.py report-tables` để sinh bảng sau. Không sửa tay.

<!-- tables:auto -->
| Chỉ số | Kết quả |
|---|---|
| Cấu hình khóa, ứng viên và cụm dev | _(điền)_ |
| Dự đoán, bảng ghép cặp và thống kê | _(điền)_ |
| Token, quyết định và rollback | _(điền)_ |
<!-- /tables:auto -->

## Lập luận

| Mục | Phân tích |
|---|---|
| Mỗi câu thêm vào dựa trên bằng chứng dev nào (task_id, bạn thấy gì) | `dev-chunk-50ce085b3a`, `dev-chunk-5a0b7d48d0` và `dev-chunk-f227677edf` đều yêu cầu từ chối danh sách rỗng và kích thước lô không dương, đồng thời giữ lô lẻ cuối. Ba trace đều qua test công khai nhưng trượt evaluator với nhãn `edge_empty`, nên câu thêm vào nhấn mạnh kiểm tra đầu vào trước khi chia lô. |
| Quyết định là gì, mỗi lý do ứng với ngưỡng nào | _(điền)_ |
| Δpass và Δtoken: dự đoán so với đo thật | _(điền)_ |
| Bài nào đổi đạt/trượt, thuộc nhóm lỗi nào. Nêu ít nhất một bài bị làm hỏng (c), nếu không có ghi c = 0 | _(điền)_ |
| Val còn hạn chế gì (ít mẫu, thiên lệch khi chọn ứng viên) | _(điền)_ |
| Held-out so với val, chưa có thì ghi CHƯA ĐO | _(điền)_ |
| Bước tiếp theo và cách kiểm chứng | _(điền)_ |
