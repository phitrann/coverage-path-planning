# T14 – Lời thoại video Wavefront (Nguyễn Minh Khang)

Sinh bằng `python -m report.make_wavefront_video`; muốn đổi lời thì sửa `SCENES` trong file đó. Video không tiếng, 1920×1080, 30 fps. Đọc mỗi câu khi tới mốc thời gian của nó. "BA sao" là BA*.

## Cảnh 1: Giới thiệu

| Bắt đầu | Lời thoại |
|---|---|
| 0:00 | Em chào thầy cô và các bạn. Em là Nguyễn Minh Khang. Trong phần này, em sẽ trình bày về thuật toán Wavefront. |
| 0:06 | Bài toán của nhóm là cho robot đi qua hết các ô trống trên bản đồ, rồi quay về đúng chỗ xuất phát. Mỗi bước, robot chỉ được sang một trong bốn ô bên cạnh. |
| 0:15 | Em sẽ nói bốn ý: thuật toán chạy thế nào, vì sao nó luôn phủ đủ, độ phức tạp ra sao, và cuối cùng là kết quả khi chạy thử. |

## Cảnh 2: Bước 1: Tính khoảng cách

| Bắt đầu | Lời thoại |
|---|---|
| 0:23 | Để dễ hình dung, em lấy một lưới nhỏ 4 nhân 4. Hai ô đậm là vật cản, còn lại 14 ô trống. Chấm đỏ là robot. Nó xuất phát ở góc trên bên trái, và đây cũng là đích để quay về. |
| 0:34 | Việc đầu tiên là tính xem mỗi ô cách đích bao nhiêu bước. Nhóm em dùng BFS, tức là tìm kiếm theo chiều rộng. Đích là số 0, các ô bên cạnh là 1, rồi tới 2, tới 3. Các con số cứ lan dần ra như một làn sóng, nên thuật toán mới có tên là Wavefront. |
| 0:48 | Lan hết bản đồ thì ô xa nhất là góc dưới bên phải, cách đích 6 bước. |
| 0:53 | Trong bản cài đặt của nhóm, đích trùng luôn với điểm xuất phát, và robot chỉ đi bốn hướng. Nhóm em cũng thêm hai quy tắc: một là khi các ô có khoảng cách bằng nhau, hai là khi robot gặp ngõ cụt. Em sẽ chỉ rõ ngay sau đây. |

## Cảnh 3: Bước 2: Robot đi phủ

| Bắt đầu | Lời thoại |
|---|---|
| 1:06 | Giờ robot bắt đầu đi. Quy tắc rất đơn giản: trong các ô bên cạnh chưa đi qua, chọn ô có số lớn nhất. Ở đây cả hai ô đều là số 1, nên robot xét theo thứ tự bắc, đông, nam, tây, và đi sang đông. |
| 1:17 | Robot cứ thế đi hết hàng trên, rồi xuống cột bên phải, tới ô số 6. |
| 1:22 | Tới đây thì có hai ô cùng là số 4, một ô bên trái và một ô phía trên. Khi bằng nhau, robot ưu tiên đi thẳng để đỡ phải quay. |
| 1:30 | Còn ở ô này, robot có thể đi lên ô số 1, hoặc rẽ sang ô số 3. Nó chọn ô số 3, vì luôn ưu tiên ô xa đích hơn. |
| 1:38 | Đi thêm một bước nữa thì robot bị kẹt. Các ô xung quanh đều đi qua rồi, nhưng vẫn còn sót một ô, là ô viền hồng. |
| 1:45 | Lúc này robot dùng BFS thêm một lần nữa, để tìm đường ngắn nhất tới ô còn sót gần nhất. Nét màu cam là đoạn phải đi lại trên những ô đã phủ. |
| 1:54 | Phủ hết rồi thì robot quay về chỗ xuất phát. Tổng cộng là 16 bước cho 14 ô, và gặp ngõ cụt một lần. |

## Cảnh 4: Vì sao luôn phủ đủ?

