"""Đổi nét vẽ (chuột, bút cảm ứng) thành ảnh 8x8 giống cách của bộ UCI Optical Digits.

1. nắn nghiêng chữ
2. co giãn vào khung cao 32, rộng tối đa WIDTH (chữ hẹp như số 1 thì giữ tỉ lệ)
3. tô nét dày PEN điểm trên lưới 32x32
4. đếm điểm mực trong mỗi ô 4x4 -> 64 giá trị 0..16
Mọi ảnh (giấy, bút, chụp) đều qua chuan_hoa() trước khi nhị phân hóa, cả lúc học lẫn lúc dùng.
Làm việc trên tọa độ nét nên chữ to hay nhỏ đều cho nét dày như nhau.
"""
import numpy as np

PEN, WIDTH, NARROW = 5.5, 22.0, 0.35      # chọn trên phần huấn luyện của UCI Pen-Based Digits
_c = np.arange(32) + 0.5
GX, GY = np.meshgrid(_c, _c)


def _segments(strokes):
    a, b = [], []
    for s in strokes:
        s = np.asarray(s, float).reshape(-1, 2)
        if len(s) == 1: a.append(s); b.append(s)
        elif len(s): a.append(s[:-1]); b.append(s[1:])
    return np.vstack(a), np.vstack(b)


def strokes_to_px(strokes, pen=None, width=None, narrow=None, deskew=True):
    """strokes: danh sách nét, mỗi nét là các điểm (x, y), y hướng xuống. Trả về 64 giá trị 0..16."""
    pen, width, narrow = pen or PEN, width or WIDTH, NARROW if narrow is None else narrow
    strokes = [s for s in strokes if len(s)]
    if not strokes: return np.zeros(64, int)
    a, b = _segments(strokes)
    if deskew:                                              # mô-men có trọng số là độ dài đoạn
        m, w = (a + b) / 2, np.hypot(*(b - a).T) + 1e-9
        cx, cy = (m * w[:, None]).sum(0) / w.sum()
        vy = (w * (m[:, 1] - cy) ** 2).sum()
        k = (w * (m[:, 1] - cy) * (m[:, 0] - cx)).sum() / vy if vy > 1e-6 else 0.0
        k = float(np.clip(k, -0.6, 0.6))
        a, b = [np.c_[q[:, 0] - k * (q[:, 1] - cy), q[:, 1]] for q in (a, b)]
    p = np.vstack([a, b]); lo, size = p.min(0), np.ptp(p, 0)
    H, W = 32 - pen, width - pen
    sy = H / max(size[1], 1e-6) if size[1] > 0.15 * size[0] else H / max(size[0], 1e-6)
    sx = W / size[0] if size[0] > narrow * size[1] and size[0] > 1e-6 else min(sy, W / max(size[0], 1e-6))
    off = np.array([16 - sx * size[0] / 2, 16 - sy * size[1] / 2])
    a, b = [(q - lo) * [sx, sy] + off for q in (a, b)]
    d = b - a; L = (d ** 2).sum(1) + 1e-9
    px, py = GX.ravel()[:, None], GY.ravel()[:, None]
    t = np.clip(((px - a[:, 0]) * d[:, 0] + (py - a[:, 1]) * d[:, 1]) / L, 0, 1)
    dist = np.hypot(px - a[:, 0] - t * d[:, 0], py - a[:, 1] - t * d[:, 1]).min(1)
    ink = (dist <= pen / 2).reshape(32, 32)
    return ink.reshape(8, 4, 8, 4).sum((1, 3)).ravel()


def chuan_hoa(px, target=1.9, gmax=1.6):
    """Nắn thẳng chữ nghiêng và căn bề rộng, làm trên PC trước khi nhị phân hóa. Vào và ra đều là ảnh 8x8, 0..16.
    Ảnh 8x8 gốc thường bỏ trống hai cột ngoài, nên giãn ngang giúp 64 bit chứa nhiều nét chữ hơn.
    target: độ lệch chuẩn ngang mong muốn (điểm ảnh); gmax: giãn tối đa, để số 1 không bị bè ra."""
    a = np.asarray(px, float).reshape(-1, 8, 8); r = np.arange(8.0)
    m = a.sum((1, 2)) + 1e-9
    cy, cx = (a.sum(2) * r).sum(1) / m, (a.sum(1) * r).sum(1) / m
    dy = r[None] - cy[:, None]
    vy = (a.sum(2) * dy ** 2).sum(1) / m + 1e-9
    k = np.clip((((a * r).sum(2) - cx[:, None] * a.sum(2)) * dy).sum(1) / m / vy, -0.8, 0.8)      # độ nghiêng
    lech = r[None, None] - cx[:, None, None] - k[:, None, None] * dy[:, :, None]
    g = np.clip(target / np.maximum(np.sqrt((a * lech ** 2).sum((1, 2)) / m), 1e-3), 1.0, gmax)   # độ giãn ngang
    A, out = np.pad(a, ((0, 0), (0, 0), (8, 9))), np.zeros_like(a)
    n, row = np.arange(len(a))[:, None, None], np.arange(8)[None, :, None]
    for s in (-0.375, -0.125, 0.125, 0.375):                # trung bình 4 điểm lấy mẫu trong mỗi ô
        x = cx[:, None, None] + (r - 3.5 + s)[None, None] / g[:, None, None] + k[:, None, None] * dy[:, :, None]
        i = np.floor(x).astype(int); f = x - i; i = np.clip(i + 8, 0, 23)
        out += A[n, row, i] * (1 - f) + A[n, row, i + 1] * f
    return (out / 4).reshape(np.shape(px))


def px_to_bits(px, T):
    """Bit i = 1 nếu điểm ảnh i >= T, đúng thứ tự thanh ghi IMG_HI:IMG_LO."""
    return sum(int(p >= T) << i for i, p in enumerate(px))


class Model:
    """Bản suy luận Python đọc thẳng trọng số trong mem/, cùng kết quả với mạch."""
    def __init__(self, mem):
        import os
        rd = lambda f: [int(q, 16) for q in open(os.path.join(mem, f))]
        self.W1, self.TH, self.W2 = rd("w1.mem"), rd("th.mem"), rd("w2.mem")
        self.B = [b - 256 if b > 127 else b for b in rd("b2.mem")]

    def scores(self, v):
        h = 0
        for j, (w, t) in enumerate(zip(self.W1, self.TH)):
            h |= (64 - bin(v ^ w).count("1") >= t) << j
        return [32 - bin(h ^ w).count("1") + b for w, b in zip(self.W2, self.B)]
