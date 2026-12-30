"""Viết số bằng chuột, đổi thành ảnh 8x8 rồi nhận dạng trên kit Arty A7-35T.

  python python/ve_so.py              # mở chương trình, chọn cổng COM trong cửa sổ
  python python/ve_so.py --port COM5  # nối kit ngay khi mở

Chưa có kit vẫn dùng được: chương trình tự tính bằng mô hình Python (cùng trọng số với mạch).
Phím tắt: Esc xóa, Ctrl+Z bỏ nét cuối, Enter nhận dạng, phím 0..9 lưu mẫu với nhãn đó.
"""
import argparse, csv, os, sys, time
import tkinter as tk
from tkinter import ttk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from net_ve import Model, chuan_hoa, px_to_bits, strokes_to_px

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
T_PIX = 7                    # phải bằng ngưỡng lúc huấn luyện (CFG["T"] trong train_bnn.py)
CV, CELL = 384, 36
NEN, GIAY, MUC, XANH, MO, DO, LUC = "#f4f5f7", "#ffffff", "#1f2937", "#2563eb", "#6b7280", "#dc2626", "#15803d"


class App:
    def __init__(self, root, port=None, log=None):
        self.root, self.kit, self.ser = root, None, None
        self.model = Model(os.path.join(ROOT, "mem"))
        self.log = log or os.path.join(ROOT, "results", "chu_viet.csv")
        self.strokes, self.bits, self.last, self.tally = [], 0, None, [0, 0]
        root.title("Viết số 8x8 - bnn_ip trên Arty A7-35T")
        root.configure(bg=NEN); root.resizable(False, False)
        st = ttk.Style(); st.theme_use("clam")
        for w in ("TFrame", "TLabel", "TCheckbutton"): st.configure(w, background=NEN, foreground=MUC, font=("Segoe UI", 10))
        st.configure("TButton", font=("Segoe UI", 10), padding=6)
        st.configure("H.TLabel", font=("Segoe UI", 11, "bold")); st.configure("M.TLabel", foreground=MO, font=("Segoe UI", 9))

        bar = ttk.Frame(root, padding=(14, 12, 14, 4)); bar.grid(row=0, column=0, columnspan=3, sticky="ew")
        ttk.Label(bar, text="Cổng kit:").pack(side="left")
        self.port = ttk.Combobox(bar, width=24); self.port.pack(side="left", padx=6)
        ttk.Button(bar, text="Tìm cổng", command=self.scan).pack(side="left")
        self.b_conn = ttk.Button(bar, text="Kết nối", command=self.toggle); self.b_conn.pack(side="left", padx=6)
        self.state = tk.Label(bar, bg=NEN, font=("Segoe UI", 10)); self.state.pack(side="left", padx=8)

        f1 = ttk.Frame(root, padding=(14, 6)); f1.grid(row=1, column=0, sticky="n")
        ttk.Label(f1, text="1. Viết một chữ số", style="H.TLabel").pack(anchor="w", pady=(0, 6))
        self.cv = tk.Canvas(f1, width=CV, height=CV, bg=GIAY, highlightthickness=1, highlightbackground="#cbd5e1", cursor="pencil")
        self.cv.pack(anchor="w")
        self.cv.bind("<Button-1>", self.down); self.cv.bind("<B1-Motion>", self.move); self.cv.bind("<ButtonRelease-1>", self.up)
        row = ttk.Frame(f1); row.pack(anchor="w", pady=8)
        ttk.Button(row, text="Xóa (Esc)", command=self.clear).pack(side="left")
        ttk.Button(row, text="Bỏ nét cuối", command=self.undo).pack(side="left", padx=6)
        self.auto = tk.BooleanVar(value=True)
        ttk.Checkbutton(row, text="Tự nhận dạng khi nhấc bút", variable=self.auto).pack(side="left", padx=6)

        f2 = ttk.Frame(root, padding=(6, 6)); f2.grid(row=1, column=1, sticky="n")
        ttk.Label(f2, text="2. Ảnh 8x8 gửi xuống kit", style="H.TLabel").pack(anchor="w", pady=(0, 6))
        self.gr = tk.Canvas(f2, width=8 * CELL, height=8 * CELL, bg=GIAY, highlightthickness=1, highlightbackground="#cbd5e1", cursor="hand2")
        self.gr.pack()
        self.cells = [self.gr.create_rectangle(c * CELL, r * CELL, (c + 1) * CELL, (r + 1) * CELL, outline="#e2e8f0", fill=GIAY)
                      for r in range(8) for c in range(8)]
        self.gr.bind("<Button-1>", self.flip)
        ttk.Label(f2, text="Bấm vào ô để bật hoặc tắt từng điểm", style="M.TLabel").pack(anchor="w", pady=(6, 0))
        self.hexa = tk.Label(f2, bg=NEN, fg=MO, font=("Consolas", 10), justify="left"); self.hexa.pack(anchor="w", pady=4)

        f3 = ttk.Frame(root, padding=(6, 6, 14, 6)); f3.grid(row=1, column=2, sticky="n")
        ttk.Label(f3, text="3. Kết quả", style="H.TLabel").pack(anchor="w")
        self.big = tk.Label(f3, text="-", bg=NEN, fg=XANH, font=("Segoe UI", 72, "bold")); self.big.pack()
        self.src = tk.Label(f3, bg=NEN, font=("Segoe UI", 10), justify="center", height=3); self.src.pack()
        self.ch = tk.Canvas(f3, width=230, height=212, bg=NEN, highlightthickness=0); self.ch.pack(pady=(4, 0))

        bot = ttk.Frame(root, padding=(14, 2, 14, 14)); bot.grid(row=2, column=0, columnspan=3, sticky="ew")
        ttk.Label(bot, text="Số bạn vừa viết là:").pack(side="left")
        for d in range(10):
            tk.Button(bot, text=str(d), width=3, font=("Segoe UI", 10), bg=GIAY, relief="groove", command=lambda d=d: self.save(d)).pack(side="left", padx=2)
        self.tl = tk.Label(bot, bg=NEN, fg=MO, font=("Segoe UI", 10)); self.tl.pack(side="left", padx=12)

        root.bind("<Escape>", lambda e: self.clear()); root.bind("<Control-z>", lambda e: self.undo())
        root.bind("<Return>", lambda e: self.recognize()); root.bind("<Key>", self.key)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.show_state(); self.clear(); self.show_tally(); self.scan(quiet=True)
        if port: self.port.set(port); self.toggle()

    # ---- kit ----
    def scan(self, quiet=False):
        try:
            from serial.tools import list_ports
            ps = ["%s - %s" % (p.device, p.description) for p in list_ports.comports()]
        except ImportError:
            ps = []
            if not quiet: self.state.config(text="Chưa cài pyserial: pip install pyserial", fg=DO)
        self.port["values"] = ps
        usb = [p for p in ps if "USB" in p.upper()]
        if ps and not self.port.get(): self.port.set((usb or ps)[-1])
        if not ps and not quiet and not self.state["text"].startswith("Chưa cài"): self.state.config(text="Không thấy cổng nào", fg=DO)

    def toggle(self):
        if self.kit: self.drop(); self.show_state(); return
        name = self.port.get().split(" - ")[0].strip()
        if not name: self.state.config(text="Hãy chọn cổng COM trước", fg=DO); return
        try:
            import serial
            from test_kit import Kit
            self.ser = serial.Serial(name, 115200, timeout=0.5, write_timeout=0.5); time.sleep(0.1); self.ser.reset_input_buffer()
            k = Kit(self.ser); k.check_id(); self.kit = k
            self.show_state(); self.recognize()
        except ImportError: self.state.config(text="Chưa cài pyserial: pip install pyserial", fg=DO)
        except Exception as e: self.drop(); self.show_state("Không nối được: %s" % str(e)[:70])

    def drop(self):
        self.kit = None
        if self.ser:
            try: self.ser.close()
            except Exception: pass
        self.ser = None

    def show_state(self, err=None):
        self.b_conn.config(text="Ngắt" if self.kit else "Kết nối")
        if err: self.state.config(text=err, fg=DO)
        elif self.kit: self.state.config(text="● Đã nối kit", fg=LUC)
        else: self.state.config(text="○ Chưa nối kit, đang dùng mô hình Python", fg=MO)

    # ---- vẽ ----
    def down(self, e): self.strokes.append([(e.x, e.y)]); self.dot(e.x, e.y)
    def dot(self, x, y): self.cv.create_oval(x - 12, y - 12, x + 12, y + 12, fill=MUC, outline=MUC, tags="ink")
    def move(self, e):
        if not self.strokes: return
        x, y = min(max(e.x, 0), CV), min(max(e.y, 0), CV); p = self.strokes[-1][-1]
        if abs(x - p[0]) + abs(y - p[1]) < 3: return
        self.strokes[-1].append((x, y)); self.cv.create_line(*p, x, y, width=24, capstyle="round", fill=MUC, tags="ink")
    def up(self, e): self.from_strokes(self.auto.get())
    def redraw(self):
        self.cv.delete("all")
        for k in (1, 2, 3): self.cv.create_line(k * CV / 4, 0, k * CV / 4, CV, fill="#eef2f7"); self.cv.create_line(0, k * CV / 4, CV, k * CV / 4, fill="#eef2f7")
        for s in self.strokes:
            self.dot(*s[0])
            for p, q in zip(s, s[1:]): self.cv.create_line(*p, *q, width=24, capstyle="round", fill=MUC, tags="ink")
    def clear(self): self.strokes = []; self.redraw(); self.set_bits(0); self.reset_result()
    def undo(self):
        if self.strokes: self.strokes.pop(); self.redraw(); self.from_strokes(True)
    def from_strokes(self, run):
        self.set_bits(px_to_bits(chuan_hoa(strokes_to_px(self.strokes)), T_PIX))
        self.recognize() if run else self.reset_result()
    def flip(self, e):
        c, r = int(e.x // CELL), int(e.y // CELL)
        if 0 <= c < 8 and 0 <= r < 8: self.set_bits(self.bits ^ 1 << (8 * r + c)); self.recognize()
    def set_bits(self, v):
        self.bits = v
        for i, c in enumerate(self.cells): self.gr.itemconfig(c, fill=XANH if v >> i & 1 else GIAY)
        self.hexa.config(text="IMG_LO = 0x%08X\nIMG_HI = 0x%08X" % (v & 0xFFFFFFFF, v >> 32))

    # ---- nhận dạng ----
    def reset_result(self): self.last = None; self.big.config(text="-", fg=XANH); self.src.config(text=""); self.bars(None)
    def recognize(self):
        if not self.bits: self.reset_result(); return
        s = self.model.scores(self.bits); m = s.index(max(s)); d, kit = m, ""
        if self.kit:
            try:
                kd, ks, cyc = self.kit.run(self.bits); d = kit = kd
                same = (kd, ks) == (m, max(s))
                self.src.config(text="Kit: %d điểm, %d chu kỳ\n%s" % (ks, cyc, "Trùng với mô hình Python" if same else "LỆCH: mô hình Python ra %d (%d điểm)" % (m, max(s))), fg=LUC if same else DO)
            except Exception as e: self.drop(); self.show_state("Mất kết nối kit: %s" % str(e)[:60])
        if kit == "": self.src.config(text="Mô hình Python: %d điểm\n(chưa phải kết quả của kit)" % max(s), fg=MO)
        self.big.config(text=str(d)); self.last = (d, kit, m); self.bars(s)
    def bars(self, s):
        self.ch.delete("all")
        self.ch.create_text(0, 6, anchor="w", text="Điểm từng chữ số (tính bằng Python)", fill=MO, font=("Segoe UI", 9))
        for k in range(10):
            y = 26 + k * 19; self.ch.create_text(8, y, text=str(k), fill=MUC, font=("Segoe UI", 10))
            if s:
                w = max(0, s[k]) / 33 * 170; top = s[k] == max(s)
                self.ch.create_rectangle(20, y - 6, 20 + w, y + 6, fill=XANH if top else "#cbd5e1", width=0)
                self.ch.create_text(26 + w, y, anchor="w", text=str(s[k]), fill=MUC if top else MO, font=("Segoe UI", 9))

    # ---- lưu mẫu ----
    def key(self, e):
        if e.char and e.char in "0123456789" and self.root.focus_get() is not self.port: self.save(int(e.char))
    def save(self, y):
        if self.last is None: self.recognize()
        if self.last is None: self.tl.config(text="Hãy viết một chữ số trước"); return
        d, kit, m = self.last; new = not os.path.exists(self.log)
        os.makedirs(os.path.dirname(self.log), exist_ok=True)
        with open(self.log, "a", newline="", encoding="utf-8-sig" if new else "utf-8") as f:
            w = csv.writer(f)
            if new: w.writerow(["thoi_gian", "nhan", "kit", "mo_hinh", "anh_64bit"])
            w.writerow([time.strftime("%Y-%m-%d %H:%M:%S"), y, kit, m, "0x%016X" % self.bits])
        self.tally[0] += d == y; self.tally[1] += 1; self.clear(); self.show_tally("Đã lưu số %d. " % y)
    def show_tally(self, pre=""):
        self.tl.config(text=pre + ("Phiên này đúng %d/%d, lưu ở results/chu_viet.csv" % tuple(self.tally) if self.tally[1] else "Bấm số đúng để lưu mẫu và tính tỉ lệ đúng"))
    def close(self): self.drop(); self.root.destroy()


def main():
    ap = argparse.ArgumentParser(description="Viết số 8x8 và nhận dạng trên kit"); ap.add_argument("--port")
    a = ap.parse_args(); root = tk.Tk(); App(root, a.port); root.mainloop()


if __name__ == "__main__":
    main()
