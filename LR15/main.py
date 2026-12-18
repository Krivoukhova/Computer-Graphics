"""
Лабораторная работа 15. 
Сохранение в OBJ.
"""
import math
import tkinter as tk
from tkinter import ttk
 
PI = math.pi
LO, HI = 0.0, 2 * PI
SAMPLES = 300
EPS = 0.5
Y_HALF = 2.2
 
 
def f(x, z):
    """Функция 9г."""
    return -2.0 * math.sin((PI / 4 - 2 * x + 4 * z) / 2.0) * math.sin(x * x)
 
class Camera:
    def __init__(self, W, H, yaw, pitch, zoom):
        self.cx, self.cy = W / 2, H / 2
        self.s = min(W, H) / 9.0 * zoom
        a, b = math.radians(yaw), math.radians(pitch)
        self.ca, self.sa = math.cos(a), math.sin(a)
        self.cb, self.sb = math.cos(b), math.sin(b)
 
    def proj(self, x, y, z):
        """Мировые (x,y,z) -> (экранный x, экранный y, глубина)."""
        X, Z = x - PI, z - PI
        x1 = X * self.ca + Z * self.sa
        z1 = -X * self.sa + Z * self.ca
        y2 = y * self.cb - z1 * self.sb
        z2 = y * self.sb + z1 * self.cb
        return self.cx + self.s * x1, self.cy - self.s * y2, z2
 
 
def pick_step(s):
    for st in (0.25, 0.5, 1.0, 2.0, 5.0):
        if s * st >= 28:
            return st
    return 5.0
 
 
def draw_axes_and_grid(c, cam, p):
    step = pick_step(cam.s)
    n = int(HI / step + 1e-9)
    if p["grid"]:
        for i in range(n + 1):
            v = i * step
            a = cam.proj(v, 0, LO); b = cam.proj(v, 0, HI)
            c.create_line(a[0], a[1], b[0], b[1], fill="#dddddd")
            a = cam.proj(LO, 0, v); b = cam.proj(HI, 0, v)
            c.create_line(a[0], a[1], b[0], b[1], fill="#dddddd")
        pts = [cam.proj(LO, 0, LO), cam.proj(HI, 0, LO),
               cam.proj(HI, 0, HI), cam.proj(LO, 0, HI), cam.proj(LO, 0, LO)]
        for u, v in zip(pts, pts[1:]):
            c.create_line(u[0], u[1], v[0], v[1], fill="#b8b8b8")
    if p["axes"]:
        ext = HI + 0.7
        for (end, col, name) in (((ext, 0, 0), "#d02020", "X"),
                                 ((0, 3.0, 0), "#20a020", "Y"),
                                 ((0, 0, ext), "#2040d0", "Z")):
            o = cam.proj(0, 0, 0); e = cam.proj(*end)
            c.create_line(o[0], o[1], e[0], e[1], fill=col, width=2, arrow="last")
            c.create_text(e[0] + 8, e[1] - 8, text=name, fill=col,
                          font=("Arial", 11, "bold"))
        for i in range(1, n + 1):
            v = i * step
            lab = ("%g" % v)
            q = cam.proj(v, 0, 0)
            c.create_text(q[0], q[1] + 10, text=lab, fill="#d02020", font=("Arial", 8))
            q = cam.proj(0, 0, v)
            c.create_text(q[0] - 10, q[1] + 8, text=lab, fill="#2040d0", font=("Arial", 8))
        for yv in (-2, -1, 1, 2):
            q = cam.proj(0, yv, 0)
            c.create_text(q[0] - 12, q[1], text=str(yv), fill="#20a020", font=("Arial", 8))
    return step
 
 
def section_family(cam):
    """Секущие z=const годятся, пока направление взгляда ближе к оси z."""
    return "z" if abs(cam.ca) >= abs(cam.sa) else "x"
 
 
def curve_points(cam, family, v):
    pts = []
    for i in range(SAMPLES):
        t = LO + (HI - LO) * i / (SAMPLES - 1)
        if family == "z":
            q = cam.proj(t, f(t, v), v)
        else:
            q = cam.proj(v, f(v, t), t)
        pts.append((q[0], q[1]))
    return pts
 
 
