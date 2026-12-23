# Huy • BA* | Kịch bản 05:00

Chỉ đọc chữ sau dấu **ĐỌC:**. Mốc giờ tính từ đầu video, không tính lại khi đổi slide. Các cảnh tự chuyển trong MP4. Đọc BA* là “bê a sao”, A* là “a sao”, STC là “ét tê xê”, BFS là “bê ép ét”, Wavefront là “uâyv-frân”. Đọc thử một lượt và điều chỉnh theo giọng của bạn. Nếu xong sớm, ngắt hơi chờ mốc mới.

## 1. Hai ô còn lại
00:00 | Nhìn hai ô vàng phía trên | ĐỌC: Em là Huy. Trên hình, robot đã đi qua bốn mươi trong số bốn mươi hai ô trống. Hai ô màu vàng vẫn còn ở phía trên. Nhưng từ vị trí hiện tại, robot không thể bước thẳng sang một ô mới.
00:14 | Nhìn chấm đỏ phía dưới | ĐỌC: Vậy robot nên quay lại đâu? Đây là câu hỏi mà thuật toán BA* cần giải quyết.

## 2. Quét theo dải
00:20 | Chấm bắt đầu ở góc dưới trái | ĐỌC: BA* kết hợp hai thao tác: quét để phủ vùng mới và tìm đường để nối các lượt quét. Khác với bài toán trực tuyến ban đầu, nhóm em biết trước bản đồ và yêu cầu robot quay về điểm xuất phát.
00:36 | Dõi theo hai cột bên trái | ĐỌC: Từ góc dưới bên trái, robot ưu tiên ô chưa quét theo thứ tự Bắc, Nam, Đông, rồi Tây. Nó đi lên hết cột đầu, dịch sang phải một ô rồi đi xuống cột thứ hai.
00:49 | Nhìn đoạn đổi hướng | ĐỌC: Cứ như vậy, trong vùng trống, robot tạo ra các dải dài. Khi không còn ô kề để quét mà vẫn còn việc, ta gọi đó là điểm tới hạn.

## 3. Nối bằng A*
01:00 | Từ chấm đỏ đến chấm xanh đậm | ĐỌC: Quay lại ví dụ đầu tiên. Chấm đỏ là nơi bị kẹt. Còn chấm xanh đậm ở hàng trên là một ô đã quét, ngay cạnh vùng màu vàng. Đó là nơi robot có thể bắt đầu quét tiếp.
01:14 | Lần theo đường cam | ĐỌC: Nhóm ưu tiên các ô biên ở góc vùng chưa quét. Với mỗi ứng viên, A* tìm đường trên lưới bốn hướng. Đoạn màu cam trong hình dài sáu bước. Sau đó robot chỉ cần đi sang trái để quét hai ô còn lại.
01:30 | Nhìn công thức f = g + h | ĐỌC: A* cộng số bước đã đi với khoảng cách Manhattan còn lại. Mỗi bước chỉ giảm khoảng cách này nhiều nhất một đơn vị. Vì thế nó là cận dưới, chứ không phải lúc nào cũng là độ dài đường thật.
01:44 | Nhìn dòng cắt tỉa | ĐỌC: Nếu đã có đường dài sáu bước, ta bỏ qua nhánh có cận từ sáu trở lên vì không thể tìm được đường ngắn hơn từ nhánh đó.

## 4. Vì sao không bỏ sót?
01:55 | Ô tâm của lưới 3 × 3 | ĐỌC: Có một tình huống dễ bỏ sót. Robot xuất phát ở tâm rồi quét hết hàng trên. Hàng dưới vẫn nguyên vẹn. Lối duy nhất để đi xuống là quay về tâm, nhưng cả hai ô chéo bên dưới đều chưa quét nên tâm không thỏa điều kiện góc.
02:12 | Dòng dự phòng | ĐỌC: Nếu chỉ xét các góc, robot sẽ dừng sai. Vì thế, khi không tìm được góc phù hợp, nhóm xét mọi ô đã quét còn kề một ô chưa quét. Trong hình, đó chính là ô tâm.
02:25 | Nhìn hai miền và cạnh nối | ĐỌC: Lập luận tổng quát là thế này. Ta chỉ xét miền robot tới được từ điểm xuất phát. Miền đó liên thông, nên nếu còn ô chưa quét, luôn có một cạnh nối phần đã quét với phần chưa quét.
02:39 | Nhấn N trừ một | ĐỌC: Sau khi nối, bước quét kế tiếp loại thêm một ô. Chỉ có N trừ một ô ngoài điểm đầu. Vậy thuật toán dừng, phủ đủ rồi dùng A* quay về.

