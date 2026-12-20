# Hướng dẫn đưa phần LaTeX của Phi vào Overleaf (`template_HCMUT`)

Project Overleaf nhóm:
https://www.overleaf.com/project/6b2804d025d180768b16751d/share#25d822028444e573d29e78b40efbb7aa0d3cbaf95725b208

## 1. Các tệp đã soạn sẵn trong thư mục `report/`

| Tệp | Mục báo cáo | Trạng thái |
|---|---|---|
| `references.bib` | Tài liệu tham khảo chuẩn BibTeX (11 bài báo đã xác minh) | Sẵn sàng dùng chung cả nhóm |
| `sec1_intro_overview.tex` | Mục 1 — Giới thiệu & Tổng quan có phản biện (10% rubric) | Hoàn chỉnh |
| `sec2_1_problem_model.tex` | Mục 2.1 — Mô hình hóa hình thức & 6 metric CCPP | Hoàn chỉnh (chờ ghép Mục 2.2 của Tấn) |
| `sec4_experimental_design.tex` | Mục 4 — Thiết kế thực nghiệm, MovingAI & Exact A* + Chứng minh | Hoàn chỉnh |
| `sec5_1_exact_and_pilot.tex` | Mục 5.1 — Kết quả thật A* vs Dijkstra + khung chờ số liệu T11 | Đã điền số liệu A* & log–log DFS; chờ điền bảng 3 thuật toán sau T11 |

## 2. Cách nạp vào Overleaf (mất ~1 phút)

1. Upload thư mục `report/` (5 tệp `.tex` và `.bib`) vào project Overleaf.
2. Trong `main.tex` của `template_HCMUT`, bảo đảm đã nạp các gói chuẩn sau (mẫu `template_HCMUT` thường có sẵn hầu hết):
   ```latex
   \usepackage{amsmath, amssymb}
   \usepackage{booktabs}
   \usepackage[ruled,vlined,linesnumbered]{algorithm2e}
   \usepackage{hyperref}
   ```
3. Chèn các mục của Phi vào đúng vị trí trong `main.tex`:
   ```latex
   \input{report/sec1_intro_overview}
   \input{report/sec2_1_problem_model}
   % \input{report/sec2_2_hardness}          % Tấn
   % \input{report/sec3_algorithms}          % Tấn (STC), Khang (Wavefront), Huy (BA*)
   \input{report/sec4_experimental_design}
   \input{report/sec5_1_exact_and_pilot}
   % \input{report/sec5_2_extensions}        % Tấn (Mở rộng +1 bonus & Ablation)
   % \input{report/sec6_conclusion}          % Phi (hoàn thiện sau T11)
   ```
4. Khai báo tài liệu tham khảo ở cuối `main.tex`:
   ```latex
   \bibliographystyle{IEEEtran} % hoặc plain / abbrv tùy template_HCMUT
   \bibliography{report/references}
   ```
5. Biên dịch bằng **pdfLaTeX** (hoặc **XeLaTeX** nếu `template_HCMUT` dùng `fontspec`). Không dùng macro tùy biến riêng nên không xung đột định lý (`\newtheorem`) với preamble sẵn có.
