"""Video thuyết trình Wavefront (cần Pillow và ffmpeg), không tiếng, kèm lời thoại và phụ đề:

    uv run --no-project --with pillow python -m report.make_wavefront_video

Ra out/demo/wavefront.mp4, wavefront.srt và report/T14_wavefront.md. Thời lượng mỗi câu tính từ số âm tiết,
nên sửa lời trong SCENES thì hình, phụ đề và mốc thời gian đổi theo.
"""
import os
import re
import subprocess
from concurrent.futures import ProcessPoolExecutor

from PIL import Image, ImageDraw, ImageFont

import stc
import wavefront
from ccpp.cases import load_cases
from ccpp.evaluate import measure_path
from ccpp.grid import Grid
from report.make_demo import COVER, FPS, H, INK, LINK, MISSED, ROOT, TILE, W, WALL, Panel, encoder, font

OUT = ROOT / "out" / "demo"
GREY, PALE, RED = "#475569", "#E2E8F0", "#DC2626"
RATE, PAUSE = 4.2, 0.7  # âm tiết mỗi giây, giây nghỉ sau mỗi câu

SCENES = [
    ("Giới thiệu", [
        "Em chào thầy cô và các bạn. Em là Nguyễn Minh Khang. Trong phần này, em sẽ trình bày về thuật toán Wavefront.",
        "Bài toán của nhóm là cho robot đi qua hết các ô trống trên bản đồ, rồi quay về đúng chỗ xuất phát. Mỗi bước, robot chỉ được sang một trong bốn ô bên cạnh.",
        "Em sẽ nói bốn ý: thuật toán chạy thế nào, vì sao nó luôn phủ đủ, độ phức tạp ra sao, và cuối cùng là kết quả khi chạy thử.",
    ]),
    ("Bước 1: Tính khoảng cách", [
        "Để dễ hình dung, em lấy một lưới nhỏ 4 nhân 4. Hai ô đậm là vật cản, còn lại 14 ô trống. Chấm đỏ là robot. Nó xuất phát ở góc trên bên trái, và đây cũng là đích để quay về.",
        "Việc đầu tiên là tính xem mỗi ô cách đích bao nhiêu bước. Nhóm em dùng BFS, tức là tìm kiếm theo chiều rộng. Đích là số 0, các ô bên cạnh là 1, rồi tới 2, tới 3. Các con số cứ lan dần ra như một làn sóng, nên thuật toán mới có tên là Wavefront.",
        "Lan hết bản đồ thì ô xa nhất là góc dưới bên phải, cách đích 6 bước.",
        "Trong bản cài đặt của nhóm, đích trùng luôn với điểm xuất phát, và robot chỉ đi bốn hướng. Nhóm em cũng thêm hai quy tắc: một là khi các ô có khoảng cách bằng nhau, hai là khi robot gặp ngõ cụt. Em sẽ chỉ rõ ngay sau đây.",
    ]),
    ("Bước 2: Robot đi phủ", [
        "Giờ robot bắt đầu đi. Quy tắc rất đơn giản: trong các ô bên cạnh chưa đi qua, chọn ô có số lớn nhất. Ở đây cả hai ô đều là số 1, nên robot xét theo thứ tự bắc, đông, nam, tây, và đi sang đông.",
        "Robot cứ thế đi hết hàng trên, rồi xuống cột bên phải, tới ô số 6.",
        "Tới đây thì có hai ô cùng là số 4, một ô bên trái và một ô phía trên. Khi bằng nhau, robot ưu tiên đi thẳng để đỡ phải quay.",
        "Còn ở ô này, robot có thể đi lên ô số 1, hoặc rẽ sang ô số 3. Nó chọn ô số 3, vì luôn ưu tiên ô xa đích hơn.",
        "Đi thêm một bước nữa thì robot bị kẹt. Các ô xung quanh đều đi qua rồi, nhưng vẫn còn sót một ô, là ô viền hồng.",
        "Lúc này robot dùng BFS thêm một lần nữa, để tìm đường ngắn nhất tới ô còn sót gần nhất. Nét màu cam là đoạn phải đi lại trên những ô đã phủ.",
        "Phủ hết rồi thì robot quay về chỗ xuất phát. Tổng cộng là 16 bước cho 14 ô, và gặp ngõ cụt một lần.",
    ]),
    ("Vì sao luôn phủ đủ?", [
        "Đây là mã giả của thuật toán, đúng những bước em vừa nói. Đầu tiên là tính khoảng cách, sau đó lặp cho tới khi không còn ô nào chưa phủ, rồi cuối cùng quay về.",
        "Vậy vì sao thuật toán luôn phủ đủ? Em gọi P là đường đi, và U là tập các ô chưa phủ. Đầu mỗi vòng lặp, P luôn là một đường đi hợp lệ, còn U chứa đúng những ô mà P chưa đi qua. Đây là bất biến của vòng lặp.",
        "Sau mỗi vòng, U mất ít nhất một ô. Nếu bên cạnh còn ô chưa phủ thì robot đi vào ô đó. Còn nếu không, vì bản đồ liên thông nên BFS luôn tìm được một ô chưa phủ ở chỗ khác.",
        "Lúc đầu U có N trừ 1 ô. Vậy nhiều nhất là sau N trừ 1 vòng thì U rỗng, nghĩa là đã phủ hết. Sau đó robot chỉ việc quay về.",
        "Có một điểm cần lưu ý: chứng minh này chỉ bảo đảm phủ đủ, chứ không bảo đảm đường đi là tối ưu.",
    ]),
    ("Độ phức tạp", [
        "Tiếp theo là độ phức tạp. Em gọi N là số ô trống, và D là số lần robot gặp ngõ cụt. Lượt BFS tính khoảng cách tốn O của N, vì mỗi ô có tối đa 4 ô kề.",
        "Mỗi bước sang ô bên cạnh thì chỉ tốn thời gian hằng số. Còn mỗi lần gặp ngõ cụt phải chạy lại một lượt BFS, tốn tối đa O của N.",
        "Cộng lại, thời gian là O của N nhân 1 cộng D. D luôn nhỏ hơn N, nên trường hợp xấu nhất là O của N bình phương. Còn bộ nhớ là O của N, cộng thêm độ dài đường đi.",
        "Nhưng khi chạy thử thì nhanh hơn nhiều, vì BFS dừng ngay khi gặp ô chưa phủ đầu tiên. Nhóm em đo trên 30 bản đồ, tính tổng số ô mà các lượt BFS này phải duyệt. Trung vị chỉ khoảng 1,1 N ở bản đồ phòng, và 1,4 N ở mê cung.",
        "Vì vậy, khi vẽ thời gian chạy trên thang log log, hệ số góc chỉ là 1,09 ở phòng và 1,11 ở mê cung, tức là gần như tuyến tính.",
    ]),
    ("Kết quả thực nghiệm", [
        "Bây giờ mình xem Wavefront chạy trên một bản đồ lớn hơn, 32 nhân 32. Nét xanh là đi vào ô mới, còn nét cam là đi lại ô cũ.",
        "Mọi người có thể thấy đường đi có nhiều đoạn bậc thang. Lý do là robot bám theo các vòng sóng, nên phải quay khá nhiều. Bù lại, cuối cùng robot phủ đủ cả 808 ô.",
        "Bản đồ thứ hai khó hơn, vì các cửa chỉ rộng 1 ô. Bên trái là STC, chỉ phủ được 4,5 phần trăm, còn toàn bộ vùng màu hồng là bị bỏ sót. Bên phải là Wavefront, vẫn phủ đủ 806 ô, nhưng tỷ lệ đi lặp lên tới 22,2 phần trăm.",
        "Trên tập bản đồ chính, Wavefront phủ đủ cả 30 bản đồ. Tỷ lệ đi lặp trung vị ở phòng là 5,1 phần trăm. Sang mê cung thì tăng lên 25,4 phần trăm, vì ở đó có nhiều ngõ cụt hơn.",
        "Điểm yếu thấy rõ nhất là số lượt quay. Ở bản đồ phòng, Wavefront quay 611 lượt, nhiều nhất trong ba thuật toán, trong khi BA sao chỉ cần 278 lượt.",
        "Nhóm em cũng so với lời giải tối ưu trên 10 lưới nhỏ. Wavefront đạt tối ưu ở 8 lưới, còn trường hợp kém nhất thì cao hơn tối ưu 28 phần trăm.",
    ]),
    ("Kết luận", [
        "Tóm lại, điểm mạnh của Wavefront là đơn giản, và luôn phủ đủ bản đồ liên thông, kể cả khi có lối đi chỉ rộng 1 ô.",
        "Đổi lại, robot phải quay nhiều ở bản đồ phòng, và đi lặp nhiều ở mê cung.",
        "Vì vậy, theo kết quả của nhóm, Wavefront phù hợp nhất với bản đồ dạng mê cung có lối đi hẹp.",
        "Phần trình bày của em đến đây là hết. Em cảm ơn thầy cô và các bạn đã lắng nghe.",
    ]),
]


