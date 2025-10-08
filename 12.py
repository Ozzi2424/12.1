import tkinter as tk
import random


GRID_SIZE = 10
CELL = 36
MARGIN = 30
GAP = 60
PANEL_H = 60

WATER = '#0b1220'
LINE = '#334155'
TEXT = '#e5e7eb'
HIT = '#ef4444'
MISS = '#3b82f6'
SHIP = '#3f83f8'

FLEET_SPEC = [(4, 1), (3, 2), (2, 3), (1, 4)]

def in_bounds(row: int, col: int) -> bool: #Проверка границ
    return 0 <= row < GRID_SIZE and 0 <= col < GRID_SIZE

def neighbors8(row: int, col: int): 
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if dr == 0 and dc == 0:
                continue
            rr, cc = row + dr, col + dc
            if in_bounds(rr, cc):
                yield rr, cc

class Board:
    def __init__(self):
        self.ships: set[tuple[int, int]] = set()
        self.blocked: set[tuple[int, int]] = set()
        self.hits: set[tuple[int, int]] = set()
        self.misses: set[tuple[int, int]] = set()
    def can_place(self, cells: list[tuple[int, int]]) -> bool:#Проверка возможности размещения
        for cell in cells:
            if cell in self.ships or cell in self.blocked:
                return False
        return True

    def commit_ship(self, cells: list[tuple[int, int]]):
        for r, c in cells:
            self.ships.add((r, c))
            for rr, cc in neighbors8(r, c):
                self.blocked.add((rr, cc))

    def place_fleet(self, strategy: str = 'ряд'):
        # Расстановка флота
        self.ships.clear(); self.blocked.clear(); self.hits.clear(); self.misses.clear()
        def try_place_sequence(seq, length):
            for r,c in seq:  # Перебираем клетки в выбранной последовательности
                if c + length <= GRID_SIZE:
                    cells=[(r, c+i) for i in range(length)]
                    if self.can_place(cells): self.commit_ship(cells); return True
                if r + length <= GRID_SIZE:
                    cells=[(r+i, c) for i in range(length)]
                    if self.can_place(cells): self.commit_ship(cells); return True
            return False
        def seq_row():  # ряд
            rows = list(range(0,GRID_SIZE,2)) + list(range(1,GRID_SIZE,2))
            for r in rows:
                for c in range(GRID_SIZE): yield r,c
        def seq_col():  # столбец
            cols = list(range(0,GRID_SIZE,2)) + list(range(1,GRID_SIZE,2))
            for c in cols:
                for r in range(GRID_SIZE): yield r,c
        def seq_diag():  # диагональ
            for d in range(GRID_SIZE*2-1):
                for r in range(GRID_SIZE):
                    c=d-r
                    if 0<=c<GRID_SIZE: yield r,c
        def seq_border():  # граница
            for c in range(GRID_SIZE): yield 0,c
            for r in range(1,GRID_SIZE): yield r,GRID_SIZE-1
            for c in range(GRID_SIZE-2,-1,-1): yield GRID_SIZE-1,c
            for r in range(GRID_SIZE-2,0,-1): yield r,0
            for r in range(1,GRID_SIZE-1):
                for c in range(1,GRID_SIZE-1): yield r,c
        def seq_center():  # центр
            center=GRID_SIZE//2
            order=sorted(((abs(r-center)+abs(c-center),r,c) for r in range(GRID_SIZE) for c in range(GRID_SIZE)))
            for _,r,c in order: yield r,c
        def place_random(length):  # случайно
            for _ in range(5000):
                hor = random.choice([True,False])
                if hor:
                    r=random.randrange(GRID_SIZE); c=random.randrange(GRID_SIZE-length+1)
                    cells=[(r,c+i) for i in range(length)]
                else:
                    r=random.randrange(GRID_SIZE-length+1); c=random.randrange(GRID_SIZE)
                    cells=[(r+i,c) for i in range(length)]
                if self.can_place(cells): self.commit_ship(cells); return True
            return False
        key=strategy
        trans={'ряд':'row','столбец':'col','диагональ':'diag','граница':'border','центр':'center','случайно':'random'}
        eng=trans.get(key,key)
        seq_map={'row':seq_row,'col':seq_col,'diag':seq_diag,'border':seq_border,'center':seq_center}
        for length, count in FLEET_SPEC:
            for _ in range(count):
                if eng=='random':
                    ok=place_random(length)
                else:
                    ok=try_place_sequence(seq_map.get(eng,seq_row)(), length)
                if not ok: raise RuntimeError('Failed to place fleet')

    def shoot(self, row: int, col: int) -> str:
        cell = (row, col)
        if cell in self.hits or cell in self.misses:
            return 'repeat'
        if cell in self.ships:
            self.hits.add(cell)
            return 'hit'
        self.misses.add(cell)
        return 'miss'

    def all_sunk(self) -> bool:
        return self.ships.issubset(self.hits)

