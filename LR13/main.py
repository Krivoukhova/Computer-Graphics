"""
Лабораторная работа 13. Отсечение и закрашивание многоугольников.
"""
import math
import sys

GW, GH = 750, 650
CELL = 1
SCALE = 12.5

COLORS = {"красный": "#e53935", "зелёный": "#43a047", "синий": "#1e88e5",
          "жёлтый": "#fdd835", "оранжевый": "#fb8c00", "фиолетовый": "#8e24aa"}

TESTS = {
    1: ("Вогнутый многоугольник и прямоугольное окно",
        [(6, 6), (30, 3), (54, 8), (40, 20), (54, 34), (28, 28), (8, 36), (18, 20)],
        [(14, 9), (46, 9), (46, 30), (14, 30)]),
    2: ("Треугольник и выпуклый пятиугольник",
        [(8, 34), (30, 3), (55, 34)],
        [(18, 8), (42, 8), (50, 22), (30, 36), (12, 24)]),
    3: ("Многоугольник целиком внутри окна",
        [(22, 12), (32, 8), (40, 14), (38, 26), (26, 28), (20, 20)],
        [(10, 5), (52, 5), (52, 34), (10, 34)]),
    4: ("Многоугольник целиком снаружи окна",
        [(4, 4), (16, 3), (18, 14), (5, 16)],
        [(30, 10), (54, 10), (54, 34), (30, 34)]),
}

def cross(ax, ay, bx, by):
    return ax * by - ay * bx


def area2(poly):
    return sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1]
               for i in range(len(poly)))


def is_convex(poly):
    n = len(poly)
    if n < 3:
        return False
    sgn = 0
    for i in range(n):
        a, b, c = poly[i], poly[(i + 1) % n], poly[(i + 2) % n]
        z = cross(b[0] - a[0], b[1] - a[1], c[0] - b[0], c[1] - b[1])
        if abs(z) < 1e-9:
            continue
        s = 1 if z > 0 else -1
        if sgn == 0:
            sgn = s
        elif s != sgn:
            return False
    return sgn != 0


def side(a, b, p):
    """Знак положения p относительно направленной прямой a->b (>0 - слева)."""
    return cross(b[0] - a[0], b[1] - a[1], p[0] - a[0], p[1] - a[1])


def intersect(p, q, a, b):
    """Пересечение отрезка pq с прямой ab."""
    dp, dq = side(a, b, p), side(a, b, q)
    t = dp / (dp - dq)
    return (p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1]))


def clip_by_edge(subject, a, b, orient):
    """Один шаг Сазерленда-Ходжмена: отсечение по прямой a->b.
    Возвращает (новый многоугольник, строки лога)."""
    out, log = [], []
    inside = lambda p: orient * side(a, b, p) >= -1e-9
    for i in range(len(subject)):
        s, e = subject[i - 1], subject[i]
        s_in, e_in = inside(s), inside(e)
        if e_in and s_in:
            out.append(e)
            log.append("  %s -> %s: обе внутри, в результат %s" % (fmt(s), fmt(e), fmt(e)))
        elif e_in and not s_in:
            x = intersect(s, e, a, b)
            out += [x, e]
            log.append("  %s -> %s: входит, добавлены %s и %s" % (fmt(s), fmt(e), fmt(x), fmt(e)))
        elif s_in and not e_in:
            x = intersect(s, e, a, b)
            out.append(x)
            log.append("  %s -> %s: выходит, добавлена %s" % (fmt(s), fmt(e), fmt(x)))
        else:
            log.append("  %s -> %s: обе снаружи, ничего" % (fmt(s), fmt(e)))
    return out, log


def fmt(p):
    return "(%.1f; %.1f)" % (p[0], p[1])

def bresenham(x0, y0, x1, y1):
    pts = []
    dx, dy = abs(x1 - x0), abs(y1 - y0)
    sx = 1 if x1 > x0 else -1
    sy = 1 if y1 > y0 else -1
    err = dx - dy
    while True:
        pts.append((x0, y0))
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x0 += sx
        if e2 < dx:
            err += dx
            y0 += sy
    return pts