def seconds(cue):
    """Mỗi chữ số đọc thành khoảng một âm tiết."""
    return round(sum(max(1, len(re.findall(r"\d", w))) for w in cue.split()) / RATE + PAUSE, 1)


def text(d, x, y, s, size=34, bold=False, fill=INK, anchor=None):
    d.text((x, y), s, font=font(size, bold), fill=fill, anchor=anchor, **({} if anchor else {"spacing": 14}))


def bullets(d, x, y, items, shown, size=36, gap=130):
    """Hiện dần: mục thứ i xuất hiện khi shown > i, mục mới nhất in đậm."""
    for i, item in enumerate(items[:shown]):
        d.ellipse((x, y + i * gap + 14, x + 20, y + i * gap + 34), fill=COVER)
        text(d, x + 45, y + i * gap, item, size, i == shown - 1)


# Lưới ví dụ 4 x 4
ROWS = ("....", ".##.", "....", "....")
GRID, START, CELL, GX, GY = Grid(ROWS), (0, 0), 185, 130, 200
DIST, PATH = wavefront.distance_field(GRID, START), wavefront.plan(GRID, START)
# Mỗi câu của cảnh 3: các đoạn (từ, tới, bước đầu, bước cuối), theo tỷ lệ thời gian của câu
MOVES = [[(.8, 1, 0, 1)], [(0, .9, 1, 6)], [(0, .12, 6, 7), (.8, 1, 7, 9)], [(0, .15, 9, 10), (.8, 1, 10, 11)],
         [(0, .2, 11, 12)], [(.4, .95, 12, 15)], [(0, .2, 15, 16)]]


