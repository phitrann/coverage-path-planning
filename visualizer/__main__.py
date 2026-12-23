import os
from functools import lru_cache

os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')
import pygame as pg

from .simulation import Simulation, scenarios

W, H = 1440, 900
BG, INK, GRAY, EDGE = '#f6f7f8', '#14202c', '#475666', '#c9d1d9'
WALL, COVER, AGAIN, MISSED, ROBOT = '#343b45', '#007466', '#cc5100', '#ffbab7', '#c31334'
BLUE, OPEN, CLOSED = '#164bba', '#ffe18c', '#bbcffb'
PHASES = {'start':'Khởi tạo', 'sweep':'Quét theo dải', 'critical':'Điểm tới hạn',
          'candidates':'Chọn điểm quay lui', 'fallback':'Dự phòng: xét toàn bộ biên',
          'search':'A* tìm đường', 'backtrack':'Đi tới điểm quay lui',
          'home':'Trở về điểm đầu', 'done':'Đã về điểm đầu'}


@lru_cache(None)
def font(size, bold):
    return pg.font.SysFont('segoeui,dejavusans,arial', size, bold=bold)


class Board:
    """Draw only new edges. Rebuild the trail when seeking backwards."""
    def __init__(self, sim, track, box):
        self.track = track
        grid = sim.case.grid
        self.cell = min(box.width//grid.width, box.height//grid.height)
        self.rect = pg.Rect(0, 0, self.cell*grid.width, self.cell*grid.height)
        self.rect.center = box.center
        self.base = pg.Surface(self.rect.size)
        self.base.fill(EDGE)
        for r, row in enumerate(grid.rows):
            for c, v in enumerate(row):
                color = WALL if v == '#' else 'white' if (r,c) in sim.reachable else '#e1e4e8'
                self.base.fill(color, self.tile((r,c)))
        self.base.fill('#cef1ea', self.tile(track.path[0]))
        self.last = -1

    def tile(self, cell):
        n = self.cell
        w = n - int(n >= 7)
        return pg.Rect(cell[1]*n, cell[0]*n, w, w)

    def draw(self, target, sim):
        tr = self.track
        i = sim.index(tr)
        if self.last < 0 or i < self.last:
            self.last, self.trail = 0, self.base.copy()
        for j in range(self.last+1, i+1):
            a, b = map(self.tile, tr.path[j-1:j+1])
            fresh = tr.first[tr.path[j]] == j
            if fresh:
                self.trail.fill('#cef1ea', b)
            pg.draw.line(self.trail, COVER if fresh else AGAIN, a.center, b.center, max(1,self.cell//5))
        self.last = i
        view = self.trail.copy()
        if i == len(tr.path)-1 and not tr.metrics.complete:
            for cell in sim.reachable - tr.first.keys():
                view.fill(MISSED, self.tile(cell))
        if sim.events:
            _, _, info = sim.event
            for key, color in [('expanded', CLOSED), ('frontier', OPEN), ('candidates', BLUE)]:
                for cell in info.get(key, ()):
                    pg.draw.rect(view, color, self.tile(cell).inflate(-6,-6), 7)
            if 'goal' in info:
                pg.draw.rect(view, BLUE, self.tile(info['goal']).inflate(-4,-4), 4)
            if 'node' in info:
                pg.draw.circle(view, BLUE, self.tile(info['node']).center, self.cell//3, 4)
        center = self.tile(tr.path[i]).center
        radius = max(4, self.cell//4)
        pg.draw.circle(view, 'white', center, radius+2)
        pg.draw.circle(view, ROBOT, center, radius)
        target.blit(view, self.rect)


class App:
    def __init__(self):
        self.surface = pg.Surface((W,H))
        self.cases = scenarios()
        self.buttons = []
        self.demo_time = None
        self.load(0)

    def load(self, index):
        self.number = index % len(self.cases)
        self.sim = Simulation(self.cases[self.number])
        self.boards = [Board(self.sim, tr, pg.Rect(36,143,768,576) if self.sim.events else
                             pg.Rect(24+472*j,142,448,448)) for j,tr in enumerate(self.sim.tracks)]

    def text(self,x,y,s,size=21,color=INK,bold=False,right=False):
        pic = font(size,bold).render(str(s),True,color)
        self.surface.blit(pic,(x-pic.get_width() if right else x,y))

    def button(self,x,y,w,label,key,active=False):
        rect = pg.Rect(x,y,w,42)
        self.buttons.append((rect,key))
        pg.draw.rect(self.surface,INK if active else 'white',rect)
        pg.draw.rect(self.surface,INK if active else EDGE,rect,1)
        pic = font(19,True).render(label, True,'white' if active else INK)
        self.surface.blit(pic,pic.get_rect(center=rect.center))

    def compare(self):
        for j,board in enumerate(self.boards):
            tr = board.track
            i = self.sim.index(tr)
            x = 24+j*472
            self.text(x,98,tr.label,27,INK,True)
            done = i+1 == len(tr.path)
            complete = tr.metrics.complete
            label = ('Phủ đủ' if complete else 'Phủ thiếu') if done else f'{tr.count[i]} / {tr.metrics.reachable_cells} ô'
            self.text(x+448,103,label,21,ROBOT if done and not complete else GRAY,True,True)
            board.draw(self.surface,self.sim)
            data = [('Độ phủ',f'{100*tr.count[i]/tr.metrics.reachable_cells:.2f}%'),
                    ('Bước',i),('Quay 90°',tr.times[i]-i),('Đi lại',f'{100*tr.overlap(i):.2f}%'),
                    ('Di chuyển',f'{tr.times[i]} s'),('Tính đường',f'{tr.ms:.2f} ms')]
            for k,(key,value) in enumerate(data):
                col = x+230*(k%2); row = 602+37*(k//2)
                self.text(col,row,key,19,GRAY)
                self.text(col+215,row,value,20,INK,True,True)
        self.text(24,721,'1 bước = 1 s    |    Quay 90° = 1 s    |    Đồng hồ chung: %d s' % self.sim.time,20,GRAY)
        self.text(1415,721,'Thời gian tính đường: đo một lần, không tính vẽ',19,GRAY,False,True)

    def explain(self):
        sim = self.sim
        phase,i,info = sim.event
        tr = sim.tracks[0]
        self.boards[0].draw(self.surface,sim)
        self.text(36,95,'BA*    /    (hàng, cột) tính từ 0',24,INK,True)
        self.text(845,133,PHASES[phase],31,BLUE,True)
        fields = [('Robot',tr.path[i]), ('Đã đi qua',f'{tr.count[i]} / {len(sim.reachable)} ô'),
                  ('Số bước',i),('Lượt quay 90°',tr.times[i]-i)]
        if 'candidates' in info:
            fields.append(('Ứng viên',', '.join(map(str,info['candidates']))))
        if 'goal' in info:
            fields.append(('Đích đoạn nối',info['goal']))
        if phase == 'search':
            g,h = info['g'],info['h']
            fields += [('Nút A* đang xét',info['node']),('f = g + h',f'{g+h} = {g} + {h}'),
                       ('Hàng đợi / đã lấy',f"{len(info['frontier'])} / {len(info['expanded'])}")]
        for k,(label,val) in enumerate(fields):
            self.text(845,202+49*k,label,23,GRAY)
            self.text(1380,202+49*k,val,23,INK,True,True)
        self.text(845,615,'N: chuyển tới giai đoạn tiếp theo',22,INK,True)
        self.text(845,659,'Viền vàng: hàng đợi   /   Xanh nhạt: đã lấy',21,GRAY)
        self.text(845,699,'Viền đậm: ứng viên hoặc đích   /   Vòng: nút A*',21,GRAY)

    def draw(self):
        sim = self.sim
        self.buttons.clear()
        self.surface.fill(BG)
        self.text(24,21,'CCPP   /   Huy',25,INK,True)
        for j,label in enumerate(['1  Phòng','2  Cửa hẹp','3  Mê cung','4  BA*','5  Dự phòng']):
            self.button(210+j*151,16,144,label,pg.K_1+j,j==self.number)
        self.button(991,16,50,'[',pg.K_LEFTBRACKET)
        self.text(1060,23,sim.case.name,21,INK,True)
        self.button(1365,16,50,']',pg.K_RIGHTBRACKET)
        pg.draw.line(self.surface,EDGE,(0,76),(W,76))
        if sim.events: self.explain()
        else: self.compare()
        for x,c,s in [(24,ROBOT,'Robot'),(140,COVER,'Ô mới'),(266,AGAIN,'Đi lại'),(380,MISSED,'Bỏ sót'),(515,WALL,'Tường')]:
            self.surface.fill(c,(x,770,16,16)); self.text(x+23,763,s,19)
        self.text(1415,763,'F11: toàn màn hình     |     Esc: thoát',19,GRAY,False,True)
        self.bar = pg.Rect(24,804,1392,9)
        self.surface.fill(EDGE,self.bar)
        self.surface.fill(COVER,(24,804,round(1392*sim.time/max(1,sim.end)),9))
        self.button(24,836,214,'Space   Tạm dừng' if sim.playing else 'Space   Chạy',pg.K_SPACE,True)
        self.button(250,836,130,'R   Đặt lại',pg.K_r)
        self.button(392,836,115,'←  Lùi',pg.K_LEFT)
        self.button(519,836,115,'Tiếp  →',pg.K_RIGHT)
        self.button(648,836,62,'−',pg.K_MINUS)
        self.text(732,844,f'{sim.speed:g}x',21,INK,True)
        self.button(802,836,62,'+',pg.K_EQUALS)
        if sim.events:
            self.button(880,836,142,'N   Kế pha',pg.K_n)
            self.button(1030,836,135,'F   Dự phòng',pg.K_f)
        else:
            label = 'D   Demo 58 s' if self.demo_time is None else f'Demo   {self.demo_time:04.1f} / 58 s'
            self.button(890,836,253,label,pg.K_d)
        self.button(1175,836,240,'End   Xem kết quả',pg.K_END)
        return self.surface

    def tick(self,dt):
        if self.demo_time is None:
            self.sim.advance(dt)
            return
        self.demo_time += dt
        if self.demo_time >= 29 and self.number == 0:
            self.load(1)
        local = self.demo_time - 29*self.number
        self.sim.seek(self.sim.end * min(1,local/25))
        self.sim.playing = local < 25
        if self.demo_time >= 58:
            self.demo_time = None

    def key(self,key):
        if key in (pg.K_LSHIFT,pg.K_RSHIFT): return
        self.demo_time = None
        sim = self.sim
        if pg.K_1 <= key <= pg.K_5: self.load(key-pg.K_1)
        elif key == pg.K_d:
            self.load(0)
            self.demo_time = 0.0
            self.tick(0)
        elif key == pg.K_f:
            self.load(4)
            self.sim.jump_to('fallback')
        elif key in (pg.K_LEFTBRACKET,pg.K_RIGHTBRACKET): self.load(self.number+(1 if key==pg.K_RIGHTBRACKET else -1))
        elif key == pg.K_SPACE: sim.toggle()
        elif key in (pg.K_r,pg.K_HOME): sim.seek(0)
        elif key == pg.K_END: sim.seek(sim.end)
        elif key == pg.K_n: sim.next_phase()
        elif key in (pg.K_LEFT,pg.K_RIGHT): sim.step(1 if key==pg.K_RIGHT else -1)
        elif key in (pg.K_EQUALS,pg.K_PLUS,pg.K_KP_PLUS): sim.speed=min(8,sim.speed*2)
        elif key in (pg.K_MINUS,pg.K_KP_MINUS): sim.speed=max(0.25,sim.speed/2)

    def click(self,pos):
        if self.bar.inflate(0,16).collidepoint(pos):
            self.demo_time = None
            self.sim.seek((pos[0]-self.bar.x)*self.sim.end/self.bar.width)
        for rect,key in self.buttons:
            if rect.collidepoint(pos):
                self.key(key)
                break


def main():
    pg.display.init(); pg.font.init()
    pg.display.set_caption('Coverage Path Planning  |  Huy')
    desktop = pg.display.get_desktop_sizes()[0]
    scale = min(1,desktop[0]*0.95/W,desktop[1]*0.88/H)
    window = int(W*scale),int(H*scale)
    screen = pg.display.set_mode(window,pg.RESIZABLE)
    app = App(); app.draw()
    clock = pg.time.Clock(); full = False
    viewport = app.surface.get_rect().fit(screen.get_rect())
    try:
        while True:
            dt = clock.tick(60)/1000
            app.tick(dt)
            for e in pg.event.get():
                if e.type==pg.QUIT or (e.type==pg.KEYDOWN and e.key==pg.K_ESCAPE): return
                if e.type==pg.KEYDOWN:
                    if e.key==pg.K_F11:
                        full = not full
                        screen = pg.display.set_mode(desktop if full else window,pg.FULLSCREEN if full else pg.RESIZABLE)
                    else: app.key(e.key)
                if e.type==pg.MOUSEBUTTONDOWN and e.button==1 and viewport.collidepoint(e.pos):
                    app.click(((e.pos[0]-viewport.x)*W//viewport.w,(e.pos[1]-viewport.y)*H//viewport.h))
            viewport = app.surface.get_rect().fit(screen.get_rect())
            screen.fill(BG)
            screen.blit(pg.transform.smoothscale(app.draw(),viewport.size),viewport)
            pg.display.flip()
    finally:
        pg.quit()


if __name__=='__main__':
    main()