## 5. Chi phí và kiểm thử
02:50 | Dòng N, K, M | ĐỌC: Với N ô tới được, gọi K là số lần bị kẹt và M là số lần tìm đường nhiều nhất tại một lần kẹt. Trên lưới bốn hướng, mỗi lần chạy A* bằng hàng đợi ưu tiên tốn tối đa bậc N lô ga N.
03:06 | Số một trong công thức | ĐỌC: Số một trong ngoặc tính cả lần trở về, kể cả khi không bị kẹt. Vì cả K và M đều có thể được chặn trên bởi N, ta có cận trên là bậc N mũ ba nhân lô ga N. Đây là cận lỏng.
03:22 | Ô kiểm thử | ĐỌC: Nhóm đối chiếu A* với tìm kiếm theo chiều rộng và kiểm tra đủ hai nghìn ba trăm linh bốn trường hợp lưới ba nhân ba, tính cả các vị trí xuất phát.
03:33 | Hai mốc thời gian | ĐỌC: Lọc biên và cắt tỉa sớm giúp giảm gần hai mươi bảy phần trăm thời gian tính đường trong phép đo riêng. Đường đi không đổi trên ba mươi bản đồ.

## 6. Demo phòng
03:44 | Demo 1 tự phát, quan sát ba robot | ĐỌC: Bây giờ ta so sánh ba thuật toán trên cùng một căn phòng. Đường xanh là bước vào ô mới, đường cam là bước đi lại.
03:53 | Nhìn BA* bên phải | ĐỌC: Các dải quét thẳng giúp BA* ít đổi hướng hơn Wavefront. Tuy nhiên, khi phải quay lui, robot đi thêm một đoạn. Mỗi lần quay chín mươi độ ở đây được tính thêm một giây mô phỏng.
04:05 | Nhìn hàng chỉ số rồi dải kết quả | ĐỌC: Cả ba phủ đủ. So với Wavefront, BA* quay ít hơn năm mươi bảy lượt nhưng đi thêm tám mươi tư bước.

## 7. Demo cửa hẹp
04:13 | Demo 2 tự phát, nhìn khung STC bên trái | ĐỌC: Ở bản đồ thứ hai, STC dừng gần như ngay lập tức. Vùng hồng không phải tường. Đó là các ô bị bỏ sót.
04:22 | So sánh cửa hẹp với hai khung bên phải | ĐỌC: Cửa chỉ rộng một ô nên cây khung trên các khối hai nhân hai hoàn toàn trống không đi qua được. Wavefront và BA* làm việc trên ô đơn, vì vậy vẫn tiếp tục sang phòng bên cạnh.
04:35 | Nhìn 36/806 và dòng kết quả | ĐỌC: STC chỉ phủ ba mươi sáu ô. Hai thuật toán còn lại phủ đủ cả tám trăm linh sáu ô.

## 8. Kết luận
04:42 | Nhìn hai tiêu chí trên slide cuối | ĐỌC: Qua hai ví dụ, trước hết ta cần kiểm tra robot có phủ đủ hay không. Sau đó mới so sánh số bước và số lần quay giữa các hành trình hoàn thành nhiệm vụ.
04:53 | Đọc câu chốt, dừng trước 05:00 | ĐỌC: A* tìm đường ngắn nhất cho từng đoạn nối, nhưng BA* không bảo đảm tối ưu toàn bộ hành trình.