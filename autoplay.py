"""
autoplay.py
===========
Tự động nhận diện map và thực hiện nước đi.

Hướng dẫn:
  1. Mở game, vào màn hình bàn cờ
  2. Chạy: python autoplay.py
  3. Tool tự nhận diện map và bắt đầu kéo
"""

import sys
import os
import json
import time
import tkinter as tk
from tkinter import messagebox
from PIL import ImageGrab, ImageTk
import numpy as np
import pyautogui
import config as cfg

# ── Nhận diện map ──────────────────────────────────────────────

def load_all_maps():
    """Load tất cả file map JSON trong thư mục maps/"""
    maps = []
    if not os.path.exists("maps"):
        return maps
    for fname in os.listdir("maps"):
        if fname.endswith(".json"):
            with open(f"maps/{fname}") as f:
                maps.append(json.load(f))
    return maps

def capture_board(board_cfg):
    """Chụp vùng bàn cờ từ màn hình"""
    c = board_cfg
    screenshot = ImageGrab.grab()
    board = screenshot.crop((
        c["board_x"], c["board_y"],
        c["board_x"] + c["cols"] * c["cell_size"],
        c["board_y"] + c["rows"] * c["cell_size"]
    ))
    return board

def image_similarity(img1_path, img2):
    """So sánh độ tương đồng giữa ảnh lưu và ảnh chụp (0.0 → 1.0)"""
    from PIL import Image
    saved = Image.open(img1_path).convert("RGB")
    current = img2.convert("RGB").resize(saved.size)
    arr1 = np.array(saved, dtype=np.float32)
    arr2 = np.array(current, dtype=np.float32)
    diff = np.abs(arr1 - arr2).mean()
    # diff=0 → giống hệt, diff=255 → hoàn toàn khác
    similarity = 1.0 - diff / 255.0
    return similarity

def detect_map(board_img, all_maps, threshold=0.90):
    """Tìm map khớp nhất với bàn cờ hiện tại"""
    best_map = None
    best_score = 0.0
    for m in all_maps:
        snap = m.get("snapshot", "")
        if not os.path.exists(snap):
            continue
        score = image_similarity(snap, board_img)
        print(f"  [{m['map_id']}] similarity = {score:.3f}")
        if score > best_score:
            best_score = score
            best_map = m
    if best_score >= threshold:
        return best_map, best_score
    return None, best_score

# ── Thực thi nước đi ───────────────────────────────────────────

def execute_move(move, board_cfg):
    """Thực thi 1 action: kéo ô KC hoặc click thẻ chưởng"""
    move_type = move.get("type", "drag")

    if move_type == "card":
        # カードをクリック（1タップのみ）
        card_x = board_cfg.get("card_x", 0)
        card_y = board_cfg.get("card_y", 0)
        if card_x == 0 and card_y == 0:
            print("  ⚠️ Chưa calibrate thẻ chưởng! Chạy lại calibration.py.")
            return
        pyautogui.moveTo(card_x, card_y, duration=0.1)
        pyautogui.click()
    else:
        # ボードのセルからドラッグ
        row, col = move["from"]
        direction = move["direction"]
        dx, dy = cfg.DIRECTION_DELTA[direction]

        src_x, src_y = cfg.get_cell_center(row, col, board_cfg)
        dst_x = src_x + dx * board_cfg["cell_size"]
        dst_y = src_y + dy * board_cfg["cell_size"]

        duration = board_cfg.get("drag_duration", 0.2)
        pyautogui.moveTo(src_x, src_y, duration=0.1)
        pyautogui.dragTo(dst_x, dst_y, duration=duration, button="left")