def centre(p):
    return GX + (p[1] + .5) * CELL, GY + (p[0] + .5) * CELL


def small_grid(d, level=99, covered=(), rings=()):
    for r, row in enumerate(ROWS):
        for c, tile in enumerate(row):
            box = GX + c * CELL, GY + r * CELL, GX + (c + 1) * CELL, GY + (r + 1) * CELL
            v = DIST.get((r, c))
            fill = WALL if tile == "#" else TILE if (r, c) in covered else "#FEF3C7" if v == level else "white"
            d.rectangle(box, fill=fill, outline="#94A3B8", width=3)
            if v is not None and v <= level:
                text(d, box[0] + 16, box[1] + 8, str(v), 44, True, GREY)
    for p, color in rings:
        x, y = GX + p[1] * CELL, GY + p[0] * CELL
        d.rectangle((x + 6, y + 6, x + CELL - 6, y + CELL - 6), outline=color, width=10)


def robot(d, x, y):
    d.ellipse((x - 26, y - 26, x + 26, y + 26), fill=RED, outline="white", width=5)


def intro(d, cue, t):
    d.rectangle((0, 0, W, H), fill=INK)
    text(d, W // 2, 250, "Grid Coverage Path Planning", 40, True, "#5EEAD4", "mm")
    text(d, W // 2, 370, "Thuật toán Wavefront", 92, True, "white", "mm")
    text(d, W // 2, 490, "Nguyễn Minh Khang  –  MSSV 2670302", 46, True, "white", "mm")
    if cue == 1:
        text(d, W // 2, 690, "Phủ mọi ô trống   →   quay về điểm xuất phát", 48, True, "#5EEAD4", "mm")
        text(d, W // 2, 770, "Mỗi bước sang 1 trong 4 ô kề: bắc, đông, nam, tây", 38, False, "#CBD5E1", "mm")
    if cue == 2:
        for i, s in enumerate(("Cách chạy", "Phủ đủ", "Độ phức tạp", "Kết quả")):
            x = 210 + i * 390
            d.rounded_rectangle((x, 670, x + 330, 790), 18, outline="#5EEAD4", width=4)
            text(d, x + 165, 730, f"{i + 1}. {s}", 38, True, "white", "mm")


def wave(d, cue, t):
    level = -1 if cue == 0 else min(6, int(t * 9) - 1) if cue == 1 else 99
    small_grid(d, level, rings=[((3, 3), LINK)] if cue == 2 else ())
    robot(d, *centre(START))
    x = 980
    if cue == 0:
        bullets(d, x, 300, ["Lưới 4 × 4: 14 ô trống, 2 vật cản", "Chấm đỏ: điểm xuất phát, cũng là đích"], 2)
    elif cue < 3:
        text(d, x, 230, "BFS từ đích", 50, True, COVER)
        bullets(d, x, 340, ["Đích có khoảng cách 0", "Mỗi vòng lan thêm 1 bước", "Số trong ô: số bước ngắn nhất tới đích"], 3)
        if level >= 0:
            text(d, x, 780, f"Khoảng cách: {min(level, 6)}", 56, True, LINK)
    else:
        text(d, x, 230, "Bản cài đặt của nhóm", 50, True, COVER)
        text(d, x, 890, "Thuật toán gốc: Zelinsky et al., 1993", 28, fill=GREY)
        bullets(d, x, 340, ["Đích trùng điểm xuất phát", "Chỉ đi 4 hướng", "Bằng khoảng cách: ưu tiên đi thẳng",
                            "Ngõ cụt: BFS tới ô chưa phủ gần nhất"], min(4, 1 + int(t * 5)))


def walk(d, cue, t):
    pos = MOVES[cue][0][2]
    for a, b, i, j in MOVES[cue]:
        if t >= a:
            pos = i + (j - i) * min(1, (t - a) / (b - a))
    done = int(pos)
    covered = set(PATH[:done + 1])
    left = [v for v in DIST if v not in covered]
    options = [v for v in GRID.neighbors(PATH[done]) if v in left]
    rings = []
    if cue in (0, 2, 3) and pos == MOVES[cue][-1][2]:
        rings = [(v, COVER if v == PATH[done + 1] else "#94A3B8") for v in options]
    elif cue in (4, 5) and done >= 12:
        rings = [(v, "#DB2777") for v in left]
    small_grid(d, covered=covered, rings=rings)
    for i, (a, b) in enumerate(zip(PATH[:done + 1], PATH[1:])):
        if i >= pos:
            break
        old = b in PATH[:i + 1]
        k = 16 if old else 0  # đoạn đi lại vẽ lệch để không che nét cũ
        (x1, y1), (x2, y2) = centre(a), centre(b)
        part = min(1, pos - i)
        x2, y2 = x1 + (x2 - x1) * part, y1 + (y2 - y1) * part
        d.line((x1 + k, y1 + k, x2 + k, y2 + k), fill=LINK if old else COVER, width=12)
    (x1, y1), (x2, y2) = centre(PATH[done]), centre(PATH[min(done + 1, len(PATH) - 1)])
    robot(d, x1 + (x2 - x1) * (pos - done), y1 + (y2 - y1) * (pos - done))
    x, notes = 980, [
        ("Quy tắc chính", "Sang ô kề chưa phủ\ncó khoảng cách lớn nhất.\n\nHòa: bắc, đông, nam, tây."),
        ("Đi ra xa đích", "Khoảng cách tăng dần: 1, 2, … 6"),
        ("Hòa: ưu tiên đi thẳng", "Hai ô kề cùng bằng 4.\nĐi thẳng nên không tốn lượt quay."),
        ("Chọn ô xa đích hơn", "3 > 1, nên robot sang ô số 3."),
        ("Ngõ cụt", "Mọi ô kề đều đã phủ.\nCòn 1 ô chưa phủ (viền hồng)."),
        ("Thoát ngõ cụt bằng BFS", "Đường ngắn nhất tới ô chưa phủ gần nhất,\nđược đi qua ô đã phủ."),
        ("Quay về", "Đã phủ hết nên về điểm xuất phát.\n\n16 bước, 14 ô, 1 ngõ cụt."),
    ]
    text(d, x, 250, notes[cue][0], 54, True, LINK if cue in (4, 5) else COVER)
    text(d, x, 350, notes[cue][1], 40)
    text(d, x, 760, f"Bước: {done}", 46, True)
    text(d, x, 830, f"Đã phủ: {len(covered)}/14 ô", 46, True)
    for y, color, label in ((775, COVER, "Ô mới"), (845, LINK, "Đi lại")):
        d.line((1500, y + 14, 1570, y + 14), fill=color, width=12)
        text(d, 1590, y - 12, label, 36)


CODE = ["Tính dist(·) từ s bằng BFS", "U ← V \\ {s};  P ← (s)", "while U chưa rỗng:", "    u ← ô cuối của P",
        "    if u có ô kề thuộc U:", "        Q ← ô kề có dist lớn nhất", "    else:", "        Q ← đường BFS tới ô gần nhất trong U",
        "    Nối Q vào P;  U ← U \\ Q", "Nối đường ngắn nhất về s"]


def proof(d, cue, t):
    mono = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 31)
    hot = [range(min(9, int(t * 11)), min(9, int(t * 11)) + 1), (1, 2, 8), (4, 5, 6, 7), (2, 9), ()][cue]
    d.rounded_rectangle((60, 170, 930, 860), 18, fill="white", outline=PALE, width=3)
    for i, row in enumerate(CODE):
        y = 200 + i * 63
        if i in hot:
            d.rectangle((70, y - 8, 920, y + 48), fill="#FEF3C7")
        d.text((90, y), row, font=mono, fill=INK)
    x = 990
    if cue == 0:
        text(d, x, 230, "s: điểm xuất phát, cũng là đích\nV: mọi ô tới được từ s\nU: các ô chưa phủ\nP: đường đi", 40)
        return
    boxes = [("1. Bất biến", "P là đường đi hợp lệ từ s.\nU = các ô chưa nằm trên P."),
             ("2. Mỗi vòng bớt ít nhất 1 ô", "Có ô kề chưa phủ: đi vào ô đó.\nKhông có: bản đồ liên thông nên BFS luôn tìm được."),
             ("3. Dừng", "|U| = N − 1 lúc đầu, nên tối đa N − 1 vòng.\nU rỗng nghĩa là đã phủ đủ.")]
    for i, (head, body) in enumerate(boxes[:cue]):
        y = 170 + i * 200
        d.rounded_rectangle((x, y, 1860, y + 180), 18, fill=TILE if i == cue - 1 else "white", outline=COVER, width=3)
        text(d, x + 25, y + 14, head, 36, True, COVER)
        text(d, x + 25, y + 68, body, 31)
    if cue == 4:
        text(d, x, 800, "Phủ đủ: có.   Tối ưu: không chắc.", 44, True, LINK)


def complexity(d, cue, t):
    if cue < 3:
        rows = [("BFS tính khoảng cách, BFS quay về", "O(N)", 0), ("Mỗi bước sang ô kề  (tối đa N − 1 bước)", "O(1)", 1),
                ("Mỗi lần gặp ngõ cụt  (D lần)", "tối đa O(N)", 1)]
        for i, (what, cost, when) in enumerate(rows):
            if cue >= when:
                y = 190 + i * 125
                d.rounded_rectangle((150, y, 1770, y + 100), 16, fill="white", outline=PALE, width=3)
                text(d, 190, y + 50, what, 40, anchor="lm")
                text(d, 1730, y + 50, cost, 46, True, COVER, "rm")
        text(d, 150, 930, "N: số ô trống      D: số lần gặp ngõ cụt", 34, fill=GREY)
        if cue == 2:
            text(d, W // 2, 650, "Thời gian:  O(N(1 + D))", 74, True, LINK, "mm")
            text(d, W // 2, 760, "Xấu nhất O(N²) vì D < N", 44, anchor="mm")
            text(d, W // 2, 835, "Bộ nhớ: O(N) + độ dài đường đi", 44, anchor="mm")
        return
    text(d, 150, 180, "Tổng số ô các lượt BFS thoát ngõ cụt duyệt (trung vị)", 40, True)
    for i, (name, v, label) in enumerate((("Phòng", 1.1, "1,1N"), ("Mê cung", 1.4, "1,4N"))):
        y, full = 270 + i * 110, v * 800
        width = full * min(1, t * 4) if cue == 3 else full
        text(d, 150, y + 40, name, 40, anchor="lm")
        d.rectangle((370, y, 370 + width, y + 80), fill=COVER)
        text(d, 370 + width + 25, y + 40, label, 46, True, COVER, "lm")
    if cue == 4:
        text(d, 150, 560, "Hệ số góc log–log của thời gian chạy", 40, True)
        for i, (name, v) in enumerate((("Phòng", "1,09"), ("Mê cung", "1,11"), ("Tuyến tính", "1"), ("Bậc hai", "2"))):
            x = 150 + i * 420
            d.rounded_rectangle((x, 640, x + 380, 850), 18, fill=TILE if i < 2 else "white", outline=PALE, width=3)
            text(d, x + 190, 710, v, 72, True, COVER if i < 2 else GREY, "mm")
            text(d, x + 190, 805, name, 36, anchor="mm")


TABLE = [("", "L", "Lượt quay", "Đi lặp", "L", "Lượt quay", "Đi lặp"), ("STC", "3628", "337", "0,0%", "1244", "229", "0,0%"),
         ("Wavefront", "3772", "611", "5,1%", "1516", "336", "25,4%"), ("BA*", "3824", "278", "7,1%", "1554", "513", "32,9%")]


def results(d, cue, t):
    text(d, 890, 185, "Phòng", 42, True, COVER, "mm")
    text(d, 1520, 185, "Mê cung", 42, True, COVER, "mm")
    for i, row in enumerate(TABLE):
        y = 230 + i * 95
        if row[0] == "Wavefront":
            d.rectangle((130, y, 1830, y + 90), fill=TILE)
        for j, v in enumerate(row):
            x = 160 if j == 0 else 680 + (j - 1) * 210
            hot = cue == 3 and i == 2 and j in (3, 6) or cue == 4 and i in (2, 3) and j == 2
            text(d, x, y + 45, v, 40, i in (0, 2) or hot, LINK if hot else INK, "lm" if j == 0 else "mm")
    text(d, 160, 630, "Trung vị trên 15 bản đồ mỗi loại. Cả ba thuật toán đều phủ đủ tập này. L: số bước.", 30, fill=GREY)
    if cue == 5:
        for i, (v, label) in enumerate((("8/10", "lưới nhỏ đạt tối ưu"), ("28%", "cao hơn tối ưu ở ca kém nhất"))):
            x = 260 + i * 740
            d.rounded_rectangle((x, 720, x + 660, 930), 18, fill="white", outline=COVER if i == 0 else LINK, width=4)
            text(d, x + 330, 795, v, 76, True, COVER if i == 0 else LINK, "mm")
            text(d, x + 330, 885, label, 36, anchor="mm")


def ending(d, cue, t):
    if cue == 3:
        d.rectangle((0, 0, W, H), fill=INK)
        text(d, W // 2, 450, "Cảm ơn thầy cô và các bạn", 80, True, "white", "mm")
        text(d, W // 2, 580, "Nguyễn Minh Khang  –  Wavefront", 44, True, "#5EEAD4", "mm")
        return
    cards = [("Điểm mạnh", COVER, "Đơn giản.\nLuôn phủ đủ bản đồ liên thông,\nkể cả hành lang rộng 1 ô."),
             ("Điểm yếu", LINK, "Quay nhiều ở phòng.\nĐi lặp nhiều ở mê cung.\nKhông bảo đảm tối ưu."),
             ("Nên dùng khi", "#1D4ED8", "Bản đồ dạng mê cung,\ncó lối đi rộng 1 ô.")]
    for i, (head, color, body) in enumerate(cards[:cue + 1]):
        x = 75 + i * 600
        d.rounded_rectangle((x, 260, x + 570, 740), 22, fill="white", outline=color, width=5)
        text(d, x + 35, 295, head, 48, True, color)
        text(d, x + 35, 400, body, 35)


DRAW = [intro, wave, walk, proof, complexity, results, ending]


def frame_base(scene):
    im = Image.new("RGB", (W, H), "#F8FAFC")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 114), fill=INK)
    text(d, 48, 57, SCENES[scene][0], 46, True, "white", "lm")
    text(d, W - 48, 57, "Nguyễn Minh Khang  |  Wavefront", 32, True, "#5EEAD4", "rm")
    return im


def maps(cue):
    """Bản đồ thật của cảnh 6: dùng lại Panel của make_demo nên số trên hình lấy từ đường đi thật."""
    manifest, name = (("report", "room-32-01"), ("partial_block", "raw-8room-32"))[cue]
    case = next(c for c in load_cases(ROOT / "manifests" / f"{manifest}.json") if c.name == name)
    planners = [("Wavefront", wavefront.plan)] if cue == 0 else [("STC", stc.plan), ("Wavefront", wavefront.plan)]
    im = frame_base(5)
    d = ImageDraw.Draw(im)
    size = 640
    xs = [130] if cue == 0 else [190, 1090]
    panels = [Panel(d, label, case, plan(case.grid, case.start), x, 215, size) for x, (label, plan) in zip(xs, planners)]
    if cue == 0:
        text(d, 900, 260, "room-32-01  (32 × 32)", 46, True, COVER)
        for y, color, label in ((380, COVER, "Bước vào ô mới"), (450, LINK, "Bước đi lại qua ô đã phủ")):
            d.line((900, y + 24, 980, y + 24), fill=color, width=12)
            text(d, 1010, y, label, 38)
        text(d, 900, 580, "Đường bậc thang bám theo\ncác vòng sóng → quay nhiều", 40, True)
    return im, panels, size


def check():
    """Các số đọc trong lời thoại phải khớp với kết quả chạy thật."""
    assert (len(PATH) - 1, len(DIST), DIST[3, 3], PATH[7], PATH[12]) == (16, 14, 6, (3, 2), (2, 2))
    get = lambda m, n: next(c for c in load_cases(ROOT / "manifests" / f"{m}.json") if c.name == n)
    room, door = get("report", "room-32-01"), get("partial_block", "raw-8room-32")
    a = measure_path(room.grid, room.start, wavefront.plan(room.grid, room.start))
    b = measure_path(door.grid, door.start, wavefront.plan(door.grid, door.start))
    c = measure_path(door.grid, door.start, stc.plan(door.grid, door.start))
    assert a.complete and a.unique_cells == 808
    assert b.complete and b.unique_cells == 806 and round(100 * b.overlap_ratio, 1) == 22.2
    assert round(100 * c.unique_cells / c.reachable_cells, 1) == 4.5


def render(job):
    scene, chosen = job
    out = OUT / f"_wavefront_{scene}_{chosen[0]}.mp4"
    video = subprocess.Popen([encoder(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                              "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                              "-preset", "veryfast", str(out)], stdin=subprocess.PIPE)
    base, cues, state = frame_base(scene), SCENES[scene][1], None
    lengths = [round(seconds(c) * FPS) for c in cues]
    for cue in chosen:
        count = lengths[cue]
        for f in range(count):
            if scene == 5 and cue < 3:
                if f == 0 and cue in (0, 2):
                    state = maps(cue // 2)
                im, panels, size = state
                # Câu 1 và 2 chung một lượt chạy; chạy xong ở 85% thời gian để còn xem kết quả
                now, total = (f, count) if cue == 2 else (f + cue * lengths[0], lengths[0] + lengths[1])
                part = min(1, now / total / .85)
                d = ImageDraw.Draw(im)
                for p in panels:
                    moving = p.i + 1 < len(p.path)
                    p.advance(d, part * max(q.goal.steps + q.goal.turns_90 for q in panels))
                    if moving and p.i + 1 == len(p.path):
                        p.finish(d)
                im = im.copy()
                for p in panels:
                    p.overlay(ImageDraw.Draw(im), size)
            else:
                im = base.copy()
                DRAW[scene](ImageDraw.Draw(im), cue, f / count)
            video.stdin.write(im.tobytes())
    video.stdin.close()
    if video.wait():
        raise SystemExit(f"ffmpeg lỗi khi ghi {out}")
    return out


def stamp(s, sep=","):
    ms = round(s * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02}{sep}{ms % 1000:03}"


def write_script():
    """Phụ đề .srt và lời thoại .md, cùng mốc thời gian với video. Trả về tổng số giây."""
    now, n, srt, md = 0.0, 0, [], [
        "# T14 – Lời thoại video Wavefront (Nguyễn Minh Khang)", "",
        "Sinh bằng `python -m report.make_wavefront_video`; muốn đổi lời thì sửa `SCENES` trong file đó. "
        "Video không tiếng, 1920×1080, 30 fps. Đọc mỗi câu khi tới mốc thời gian của nó. \"BA sao\" là BA*."]
    for i, (title, cues) in enumerate(SCENES):
        md += ["", f"## Cảnh {i + 1}: {title}", "", "| Bắt đầu | Lời thoại |", "|---|---|"]
        for cue in cues:
            n, end = n + 1, now + round(seconds(cue) * FPS) / FPS
            srt += [str(n), f"{stamp(now)} --> {stamp(end - .1)}", cue, ""]
            md.append(f"| {int(now) // 60}:{int(now) % 60:02} | {cue} |")
            now = end
    (OUT / "wavefront.srt").write_text("\n".join(srt), encoding="utf-8")
    (ROOT / "report" / "T14_wavefront.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return now


def main():
    check()
    OUT.mkdir(parents=True, exist_ok=True)
    total = write_script()
    # Mỗi câu một tiến trình, trừ hai câu đầu của cảnh 6 dùng chung một lượt chạy bản đồ
    jobs = [(s, [c]) for s, (_, cues) in enumerate(SCENES) for c in range(len(cues)) if (s, c) not in ((5, 0), (5, 1))]
    with ProcessPoolExecutor(min(8, os.cpu_count() or 1)) as pool:
        parts = list(pool.map(render, sorted([*jobs, (5, [0, 1])])))
    listing = OUT / "_wavefront.txt"
    listing.write_text("".join(f"file '{p.name}'\n" for p in parts), encoding="utf-8")
    subprocess.run([encoder(), "-y", "-loglevel", "error", "-f", "concat", "-i", str(listing), "-c", "copy",
                    "-movflags", "+faststart", str(OUT / "wavefront.mp4")], check=True)
    for p in (*parts, listing):
        p.unlink()
    print(f"out/demo/wavefront.mp4: {int(total) // 60}:{int(total) % 60:02}")


if __name__ == "__main__":
    main()
