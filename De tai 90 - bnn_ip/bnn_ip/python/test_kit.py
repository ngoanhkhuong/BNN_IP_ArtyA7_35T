"""Test bnn_ip trên kit Arty A7-35T qua cáp USB (UART 115200, 8N1).

  python python/test_kit.py --list                 # liệt kê cổng COM
  python python/test_kit.py --port COM5            # chạy 1797 ảnh digits kiểm tra
  python python/test_kit.py --port COM5 --tap but  # chạy 3498 ảnh nét bút kiểm tra
  python python/test_kit.py --port COM5 --show 5   # hiện 5 ảnh đầu cùng kết quả
  python python/test_kit.py --gia-lap              # chạy thử không cần kit

Đạt khi mọi ảnh trùng kết quả mô phỏng (mem/exp.mem), kể cả các ảnh mô hình nhận sai.
"""
import argparse, os, struct, sys, time
import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CTRL, STATUS, IMG_LO, IMG_HI, RESULT, HIDDEN, CYCLES, ID = range(0, 32, 4)
W = lambda a, d: b"W" + bytes([a]) + struct.pack("<I", d)
R = lambda a: b"R" + bytes([a])


class GiaLap:
    """Đóng vai kit: nhận đúng chuỗi byte UART, tính bằng mô hình Python."""
    def __init__(self):
        m = np.load(os.path.join(ROOT, "results", "model.npz"))
        self.net, self.reg, self.out = [m[k] for k in ("W1", "TH", "W2", "B")], {ID: 0x424E4E31, STATUS: 0}, b""
    def write(self, b):
        from train_bnn import infer
        while b:
            a = b[1]
            if b[:1] == b"W":
                d, b = struct.unpack("<I", b[2:6])[0], b[6:]
                self.reg[a] = d; self.out += b"K"
                if a == CTRL and d & 1:
                    v = self.reg[IMG_LO] | self.reg[IMG_HI] << 32
                    y, s, _, _ = infer(np.array([[v >> i & 1 for i in range(64)]]), *self.net)
                    self.reg.update({STATUS: 2, RESULT: int(y[0]) | (int(s.max()) & 511) << 16, CYCLES: 50})
            else:
                self.out += struct.pack("<I", self.reg.get(a, 0)); b = b[2:]
    def read(self, n):
        r, self.out = self.out[:n], self.out[n:]
        return r
    def reset_input_buffer(self): self.out = b""


class Kit:
    def __init__(self, port): self.p = port
    def ask(self, msg, n):
        self.p.write(msg)
        r = self.p.read(n)
        if len(r) != n: raise IOError("kit trả %d/%d byte (kiểm tra cổng COM, bitstream, nút RESET)" % (len(r), n))
        return r
    def check_id(self):
        v = struct.unpack("<I", self.ask(R(ID), 4))[0]
        if v != 0x424E4E31: raise IOError("ID sai: 0x%08X" % v)
    def run(self, v):
        r = self.ask(W(IMG_LO, v & 0xFFFFFFFF) + W(IMG_HI, v >> 32) + W(CTRL, 1) + R(STATUS) + R(RESULT) + R(CYCLES), 15)
        st, res, cyc = struct.unpack("<III", r[3:])
        if r[:3] != b"KKK" or st & 3 != 2: raise IOError("phản hồi lạ: " + r.hex())
        s = res >> 16 & 511
        return res & 15, s - 512 if s > 255 else s, cyc


def picture(v):
    return "\n".join("".join("██" if v >> (8 * r + c) & 1 else "· " for c in range(8)) for r in range(8))



def main():
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Test bnn_ip trên kit Arty A7-35T")
    ap.add_argument("--port"); ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--tap", choices=("digits", "but", "tat-ca"), default="digits", help="digits: 1797 ảnh giấy, but: 3498 ảnh nét bút, tat-ca: mọi ảnh")
    ap.add_argument("--n", type=int, help="chỉ chạy N ảnh đầu của tập")
    ap.add_argument("--show", type=int, default=0, help="hiện N ảnh đầu")
    ap.add_argument("--list", action="store_true"); ap.add_argument("--gia-lap", action="store_true")
    a = ap.parse_args()
    if a.list:
        from serial.tools import list_ports
        for p in list_ports.comports(): print(p.device, "-", p.description)
        return 0
    if a.gia_lap: port = GiaLap(); print("CHẾ ĐỘ GIẢ LẬP, không phải kết quả đo trên kit")
    elif a.port:
        import serial
        port = serial.Serial(a.port, a.baud, timeout=2); time.sleep(0.1); port.reset_input_buffer()
    else: ap.error("cần --port, --list hoặc --gia-lap")
    kit = Kit(port); kit.check_id(); print("Đã kết nối, ID đúng (BNN1)")

    img = [int(q, 16) for q in open(os.path.join(ROOT, "mem", "img.mem"))]
    exp = [int(q, 16) for q in open(os.path.join(ROOT, "mem", "exp.mem"))]
    lo, hi = {"digits": (0, 1797), "but": (1797, 1797 + 3498), "tat-ca": (0, len(img))}[a.tap]
    img, exp = img[lo:hi], exp[lo:hi]
    n = min(a.n or len(img), len(img)); ok = bad = 0; cyc = set(); t0 = time.time()
    log = open(os.path.join(ROOT, "results", ("gia_lap_" if a.gia_lap else "kit_log_") + a.tap + ".csv"), "w")
    log.write("anh,nhan,kit,mo_phong,diem_kit,diem_mo_phong,chu_ky\n")
    for i in range(n):
        d, s, c = kit.run(img[i])
        y, g, gs = exp[i] >> 12, exp[i] >> 8 & 15, exp[i] & 255
        gs = gs - 256 if gs > 127 else gs
        ok += d == y; bad += (d, s) != (g, gs); cyc.add(c)
        log.write("%d,%d,%d,%d,%d,%d,%d\n" % (i, y, d, g, s, gs, c))
        if i < a.show: print("\nẢnh %d, nhãn %d\n%s\n=> kit: %d (điểm %d)" % (i, y, picture(img[i]), d, s))
    log.close()
    print("\nTập ảnh             : %s, %d ảnh (%.1f s)" % (a.tap, n, time.time() - t0))
    print("Lệch so với mô phỏng: %d" % bad)
    print("Nhận đúng nhãn      : %d/%d = %.2f%%" % (ok, n, 100 * ok / n))
    print("Số chu kỳ mỗi ảnh   :", sorted(cyc))
    print("ĐẠT" if bad == 0 else "KHÔNG ĐẠT")
    return int(bad != 0)


if __name__ == "__main__":
    sys.exit(main())