class Tracer:
    """Один проход по ломаной с проверкой видимости относительно горизонтов."""
 
    def __init__(self, c, up, low, W, show_hidden):
        self.c, self.up, self.low, self.W = c, up, low, W
        self.show_hidden = show_hidden
 
    def _line(self, pts, hidden):
        if len(pts) < 2:
            return
        if hidden:
            if self.show_hidden:
                self.c.create_line(*pts, fill="#b0b0b0", dash=(3, 3))
        else:
            self.c.create_line(*pts, fill="black")
 
    def trace(self, pts):
        W, up, low = self.W, self.up, self.low
        seen = bytearray(W)
        vis_run, hid_run = [], []
        state = None
 
        def put(ix, y, vis):
            nonlocal vis_run, hid_run, state
            if state is not None and vis != state:
                (vis_run if state else hid_run).extend((ix, y))
                self._line(vis_run, False) if state else self._line(hid_run, True)
                vis_run, hid_run = [], []
            state = vis
            (vis_run if vis else hid_run).extend((ix, y))
 
        def flush():
            nonlocal vis_run, hid_run, state
            self._line(vis_run, False)
            self._line(hid_run, True)
            vis_run, hid_run, state = [], [], None
 
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            lo, hi = math.ceil(min(x0, x1)), math.floor(max(x0, x1))
            dx = x1 - x0
            if hi < lo or abs(dx) < 1e-9:
                flush()
                ix = int(round((x0 + x1) / 2))
                if not (0 <= ix < W):
                    continue
                ymin, ymax = min(y0, y1), max(y0, y1)
                if ymin < up[ix] - EPS:
                    self.c.create_line(ix, ymin, ix, min(ymax, up[ix]), fill="black")
                if ymax > low[ix] + EPS:
                    self.c.create_line(ix, max(ymin, low[ix]), ix, ymax, fill="black")
                up[ix] = min(up[ix], ymin)
                low[ix] = max(low[ix], ymax)
                continue
            cols = range(lo, hi + 1) if dx > 0 else range(hi, lo - 1, -1)
            for ix in cols:
                if ix < 0 or ix >= W:
                    flush()
                    continue
                if seen[ix]:
                    continue
                seen[ix] = 1
                y = y0 + (y1 - y0) * (ix - x0) / dx
                vis = (y < up[ix] - EPS) or (y > low[ix] + EPS)
                up[ix] = min(up[ix], y)
                low[ix] = max(low[ix], y)
                put(ix, y, vis)
        flush()
 
 
def render(c, W, H, p):
    """Рисует сцену. p: словарь параметров. Возвращает строку состояния."""
    c.delete("all")
    cam = Camera(W, H, p["yaw"], p["pitch"], p["zoom"])
    step = draw_axes_and_grid(c, cam, p)
 
    n = max(2, int(p["n"]))
    k = max(0, min(n, int(p["k"])))
    family = section_family(cam)
    vals = [LO + (HI - LO) * i / (n - 1) for i in range(n)]
 
    def depth(v):
        return (cam.proj(PI, 0, v) if family == "z" else cam.proj(v, 0, PI))[2]
 
    order = sorted(vals, key=depth, reverse=True)
 
    if p["planes"]:
        for v in vals:
            if family == "z":
                corners = [(LO, -Y_HALF, v), (HI, -Y_HALF, v), (HI, Y_HALF, v), (LO, Y_HALF, v)]
            else:
                corners = [(v, -Y_HALF, LO), (v, -Y_HALF, HI), (v, Y_HALF, HI), (v, Y_HALF, LO)]
            q = [cam.proj(*pt) for pt in corners]
            q.append(q[0])
            for a, b in zip(q, q[1:]):
                c.create_line(a[0], a[1], b[0], b[1], fill="#c4d8f0", dash=(2, 3))
 
    W_int = int(W)
    up = [float("inf")] * W_int
    low = [float("-inf")] * W_int
    tr = Tracer(c, up, low, W_int, p["hidden"])
    prev = None
    for v in order[:k]:
        pts = curve_points(cam, family, v)
        if prev is not None and p["edges"]:
            tr.trace([prev[0], pts[0]])
            tr.trace([prev[-1], pts[-1]])
        tr.trace(pts)
        prev = pts
 
    if p["horizons"] and k > 0:
        for arr, col in ((up, "#e01010"), (low, "#1060e0")):
            run = []
            for ix in range(W_int):
                y = arr[ix]
                if math.isinf(y):
                    if len(run) >= 4:
                        c.create_line(*run, fill=col, width=2)
                    run = []
                else:
                    run.extend((ix, y))
            if len(run) >= 4:
                c.create_line(*run, fill=col, width=2)
    return ("сечения %s=const | плоскостей: %d, обработано: %d | масштаб: %.2f | "
            "шаг сетки: %g | поворот %d°, наклон %d°" %
            (family, n, k, p["zoom"], step, p["yaw"], p["pitch"]))
 