| Bắt đầu | Lời thoại |
|---|---|
| 2:01 | Đây là mã giả của thuật toán, đúng những bước em vừa nói. Đầu tiên là tính khoảng cách, sau đó lặp cho tới khi không còn ô nào chưa phủ, rồi cuối cùng quay về. |
| 2:10 | Vậy vì sao thuật toán luôn phủ đủ? Em gọi P là đường đi, và U là tập các ô chưa phủ. Đầu mỗi vòng lặp, P luôn là một đường đi hợp lệ, còn U chứa đúng những ô mà P chưa đi qua. Đây là bất biến của vòng lặp. |
| 2:23 | Sau mỗi vòng, U mất ít nhất một ô. Nếu bên cạnh còn ô chưa phủ thì robot đi vào ô đó. Còn nếu không, vì bản đồ liên thông nên BFS luôn tìm được một ô chưa phủ ở chỗ khác. |
| 2:34 | Lúc đầu U có N trừ 1 ô. Vậy nhiều nhất là sau N trừ 1 vòng thì U rỗng, nghĩa là đã phủ hết. Sau đó robot chỉ việc quay về. |
| 2:42 | Có một điểm cần lưu ý: chứng minh này chỉ bảo đảm phủ đủ, chứ không bảo đảm đường đi là tối ưu. |

## Cảnh 5: Độ phức tạp

| Bắt đầu | Lời thoại |
|---|---|
| 2:48 | Tiếp theo là độ phức tạp. Em gọi N là số ô trống, và D là số lần robot gặp ngõ cụt. Lượt BFS tính khoảng cách tốn O của N, vì mỗi ô có tối đa 4 ô kề. |
| 2:58 | Mỗi bước sang ô bên cạnh thì chỉ tốn thời gian hằng số. Còn mỗi lần gặp ngõ cụt phải chạy lại một lượt BFS, tốn tối đa O của N. |
| 3:07 | Cộng lại, thời gian là O của N nhân 1 cộng D. D luôn nhỏ hơn N, nên trường hợp xấu nhất là O của N bình phương. Còn bộ nhớ là O của N, cộng thêm độ dài đường đi. |
| 3:17 | Nhưng khi chạy thử thì nhanh hơn nhiều, vì BFS dừng ngay khi gặp ô chưa phủ đầu tiên. Nhóm em đo trên 30 bản đồ, tính tổng số ô mà các lượt BFS này phải duyệt. Trung vị chỉ khoảng 1,1 N ở bản đồ phòng, và 1,4 N ở mê cung. |
| 3:31 | Vì vậy, khi vẽ thời gian chạy trên thang log log, hệ số góc chỉ là 1,09 ở phòng và 1,11 ở mê cung, tức là gần như tuyến tính. |

## Cảnh 6: Kết quả thực nghiệm

| Bắt đầu | Lời thoại |
|---|---|
| 3:40 | Bây giờ mình xem Wavefront chạy trên một bản đồ lớn hơn, 32 nhân 32. Nét xanh là đi vào ô mới, còn nét cam là đi lại ô cũ. |
| 3:48 | Mọi người có thể thấy đường đi có nhiều đoạn bậc thang. Lý do là robot bám theo các vòng sóng, nên phải quay khá nhiều. Bù lại, cuối cùng robot phủ đủ cả 808 ô. |
| 3:58 | Bản đồ thứ hai khó hơn, vì các cửa chỉ rộng 1 ô. Bên trái là STC, chỉ phủ được 4,5 phần trăm, còn toàn bộ vùng màu hồng là bị bỏ sót. Bên phải là Wavefront, vẫn phủ đủ 806 ô, nhưng tỷ lệ đi lặp lên tới 22,2 phần trăm. |
| 4:12 | Trên tập bản đồ chính, Wavefront phủ đủ cả 30 bản đồ. Tỷ lệ đi lặp trung vị ở phòng là 5,1 phần trăm. Sang mê cung thì tăng lên 25,4 phần trăm, vì ở đó có nhiều ngõ cụt hơn. |
| 4:24 | Điểm yếu thấy rõ nhất là số lượt quay. Ở bản đồ phòng, Wavefront quay 611 lượt, nhiều nhất trong ba thuật toán, trong khi BA sao chỉ cần 278 lượt. |
| 4:33 | Nhóm em cũng so với lời giải tối ưu trên 10 lưới nhỏ. Wavefront đạt tối ưu ở 8 lưới, còn trường hợp kém nhất thì cao hơn tối ưu 28 phần trăm. |

## Cảnh 7: Kết luận

| Bắt đầu | Lời thoại |
|---|---|
| 4:42 | Tóm lại, điểm mạnh của Wavefront là đơn giản, và luôn phủ đủ bản đồ liên thông, kể cả khi có lối đi chỉ rộng 1 ô. |
| 4:49 | Đổi lại, robot phải quay nhiều ở bản đồ phòng, và đi lặp nhiều ở mê cung. |
| 4:53 | Vì vậy, theo kết quả của nhóm, Wavefront phù hợp nhất với bản đồ dạng mê cung có lối đi hẹp. |
| 4:59 | Phần trình bày của em đến đây là hết. Em cảm ơn thầy cô và các bạn đã lắng nghe. |
