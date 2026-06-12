"""
calibration.py
==============
Chạy 1 lần duy nhất để xác định vị trí bàn cờ trên màn hình.

Hướng dẫn:
  1. Mở game, vào màn hình bàn cờ
  2. Chạy: python calibration.py
  3. Một cửa sổ preview màn hình sẽ hiện ra
  4. Click vào GÓC TRÊN TRÁI của ô đầu tiên [0,0]
  5. Click vào GÓC TRÊN TRÁI của ô [1,0] (ô ngay bên dưới)
  6. Tool tự tính cell_size và lưu config
"""

import sys
import tkinter as tk
from tkinter import messagebox
from PIL import ImageGrab, ImageTk
import config as cfg

click_points = []

def run_calibration():
    # Chụp màn hình hiện tại
    print("[Calibration] Chụp màn hình...")
    screenshot = ImageGrab.grab()
    screen_w, screen_h = screenshot.size

    # Scale ảnh cho vừa màn hình nếu quá lớn
    max_display = 900
    scale = min(max_display / screen_w, max_display / screen_h, 1.0)
    display_w = int(screen_w * scale)
    display_h = int(screen_h * scale)
    display_img = screenshot.resize((display_w, display_h))

    root = tk.Tk()
    root.title("Calibration - Click 2 điểm theo hướng dẫn")

    instructions = (
        "Bước 1: Click vào GÓC TRÊN TRÁI của ô [0,0] (ô đầu tiên, góc trên bên trái bàn cờ)\n"
        "Bước 2: Click vào GÓC TRÊN TRÁI của ô [1,0] (ô ngay bên dưới ô đầu tiên)\n"
        "→ Khoảng cách giữa 2 click = kích thước 1 ô"
    )
    lbl = tk.Label(root, text=instructions, justify="left",
                   bg="#222", fg="#fff", padx=10, pady=8, font=("Consolas", 10))
    lbl.pack(fill="x")

    status_var = tk.StringVar(value="Đang chờ click 1/2: GÓC TRÊN TRÁI ô [0,0]")
    status_lbl = tk.Label(root, textvariable=status_var,
                          bg="#1a1a2e", fg="#00ff88", font=("Consolas", 11, "bold"),
                          padx=10, pady=6)
    status_lbl.pack(fill="x")

    canvas = tk.Canvas(root, width=display_w, height=display_h, cursor="crosshair")
    canvas.pack()

    tk_img = ImageTk.PhotoImage(display_img)
    canvas.create_image(0, 0, anchor="nw", image=tk_img)

    markers = []

    def on_click(event):
        # Chuyển tọa độ display về tọa độ thực
        real_x = int(event.x / scale)
        real_y = int(event.y / scale)
        click_points.append((real_x, real_y))

        # Vẽ marker
        r = 6
        marker = canvas.create_oval(
            event.x - r, event.y - r, event.x + r, event.y + r,
            fill="red", outline="white", width=2
        )
        label = canvas.create_text(
            event.x + 12, event.y, text=f"P{len(click_points)} ({real_x},{real_y})",
            fill="yellow", font=("Consolas", 9), anchor="w"
        )
        markers.extend([marker, label])

        if len(click_points) == 1:
            status_var.set("Đang chờ click 2/2: GÓC TRÊN TRÁI ô [1,0] (ô bên dưới)")
        elif len(click_points) == 2:
            status_var.set("✅ Đã nhận đủ 2 điểm — đang tính toán...")
            root.after(500, finish_calibration)

    canvas.bind("<Button-1>", on_click)

    def finish_calibration():
        p1 = click_points[0]
        p2 = click_points[1]

        cell_size = abs(p2[1] - p1[1])
        if cell_size < 10:
            messagebox.showerror(
                "Lỗi",
                f"Cell size quá nhỏ ({cell_size}px).\n"
                "Hãy click đúng góc trên trái của 2 ô liên tiếp theo chiều dọc."
            )
            click_points.clear()
            for m in markers:
                canvas.delete(m)
            markers.clear()
            status_var.set("Thử lại: Click GÓC TRÊN TRÁI ô [0,0]")
            return

        board_cfg = cfg.load_config()
        board_cfg["board_x"] = p1[0]
        board_cfg["board_y"] = p1[1]
        board_cfg["cell_size"] = cell_size
        cfg.save_config(board_cfg)

        result = (
            f"✅ Calibration hoàn tất!\n\n"
            f"  board_x   = {p1[0]} px\n"
            f"  board_y   = {p1[1]} px\n"
            f"  cell_size = {cell_size} px\n\n"
            f"Đã lưu vào board_config.json\n"
            f"Bây giờ bạn có thể chạy recorder.py"
        )
        messagebox.showinfo("Calibration xong!", result)
        print(result)
        root.destroy()

    root.mainloop()

if __name__ == "__main__":
    # Kiểm tra thư viện
    try:
        from PIL import Image
        import pyautogui
    except ImportError:
        print("❌ Thiếu thư viện. Chạy lệnh sau để cài:")
        print("   pip install pillow pyautogui")
        sys.exit(1)

    print("=" * 50)
    print("  POKIGUARD BOT - CALIBRATION")
    print("=" * 50)
    print("Hãy mở game và vào màn hình bàn cờ trước khi tiếp tục.")
    input("Nhấn Enter khi sẵn sàng...")
    run_calibration()
