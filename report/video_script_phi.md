# Kịch bản thuyết trình phần của Phi (Mục tiêu: 7 phút / tổng 22 phút)

> **Checklist bắt buộc theo Mục 5.4 & 6.1 của đề:**
> - [ ] Luôn hiển thị nhãn tên **`Trần Hoàng Anh Phi – 2670350`** ở góc màn hình trong suốt 7 phút trình bày.
> - [ ] Tự giải thích rõ **mã nguồn**, **chứng minh tính khả chấp** và **độ phức tạp** của Exact A* Solver (không chỉ đọc lại bảng số liệu).
> - [ ] Ghi âm rõ, độ phân giải 1080p, xuất định dạng `.mp4` gửi Tấn ghép trước **12:00 ngày 24/12/2026**.

---

## Phân bổ thời lượng (7:00)

| Mốc | Thời lượng | Nội dung chính | Hình ảnh / Slide hiển thị |
|---|---|---|---|
| **0:00 – 1:15** | 1p15s | Bài toán Grid-based CCPP, câu hỏi nghiên cứu `room` vs `maze`, 6 metric chuẩn và hàm mục tiêu $J_\lambda = L + \lambda T_{90}$ | Slide bìa có tên Phi → Slide mô hình lưới 4 hướng + công thức $T_{\text{exec}}, E, J_\lambda$ |
| **1:15 – 3:30** | 2p15s | **Đóng góp giải thuật lõi — Exact A* Solver (`ccpp/exact.py`)**: không gian trạng thái `(ô, hướng, bitmask)`, trực quan chứng minh tính khả chấp ($L_{\text{LB}}$ MST 3 đoạn + $T_{\text{LB}}$ trên vòng $C_4$), độ phức tạp $O(N \cdot 2^N)$ và kết quả giảm 60×–95× số node so với Dijkstra | `exact_expansions.png` + `path_square-16.png` + mã giả `Algorithm 1` / snippet `ccpp/exact.py` |
| **3:30 – 4:45** | 1p15s | **Thiết kế thực nghiệm MovingAI**: lý do tách `tuning` vs `report` (không rò rỉ dữ liệu), 30 ca tinh chỉnh $2\times 2$ + 6 ca `partial_block` cắt thô, tách lượt đo `tracemalloc` khỏi `perf_counter_ns`, kiểm định Wilcoxon | Bảng 4 manifest (`PROVENANCE.md`) + sơ đồ pipeline `ccpp.pipeline` |
| **4:45 – 6:30** | 1p45s | **Phân tích kết quả & trade-off (`T11`)**: đối chiếu 6 metric trên `room` vs `maze`, ngưỡng đảo chiều $\lambda^*$, độ dốc thực nghiệm log–log vs lý thuyết, thất bại phủ thiếu của STC trên `partial_block`, và đối chiếu paper (Viet et al. 2013, TMSTC* 2023) | Bảng 6 metric + `sensitivity_lambda.png` + `runtime_loglog.png` + `path_raw-8room-32.png` + kết quả Wilcoxon |
| **6:30 – 7:00** | 30s | **Kết luận & giới hạn**: chọn thuật toán nào theo cấu trúc map và $\lambda$, giới hạn của mô hình chi phí tuyến tính và bước chuyển sang phần kết / demo | Slide tóm tắt 3 kết luận chính |

---

## Ý nói trọng tâm cho từng đoạn (nói tự nhiên, không đọc thuộc lòng)

### 1. Mở đầu & Mô hình hóa (0:00 – 1:15)
- Chào cô, em là **Trần Hoàng Anh Phi**; em phụ trách phần mô hình hóa bài toán, thiết kế thực nghiệm, bộ giải tối ưu chính xác Exact A* và phân tích so sánh kết quả.
- Trong CCPP trên lưới 2D, chỉ tối ưu độ dài $L$ là chưa đủ vì mỗi lần rẽ $90^\circ$ hay quay đầu $180^\circ$ làm robot giảm tốc và tốn năng lượng; do đó nhóm đánh giá đồng thời đủ **6 metric chuẩn**: coverage, độ dài, số đơn vị quay $90^\circ$, overlap, thời gian hoàn thành/năng lượng, và runtime kèm bộ nhớ đỉnh, dưới hàm mục tiêu $J_\lambda = L + \lambda T_{90}$.
- Quy ước công bằng xuyên suốt: cùng điểm xuất phát, tour khép kín quay về `start` (khớp STC), và **chỉ so sánh độ dài/lượt quay trên các bản đồ mà tất cả thuật toán cùng phủ đủ 100%**, tách riêng các ca phủ thiếu để phân tích giới hạn.