def export_obj(path, nz=40, nx=80):
    """Записывает поверхность y = f(x, z) на [0, 2pi]^2 в текстовый файл OBJ.
 
    nz - число секущих плоскостей (линий сетки по z), nx - число точек вдоль x.
    Файл содержит: v - вершины, vn - нормали, f - четырёхугольные грани
    (формат f v//vn), нумерация вершин сквозная, начиная с 1.
    Возвращает (число вершин, число граней).
    """
    h = 1e-5
    lines = ["# ЛР15",
             "# y = -2*sin((pi/4 - 2x + 4z)/2)*sin(x^2), x, z in [0, 2*pi]",
             "o Surface"]
    xs = [LO + (HI - LO) * i / (nx - 1) for i in range(nx)]
    zs = [LO + (HI - LO) * j / (nz - 1) for j in range(nz)]
    for z in zs:
        for x in xs:
            lines.append("v %.6f %.6f %.6f" % (x, f(x, z), z))
    for z in zs:
        for x in xs:
            fx = (f(x + h, z) - f(x - h, z)) / (2 * h)
            fz = (f(x, z + h) - f(x, z - h)) / (2 * h)
            ln = math.sqrt(fx * fx + 1 + fz * fz)
            lines.append("vn %.6f %.6f %.6f" % (-fx / ln, 1 / ln, -fz / ln))
    for j in range(nz - 1):
        for i in range(nx - 1):
            a = j * nx + i + 1
            b, c, d = a + 1, a + nx + 1, a + nx
            lines.append("f %d//%d %d//%d %d//%d %d//%d" % (a, a, b, b, c, c, d, d))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return nx * nz, (nx - 1) * (nz - 1)
 
