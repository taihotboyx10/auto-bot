import json
import os

CONFIG_FILE = "board_config.json"

DEFAULT_CONFIG = {
    "board_x": 0,        # pixel x góc trên trái bàn cờ
    "board_y": 0,        # pixel y góc trên trái bàn cờ
    "cell_size": 0,      # kích thước mỗi ô (pixel)
    "cols": 7,           # số cột (nhìn ảnh game ~7)
    "rows": 7,           # số hàng
    "card_x": 0,         # pixel x trung tâm thẻ chưởng
    "card_y": 0,         # pixel y trung tâm thẻ chưởng
    "drag_duration": 0.2,    # giây để kéo 1 nước
    "delay_between_moves": 5.0   # giây chờ sau khi bot kéo xong (= thời gian boss suy nghĩ và kéo ở s11 ≈ 4s)
}

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    return DEFAULT_CONFIG.copy()

def save_config(cfg):
    with open(CONFIG_FILE, "w") as f:
        json.dump(cfg, f, indent=2)
    print(f"[Config] Đã lưu config vào {CONFIG_FILE}")

def get_cell_center(row, col, cfg=None):
    """Trả về tọa độ pixel (x, y) trung tâm của ô [row, col]"""
    if cfg is None:
        cfg = load_config()
    x = cfg["board_x"] + col * cfg["cell_size"] + cfg["cell_size"] // 2
    y = cfg["board_y"] + row * cfg["cell_size"] + cfg["cell_size"] // 2
    return (x, y)

DIRECTION_DELTA = {
    "right": (1, 0),
    "left":  (-1, 0),
    "down":  (0, 1),
    "up":    (0, -1),
}
