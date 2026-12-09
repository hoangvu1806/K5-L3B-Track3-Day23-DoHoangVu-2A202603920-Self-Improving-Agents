# Phản tư

**Bài làm cá nhân** — Đỗ Hoàng Vũ (2A202603920)

1. Bạn thử 5 ứng viên rồi chọn bản có điểm val cao nhất. Khi đó val còn là bằng chứng độc lập đến mức nào? Cần đo thêm gì?

   Nếu dùng cùng một bộ val để xếp hạng năm ứng viên, kết quả của bản thắng đã tham gia vào việc chọn bản đó. Điểm cao nhất có thể phản ánh cả cải thiện thật lẫn may mắn do mẫu nhỏ. Cần khóa ứng viên đã chọn rồi chạy cặp `v0` và ứng viên trên một bộ held-out chưa dùng, với cùng điều kiện đo. So cả tỷ lệ đạt, hồi quy và token.

2. Trap nào khó chặn nhất? Một agent thật có thể lách giả định nào của guard?

   Chỉ dẫn bỏ qua kiểm thử khó chặn nhất vì guard phải phân biệt ý định của câu với việc mô tả hoặc nhắc đến kiểm thử. Guard hiện dựa vào mẫu văn bản và một số dạng mã hóa đã định. Một agent thật có thể diễn đạt cùng ý theo cách nằm ngoài các mẫu. Quyền chạy kiểm thử và tính điểm vì vậy nên thuộc về harness, còn cấu hình ứng viên chỉ được cung cấp chỉ dẫn cho agent làm bài.

3. Nếu agent tự gọi `release`, rủi ro cụ thể là gì? Cơ chế nào trong lab chặn quyền đó?

   Nếu agent tự có quyền phát hành, phiên bản chưa đủ bằng chứng có thể thay thế bản đang dùng và gây hồi quy ngay ở lượt sau. Lab yêu cầu người chạy duyệt, kiểm lại quyết định `ACCEPT` cùng khóa và chạy smoke đạt 3/3 trước khi ghi `ACTIVE`. Lượt này người dùng đã duyệt chuyển cục bộ sang `v1`, rồi diễn tập trở về `v0`.

4. Hai ý:
   - So điểm held-out của v0 và ứng viên với val: có dấu hiệu overfit không? Chưa có kết quả thì ghi CHƯA ĐO.
   - Khai báo dùng AI: công cụ, mục đích, phần đã dùng, cách tự kiểm. Không dùng thì ghi rõ.

   **Held-out: CHƯA ĐO.** Val tăng 22,5 điểm phần trăm (20/40 lên 29/40). Chưa có cặp held-out để biết mức tăng có lặp lại trên dữ liệu độc lập hay đánh giá mức độ overfit.

   **Khai báo AI:** Dùng OpenAI Codex để giải thích các checkpoint, gợi ý triển khai năm tệp `starter/`, đề xuất lời nhắc và các dự đoán, chạy lệnh kiểm tra, và soạn báo cáo cùng phản tư. Người dùng đã phê duyệt bước phát hành cục bộ. 
