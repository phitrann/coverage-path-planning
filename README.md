# GTNC Topic 6 – Grid coverage

So sánh STC, Wavefront và BA* theo coverage, độ dài, số lần quay, overlap và runtime trên lưới. Repo có sẵn runner và lời giải tối ưu cho các map nhỏ để nhóm kiểm tra kết quả của từng thuật toán.

## Chạy thử

Cần Python 3.9 trở lên. Runner dùng thư viện chuẩn.

```sh
python3 -m unittest discover -s tests -v
python3 -m ccpp.run --pilot --out out/pilot --repeats 3 --save-paths
python3 -m ccpp.plot_runtime out/pilot/summary.csv out/pilot/runtime.svg --title 'Pilot tổng hợp – DFS tham chiếu'
```

Pilot dùng 10 map tổng hợp và một DFS tham chiếu để kiểm tra pipeline. Kết quả trên map vuông 2×2 tính được bằng tay. Tour tối ưu có 4 bước và 3 lần quay 90°, chi phí 7. DFS tham chiếu đi 6 bước, có 6 đơn vị quay và chi phí 12, tức gap 71,4% với chi phí mặc định. Dùng pilot để thử tích hợp và chuẩn bị demo.

## Ghép thuật toán của nhóm

| Người | Module gợi ý | Đầu ra |
|---|---|---|
| Huy | `stc.py` | STC và biến thể giảm số lần quay |
| Khang | `wavefront.py` | Wavefront và đối chiếu phép đo |
| Tấn | `ba_star.py` | BA* và demo |
| Phi | `ccpp/` | Runner, solver tối ưu, thiết kế thực nghiệm và tổng hợp |

Từ thư mục gốc, mỗi module cung cấp `plan(grid, start)`. `grid.rows` là tuple các dòng gồm `.` và `#`. Hàm `grid.neighbors(cell)` trả hàng xóm đi được theo bốn hướng. `start` và từng bước có tọa độ `(hàng, cột)` tính từ 0. Đường đi bắt đầu và kết thúc tại `start`. Mỗi bước di chuyển sang đúng một ô kề.

```sh
python3 -m ccpp.run --pilot --out out/integration \
  --planner STC=stc:plan \
  --planner Wavefront=wavefront:plan \
  --planner 'BA*=ba_star:plan'
```

Chạy bất kỳ module nào đã sẵn sàng bằng một đối số `--planner`. Phần output vẫn tách riêng ca phủ đủ, ca phủ thiếu và ca lỗi.

## Chạy benchmark

Tải map [Room](https://movingai.com/benchmarks/room/index.html) và [Maze](https://movingai.com/benchmarks/maze/index.html). Mỗi case trong manifest JSON có `name`, `family`, `start` và `map` hoặc `rows`. Đường dẫn `map` tính từ manifest. `crop` là tùy chọn, theo thứ tự `[top, left, height, width]`. Điểm xuất phát tính trên lưới sau khi crop. Giữ thông tin map gốc và tọa độ crop để chạy lại. Mẫu dưới đây chạy được ngay bằng `rows`.

```json
[
  {"name": "square-4", "family": "tiny", "rows": ["..", ".."], "start": [0, 0]}
]
```

```sh
python3 -m ccpp.run --cases benchmark.json --out out/benchmark --repeats 3 \
  --planner STC=stc:plan \
  --planner Wavefront=wavefront:plan \
  --planner 'BA*=ba_star:plan'
python3 -m ccpp.plot_runtime out/benchmark/summary.csv out/benchmark/runtime.svg
```

- `runs.csv` lưu từng lần chạy, seed, trạng thái và lý do lỗi. `summary.csv` lưu số ca phủ đủ, phủ thiếu và lỗi, cùng median theo từng case. `environment.json` ghi cấu hình chạy.
- Thêm `--save-paths` trên các case demo để xuất map và đường đi đầu tiên hợp lệ của mỗi thuật toán. Map nhỏ có cả đường đi tối ưu.
- Chốt chung map và điểm xuất phát. Chạy ba baseline ngay sau kiểm thử tích hợp. Có thể chạy tính gap và ablation STC song song. Tách map chỉnh tham số khỏi tập báo cáo, và dùng cùng danh sách case cho mọi phương pháp.
- Nếu có lựa chọn ngẫu nhiên, dùng seed được runner đặt qua `random` của Python, chạy tối thiểu 30 lần mỗi instance theo đề và báo cáo median cùng IQR. Chỉ dùng kiểm định trên các quan sát độc lập phù hợp, chẳng hạn Wilcoxon trên chênh lệch của cùng các map báo cáo. Số lần đo lại runtime trên cùng một map phản ánh nhiễu đo.
- Dùng `python3 -m cProfile -s cumulative -m ccpp.run ...` trong một lượt riêng để tìm phần tốn thời gian. Khi báo cáo runtime, ghi cấu hình máy và lấy số đo từ lượt chạy bình thường.

## Quy ước đo và lời giải tối ưu

Coverage lấy số ô đã đi qua chia cho số ô trống đi tới được từ start trên lưới gốc của case. Overlap là số lượt thăm lặp chia cho tổng lượt thăm, bỏ bản ghi start ở bước quay về cuối cùng. Một lần quay đầu tính hai đơn vị 90°. Hướng ban đầu tự do. Hướng sau khi trở lại start cũng tự do. Runtime đo từ lúc gọi planner tới khi thu được đường đi, trước validation.

Khi so sánh độ dài và số lần quay, đối chiếu trên cùng các instance có coverage 100% cho mọi thuật toán được so sánh. Báo cáo coverage và số ca phủ thiếu trên toàn bộ tập để thấy thất bại của từng phương pháp.

Chi phí gap là `số bước + trọng số quay × số lần quay 90°`, mặc định trọng số 1. Dijkstra duyệt trạng thái gồm ô hiện tại, hướng vừa di chuyển và bitmask ô đã phủ. Thuật toán dừng khi lấy khỏi hàng đợi một trạng thái đã phủ đủ và ở start. Mỗi cạnh có chi phí dương, nên đường đi tìm được tối ưu theo chi phí đã chọn. Với `n` ô tới được, không gian trạng thái có cận `O(n × 2^n)`. Mỗi trạng thái có tối đa 4 cạnh. Solver chạy trên các case có tối đa 12 ô, và gap dành cho các đường đi hợp lệ phủ đủ. Dùng chung điều kiện đầu, cuối và trọng số cho mọi phương pháp.

Định dạng map được mô tả tại [Moving AI Lab](https://movingai.com/benchmarks/formats.html). Khi dùng dữ liệu MovingAI trong báo cáo, trích Nathan R. Sturtevant, *Benchmarks for Grid-Based Pathfinding*, 2012.

Bản khởi đầu runner, solver và tài liệu có hỗ trợ của Codex. Ghi phạm vi hỗ trợ AI trong báo cáo theo hướng dẫn môn học.