def run_autoplay(map_data, board_cfg, status_cb=None, stop_flag=None):
    """Thực thi toàn bộ nước đi của map_data"""
    moves = map_data["moves"]
    delay = board_cfg.get("delay_between_moves", 5.0)

    for i, move in enumerate(moves):
        if stop_flag and stop_flag():
            print("[Auto] Đã dừng.")
            break

        move_type = move.get("type", "drag")
        if move_type == "card":
            desc = f"Nước {i+1}/{len(moves)}: 🃏 Dùng thẻ chưởng"
        else:
            desc = f"Nước {i+1}/{len(moves)}: [{move['from'][0]},{move['from'][1]}] → {move['direction']}"
        print(f"  {desc}")
        if status_cb:
            status_cb(desc)

        # ユーザーターン開始直後に即座に引く → ターンが即終了してボスターンへ
        execute_move(move, board_cfg)
        # ボスが手を打つまで待機（s11に引くため約4~5秒）
        time.sleep(delay)

    if status_cb:
        status_cb("✅ Hoàn tất!" if not (stop_flag and stop_flag()) else "⏹ Đã dừng")

# ── GUI ────────────────────────────────────────────────────────

class AutoPlayApp:
    def __init__(self, root):
        self.root = root
        self.root.title("PokiGuard AutoPlay")
        self.root.configure(bg="#1a1a2e")
        self.root.resizable(False, False)
        self.board_cfg = cfg.load_config()
        self.all_maps = load_all_maps()
        self._stop = False
        self._running = False
        self._build_ui()

    def _build_ui(self):
        tk.Label(self.root, text="🤖 POKIGUARD AUTOPLAY",
                 bg="#1a1a2e", fg="#00ff88",
                 font=("Consolas", 14, "bold")).pack(pady=(12, 4))

        # Map list
        frame_maps = tk.Frame(self.root, bg="#1a1a2e")
        frame_maps.pack(padx=14, pady=4, fill="x")
        tk.Label(frame_maps, text=f"Maps đã load: {len(self.all_maps)}",
                 bg="#1a1a2e", fg="#aaa", font=("Consolas", 10)).pack(anchor="w")
        for m in self.all_maps:
            tk.Label(frame_maps,
                     text=f"  • {m['map_id']}  ({m.get('total_moves', len(m['moves']))} nước)",
                     bg="#1a1a2e", fg="#66ccff", font=("Consolas", 10)).pack(anchor="w")

        if not self.all_maps:
            tk.Label(frame_maps, text="  ⚠️ Chưa có map nào! Hãy chạy recorder.py trước.",
                     bg="#1a1a2e", fg="#ff6666", font=("Consolas", 10)).pack(anchor="w")

        # ── Delay settings ──────────────────────────────────────────
        frame_cfg = tk.Frame(self.root, bg="#1a1a2e")
        frame_cfg.pack(padx=14, pady=6, fill="x")
        tk.Label(frame_cfg, text="Delay chờ boss (giây):",
                 bg="#1a1a2e", fg="#ccc", font=("Consolas", 10)).pack(side="left")
        self.delay_var = tk.DoubleVar(value=self.board_cfg.get("delay_between_moves", 5.0))
        tk.Spinbox(frame_cfg, from_=1.0, to=15.0, increment=0.5,
                   textvariable=self.delay_var, width=6,
                   bg="#0d0d1a", fg="white", font=("Consolas", 10),
                   buttonbackground="#333").pack(side="left", padx=6)
        tk.Label(frame_cfg, text="(boss kéo ở s11 ≈ 4s → mặc định 5s)",
                 bg="#1a1a2e", fg="#ff9900", font=("Consolas", 9)).pack(side="left", padx=4)

        # Buttons
        frame_btn = tk.Frame(self.root, bg="#1a1a2e")
        frame_btn.pack(pady=8)
        self.btn_detect = tk.Button(frame_btn, text="🔍 Nhận diện Map",
                                    command=self.detect_and_show,
                                    bg="#005599", fg="white",
                                    font=("Consolas", 11, "bold"),
                                    relief="flat", padx=12)
        self.btn_detect.pack(side="left", padx=6)
        self.btn_start = tk.Button(frame_btn, text="▶ Bắt đầu Auto",
                                   command=self.start_auto,
                                   bg="#006633", fg="white",
                                   font=("Consolas", 11, "bold"),
                                   relief="flat", padx=12, state="disabled")
        self.btn_start.pack(side="left", padx=6)
        self.btn_stop = tk.Button(frame_btn, text="⏹ Dừng",
                                  command=self.stop_auto,
                                  bg="#660000", fg="white",
                                  font=("Consolas", 11, "bold"),
                                  relief="flat", padx=12, state="disabled")
        self.btn_stop.pack(side="left", padx=6)

        # Status
        self.status_var = tk.StringVar(value="Sẵn sàng — nhấn 'Nhận diện Map' để bắt đầu")
        tk.Label(self.root, textvariable=self.status_var,
                 bg="#1a1a2e", fg="#ffcc00",
                 font=("Consolas", 10), wraplength=480).pack(pady=(0, 6))

        # Progress
        self.progress_var = tk.StringVar(value="")
        tk.Label(self.root, textvariable=self.progress_var,
                 bg="#1a1a2e", fg="#00ff88",
                 font=("Consolas", 10)).pack(pady=(0, 10))

        self.detected_map = None

    def detect_and_show(self):
        if not self.all_maps:
            messagebox.showwarning("Không có map", "Hãy record map trước bằng recorder.py!")
            return

        self.status_var.set("⏳ Đang chụp màn hình và nhận diện...")
        self.root.update()

        self.root.withdraw()
        time.sleep(0.3)
        board_img = capture_board(self.board_cfg)
        self.root.deiconify()

        print("[Detect] Đang so sánh với các map đã lưu...")
        matched, score = detect_map(board_img, self.all_maps)

        if matched:
            self.detected_map = matched
            self.btn_start.config(state="normal")
            self.status_var.set(
                f"✅ Nhận diện: {matched['map_id']}  (similarity={score:.1%})\n"
                f"   {matched.get('total_moves', len(matched['moves']))} nước đi — nhấn ▶ để bắt đầu!"
            )
        else:
            self.detected_map = None
            self.btn_start.config(state="disabled")
            self.status_var.set(
                f"❌ Không nhận ra map (score={score:.1%} < 90%)\n"
                "Hãy đảm bảo cửa sổ game đúng vị trí, hoặc record thêm map."
            )

    def start_auto(self):
        if not self.detected_map:
            return
        self._stop = False
        self._running = True
        delay = self.delay_var.get()
        self.board_cfg["delay_between_moves"] = delay
        self.btn_start.config(state="disabled")
        self.btn_detect.config(state="disabled")
        self.btn_stop.config(state="normal")
        self.status_var.set(f"🤖 Đang auto play: {self.detected_map['map_id']}...")

        import threading
        def worker():
            run_autoplay(
                self.detected_map, self.board_cfg,
                status_cb=lambda s: self.root.after(0, self.progress_var.set, s),
                stop_flag=lambda: self._stop
            )
            self.root.after(0, self._on_done)
        threading.Thread(target=worker, daemon=True).start()

    def stop_auto(self):
        self._stop = True
        self.status_var.set("⏹ Đang dừng...")

    def _on_done(self):
        self._running = False
        self.btn_start.config(state="normal")
        self.btn_detect.config(state="normal")
        self.btn_stop.config(state="disabled")


def main():
    try:
        import pyautogui
        import numpy
        from PIL import Image
    except ImportError:
        print("❌ Thiếu thư viện. Chạy:")
        print("   pip install pillow pyautogui numpy")
        sys.exit(1)

    if not os.path.exists("board_config.json"):
        print("❌ Chưa có board_config.json — hãy chạy calibration.py trước!")
        sys.exit(1)

    pyautogui.FAILSAFE = True  # Di chuột vào góc trên trái để dừng khẩn cấp

    root = tk.Tk()
    app = AutoPlayApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
