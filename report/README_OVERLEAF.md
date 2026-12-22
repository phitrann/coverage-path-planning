# Hướng dẫn đưa phần LaTeX của Phi vào Overleaf (`template_HCMUT`)

Project Overleaf nhóm:
https://www.overleaf.com/project/6b2804d025d180768b16751d/share#25d822028444e573d29e78b40efbb7aa0d3cbaf95725b208

## 1. Các tệp đã soạn sẵn trong thư mục `report/`

| Tệp | Mục báo cáo | Trạng thái |
|---|---|---|
| `references.bib` | Tài liệu tham khảo chuẩn BibTeX (13 bài báo) | Sẵn sàng dùng chung cả nhóm |
| `sec1_intro_overview.tex` | Mục 1 — Giới thiệu & Tổng quan có phản biện (10% rubric) | Hoàn chỉnh |
| `sec2_1_problem_model.tex` | Mục 2.1 — Mô hình hóa hình thức & 6 metric CCPP | Hoàn chỉnh |
| `sec2_2_hardness.tex` | Mục 2.2 — Độ khó và ý tưởng xấp xỉ | Bản nháp, Tấn rà và viết lại |
| `sec3_1_stc.tex` | Mục 3.1 — STC | Bản nháp, Tấn rà và viết lại |
| `sec3_2_wavefront.tex` | Mục 3.2 — Wavefront | Bản nháp, Khang rà và viết lại |
| `sec3_3_bastar.tex` | Mục 3.3 — BA* | Bản nháp, Huy rà và viết lại |
| `sec4_experimental_design.tex` | Mục 4 — Thiết kế thực nghiệm, MovingAI & Exact A* + Chứng minh | Hoàn chỉnh |
| `sec5_1_exact_and_pilot.tex` | Mục 5.1 — Kiểm chứng Exact A* so với Dijkstra | Hoàn chỉnh |
| `sec5_2_benchmark.tex` | Mục 5.2 — So sánh STC, Wavefront và BA* | Bản nháp, số liệu từ `out/final` |
| `sec5_3_tree_exchange.tex` | Mục 5.3 — Đổi cạnh cây khung để giảm lượt quay | Bản nháp, số liệu từ `out/t10` |
| `sec5_4_vs_papers.tex` | Mục 5.4 — So sánh với các bài báo gốc | Bản nháp |
| `sec6_conclusion.tex` | Mục 6 — Kết luận và giới hạn | Bản nháp |
| `tables/`, `figs/` | Bảng và hình: Mục 3 sinh bằng `python3 -m report.make_figs`, Mục 5 bằng `python3 -m report.make_tables` | Upload cả hai thư mục |

## 2. Cách nạp vào Overleaf (mất ~1 phút)

1. Upload thư mục `report/` (các tệp `.tex` và `.bib`) vào project Overleaf. Riêng `tables/` và `figs/` phải đặt ở thư mục gốc của project, cùng cấp với `main.tex`, vì Mục 5 gọi `\input{tables/...}`.
2. Trong `main.tex` của `template_HCMUT`, bảo đảm đã nạp các gói chuẩn sau (mẫu `template_HCMUT` thường có sẵn hầu hết):
   ```latex
   \usepackage{amsmath, amssymb}
   \usepackage{booktabs}
   \usepackage[ruled,vlined,linesnumbered]{algorithm2e}
   \usepackage{hyperref}
   \graphicspath{{figs/}}
   \newtheorem{proposition}{Mệnh đề} % bỏ dòng này nếu template đã định nghĩa
   ```
3. Chèn các mục vào đúng vị trí trong `main.tex`:
   ```latex
   \input{report/sec1_intro_overview}
   \input{report/sec2_1_problem_model}
   \input{report/sec2_2_hardness}
   \input{report/sec3_1_stc}
   \input{report/sec3_2_wavefront}
   \input{report/sec3_3_bastar}
   \input{report/sec4_experimental_design}
   \input{report/sec5_1_exact_and_pilot}
   \input{report/sec5_2_benchmark}
   \input{report/sec5_3_tree_exchange}
   \input{report/sec5_4_vs_papers}
   \input{report/sec6_conclusion}
   ```
4. Khai báo tài liệu tham khảo ở cuối `main.tex`:
   ```latex
   \bibliographystyle{IEEEtran} % hoặc plain / abbrv tùy template_HCMUT
   \bibliography{report/references}
   ```
5. Biên dịch bằng **pdfLaTeX** (hoặc **XeLaTeX** nếu `template_HCMUT` dùng `fontspec`).
