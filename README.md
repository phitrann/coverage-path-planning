# GTNC Topic 6 – Grid Coverage Path Planning

So sánh **STC**, **Wavefront** và **BA*** theo đủ 6 metric CCPP chuẩn (**coverage**, **độ dài**, **số lần quay**, **overlap**, **thời gian hoàn thành / năng lượng**, **runtime**) kèm **peak memory**, **optimality gap** bằng **exact A* solver** (admissible lower bound), kiểm định phi tham số (**Wilcoxon / Mann–Whitney**) và phân tích độ nhạy theo trọng số quay $\lambda$.

## Yêu cầu môi trường

- **Python 3.10+** (đã kiểm chứng trên `Python 3.12.14`; bộ kiểm thử cũng đạt trên 3.10). Kiểm tra bằng `python3 --version` trước khi chạy: `python3` có sẵn trên macOS có thể là 3.9 và sẽ báo `TypeError` khi nạp `stc_turns.py`. Khi đó tạo môi trường mới, ví dụ `uv venv -p 3.12 && source .venv/bin/activate`.
- Toàn bộ lõi benchmark, solver tối ưu A*/Dijkstra, kiểm định thống kê và xuất biểu đồ SVG chỉ dùng **thư viện chuẩn Python** (xem `requirements.txt`, không cần cài thêm package ngoài).

## Chạy nhanh & kiểm thử

```sh
python3 -m unittest discover -s tests -v
python3 -m ccpp.run --pilot --out out/pilot --repeats 3 --save-paths
python3 -m ccpp.analyze out/pilot/summary.csv --out out/pilot/analysis
python3 -m ccpp.plot_runtime out/pilot/summary.csv out/pilot/runtime.svg --title 'Pilot tổng hợp – DFS tham chiếu'
python3 -m ccpp.plot_paths out/pilot/paths.json --case narrow-door-9 --out out/pilot/narrow-door-9.svg
```

## Ghép thuật toán của nhóm

| Người | Module gợi ý | Đầu ra |
|---|---|---|
| Huy | `ba_star.py` | BA* và demo |
| Khang | `wavefront.py` | Wavefront và đối chiếu phép đo |
| Tấn | `stc.py` | STC |
| Phi | `ccpp/`, `stc_turns.py` | STC giảm số lần quay (đổi cạnh cây khung), runner, exact A* solver, thiết kế thực nghiệm, phân tích thống kê và tổng hợp |

Từ thư mục gốc, mỗi module cung cấp hàm `plan(grid, start)`:
- `grid.rows` là `tuple[str, ...]` gồm `.` (trống) và `#` (vật cản); `grid.neighbors(cell)` trả các ô kề 4 hướng đi được.
- `start` và mỗi bước có tọa độ `(row, col)` tính từ 0; đường đi bắt đầu và kết thúc tại `start`, mỗi bước đi đúng 1 ô kề 4 hướng.

```sh
python3 -m ccpp.pipeline --out out/final --repeats 25 \
  --planner STC=stc:plan \
  --planner Wavefront=wavefront:plan \
  --planner 'BA*=ba_star:plan'
```

Lệnh `ccpp.pipeline` trên chạy trọn gói 1 bước: đối chứng Exact A* vs Dijkstra (`tiny_exact.json`), tập báo cáo chính 30 ca (`report.json`), tập phủ thiếu (`partial_block.json`), tập không tinh chỉnh (`unrefined.json`), kiểm định Wilcoxon + độ nhạy $\lambda$ + độ dốc log–log, xuất toàn bộ hình SVG (và tự chuyển sang PDF/PNG nếu máy có `rsvg-convert`), chạy `cProfile` tách riêng trên `tuning.json`, và sinh sẵn 5 bảng LaTeX `booktabs` trong `out/final/latex_tables/`.

Hoặc chạy riêng từng bước:

```sh
python3 -m ccpp.run --cases manifests/report.json --out out/report --repeats 25 \
  --planner STC=stc:plan \
  --planner Wavefront=wavefront:plan \
  --planner 'BA*=ba_star:plan'
python3 -m ccpp.analyze out/report/summary.csv --out out/report/analysis
python3 -m ccpp.plot_runtime out/report/summary.csv out/report/runtime.svg
```

Chạy riêng từng module ngay khi có bằng một cờ `--planner`. Nếu thuật toán có yếu tố ngẫu nhiên (như STC đổi cạnh ngẫu nhiên), dùng `--repeats 30` (theo quy chuẩn thực nghiệm) và chỉ dùng `random` chuẩn của Python (runner tự đặt seed theo từng lần chạy).

### Viết lại một thuật toán và so với bản hiện có

Viết bản mới vào file riêng, ví dụ `wavefront_new.py` có hàm `plan(grid, start)`, rồi chạy cả hai bản trên cùng 30 bản đồ (khoảng 3 giây):

