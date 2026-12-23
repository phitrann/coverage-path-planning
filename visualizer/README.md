# Huy – demo Pygame cho phần BA*

Trên máy Huy: mở `C:\Users\USER\Desktop\GTNC_le_hong_trang\coverage-path-planning\run_demo.bat`. Trên máy khác, từ gốc repo dùng Python 3.11, chạy `python -m pip install -r requirements-visualizer.txt` rồi `python -m visualizer`. Thư viện này chỉ phục vụ cửa sổ demo. Không cần Pillow hay FFmpeg.

## Quay thay slide 6 và 7 (03:44–04:42)

Bấm F11 để toàn màn hình. Bắt đầu ghi cửa sổ Pygame kèm micro, nhấn **D** khi bắt đầu nói. Hai bản đồ tự chạy theo đồng hồ 25 giây và giữ kết quả 4 giây mỗi bản đồ. Không nhấn thêm phím trong 58 giây này. Cắt phần chờ đầu và cuối rồi ghép trước slide 8. Ứng dụng không tự ghi âm hay ghi màn hình.

| Từ lúc bấm D | Mốc bài | Nhìn vào | Lời đọc gợi ý |
|---|---|---|---|
| 00:00 | 03:44 | Ba lưới | Em chạy ba thuật toán trên cùng một bản đồ phòng. Đường xanh là bước vào ô mới, đường cam là bước đi lại. |
| 00:09 | 03:53 | Khung BA* bên phải | BA* quét thành những dải thẳng. Khi bị kẹt, robot phải quay lại để tìm nơi quét tiếp. Đồng hồ chung tính một giây mỗi bước, cộng một giây mỗi lần quay chín mươi độ. |
| 00:21 | 04:05 | Dòng Bước và Quay | Cả ba phủ đủ. So với Wavefront, BA* quay ít hơn năm mươi bảy lượt, nhưng đi thêm tám mươi tư bước. |
| 00:29 | 04:13 | Tự đổi sang cửa hẹp | Ở bản đồ thứ hai, STC dừng rất sớm. Màu hồng bên trái là những ô robot có thể đến nhưng STC bỏ sót. |
| 00:38 | 04:22 | Cửa rộng một ô | Cửa quá hẹp để tạo chuỗi khối hai nhân hai hoàn toàn trống. Do đó cây khung không đi qua được cửa. Trong khi đó, Wavefront và BA* di chuyển trên ô đơn nên vẫn tiếp tục sang phòng bên cạnh. |
| 00:51 | 04:35 | Ba giá trị độ phủ | STC chỉ phủ ba mươi sáu ô. Hai thuật toán còn lại phủ đủ tám trăm linh sáu ô. |
| 00:58 | 04:42 | Chuyển về slide 8 | Kết thúc phần Pygame. Đọc kết luận theo kịch bản slide. |

## Thao tác tự do (không cần quay nếu đã nói lý thuyết)

- **1, 2, 3:** phòng, cửa hẹp, mê cung. **[ / ]** lần lượt duyệt đủ 36 bản đồ và 2 ví dụ. Đổi bản đồ đặt lại tốc độ và dừng ở đầu.
- **Space:** chạy/dừng. **R:** về đầu. **← / →:** lùi/tiến một mốc chuyển động chung hoặc một sự kiện. **+ / −:** đổi tốc độ. Nhấp thanh tiến độ để tua. **End:** kết quả. **Esc:** thoát. Thao tác điều khiển thủ công sẽ thoát chế độ D.
- **4 → N → N:** dừng tại điểm tới hạn, còn hai ô chưa quét trên lưới 6×8. **→** hiện ứng viên. **→** một lần nữa để vào A*. Bấm tiếp để xem g, h, f. Chấm đỏ là robot, vòng xanh là nút A* đang lấy khỏi hàng đợi. Robot chưa đi khi A* đang tính. **N** qua pha tiếp theo.
- **5:** chạy ví dụ 3×3 từ đầu. **F:** nhảy thẳng đến lần dùng phương án dự phòng ở tâm. Bấm **Space** để xem robot tiếp tục phủ hàng cuối.

Chương trình tính đường bằng chính các planner khi nạp bản đồ rồi phát lại theo chi phí di chuyển, không phát MP4. Số ms là thời gian đo một lần gọi planner, không gồm vẽ, không thay benchmark. Phần trăm đi lại tạm tính trên các ô đã đi qua; lúc về đích loại ô đóng tour như bộ đo chung. Hai lưới nhỏ phát lại bản ghi sự kiện thực của BA* (kể cả quá trình A* chọn điểm quay lui), không dùng để đo tốc độ. Ô xám nhạt ngoài miền tới được không tính vào độ phủ.