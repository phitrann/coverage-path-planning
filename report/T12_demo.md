# T12 – Lời dẫn và hướng dẫn ghép demo

Chạy `python -m report.make_demo` từ gốc repo với Pillow và FFmpeg (nếu thiếu dùng `uv pip install --target out/tools imageio-ffmpeg`). Đầu ra `out/demo/`: MP4 không tiếng, 1920×1080, 30 fps. Mỗi cảnh chạy 25 giây rồi giữ kết quả 4 giây. Hai cảnh đầu dành cho Huy, cảnh thứ ba tùy chọn cho Phi. Khi ghép, thêm tên người đang trình bày.

## 1_ba_thuat_toan.mp4 — room-32-01

- 00–08 s: Ba robot xuất phát cùng vị trí. Màu xanh là bước vào ô mới, màu cam là bước đi lại. Đồng hồ mô phỏng tính thêm một giây cho mỗi lần quay 90 độ.
- 08–21 s: Hãy so sánh đường quét của BA* với Wavefront. BA* đi thành các dải dài, nhưng khi gặp ngõ cụt, robot phải quay lui để đến vùng chưa quét.
- 21–29 s: Cả ba phủ đủ 808 ô. So với Wavefront, BA* quay ít hơn 57 lượt nhưng đi thêm 84 bước.

## 2_stc_bo_sot.mp4 — raw-8room-32

- 00–08 s: STC dừng rất sớm. Vùng hồng không phải vật cản mà là các ô robot có thể tới nhưng đã bỏ sót.
- 08–21 s: Cửa chỉ rộng một ô, nên không tạo được chuỗi khối hai nhân hai hoàn toàn trống đi qua cửa. Wavefront và BA* di chuyển trên ô đơn nên vẫn qua được.
- 21–29 s: STC chỉ phủ 36 trong 806 ô. Không thể coi đường ngắn hơn là tốt hơn khi còn thiếu 770 ô.

## 3_doi_canh_cay_khung.mp4 — room-32-01

Cùng phủ đủ 808 ô trong 808 bước, thay đổi cây khung giúp giảm từ 139 xuống 111 lượt quay trên bản đồ này. Đây là ví dụ riêng của STC, không phải cải tiến BA*.

Các con số là của từng cảnh, không phải trung vị 30 bản đồ. Thời gian trên màn hình là chi phí di chuyển mô phỏng, không phải runtime Python.