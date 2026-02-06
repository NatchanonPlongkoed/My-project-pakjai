import tkinter as tk
from tkinter import ttk, messagebox  

COLORS = {
    "clear": "#FFFFFF",
    "train": "#22C55E",
    "occupied": "#EF4444",
}

LINE_COLOR = "#CBD5E1"
TEXT_COLOR = "#0F172A"
BG = "#F5F7FB"
CARD = "#FFFFFF"
BORDER = "#E5E7EB"

STEP_DELAY_MS = 1000
BLINK_DELAY_MS = 100

DOT_RADIUS = 10
DOT_OUTLINE = "#000000"
MARGIN_X = 60

class InterlockingStationGUI:
    def __init__(self, root):
        self.root = root
        self._setup_theme()

        win_w, win_h = 1120, 640
        self._center_window(win_w, win_h)
        self.root.title("สถานีพักใจ")
        self.root.configure(bg=BG)

        # track states
        self.main = ["clear"] * 9  
        self.upper = ["clear"] * 3  

        # runtime flags
        self.running = False
        self.route = "none"

        # blink handling
        self.blink_targets = set()
        self.blink_phase = False
        self.blink_timer_id = None

        self._build_layout()
        self._init_positions()
        self.update_display()

    # ---------- UI / Layout ----------
    def _setup_theme(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("Title.TLabel", font=("Kanit", 22, "bold"), foreground=TEXT_COLOR, background=BG)
        style.configure("Sub.TLabel", font=("Kanit", 11), background=BG)
        style.configure("Card.TFrame", background=CARD)
        style.configure("Muted.TLabel", font=("Kanit", 10), background=CARD)
        style.configure("Status.TLabel", font=("Kanit", 12, "bold"), foreground=TEXT_COLOR, background=BG)

        style.configure("Accent.TButton", font=("Kanit", 11, "bold"), padding=(12, 8),
                        relief="flat", background="#FFFFFF", foreground="#1E293B", borderwidth=0)
        style.map("Accent.TButton",
                  background=[("pressed", "#E5E7EB"), ("active", "#F3F4F6"), ("disabled", "#F9FAFB")],
                  foreground=[("disabled", "#9CA3AF")])

        style.configure("Ghost.TButton", font=("Kanit", 11, "bold"), padding=(12, 8),
                        relief="flat", background="#F9FAFB", foreground="#374151", borderwidth=0)
        style.map("Ghost.TButton",
                  background=[("pressed", "#E5E7EB"), ("active", "#F1F5F9"), ("disabled", "#F9FAFB")],
                  foreground=[("disabled", "#94A3B8")])

    def _center_window(self, w, h):
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw // 2) - (w // 2)
        y = (sh // 2) - (h // 2)
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    def _build_layout(self):
        outer = ttk.Frame(self.root, style="Card.TFrame")
        outer.pack(expand=True, padx=24, pady=24)
        outer.configure(padding=18)

        ttk.Label(outer, text="สถานีพักใจ", style="Title.TLabel").pack(anchor="center")
        ttk.Label(outer, text="Pakjai Station", style="Title.TLabel").pack(anchor="center")

        panel = ttk.Frame(outer, style="Card.TFrame")
        panel.pack(anchor="center", padx=6, pady=6)
        panel.configure(padding=16)

        self.canvas_w = 1000
        self.canvas_h = 260
        self.canvas = tk.Canvas(panel, width=self.canvas_w, height=self.canvas_h,
                                bg=CARD, highlightthickness=1, highlightbackground=BORDER)
        self.canvas.pack()

        controls = ttk.Frame(outer, style="Card.TFrame")
        controls.pack(anchor="center", fill="x", pady=10)
        controls.configure(padding=14)

        ttk.Button(controls, text="เรียก M1→M5", style="Accent.TButton",
                   command=self.route_m1_m5).grid(row=0, column=0, padx=6, pady=4)
        ttk.Button(controls, text="เรียก M1→U2", style="Accent.TButton",
                   command=self.route_m1_u2).grid(row=0, column=1, padx=6, pady=4)
        ttk.Button(controls, text="เดินต่อ M5→M9", style="Ghost.TButton",
                   command=self.route_m5_m9).grid(row=0, column=2, padx=6, pady=4)
        ttk.Button(controls, text="เดินต่อ U2→M9", style="Ghost.TButton",
                   command=self.route_u2_m9).grid(row=0, column=3, padx=6, pady=4)
        ttk.Button(controls, text="รีเซ็ต", style="Ghost.TButton",
                   command=self.reset).grid(row=0, column=4, padx=6, pady=4)

        self.status = ttk.Label(outer, text="สถานะ: พร้อมทำงาน", style="Status.TLabel")
        self.status.pack(anchor="center", pady=(6, 0))

    # ---------- Geometry / Draw ----------
    def _init_positions(self):
        W, H = self.canvas_w, self.canvas_h
        y_main = H // 2 + 30
        y_upper = y_main - 80

        x1 = MARGIN_X
        x2 = W - MARGIN_X
        steps = 8
        gap = (x2 - x1) / steps
        self.coords_main = [(int(x1 + i * gap), y_main) for i in range(9)]

        u_anchor = self.coords_main[4][0]  # around M5
        u_gap = 50
        self.coords_upper = [
            (u_anchor - u_gap, y_upper),  # U1
            (u_anchor, y_upper),          # U2
            (u_anchor + u_gap, y_upper),  # U3
        ]

    def _draw_network(self):
        c = self.canvas
        c.delete("all")

        # main line
        x_main1 = self.coords_main[0][0]
        x_main2 = self.coords_main[-1][0]
        y_main = self.coords_main[0][1]
        c.create_line(x_main1, y_main, x_main2, y_main, fill=LINE_COLOR, width=6, capstyle=tk.ROUND)

        # branch U1-U3 joining M4..M6
        x_m4, y_m4 = self.coords_main[3]
        x_m6, y_m6 = self.coords_main[5]
        x_u1, y_u1 = self.coords_upper[0]
        x_u2, y_u2 = self.coords_upper[1]
        x_u3, y_u3 = self.coords_upper[2]

        c.create_line(x_m4, y_m4, x_u1, y_u1, fill=LINE_COLOR, width=5)
        c.create_line(x_u1, y_u1, x_u2, y_u2, fill=LINE_COLOR, width=5)
        c.create_line(x_u2, y_u2, x_u3, y_u3, fill=LINE_COLOR, width=5)
        c.create_line(x_u3, y_u3, x_m6, y_m6, fill=LINE_COLOR, width=5)

        # dots + labels
        for i, (x, y) in enumerate(self.coords_main):
            self._draw_dot(c, x, y, self.main[i], ("M", i))
            c.create_text(x, y + 26, text=f"M{i+1}", fill=TEXT_COLOR, font=("Kanit", 10))

        labels_u = ["U1", "U2", "U3"]
        for i, (x, y) in enumerate(self.coords_upper):
            self._draw_dot(c, x, y, self.upper[i], ("U", i))
            c.create_text(x, y - 18, text=labels_u[i], fill=TEXT_COLOR, font=("Kanit", 10))

    def _draw_dot(self, canvas, x, y, state, node_key):
        r = DOT_RADIUS
        fill = COLORS[state]
        if state == "occupied" and node_key in self.blink_targets:
            fill = COLORS["occupied"] if not self.blink_phase else COLORS["clear"]
        canvas.create_oval(x - r, y - r, x + r, y + r, fill=fill, outline=DOT_OUTLINE, width=2)

    # ---------- Blink helpers ----------
    def _start_blink(self, track, idx):
        key = (track, idx)
        if key not in self.blink_targets:
            self.blink_targets.add(key)
        if self.blink_timer_id is None:
            self._schedule_blink()

    def _stop_blink(self, track, idx):
        key = (track, idx)
        if key in self.blink_targets:
            self.blink_targets.remove(key)
        if not self.blink_targets and self.blink_timer_id is not None:
            try:
                self.root.after_cancel(self.blink_timer_id)
            except Exception:
                pass
            self.blink_timer_id = None
            self.blink_phase = False
        self.update_display()

    def _stop_all_blinks(self):
        self.blink_targets.clear()
        if self.blink_timer_id is not None:
            try:
                self.root.after_cancel(self.blink_timer_id)
            except Exception:
                pass
        self.blink_timer_id = None
        self.blink_phase = False

    def _schedule_blink(self):
        if not self.blink_targets:
            self.blink_timer_id = None
            return
        self.blink_phase = not self.blink_phase
        self.update_display()
        self.blink_timer_id = self.root.after(400, self._schedule_blink)

    def _maybe_blink_if_special_stop(self, track, idx):
        # blink when parked at M5 or U2
        if (track == "M" and idx == 4) or (track == "U" and idx == 1):
            self._start_blink(track, idx)

    # ---------- State helpers ----------
    def update_display(self):
        self._draw_network()
        self.status.config(text=f"เส้นทาง: {self.route}")

    def _get_track_list(self, track):
        return self.main if track == "M" else self.upper

    def _set_cell(self, track, idx, state):
        arr = self._get_track_list(track)
        arr[idx] = state

    def _get_cell(self, track, idx):
        arr = self._get_track_list(track)
        return arr[idx]

    # ----- Capacity / Safety rules -----
    def _is_station_full(self):
        """สถานีเต็มเมื่อ U2 และ M5 'occupied' พร้อมกัน"""
        u2_full = self._get_cell("U", 1) == "occupied"
        m5_full = self._get_cell("M", 4) == "occupied"
        return u2_full and m5_full

    def _is_slot_free(self, track, idx):
        """ปลายทางต้องว่าง ก่อนเรียกเส้นทางใหม่"""
        return self._get_cell(track, idx) == "clear"

    def _block_if_busy(self):
        if self.running:
            messagebox.showwarning("สถานีไม่พร้อม", "สถานีไม่พร้อม")
            return True
        return False

    # ---------- Animator ----------
    def animate_route(self, sequence, include_start=True):
        if not sequence:
            return

        self.running = True
        self.update_display()

        first_track, first_idx = sequence[0]
        self._stop_blink(first_track, first_idx)

        # place train at start
        if self._get_cell(first_track, first_idx) == "occupied":
            self._set_cell(first_track, first_idx, "train")
            self.update_display()
        elif include_start:
            self._set_cell(first_track, first_idx, "train")
            self.update_display()

        prev = (first_track, first_idx)

        def step(i):
            if i >= len(sequence):
                last_track, last_idx = sequence[-1]
                self._set_cell(last_track, last_idx, "occupied")
                self._maybe_blink_if_special_stop(last_track, last_idx)
                self.status.config(text="ถึงปลายทางแล้ว (เปลี่ยนเป็นสีแดง)")
                self.running = False
                self.update_display()
                return

            track, idx = sequence[i]
            if prev:
                p_track, p_idx = prev
                if self._get_cell(p_track, p_idx) == "train":
                    self._set_cell(p_track, p_idx, "clear")

                self._set_cell(track, idx, "train")
                self.update_display()

            def next_step():
                nonlocal prev
                prev = (track, idx)
                step(i + 1)

            self.root.after(STEP_DELAY_MS, next_step)

        self.root.after(BLINK_DELAY_MS, lambda: step(1))

    # ---------- Routes ----------
    def route_m1_m5(self):
        if self._block_if_busy():
            return

        # ห้ามเรียกขบวนใหม่ถ้าสถานีเต็ม (U2 และ M5 occupied พร้อมกัน)
        if self._is_station_full():
            messagebox.showwarning("สถานีเต็ม", "สถานีเต็ม — กรุณาปล่อยขบวนออกก่อน")
            return

        # จุดปลายทาง M5 ต้องว่าง
        if not self._is_slot_free("M", 4):
            messagebox.showinfo("ปลายทางไม่ว่าง", "ปลายทางไม่ว่าง ไม่สามารถเรียกขบวนใหม่ได้")
            return

        self.route = "M1 → M5"
        seq = [("M", i) for i in range(0, 5)]
        self.animate_route(seq, include_start=True)

    def route_m1_u2(self):
        if self._block_if_busy():
            return

        # ห้ามเรียกขบวนใหม่ถ้าสถานีเต็ม
        if self._is_station_full():
            messagebox.showwarning("สถานีเต็ม", "สถานีเต็ม — กรุณาปล่อยขบวนออกก่อน")
            return

        # จุดปลายทาง U2 ต้องว่าง
        if not self._is_slot_free("U", 1):
            messagebox.showinfo("ปลายทางไม่ว่าง", "ปลายทางไม่ว่าง ไม่สามารถเรียกขบวนใหม่ได้")
            return

        self.route = "M1 → U2"
        # เดินทีละจุด: M1 M2 M3 M4 U1 U2
        seq = [("M", 0), ("M", 1), ("M", 2), ("M", 3), ("U", 0), ("U", 1)]
        self.animate_route(seq, include_start=True)

    def route_m5_m9(self):
        if self._block_if_busy():
            return

        # ต้องมีรถค้างที่ M5 (train/occupied) ถึงจะ "เดินต่อ" ได้
        if self._get_cell("M", 4) not in ["train", "occupied"]:
            messagebox.showinfo("ไม่มีขบวนค้าง", "ไม่มีขบวนค้างที่ M5")
            return

        self.route = "M5 → M9"
        # เดินต่อจาก M5 ไป M9 (ไม่ต้องลงรถใหม่)
        seq = [("M", i) for i in range(4, 9)]
        self.animate_route(seq, include_start=False)

    def route_u2_m9(self):
        if self._block_if_busy():
            return

        # ต้องมีรถค้างที่ U2 ถึงจะ "เดินต่อ" ได้
        if self._get_cell("U", 1) not in ["train", "occupied"]:
            messagebox.showinfo("ไม่มีขบวนค้าง", "ไม่มีขบวนค้างที่ U2")
            return

        self.route = "U2 → M9"
        seq = [("U", 1), ("U", 2), ("M", 5), ("M", 6), ("M", 7), ("M", 8)]
        self.animate_route(seq, include_start=False)

    def reset(self):
        if self.running:
            messagebox.showwarning("ยังรีเซ็ตไม่ได้", "ขบวนกำลังวิ่งอยู่")
            return
        self._stop_all_blinks()
        self.main = ["clear"] * 9
        self.upper = ["clear"] * 3
        self.route = "none"
        self.update_display()
        self.status.config(text="รีเซ็ตแล้ว — พร้อมเรียกเส้นทางใหม่")


if __name__ == "__main__":
    root = tk.Tk()
    app = InterlockingStationGUI(root)
    root.mainloop()