class Bot:
    def __init__(self):
        self.to_hunt = {(r, c) for r in range(GRID_SIZE) for c in range(GRID_SIZE)}
        self.targets: list[tuple[int, int]] = []
        self.tried: set[tuple[int, int]] = set()
        self.current_hits: list[tuple[int, int]] = []

    def add_targets_around(self, row: int, col: int):
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            rr, cc = row + dr, col + dc
            if in_bounds(rr, cc) and (rr, cc) not in self.tried:
                self.targets.append((rr, cc))

    def choose(self) -> tuple[int, int]: #ФО
        if self.targets:
            return self.targets.pop(0)
        choices = [(r, c) for (r, c) in self.to_hunt if (r + c) % 2 == 0] or list(self.to_hunt)
        return random.choice(choices)

    def line_extend_targets(self):
        if len(self.current_hits) < 2: return
        rows = {r for r,_ in self.current_hits}; cols = {c for _,c in self.current_hits}
        if len(rows) == 1:  # Горизонтальный корабль
            r = next(iter(rows)); cs = sorted(c for _,c in self.current_hits)
            for dc in (-1, 1):# Стреляем влево и вправо
                c = cs[0]-1 if dc==-1 else cs[-1]+1
                if in_bounds(r,c) and (r,c) not in self.tried: self.targets.append((r,c))
        elif len(cols) == 1:# Вертикальный корабль
            c = next(iter(cols)); rs = sorted(r for r,_ in self.current_hits)
            for dr in (-1, 1):# Стреляем вверх и вниз
                r = rs[0]-1 if dr==-1 else rs[-1]+1
                if in_bounds(r,c) and (r,c) not in self.tried: self.targets.append((r,c))

    def mark(self, row: int, col: int, result: str):
        self.tried.add((row, col))
        self.to_hunt.discard((row, col))
        if result == 'hit':
            self.current_hits.append((row, col))
            self.line_extend_targets()
            if len(self.current_hits) == 1:
                self.add_targets_around(row, col)
        elif result == 'miss':
            pass