```sh
python3 -m ccpp.run --cases manifests/report.json --out out/so_sanh --repeats 1 \
  --no-memory --exact-method none --planner cu=wavefront:plan --planner moi=wavefront_new:plan
python3 -m ccpp.analyze out/so_sanh/summary.csv --out out/so_sanh/analysis
```

Dòng cuối của lệnh đầu phải là `60 runs, 60 complete` (30 bản đồ, hai bản). Độ dài và số lượt quay của từng bản đồ nằm trong `out/so_sanh/summary.csv`. Khi đạt, chép bản mới đè lên `wavefront.py` và chạy `python3 -m unittest discover -s tests`.

Nên duyệt ô kề bằng `grid.neighbors()` để giữ thứ tự bắc, đông, nam, tây. Đổi thứ tự này vẫn cho thuật toán đúng nhưng làm đổi số liệu: thử đảo thứ tự với Wavefront thì 29/30 bản đồ cho kết quả khác, khi đó phải chạy lại benchmark và sửa Mục 5, 6.

### Ablation giảm số lần quay của STC

`stc_turns.py` có các biến thể `plan_dfs`, `plan_dfs_x1`, `plan_dfs_x5`, `plan_dfs_x20`, `plan_line`, `plan_line_x5`, `plan_line_x20` (`xK` = K lần thử đổi cạnh trên mỗi siêu ô). Biến thể có đổi cạnh là ngẫu nhiên nên chạy 30 lần. Cả vòng lặp mất khoảng 6 phút:

```sh
for v in dfs dfs_x1 dfs_x5 dfs_x20 line line_x5 line_x20; do
  case $v in *_x*) n=30 ;; *) n=5 ;; esac
  python3 -m ccpp.run --cases manifests/report.json --out out/t10/$v --repeats $n \
    --no-memory --exact-method none --planner $v=stc_turns:plan_$v
done
```

### Bảng và hình trong báo cáo

Sau khi có `out/final` (lệnh `ccpp.pipeline`) và `out/t10`, lệnh đầu sinh `report/tables/` và chép hình vào `report/figs/`. Hai lệnh sau vẽ hình trước/sau khi đổi cạnh; bước chuyển sang PDF cần `rsvg-convert` (gói librsvg). `make_tables` cũng cần các hình PDF mà `ccpp.pipeline` chỉ xuất khi máy có `rsvg-convert`:

```sh
python3 -m report.make_tables
python3 -m ccpp.run --cases manifests/report.json --out out/t10/figure --repeats 1 \
  --no-memory --exact-method none --save-paths \
  --planner 'STC-DFS=stc_turns:plan_dfs' --planner 'STC đổi cạnh (x20)=stc_turns:plan_line_x20'
python3 -m ccpp.plot_paths out/t10/figure/paths.json --case room-32-01 --out out/t10/figure/path_tree_exchange.svg
rsvg-convert -f pdf out/t10/figure/path_tree_exchange.svg -o report/figs/path_tree_exchange.pdf
# Hình so sánh DFS tham chiếu với nghiệm tối ưu trên square-16
python3 -m ccpp.run --cases manifests/tiny_exact.json --out out/hinh_dfs --repeats 1 --no-memory --save-paths \
  --planner 'DFS tham chiếu=ccpp.baseline:dfs_walk'
python3 -m ccpp.plot_paths out/hinh_dfs/paths.json --case square-16 --out out/hinh_dfs/path_square-16.svg
rsvg-convert -f pdf out/hinh_dfs/path_square-16.svg -o report/figs/path_square-16.pdf
```

Hình minh họa ba thuật toán ở Mục 3 (cần `rsvg-convert`) và video demo cho phần thuyết trình (cần `ffmpeg`, Pillow; ra `out/demo/*.mp4`, 3 clip dài 29 giây):

```sh
python3 -m report.make_figs
uv run --no-project --with pillow python -m report.make_demo
uv run --no-project --with pillow python -m report.make_wavefront_video  # video Wavefront kèm lời thoại và phụ đề
```

## Bộ dữ liệu MovingAI và 5 manifest đi kèm

Tất cả `.map` trong `data/movingai/` là bản đồ gốc chưa chỉnh sửa từ Moving AI Lab (chi tiết nguồn và SHA-256 trong `data/movingai/PROVENANCE.md`). Tập chỉnh tham số (`*_001.map`, `*-1.map`) tách hoàn toàn khỏi tập báo cáo (`*_000.map`, `*-0.map`):

| Manifest | Số ca | Mục đích |
|---|---|---|
| `manifests/tiny_exact.json` | 10 (`3–16` ô) | Đo optimality gap và so sánh số node mở rộng **A* vs Dijkstra** (`--exact-method both`) |
| `manifests/tuning.json` | 6 (`32, 64, 128`) | Tập chỉnh tham số độc lập (`8room_001`, `16room_001`, `maze512-1-1`, `maze512-2-1`) |
| `manifests/report.json` | 30 (`32, 64, 128`, 5 `room` + 5 `maze`/mức) | Tập báo cáo chính, tinh chỉnh `2×2` bảo toàn cấu trúc MovingAI để STC/Wavefront/BA* cùng phủ 100% |
| `manifests/partial_block.json` | 6 (`32, 64` cắt thô) | Tập stress-test cửa 1 ô / hành lang hẹp minh họa ô bị bỏ sót của STC (STC phủ 0,2%–88,8%) |
| `manifests/unrefined.json` | 30 (`32, 64, 128`, 5 `room` + 5 `maze`/mức) | Cùng góc cắt với tập báo cáo nhưng không tinh chỉnh `2×2` (dời 2 vùng để không chồng nhau), kiểm tra kết luận có phụ thuộc cách dựng có lợi cho STC không |