class App:
    def __init__(self, root):
        self.root = root
        self.canvas = tk.Canvas(root, bg="white", width=980, height=620)
        self.canvas.pack(fill="both", expand=True)
 
        self.v = dict(
            yaw=tk.DoubleVar(value=20), pitch=tk.DoubleVar(value=35),
            zoom=tk.DoubleVar(value=1.0), n=tk.IntVar(value=25), k=tk.IntVar(value=25),
            axes=tk.BooleanVar(value=True), grid=tk.BooleanVar(value=True),
            planes=tk.BooleanVar(value=False), hidden=tk.BooleanVar(value=False),
            horizons=tk.BooleanVar(value=False), edges=tk.BooleanVar(value=True))
        self.prev_n = 25
 
        panel = ttk.Frame(root)
        panel.pack(fill="x")
        row1 = ttk.Frame(panel); row1.pack(fill="x", padx=6, pady=2)
        row2 = ttk.Frame(panel); row2.pack(fill="x", padx=6, pady=2)
        row3 = ttk.Frame(panel); row3.pack(fill="x", padx=6, pady=2)
 
        ttk.Label(row1, text="Секущих плоскостей:").pack(side="left")
        ttk.Spinbox(row1, from_=2, to=200, width=5, textvariable=self.v["n"],
                    command=self.on_n).pack(side="left", padx=4)
        self.v["n"].trace_add("write", lambda *a: self.on_n())
        self.mk_scale(row1, "Масштаб", "zoom", 0.3, 4.0)
        self.mk_scale(row1, "Поворот Y°", "yaw", -180, 180)
        self.mk_scale(row1, "Наклон X°", "pitch", -80, 80)
 
        ttk.Label(row2, text="Обработано плоскостей:").pack(side="left")
        ttk.Button(row2, text="◀", width=3, command=lambda: self.step_k(-1)).pack(side="left")
        self.k_scale = tk.Scale(row2, from_=0, to=25, orient="horizontal", length=300,
                                variable=self.v["k"], command=lambda e: self.schedule())
        self.k_scale.pack(side="left")
        ttk.Button(row2, text="▶", width=3, command=lambda: self.step_k(1)).pack(side="left")
        ttk.Button(row2, text="Все", command=self.all_k).pack(side="left", padx=4)
        ttk.Button(row2, text="Сохранить в OBJ…", command=self.save_obj).pack(side="left", padx=8)
        for text, key in (("Оси", "axes"), ("Сетка", "grid"), ("Секущие плоскости", "planes"),
                          ("Невидимые линии", "hidden"), ("Горизонты (верх/низ)", "horizons"),
                          ("Боковые рёбра", "edges")):
            ttk.Checkbutton(row2, text=text, variable=self.v[key],
                            command=self.schedule).pack(side="left", padx=4)
 
        self.status = ttk.Label(row3, text="")
        self.status.pack(side="left")
 
        c = self.canvas
        c.bind("<Configure>", lambda e: self.schedule())
        c.bind("<ButtonPress-1>", self.press)
        c.bind("<B1-Motion>", self.drag)
        c.bind("<MouseWheel>", lambda e: self.zoom_by(1.1 ** (e.delta / 120)))
        c.bind("<Button-4>", lambda e: self.zoom_by(1.1))
        c.bind("<Button-5>", lambda e: self.zoom_by(1 / 1.1))
        root.bind("<Left>", lambda e: self.rot(-5, 0)); root.bind("<Right>", lambda e: self.rot(5, 0))
        root.bind("<Up>", lambda e: self.rot(0, 5)); root.bind("<Down>", lambda e: self.rot(0, -5))
        root.bind("<plus>", lambda e: self.zoom_by(1.1)); root.bind("<minus>", lambda e: self.zoom_by(1 / 1.1))
        root.bind("<equal>", lambda e: self.zoom_by(1.1))
        self._job = None
        self.schedule()
 
    def save_obj(self):
        from tkinter import filedialog, messagebox
        path = filedialog.asksaveasfilename(defaultextension=".obj",
                                            filetypes=[("Wavefront OBJ", "*.obj")],
                                            initialfile="surface.obj")
        if not path:
            return
        try:
            nz = max(2, int(self.v["n"].get()))
        except (tk.TclError, ValueError):
            nz = 40
        nv, nf = export_obj(path, nz=max(nz, 40))
        messagebox.showinfo("OBJ", "Сохранено: %d вершин, %d граней\n%s" % (nv, nf, path))
 
    def mk_scale(self, parent, text, key, lo, hi):
        ttk.Label(parent, text=text).pack(side="left", padx=(10, 0))
        tk.Scale(parent, from_=lo, to=hi, resolution=0.05 if key == "zoom" else 1,
                 orient="horizontal", length=140, variable=self.v[key],
                 command=lambda e: self.schedule()).pack(side="left")
 
    # --- события
    def press(self, e):
        self.last = (e.x, e.y)
 
    def drag(self, e):
        self.rot((e.x - self.last[0]) * 0.5, (e.y - self.last[1]) * 0.5)
        self.last = (e.x, e.y)
 
    def rot(self, dyaw, dpitch):
        yaw = (self.v["yaw"].get() + dyaw + 180) % 360 - 180
        self.v["yaw"].set(yaw)
        self.v["pitch"].set(max(-80, min(80, self.v["pitch"].get() + dpitch)))
        self.schedule()
 
    def zoom_by(self, m):
        self.v["zoom"].set(round(max(0.3, min(4.0, self.v["zoom"].get() * m)), 2))
        self.schedule()
 
    def on_n(self):
        try:
            n = max(2, min(200, int(self.v["n"].get())))
        except (tk.TclError, ValueError):
            return
        full = self.v["k"].get() >= self.prev_n
        self.prev_n = n
        self.k_scale.config(to=n)
        if full or self.v["k"].get() > n:
            self.v["k"].set(n)
        self.schedule()
 
    def step_k(self, d):
        n = self.prev_n
        self.v["k"].set(max(0, min(n, self.v["k"].get() + d)))
        self.schedule()
 
    def all_k(self):
        self.v["k"].set(self.prev_n)
        self.schedule()
 
    def schedule(self):
        if self._job is None:
            self._job = self.root.after_idle(self.draw)
 
    def draw(self):
        self._job = None
        W, H = self.canvas.winfo_width(), self.canvas.winfo_height()
        if W < 50 or H < 50:
            return
        try:
            p = {k: var.get() for k, var in self.v.items()}
        except tk.TclError:
            return
        self.status.config(text=render(self.canvas, W, H, p))
 
 
if __name__ == "__main__":
    import sys
    if "--obj" in sys.argv:
        print(export_obj(sys.argv[sys.argv.index("--obj") + 1]))
        raise SystemExit
    root = tk.Tk()
    App(root)
    root.mainloop()