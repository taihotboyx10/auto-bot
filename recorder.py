"""
recorder.py
===========
Ghi lại nước đi khi bạn chơi thủ công.

Hướng dẫn:
  1. Mở game, vào màn hình bàn cờ của map cần record
  2. Chạy: python recorder.py
  3. Nhập tên map (vd: map_01)
  4. Tool chụp snapshot bàn cờ làm fingerprint
  5. Chơi bình thường — mỗi lần bạn CLICK (mousedown) vào 1 ô,
     tool hỏi bạn kéo hướng nào
  6. Nhấn S để save, Q để thoát không lưu
"""

import sys
import os
import json
import time
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import ImageGrab, ImageTk
import config as cfg

class RecorderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("PokiGuard Recorder")
        self.root.configure(bg="#1a1a2e")
        self.cfg = cfg.load_config()
        self.map_name = ""
        self.moves = []
        self.snapshot_path = ""
        self.screenshot = None

        self._build_ui()

    def _build_ui(self):
        # Header
        tk.Label(self.root, text="🎮 POKIGUARD RECORDER",
                 bg="#1a1a2e", fg="#00ff88",
                 font=("Consolas", 14, "bold")).pack(pady=(12, 4))

        # Map name input
        frame_top = tk.Frame(self.root, bg="#1a1a2e")
        frame_top.pack(pady=6)
        tk.Label(frame_top, text="Tên map:", bg="#1a1a2e", fg="#ccc",
                 font=("Consolas", 11)).pack(side="left", padx=6)
        self.map_entry = tk.Entry(frame_top, font=("Consolas", 11), width=15,
                                  bg="#0d0d1a", fg="white", insertbackground="white")
        self.map_entry.insert(0, "map_01")
        self.map_entry.pack(side="left", padx=4)
        tk.Button(frame_top, text="📸 Bắt đầu Record",
                  command=self.start_record,
                  bg="#00aa55", fg="white", font=("Consolas", 10, "bold"),
                  relief="flat", padx=10).pack(side="left", padx=8)

        # Board canvas
        self.canvas_frame = tk.Frame(self.root, bg="#1a1a2e")
        self.canvas_frame.pack(padx=10, pady=4)
        self.canvas = tk.Canvas(self.canvas_frame, bg="#111",
                                width=500, height=500, cursor="crosshair")
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self.on_board_click)

        # Move list
        frame_mid = tk.Frame(self.root, bg="#1a1a2e")
        frame_mid.pack(fill="x", padx=10, pady=4)
        tk.Label(frame_mid, text="Danh sách nước đi:",
                 bg="#1a1a2e", fg="#aaa", font=("Consolas", 10)).pack(anchor="w")
        self.moves_listbox = tk.Listbox(frame_mid, height=6,
                                        bg="#0d0d1a", fg="#00ff88",
                                        font=("Consolas", 10), selectbackground="#003322")
        self.moves_listbox.pack(fill="x")

        # Undo + Save + Status
        frame_bot = tk.Frame(self.root, bg="#1a1a2e")
        frame_bot.pack(pady=6)
        tk.Button(frame_bot, text="↩ Undo", command=self.undo_move,
                  bg="#555", fg="white", font=("Consolas", 10),
                  relief="flat", padx=8).pack(side="left", padx=4)
        tk.Button(frame_bot, text="🃏 Dùng thẻ", command=self.record_card,
                  bg="#6600aa", fg="white", font=("Consolas", 10, "bold"),
                  relief="flat", padx=8).pack(side="left", padx=4)
        tk.Button(frame_bot, text="💾 Save Map", command=self.save_map,
                  bg="#0055aa", fg="white", font=("Consolas", 10, "bold"),
                  relief="flat", padx=10).pack(side="left", padx=4)

        self.status_var = tk.StringVar(value="Nhập tên map và nhấn 'Bắt đầu Record'")
        tk.Label(self.root, textvariable=self.status_var,
                 bg="#1a1a2e", fg="#ffcc00", font=("Consolas", 10),
                 wraplength=520).pack(pady=(0, 8))

    def start_record(self):
        self.map_name = self.map_entry.get().strip()
        if not self.map_name:
            messagebox.showwarning("Thiếu tên map", "Vui lòng nhập tên map!")
            return

        # Chụp screenshot hiện tại
        self.root.withdraw()
        time.sleep(0.4)
        self.screenshot = ImageGrab.grab()
        self.root.deiconify()

        # Lưu snapshot vùng bàn cờ
        os.makedirs("maps", exist_ok=True)
        self.snapshot_path = f"maps/{self.map_name}_snapshot.png"
        c = self.cfg
        board_region = self.screenshot.crop((
            c["board_x"], c["board_y"],
            c["board_x"] + c["cols"] * c["cell_size"],
            c["board_y"] + c["rows"] * c["cell_size"]
        ))
        board_region.save(self.snapshot_path)

        # Hiển thị bàn cờ lên canvas
        self._draw_board()
        self.moves = []
        self.moves_listbox.delete(0, "end")
        self.status_var.set(f"✅ Snapshot đã lưu! Click vào ô KC muốn kéo.")

    def _draw_board(self):
        c = self.cfg
        size = c["cell_size"]
        cols, rows = c["cols"], c["rows"]

        # Resize canvas
        canvas_size = min(500, size * cols)
        cell_px = canvas_size // cols
        self._cell_px = cell_px
        self.canvas.config(width=cell_px * cols, height=cell_px * rows)

        # Vẽ ảnh board
        board_img = self.screenshot.crop((
            c["board_x"], c["board_y"],
            c["board_x"] + cols * size,
            c["board_y"] + rows * size
        )).resize((cell_px * cols, cell_px * rows))
        self._tk_board = ImageTk.PhotoImage(board_img)
        self.canvas.create_image(0, 0, anchor="nw", image=self._tk_board)

        # Vẽ grid
        for r in range(rows + 1):
            self.canvas.create_line(0, r * cell_px, cell_px * cols, r * cell_px,
                                    fill="#ffffff33", width=1)
        for col in range(cols + 1):
            self.canvas.create_line(col * cell_px, 0, col * cell_px, cell_px * rows,
                                    fill="#ffffff33", width=1)

        # Label row/col
        for r in range(rows):
            for col in range(cols):
                self.canvas.create_text(
                    col * cell_px + 4, r * cell_px + 4,
                    text=f"{r},{col}", fill="#ffffff88",
                    font=("Consolas", 7), anchor="nw"
                )

    def on_board_click(self, event):
        if not self.map_name or not self.screenshot:
            self.status_var.set("⚠️ Nhấn 'Bắt đầu Record' trước!")
            return

        cell_px = getattr(self, "_cell_px", self.cfg["cell_size"])
        col = event.x // cell_px
        row = event.y // cell_px

        # Highlight ô được chọn
        self.canvas.delete("highlight")
        x0, y0 = col * cell_px, row * cell_px
        self.canvas.create_rectangle(x0, y0, x0 + cell_px, y0 + cell_px,
                                     outline="#ff4444", width=3, tags="highlight")

        # Hỏi hướng kéo
        self._ask_direction(row, col)

    def _ask_direction(self, row, col):
        popup = tk.Toplevel(self.root)
        popup.title(f"Ô [{row},{col}] → Kéo hướng nào?")
        popup.configure(bg="#1a1a2e")
        popup.resizable(False, False)

        tk.Label(popup, text=f"Ô [{row}, {col}]  — Chọn hướng kéo:",
                 bg="#1a1a2e", fg="white", font=("Consolas", 11)).pack(pady=(12, 6))

        btn_cfg = dict(width=10, font=("Consolas", 11, "bold"), relief="flat",
                       bg="#003366", fg="white", activebackground="#0055aa")

        frame = tk.Frame(popup, bg="#1a1a2e")
        frame.pack(padx=20, pady=6)

        def choose(direction):
            self.moves.append({"type": "drag", "from": [row, col], "direction": direction})
            self.moves_listbox.insert("end", f"#{len(self.moves):>3}  [{row},{col}] → {direction}")
            self.moves_listbox.see("end")
            self.status_var.set(f"Đã ghi: [{row},{col}] → {direction}  |  Tổng: {len(self.moves)} nước")
            popup.destroy()

        tk.Button(frame, text="⬆ Lên",    **btn_cfg, command=lambda: choose("up")).grid(row=0, column=1, padx=4, pady=4)
        tk.Button(frame, text="⬅ Trái",   **btn_cfg, command=lambda: choose("left")).grid(row=1, column=0, padx=4, pady=4)
        tk.Button(frame, text="❌ Hủy",   width=10, font=("Consolas", 11), relief="flat",
                  bg="#550000", fg="white", command=popup.destroy).grid(row=1, column=1, padx=4, pady=4)
        tk.Button(frame, text="➡ Phải",  **btn_cfg, command=lambda: choose("right")).grid(row=1, column=2, padx=4, pady=4)
        tk.Button(frame, text="⬇ Xuống", **btn_cfg, command=lambda: choose("down")).grid(row=2, column=1, padx=4, pady=4)

        popup.transient(self.root)
        popup.grab_set()
        self.root.wait_window(popup)

    def undo_move(self):
        if self.moves:
            self.moves.pop()
            self.moves_listbox.delete("end")
            self.status_var.set(f"Đã undo. Còn {len(self.moves)} nước.")

    def record_card(self):
        """Ghi 1 action dùng thẻ chưởng vào chuỗi nước đi"""
        if not self.map_name or not self.screenshot:
            self.status_var.set("⚠️ Nhấn 'Bắt đầu Record' trước!")
            return
        # カードを使うアクションをmoveリストに追加
        self.moves.append({"type": "card"})
        self.moves_listbox.insert("end", f"#{len(self.moves):>3}  🃏 Dùng thẻ chưởng")
        self.moves_listbox.see("end")
        self.status_var.set(f"Đã ghi: 🃏 Dùng thẻ  |  Tổng: {len(self.moves)} nước")

    def save_map(self):
        if not self.map_name:
            messagebox.showwarning("Chưa có map", "Hãy bắt đầu record trước!")
            return
        if not self.moves:
            messagebox.showwarning("Chưa có nước đi", "Hãy record ít nhất 1 nước đi!")
            return

        data = {
            "map_id": self.map_name,
            "snapshot": self.snapshot_path,
            "total_moves": len(self.moves),
            "moves": self.moves
        }
        path = f"maps/{self.map_name}.json"
        with open(path, "w") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        messagebox.showinfo("✅ Đã lưu!",
                            f"Map '{self.map_name}' đã được lưu!\n"
                            f"File: {path}\n"
                            f"Tổng nước đi: {len(self.moves)}")
        self.status_var.set(f"💾 Đã lưu {path} ({len(self.moves)} nước)")


def main():
    try:
        from PIL import Image
        import pyautogui
    except ImportError:
        print("❌ Thiếu thư viện. Chạy:")
        print("   pip install pillow pyautogui")
        sys.exit(1)

    if not os.path.exists("board_config.json"):
        print("❌ Chưa có board_config.json — hãy chạy calibration.py trước!")
        sys.exit(1)

    root = tk.Tk()
    app = RecorderApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