### 2. Exact A* Solver & Chứng minh tính khả chấp (1:15 – 3:30)
- Để đo *optimality gap* trên lưới nhỏ mà không bị bùng nổ trạng thái như Dijkstra thuần (`<= 12` ô), em cài bộ giải **Exact A*** trên trạng thái nén bitmask `(u, heading, covered_mask)` kích thước tối đa $O(N \cdot 2^N)$.
- **Chứng minh trực quan tính khả chấp (không vượt chi phí thật):**
  - Với phần số bước: mọi đường đi hoàn thiện từ $u$ qua tập ô chưa phủ $U$ rồi về $s$ luôn tách thành 3 đoạn thời gian rời nhau: từ $u$ vào ô đầu tiên của $U$ ($\ge \min_{w\in U}\mathrm{dist}(u,w)$), nối toàn bộ các ô trong $U$ ($\ge \mathrm{MST}(U)$ do bất đẳng thức tam giác, được memoize theo bitmask $U$ để tra trong $O(1)$), và từ ô cuối của $U$ quay về $s$ ($\ge \min_{w\in U}\mathrm{dist}(w,s)$).
  - Với phần lượt quay: từ bounding box của $U \cup \{u, s\}$, ta suy ra tập hướng chính $D_{\text{req}}$ bắt buộc phải đi qua; vì hàm quay $\tau$ là khoảng cách trên đồ thị vòng 4 đỉnh $C_4$, đường đi ngắn nhất trên $C_4$ phủ $D_{\text{req}}$ là cận dưới chặt cho tổng lượt quay. Khi $U = \emptyset$, dùng luôn chi phí quay về `start` chính xác từ Dijkstra ngược.
- **Bằng chứng thực nghiệm (`exact_expansions.png`):** Kiểm chứng cạn trên cả 32 lưới $2\times 3$ và mọi $\lambda \in \{0,1,2,5\}$ đều cho đúng nghiệm bằng Dijkstra; số trạng thái mở rộng giảm **18×** ở lưới $3\times 3$, **60×** ở $3\times 4$, và **94,65×** ở phòng chữ L 12 ô; nhờ đó giải được lưới **$4\times 4$ (16 ô, >4 triệu trạng thái) tìm đúng $J_1^* = 23$ chỉ sau 142 node trong 2,66 ms**.

### 3. Thiết kế thực nghiệm MovingAI (3:30 – 4:45)
- Toàn bộ bản đồ lấy từ Moving AI Lab (Sturtevant 2012), lưu nguyên gốc kèm SHA-256 trong `data/movingai/PROVENANCE.md` và tách tuyệt đối nguồn: `*_001`/`*-1` chỉ dùng để chỉnh tham số (`tuning.json`), `*_000`/`*-0` dùng cho báo cáo (`report.json`, 30 ca cỡ 32–64–128).
- Giải thích ngắn lý do có 2 bộ báo cáo: `report.json` tinh chỉnh $2\times 2$ bảo toàn cấu trúc phòng/mê cung để cả STC, Wavefront, BA* cùng đạt 100% coverage phục vụ kiểm định cặp **Wilcoxon signed-rank**; còn `partial_block.json` cắt thô giữ nguyên cửa 1 ô và hành lang hẹp để thấy rõ trường hợp STC chỉ phủ được tối đa 0%–88,8% tùy bản đồ (cận trên tính từ bản đồ; thay bằng số đo sau T11) trong khi Wavefront và BA* vẫn phủ 100%.
- Nêu kỷ luật đo: tách lượt đo `tracemalloc` khỏi `perf_counter_ns()` để không nhiễu runtime, cố định seed, chạy $\ge 30$ lần với biến thể ngẫu nhiên và báo `median ± IQR`.

### 4. Kết quả, Trade-off & Kết luận (4:45 – 7:00)
- *(Điền số thực sau khi chạy `T11` ngày 23/12)*:
  - Chỉ vào **1 bản đồ phòng** và **1 bản đồ mê cung** nơi thứ hạng theo độ dài $L$ và theo số lượt quay $T_{90}$ khác nhau, nối sang đồ thị `sensitivity_lambda.png` chỉ ra ngưỡng đảo chiều $\lambda^*$.
  - Báo kết quả **Wilcoxon $p$-value**, hệ số góc thực nghiệm $b$ trên `runtime_loglog.png` (so với cận lý thuyết $O(N)$), điểm nghẽn từ `cProfile`, bộ nhớ đỉnh và đối chiếu xu hướng giảm lượt quay với paper Viet et al. (2013) & TMSTC* (2023).
  - Kết luận ngắn: khi nào nên chọn STC (+ tối ưu cây khung), khi nào chọn BA* hoặc Wavefront, và giới hạn của mô hình chi phí tuyến tính so với động học thực tế (gia tốc liên tục, bán kính quay).