def outline_cells(poly):
    cells = set()
    n = len(poly)
    if n == 0:
        return cells
    if n == 1:
        return {(int(poly[0][0]), int(poly[0][1]))}
    for i in range(n):
        a, b = poly[i - 1], poly[i]
        cells.update(bresenham(int(math.floor(a[0])), int(math.floor(a[1])),
                               int(math.floor(b[0])), int(math.floor(b[1]))))
    return cells


def scanline_fill(poly):
    """Построчная заливка. Строка y берётся по центру пикселя (y + 0.5).
    Ребро учитывается при ymin <= yc < ymax: верхний конец и горизонтальные
    рёбра игнорируются, вершины не считаются дважды."""
    spans = []
    n = len(poly)
    if n < 3:
        return spans
    ys = [p[1] for p in poly]
    for y in range(max(0, int(math.floor(min(ys)))), min(GH - 1, int(math.ceil(max(ys)))) + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            (x0, y0), (x1, y1) = poly[i - 1], poly[i]
            if y0 == y1:
                continue
            lo, hi = (y0, y1) if y0 < y1 else (y1, y0)
            if lo <= yc < hi:
                xs.append(x0 + (yc - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            x0 = max(0, int(math.ceil(xs[k] - 0.5)))
            x1 = min(GW, int(math.ceil(xs[k + 1] - 0.5)))
            if x1 > x0:
                spans.append((x0, y, x1))
    return spans


class Model:
    def __init__(self):
        self.subject, self.window = [], []
        self.fill_color = COLORS["синий"]
        self.reset_clip()

    def reset_clip(self):
        self.cur = list(self.subject)
        self.k = 0
        self.filled = False
        self.log = []

    def load_test(self, n):
        title, s, w = TESTS[n]
        self.subject = [(x * SCALE, y * SCALE) for x, y in s]
        self.window = [(x * SCALE, y * SCALE) for x, y in w]
        self.reset_clip()
        self.log = ["Тест %d: %s" % (n, title)]

    def ready(self):
        return len(self.subject) >= 3 and len(self.window) >= 3 and is_convex(self.window)

    def step(self):
        """Следующий шаг: отсечение по очередному ребру окна, затем заливка."""
        if not self.ready():
            if len(self.window) >= 3 and not is_convex(self.window):
                self.log.append("Окно не выпуклое - алгоритм неприменим.")
            else:
                self.log.append("Нужен многоугольник (>=3 вершин) и окно (>=3 вершин).")
            return False
        if self.k == 0 and not self.log_started():
            self.log.append("Ориентация окна: %s" %
                            ("против часовой" if self.orient() > 0 else "по часовой"))
        n = len(self.window)
        if self.k < n:
            a, b = self.window[self.k], self.window[(self.k + 1) % n]
            if not self.cur:
                self.log.append("Ребро окна %d: многоугольник пуст, пропуск." % (self.k + 1))
            else:
                new, lg = clip_by_edge(self.cur, a, b, self.orient())
                self.log.append("Ребро окна %d: %s -> %s, вершин было %d, стало %d" %
                                (self.k + 1, fmt(a), fmt(b), len(self.cur), len(new)))
                self.log += lg
                self.cur = new
            self.k += 1
            if self.k == n:
                self.log.append("Отсечение завершено. Вершин результата: %d" % len(self.cur))
                if not self.cur:
                    self.log.append("Многоугольник целиком вне окна.")
            return True
        if not self.filled:
            self.filled = True
            self.log.append("Заливка построчным алгоритмом, цвет %s" % self.fill_color)
            return True
        return False

    def log_started(self):
        return any(s.startswith("Ориентация") for s in self.log)

    def orient(self):
        return 1 if area2(self.window) > 0 else -1

    def run_all(self):
        while self.step():
            pass

    def layers(self):
        fill = scanline_fill(self.cur) if self.filled else []
        return {"fill": fill,
                "subject": outline_cells(self.subject),
                "window": outline_cells(self.window),
                "result": outline_cells(self.cur) if self.k >= len(self.window) and self.window else set(),
                "partial": outline_cells(self.cur) if 0 < self.k < len(self.window) else set()}


LEGEND = (("Многоугольник", "#1e88e5"), ("Окно отсечения", "#d32f2f"),
          ("Промежуточный результат", "#fb8c00"), ("Результат", "#212121"))


def vertex_labels(model):
    """Номера вершин результата отсечения (в координатах растра)."""
    if model.window and model.k >= len(model.window):
        return [(p[0], p[1], str(i)) for i, p in enumerate(model.cur)]
    return []


def stats_text(model):
    t = "Многоугольник: %d вершин\nОкно: %d вершин" % (len(model.subject), len(model.window))
    if model.window and model.k >= len(model.window):
        t += "\nРезультат: %d вершин" % len(model.cur)
    return t


def render_png(model, path):
    from PIL import Image, ImageDraw, ImageFont
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 12)
    except OSError:
        font = ImageFont.load_default()
    img = Image.new("RGB", (GW, GH), "white")
    d = ImageDraw.Draw(img)
    L = model.layers()
    for x in range(0, GW, 50):
        d.line([x, 0, x, GH], fill="#eeeeee")
    for y in range(0, GH, 50):
        d.line([0, y, GW, y], fill="#eeeeee")
    for x0, y, x1 in L["fill"]:
        d.line([x0, y, x1 - 1, y], fill=model.fill_color)
    for key, col in (("subject", "#1e88e5"), ("partial", "#fb8c00"), ("window", "#d32f2f"),
                     ("result", "#212121")):
        for x, y in L[key]:
            d.rectangle([x, y, x + 1, y + 1], fill=col)
    for pts, col in ((model.subject, "#1e88e5"), (model.window, "#d32f2f")):
        for x, y in pts:
            d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=col)
    for x, y, t in vertex_labels(model):
        d.text((x - 3, y - 20), t, fill="#1b5e20", font=font)
    for i, (name, col) in enumerate(LEGEND):
        d.rectangle([GW - 230, 10 + i * 18, GW - 218, 22 + i * 18], fill=col)
        d.text((GW - 210, 8 + i * 18), name, fill="black", font=font)
    img.save(path)


def run_gui():
    import tkinter as tk
    from tkinter import ttk

    m = Model()
    root = tk.Tk()
    cv = tk.Canvas(root, width=GW * CELL, height=GH * CELL, bg="white")
    cv.grid(row=0, column=0, rowspan=3, padx=4, pady=4)

    side_panel = ttk.Frame(root)
    side_panel.grid(row=0, column=1, sticky="n", padx=4, pady=4)
    mode = tk.StringVar(value="subject")
    ttk.Radiobutton(side_panel, text="Рисуем многоугольник", variable=mode, value="subject").pack(anchor="w")
    ttk.Radiobutton(side_panel, text="Рисуем окно (выпуклое)", variable=mode, value="window").pack(anchor="w")
    ttk.Label(side_panel, text="Цвет заливки:").pack(anchor="w", pady=(8, 0))
    color_var = tk.StringVar(value="синий")
    cb = ttk.Combobox(side_panel, textvariable=color_var, values=list(COLORS), state="readonly", width=14)
    cb.pack(anchor="w")
    stats = ttk.Label(side_panel, text="", justify="left")
    stats.pack(anchor="w", pady=(8, 0))
    ttk.Label(side_panel, text="ЛКМ: добавить вершину / перетащить вершину\nПКМ: удалить ближайшую вершину",
              justify="left").pack(anchor="w", pady=(6, 0))
    log_box = tk.Text(root, width=52, height=28, font=("Consolas", 9))
    log_box.grid(row=1, column=1, padx=4, sticky="n")

    photo = tk.PhotoImage(width=GW, height=GH)
    cv.create_image(0, 0, image=photo, anchor="nw")

    def redraw():
        cv.delete("overlay")
        photo.put("white", to=(0, 0, GW, GH))
        for x in range(0, GW, 50):
            photo.put("#eeeeee", to=(x, 0, x + 1, GH))
        for y in range(0, GH, 50):
            photo.put("#eeeeee", to=(0, y, GW, y + 1))
        L = m.layers()
        for x0, y, x1 in L["fill"]:
            photo.put(m.fill_color, to=(x0, y, x1, y + 1))
        for key, col in (("subject", "#1e88e5"), ("partial", "#fb8c00"),
                         ("window", "#d32f2f"), ("result", "#212121")):
            for x, y in L[key]:
                photo.put(col, to=(x, y, min(GW, x + 2), min(GH, y + 2)))
        for pts, col in ((m.subject, "#1e88e5"), (m.window, "#d32f2f")):
            for x, y in pts:
                cv.create_oval(x - 4, y - 4, x + 4, y + 4, fill=col, outline=col, tags="overlay")
        for x, y, t in vertex_labels(m):
            cv.create_text(x, y - 12, text=t, fill="#1b5e20", font=("Arial", 9, "bold"), tags="overlay")
        for i, (name, col) in enumerate(LEGEND):
            cv.create_rectangle(GW - 230, 10 + i * 18, GW - 218, 22 + i * 18, fill=col, outline="", tags="overlay")
            cv.create_text(GW - 210, 16 + i * 18, text=name, anchor="w", font=("Arial", 9), tags="overlay")
        stats.config(text=stats_text(m))
        log_box.delete("1.0", "end")
        log_box.insert("end", "\n".join(m.log[-200:]))
        log_box.see("end")

    def changed():
        m.reset_clip()
        redraw()

    drag = {"pts": None, "i": -1}

    def nearest(x, y, radius):
        """Ближайшая вершина (обеих фигур) в радиусе radius пикселей экрана."""
        best, bd = None, radius
        for pts in (m.subject, m.window):
            for i, (vx, vy) in enumerate(pts):
                dd = math.hypot(vx * CELL - x, vy * CELL - y)
                if dd <= bd:
                    best, bd = (pts, i), dd
        return best

    def click(e):
        hit = nearest(e.x, e.y, 9)
        if hit:
            drag["pts"], drag["i"] = hit
            return
        if 0 <= e.x < GW and 0 <= e.y < GH:
            (m.subject if mode.get() == "subject" else m.window).append((float(e.x), float(e.y)))
            changed()

    def move(e):
        if drag["pts"] is not None:
            x, y = min(GW - 1, max(0, e.x)), min(GH - 1, max(0, e.y))
            drag["pts"][drag["i"]] = (float(x), float(y))
            changed()

    def release(e):
        drag["pts"] = None

    def undo(e):
        hit = nearest(e.x, e.y, 14)
        if hit:
            hit[0].pop(hit[1])
            changed()

    cv.bind("<Button-1>", click)
    cv.bind("<B1-Motion>", move)
    cv.bind("<ButtonRelease-1>", release)
    cv.bind("<Button-3>", undo)

    def do_step():
        m.fill_color = COLORS[color_var.get()]
        m.step()
        redraw()

    def do_all():
        m.fill_color = COLORS[color_var.get()]
        m.reset_clip()
        m.run_all()
        redraw()

    def clear():
        m.subject, m.window = [], []
        changed()

    def test(n):
        m.load_test(n)
        redraw()

    def recolor(_=None):
        m.fill_color = COLORS[color_var.get()]
        redraw()

    cb.bind("<<ComboboxSelected>>", recolor)
    for text, cmd in (("Шаг (ребро окна / заливка)", do_step), ("Выполнить всё", do_all),
                      ("Начать заново", changed), ("Очистить", clear),
                      ("Тест 1: вогнутый + прямоугольник", lambda: test(1)),
                      ("Тест 2: треугольник + пятиугольник", lambda: test(2)),
                      ("Тест 3: многоугольник внутри окна", lambda: test(3)),
                      ("Тест 4: многоугольник вне окна", lambda: test(4))):
        ttk.Button(side_panel, text=text, command=cmd).pack(fill="x", pady=2)
    test(1)
    root.mainloop()


if __name__ == "__main__":
    if "--png" in sys.argv:
        out = sys.argv[sys.argv.index("--png") + 1]
        t = int(sys.argv[sys.argv.index("--test") + 1]) if "--test" in sys.argv else 1
        steps = int(sys.argv[sys.argv.index("--steps") + 1]) if "--steps" in sys.argv else 99
        mod = Model()
        mod.load_test(t)
        for _ in range(steps):
            if not mod.step():
                break
        render_png(mod, out)
        print("\n".join(mod.log))
    else:
        run_gui()