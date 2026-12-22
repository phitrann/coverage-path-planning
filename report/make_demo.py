"""Video demo đường đi cho phần thuyết trình (cần Pillow và ffmpeg):

    uv run --no-project --with pillow python -m report.make_demo     # ra out/demo/*.mp4

Robot chạy theo T_exec: mỗi bước 1 s, mỗi lượt quay 90 độ thêm 1 s, tua nhanh cho vừa SECONDS giây.
"""
import random
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import ba_star
import stc
import stc_turns
import wavefront
from ccpp.cases import load_cases
from ccpp.evaluate import measure_path

ROOT = Path(__file__).resolve().parent.parent
W, H, FPS, SECONDS, HOLD = 1920, 1080, 30, 25, 4
WALL, TILE, COVER, LINK, MISSED, INK = "#334155", "#CCFBF1", "#0F766E", "#EA580C", "#FCA5A5", "#0F172A"
THREE = {"STC": stc.plan, "Wavefront": wavefront.plan, "BA*": ba_star.plan}
DEMOS = [
    ("1_ba_thuat_toan", "report", "room-32-01", "Mọi siêu ô đều trống: cả ba thuật toán phủ đủ", THREE),
    ("2_stc_bo_sot", "partial_block", "raw-8room-32", "Cửa rộng 1 ô: STC bỏ sót phần lớn bản đồ", THREE),
    ("3_doi_canh_cay_khung", "report", "room-32-01", "STC trước và sau khi đổi cạnh cây khung",
     {"STC, cây DFS": stc_turns.plan_dfs, "STC, đổi cạnh (K = 20)": stc_turns.plan_line_x20}),
]


def font(size):
    for name in ("Arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    raise SystemExit("Cần font Arial hoặc DejaVu Sans để hiện chữ tiếng Việt")


class Panel:
    def __init__(self, draw, name, case, path, x, y, size):
        self.name, self.path, self.x, self.y = name, path, x, y
        self.cell = size // max(case.grid.height, case.grid.width)
        self.goal = measure_path(case.grid, case.start, path)
        self.reachable = case.grid.reachable(case.start)
        self.seen, self.i, self.turns, self.clock = {path[0]}, 0, 0, 0
        for r, row in enumerate(case.grid.rows):
            for c, tile in enumerate(row):
                draw.rectangle(self.box((r, c)), fill=WALL if tile == "#" else "white", outline="#E2E8F0")
        draw.rectangle(self.box(path[0]), fill=TILE)

    def box(self, p):
        x, y = self.x + p[1] * self.cell, self.y + p[0] * self.cell
        return x, y, x + self.cell, y + self.cell

    def centre(self, p):
        return self.x + p[1] * self.cell + self.cell // 2, self.y + p[0] * self.cell + self.cell // 2

    def cost(self):
        """Lượt quay 90 độ của bước kế tiếp."""
        if self.i == 0:
            return 0
        a, b, c = self.path[self.i - 1:self.i + 2]
        u, v = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1])
        return 0 if u == v else 2 if u == (-v[0], -v[1]) else 1

    def advance(self, draw, now):
        while self.i + 1 < len(self.path) and self.clock + 1 + self.cost() <= now:
            turn = self.cost()
            self.clock, self.turns = self.clock + 1 + turn, self.turns + turn
            a, b = self.path[self.i], self.path[self.i + 1]
            new = b not in self.seen
            if new:
                draw.rectangle(self.box(b), fill=TILE)
            draw.line((*self.centre(a), *self.centre(b)), fill=COVER if new else LINK, width=max(2, self.cell // 5))
            self.seen.add(b)
            self.i += 1

    def finish(self, draw):
        assert (self.i, self.turns, len(self.seen)) == (self.goal.steps, self.goal.turns_90, self.goal.unique_cells)
        for p in self.reachable - self.seen:
            draw.rectangle(self.box(p), fill=MISSED, outline="#E2E8F0")

    def overlay(self, draw, size):
        x, y = self.centre(self.path[self.i])
        k = max(5, self.cell // 2)
        draw.ellipse((x - k, y - k, x + k, y + k), fill="#DC2626", outline="white", width=2)
        draw.text((self.x, self.y - 56), self.name, font=font(38), fill=INK)
        cover = 100 * len(self.seen) / len(self.reachable)
        done = "  xong" if self.i + 1 == len(self.path) else ""
        for k, text in enumerate((f"Độ phủ {cover:.1f}%".replace(".", ","), f"{self.i} bước, {self.turns} lượt quay 90°",
                                  f"Thời gian {self.clock} s{done}")):
            draw.text((self.x, self.y + size + 14 + 42 * k), text, font=font(32), fill=INK)


def render(name, manifest, case_name, title, planners):
    case = next(c for c in load_cases(ROOT / "manifests" / f"{manifest}.json") if c.name == case_name)
    canvas = Image.new("RGB", (W, H), "#F8FAFC")
    draw = ImageDraw.Draw(canvas)
    draw.text((60, 36), title, font=font(46), fill=INK)
    draw.text((60, 1030), f"Bản đồ {case_name}.  Xanh: vào ô mới.  Cam: đi lại ô đã phủ.  Hồng: ô bị bỏ sót.  "
              "Mỗi bước 1 s, mỗi lượt quay 90° thêm 1 s.", font=font(26), fill="#475569")
    size = 32 * (580 // 32)
    gap = (W - len(planners) * size) // (len(planners) + 1)
    panels = []
    for i, (label, plan) in enumerate(planners.items()):
        random.seed(20261210)
        panels.append(Panel(draw, label, case, plan(case.grid, case.start), gap + i * (size + gap), 200, size))
    end = max(p.goal.steps + p.goal.turns_90 for p in panels)
    out = ROOT / "out" / "demo" / f"{name}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    video = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                              "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", str(out)],
                             stdin=subprocess.PIPE)
    frames = SECONDS * FPS
    for f in range(frames + 1):
        for p in panels:
            p.advance(draw, end * f / frames)
        if f == frames:
            for p in panels:
                p.finish(draw)
        frame = canvas.copy()
        for p in panels:
            p.overlay(ImageDraw.Draw(frame), size)
        for _ in range(HOLD * FPS if f == frames else 1):
            video.stdin.write(frame.tobytes())
    video.stdin.close()
    if video.wait():
        raise SystemExit(f"ffmpeg lỗi khi ghi {out}")
    print(out.relative_to(ROOT), [(p.name, p.goal.steps, p.goal.turns_90) for p in panels])


if __name__ == "__main__":
    for demo in DEMOS:
        render(*demo)
