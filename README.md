# PokiGuard Bot

Tool tự động chơi game PokiGuard (PC only).

## Cài đặt

```bash
pip install pillow pyautogui numpy
```

## Thứ tự sử dụng

### Bước 1 — Calibration (chạy 1 lần duy nhất)
```bash
python calibration.py
```
- Mở game, vào màn hình bàn cờ
- Click vào góc trên trái ô [0,0]
- Click vào góc trên trái ô [1,0] (ô ngay bên dưới)
- Tool tự tính kích thước ô và lưu `board_config.json`

> ⚠️ Sau khi calibration, **giữ nguyên kích thước và vị trí cửa sổ game** mỗi lần dùng

---

### Bước 2 — Record map (chạy 1 lần mỗi map)
```bash
python recorder.py
```
- Vào đúng map muốn record
- Nhập tên map (vd: `map_01`) → nhấn **Bắt đầu Record**
- Click vào từng ô KC muốn kéo → chọn hướng
- Nhấn **💾 Save Map** khi xong
- Lặp lại cho tất cả 10–12 map

---

### Bước 3 — Auto Play (dùng hàng ngày)
```bash
python autoplay.py
```
- Vào màn hình bàn cờ
- Nhấn **🔍 Nhận diện Map**
- Nhấn **▶ Bắt đầu Auto**
- Di chuột vào **góc trên trái màn hình** để dừng khẩn cấp

---

## Cấu trúc file

```
pokiguard-bot/
├── calibration.py      # Bước 1
├── recorder.py         # Bước 2
├── autoplay.py         # Bước 3
├── config.py           # Thư viện dùng chung
├── board_config.json   # Sinh ra sau calibration
└── maps/
    ├── map_01.json
    ├── map_01_snapshot.png
    ├── map_02.json
    └── ...
```