### Chạy đối chứng Exact A* vs Dijkstra trên `tiny_exact.json`

```sh
python3 -m ccpp.run --cases manifests/tiny_exact.json --out out/tiny_exact \
  --repeats 1 --exact-method both --save-paths
python3 -m ccpp.analyze out/tiny_exact/summary.csv --out out/tiny_exact/analysis
python3 -m ccpp.plot_paths out/tiny_exact/paths.json --all --out out/tiny_exact/figs
```

### Profiling hiệu năng

Chạy `cProfile` ở một lượt riêng (không dùng số runtime từ lượt profiling để báo cáo):

```sh
python3 -m cProfile -s cumulative -m ccpp.run --cases manifests/tuning.json --out out/profile --repeats 1 --no-memory
```

## Quy ước đo, mô hình năng lượng và Exact A* Solver

- **6 metric CCPP bắt buộc:**
  1. `coverage_pct`: số ô duy nhất đã đi qua / số ô trống tới được từ `start` trên lưới gốc.
  2. `steps` ($L$): tổng số bước đi (không tính ô mở đầu).
  3. `turns_90` ($T_{90}$): tổng số đơn vị quay 90° (quay 180° tính 2 đơn vị; hướng xuất phát và hướng kết thúc tự do).
  4. `overlap_pct`: tỷ lệ lượt thăm lặp (không tính bản ghi `start` ở bước khép kín cuối cùng).
  5. `completion_time_s` & `energy_j`: mô hình tuyến tính $T_{\text{exec}} = L \cdot t_{\text{move}} + T_{90} \cdot t_{\text{turn}}$ (mặc định `1.0 s/ô`, `1.0 s/90°`) và $E = L \cdot e_{\text{move}} + T_{90} \cdot e_{\text{turn}}$ (mặc định `1.0 J/ô`, `1.5 J/90°`).
  6. `runtime_ms`: thời gian gọi planner bằng `perf_counter_ns()`, tách hoàn toàn khỏi lượt đo `peak_memory_kb` bằng `tracemalloc` để không làm nhiễu runtime.
- **Thống kê & so sánh công bằng:** Chỉ so độ dài, lượt quay, thời gian hoàn thành, năng lượng và overlap trên tập các ca mà mọi thuật toán được so đều đạt 100% coverage; báo coverage và số ca phủ thiếu trên toàn bộ tập. `ccpp.analyze` xuất `median + IQR`, kiểm định **Wilcoxon signed-rank** (exact DP cho $n \le 20$, xấp xỉ chuẩn có hiệu chỉnh tie + liên tục cho $n > 20$), độ nhạy theo $\lambda$ kèm ngưỡng đảo chiều $\lambda^*$, và hệ số góc thực nghiệm log–log.
- **Exact A* Solver (`ccpp/exact.py`):** Tìm tour khép kín tối ưu toàn cục theo $J = L + \lambda T_{90}$ trên không gian trạng thái `(ô, hướng vào, bitmask ô đã phủ)` với admissible heuristic:
  - Cận dưới số bước trên tập ô chưa phủ $U$: $L_{\text{LB}} = \max\bigl(\min_{w \in U}\mathrm{dist}(u,w) + \mathrm{MST}(U) + \min_{w \in U}\mathrm{dist}(w,s),\; \max_{w \in U}(\mathrm{dist}(u,w)+\mathrm{dist}(w,s))\bigr)$.
  - Cận dưới số lần quay 90°: chi phí ngắn nhất trên đồ thị vòng 4 hướng $C_4$ từ hướng hiện tại phủ đủ tập hướng bắt buộc suy ra từ bounding box của $U \cup \{u, s\}$.
  - Khi $U = \emptyset$, dùng chi phí quay về `start` chính xác tính trước bằng Dijkstra ngược trên `(ô, hướng)`.

## Tài liệu tham khảo dữ liệu & ghi nhận AI

- Dữ liệu bản đồ MovingAI: Nathan R. Sturtevant, *Benchmarks for Grid-Based Pathfinding*, IEEE TCIAIG, 4(2):144–148, 2012 (`https://movingai.com/benchmarks/formats.html`).
- Mã nguồn hạ tầng, bộ test và tài liệu được phát triển có hỗ trợ của AI coding assistant (Codex / Antigravity / ChatGPT / Claude Code); phạm vi sử dụng được khai báo cụ thể trong phụ lục báo cáo theo quy định môn học.