class Game:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.width = MARGIN + GRID_SIZE * CELL + GAP + GRID_SIZE * CELL + MARGIN
        self.height = MARGIN + GRID_SIZE * CELL + MARGIN + PANEL_H
        self.canvas = tk.Canvas(root, width=self.width, height=self.height, bg=WATER, highlightthickness=0)
        self.canvas.pack()
        self.status = tk.StringVar(value='Добро пожаловать! Нажмите Старт')
        panel = tk.Frame(root, bg=WATER); panel.pack(fill='x')
        tk.Label(panel, textvariable=self.status, fg=TEXT, bg=WATER, font=('Segoe UI', 11)).pack(side='left', padx=10, pady=8)
        # Выбор стратегии размещения
        self.place_var = tk.StringVar(value='ряд')
        tk.OptionMenu(panel, self.place_var, 'ряд', 'столбец', 'диагональ', 'граница', 'центр', 'случайно').pack(side='right', padx=6)
        tk.Label(panel, text='Размещение:', fg=TEXT, bg=WATER).pack(side='right')
        tk.Button(panel, text='Старт', command=self.new_game).pack(side='right', padx=10)

        self.player_board = Board(); self.bot_board = Board(); self.bot_ai = Bot(); self.player_turn = True
        self.canvas.bind('<Button-1>', self.on_click)
        self.draw(welcome=True)

    def new_game(self):
        self.player_board = Board(); self.bot_board = Board(); self.bot_ai = Bot()

        player_strategy = self.place_var.get()
        self.player_board.place_fleet(player_strategy)
        self.bot_board.place_fleet('случайно')
        self.player_turn = True
        self.status.set('Ваш ход: клик по правому полю (бот)')
        self.draw()

    def board_to_xy(self, right: bool, row: int, col: int) -> tuple[int, int, int, int]:
        left_x = MARGIN + (GRID_SIZE * CELL + GAP if right else 0)
        x0 = left_x + col * CELL
        y0 = MARGIN + row * CELL
        return x0, y0, x0 + CELL, y0 + CELL

    def cell_from_xy(self, x: int, y: int, right: bool):
        left_x = MARGIN + (GRID_SIZE * CELL + GAP if right else 0)
        if not (left_x <= x < left_x + GRID_SIZE * CELL and MARGIN <= y < MARGIN + GRID_SIZE * CELL):
            return None
        col = (x - left_x) // CELL
        row = (y - MARGIN) // CELL
        return row, col

    def draw_grid(self, right: bool):
        x0 = MARGIN + (GRID_SIZE * CELL + GAP if right else 0)
        self.canvas.create_rectangle(x0, MARGIN, x0 + GRID_SIZE * CELL, MARGIN + GRID_SIZE * CELL, fill=WATER, outline=WATER)
        for i in range(GRID_SIZE + 1):
            x = x0 + i * CELL; y = MARGIN + i * CELL
            self.canvas.create_line(x0, y, x0 + GRID_SIZE * CELL, y, fill=LINE, width=2)
            self.canvas.create_line(x, MARGIN, x, MARGIN + GRID_SIZE * CELL, fill=LINE, width=2)
        for i in range(GRID_SIZE):
            self.canvas.create_text(x0 - 12, MARGIN + i * CELL + CELL / 2, text=str(i + 1), fill=TEXT)
            self.canvas.create_text(x0 + i * CELL + CELL / 2, MARGIN + GRID_SIZE * CELL + 12, text=chr(65 + i), fill=TEXT)
        self.canvas.create_text(x0 + GRID_SIZE * CELL // 2, MARGIN - 12, text=('Бот' if right else 'Вы'), fill=TEXT, font=('Segoe UI', 12, 'bold'))

    def draw_board(self, board: Board, right: bool, show_ships: bool):
        if show_ships:
            for r, c in board.ships:
                a, b, c2, d = self.board_to_xy(right, r, c)
                self.canvas.create_rectangle(a + 4, b + 4, c2 - 4, d - 4, fill=SHIP, outline='')
        for r, c in board.misses:
            a, b, c2, d = self.board_to_xy(right, r, c)
            cx, cy = (a + c2) // 2, (b + d) // 2
            self.canvas.create_oval(cx - 5, cy - 5, cx + 5, cy + 5, fill=MISS, outline='')
        for r, c in board.hits:
            a, b, c2, d = self.board_to_xy(right, r, c)
            self.canvas.create_line(a + 6, b + 6, c2 - 6, d - 6, fill=HIT, width=3)
            self.canvas.create_line(a + 6, d - 6, c2 - 6, b + 6, fill=HIT, width=3)

    def draw(self, welcome: bool=False):
        self.canvas.delete('all')
        self.draw_grid(False); self.draw_grid(True)
        self.draw_board(self.player_board, right=False, show_ships=True)
        self.draw_board(self.bot_board, right=True, show_ships=False)
        if welcome:
            self.canvas.create_rectangle(0, 0, self.width, self.height, fill='#000000', outline='', stipple='gray50')
        elif self.player_board.all_sunk() or self.bot_board.all_sunk():
            self.canvas.create_rectangle(0, 0, self.width, self.height, fill='#000000', outline='', stipple='gray50')
            msg = 'Вы победили!' if self.bot_board.all_sunk() else 'Бот победил'
            self.canvas.create_text(self.width // 2, self.height // 2, text=msg, fill=TEXT, font=('Segoe UI', 24, 'bold'))

    def player_shoot(self, row: int, col: int):
        res = self.bot_board.shoot(row, col)
        if res == 'repeat':
            return
        self.draw()
        if self.bot_board.all_sunk():
            self.status.set('Вы победили!'); return
        if res == 'miss':
            self.player_turn = False
            self.status.set('Ход бота...')
            self.root.after(400, self.bot_turn)

    def bot_turn(self):
        if self.player_turn:
            return
        r, c = self.bot_ai.choose()
        res = self.player_board.shoot(r, c)
        self.bot_ai.mark(r, c, res)
        self.draw()
        if self.player_board.all_sunk():
            self.status.set('Бот победил'); return
        if res == 'miss':
            self.player_turn = True
            self.status.set('Ваш ход: клик по правому полю (бот)')
        else:
            self.root.after(350, self.bot_turn)

    def on_click(self, e):
        if not self.player_turn or self.bot_board.all_sunk() or self.player_board.all_sunk():
            return
        cell = self.cell_from_xy(e.x, e.y, right=True)
        if cell:
            self.player_shoot(*cell)

if __name__ == '__main__':
    root = tk.Tk(); root.title('Морской бой — Игрок vs Бот')
    Game(root)
    root.mainloop()


