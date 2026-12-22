"""Video demo đường đi cho phần thuyết trình (cần Pillow và ffmpeg):

    uv run --no-project --with pillow python -m report.make_demo     # ra out/demo/*.mp4
    Nếu thiếu ffmpeg: uv pip install --target out/tools imageio-ffmpeg

Robot chạy theo T_exec: mỗi bước 1 s, mỗi lượt quay 90 độ thêm 1 s, tua nhanh cho vừa SECONDS giây.
"""
import random
import shutil
import subprocess
from functools import lru_cache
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
    ("1_ba_thuat_toan", "report", "room-32-01", "Cùng phủ đủ phòng, robot nào quay ít hơn?", THREE),
    ("2_stc_bo_sot", "partial_block", "raw-8room-32", "Cửa rộng 1 ô: STC bỏ sót phần lớn bản đồ", THREE),
    ("3_doi_canh_cay_khung", "report", "room-32-01", "STC trước và sau khi đổi cạnh cây khung",
     {"STC, cây DFS": stc_turns.plan_dfs, "STC, đổi cạnh (K = 20)": stc_turns.plan_line_x20}),
]


@lru_cache(maxsize=None)
def font(size, bold=False):
    names = ("C:/Windows/Fonts/segoeuib.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf") if bold else ()
    for name in (*names, "C:/Windows/Fonts/segoeui.ttf", "Arial.ttf", "DejaVuSans.ttf"):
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
        if not self.goal.complete:
            for p in self.reachable - self.seen:
                draw.rectangle(self.box(p), fill=MISSED, outline="#FEE2E2")

    def overlay(self, draw, size):
        x, y = self.centre(self.path[self.i])
        k = max(5, self.cell // 2)
        draw.ellipse((x - k, y - k, x + k, y + k), fill="#DC2626", outline="white", width=2)
        draw.text((self.x, self.y - 60), self.name, font=font(34, True), fill=INK)
        cover = 100 * len(self.seen) / len(self.reachable)
        stopped = self.i + 1 == len(self.path)
        status = ("Phủ đủ" if self.goal.complete else "Phủ thiếu") if stopped else "Đang chạy"
        color = (COVER if self.goal.complete else "#B91C1C") if stopped else "#475569"
        draw.text((self.x + size, self.y - 49), status, anchor="ra", font=font(25, True), fill=color)
        top = self.y + size + 10
        draw.rectangle((self.x, top, self.x + size, top + 6), fill="#E2E8F0")
        draw.rectangle((self.x, top, self.x + round(size * cover / 100), top + 6), fill=color)
        draw.text((self.x, top + 19), f"Độ phủ  {cover:.2f}%".replace('.', ','), font=font(28, True), fill=color)
        draw.text((self.x + size, top + 20), f"{len(self.seen)}/{len(self.reachable)} ô", anchor="ra", font=font(26), fill=INK)
        for offset, label, value in ((0, 'Bước', self.i), (175, 'Quay 90°', self.turns), (375, 'Mô phỏng', f'{self.clock} s')):
            draw.text((self.x + offset, top + 64), label, font=font(23), fill='#475569')
            draw.text((self.x + offset, top + 91), str(value), font=font(32, True), fill=INK)


def encoder():
    exe = shutil.which('ffmpeg') or next((ROOT / 'out/tools/imageio_ffmpeg/binaries').glob('ffmpeg-*'), None)
    if not exe:
        raise SystemExit('Cần ffmpeg: uv pip install --target out/tools imageio-ffmpeg')
    return str(exe)


def conclusion(panels):
    if len(panels) == 2:
        a, b = (p.goal for p in panels)
        return f'Đổi cạnh: từ {a.turns_90} xuống {b.turns_90} lượt quay. Cả hai đường đều dài {a.steps} bước.'
    stc_goal, wave, ba = (p.goal for p in panels)
    if not stc_goal.complete:
        return f'STC bỏ sót {stc_goal.reachable_cells - stc_goal.unique_cells} ô. Wavefront và BA* đều phủ đủ.'
    return f'So với Wavefront, BA* giảm {wave.turns_90 - ba.turns_90} lượt quay nhưng đi thêm {ba.steps - wave.steps} bước.'


def render(name, manifest, case_name, title, planners):
    case = next(c for c in load_cases(ROOT / "manifests" / f"{manifest}.json") if c.name == case_name)
    canvas = Image.new("RGB", (W, H), "#F8FAFC")
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 0, W, 114), fill=INK)
    draw.text((48, 11), f'CCPP   /   {case_name}   /   32 × 32', font=font(22, True), fill='#5EEAD4')
    draw.text((48, 42), title, font=font(43, True), fill='white')
    for x, color, label in ((48, COVER, 'Ô mới'), (220, LINK, 'Đi lại'), (380, MISSED, 'Bỏ sót'), (560, '#DC2626', 'Robot')):
        draw.ellipse((x, 1041, x + 18, 1059), fill=color)
        draw.text((x + 30, 1031), label, font=font(25), fill=INK)
    draw.text((W - 48, 1031), 'Mô phỏng tua nhanh: 1 s mỗi bước, thêm 1 s mỗi lượt quay 90°',
              anchor='ra', font=font(25), fill='#475569')
    size = 32 * (580 // 32)
    gap = (W - len(planners) * size) // (len(planners) + 1)
    panels = []
    for i, (label, plan) in enumerate(planners.items()):
        random.seed(20261210)
        panels.append(Panel(draw, label, case, plan(case.grid, case.start), gap + i * (size + gap), 200, size))
    end = max(p.goal.steps + p.goal.turns_90 for p in panels)
    out = ROOT / "out" / "demo" / f"{name}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    video = subprocess.Popen([encoder(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                              "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                              "-preset", "veryfast", "-movflags", "+faststart", str(out)],
                             stdin=subprocess.PIPE)
    frames = SECONDS * FPS
    for f in range(frames + 1):
        for p in panels:
            moving = p.i + 1 < len(p.path)
            p.advance(draw, end * f / frames)
            if moving and p.i + 1 == len(p.path):
                p.finish(draw)
        if f == frames:
            assert all(p.i + 1 == len(p.path) for p in panels)
            draw.rounded_rectangle((48, 942, W - 48, 1017), 16, fill='#CCFBF1')
            draw.text((W // 2, 976), conclusion(panels), anchor='mm', font=font(33, True), fill='#115E59')
        frame = canvas.copy()
        overlay = ImageDraw.Draw(frame)
        if f < frames:
            overlay.text((W // 2, 976), 'Cùng điểm xuất phát  •  Cùng đồng hồ mô phỏng  •  Quay 180° tính hai lượt',
                         anchor='mm', font=font(27), fill='#475569')
        for p in panels:
            p.overlay(overlay, size)
        data = frame.tobytes()
        for _ in range(HOLD * FPS if f == frames else 1):
            video.stdin.write(data)
    video.stdin.close()
    if video.wait():
        raise SystemExit(f"ffmpeg lỗi khi ghi {out}")
    print(out.relative_to(ROOT), [(p.name, p.goal.steps, p.goal.turns_90) for p in panels])


if __name__ == "__main__":
    for demo in DEMOS:
        render(*demo)
