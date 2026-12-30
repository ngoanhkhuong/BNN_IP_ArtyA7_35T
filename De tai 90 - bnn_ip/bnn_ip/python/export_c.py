"""Sinh sw/bnn_data.h (trọng số + 20 ảnh kiểm tra) từ results/model.npz."""
import os
import numpy as np
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
m = np.load(os.path.join(R, "results", "model.npz"))
bits = lambda r: sum(int(b) << i for i, b in enumerate(r))
arr = lambda t, n, v: "static const %s %s[%d] = {%s};\n" % (t, n, len(v), ", ".join(v))
x = [int(q, 16) for q in open(os.path.join(R, "mem", "img.mem"))][:20]        # đã chuẩn hóa và nhị phân hóa
with open(os.path.join(R, "sw", "bnn_data.h"), "w") as f:
    f.write("/* Tu sinh boi python/export_c.py, khong sua tay */\n#include <stdint.h>\n")
    f.write("#define N_IMG 20\n#define T_PIX %d\n" % int(m["T"]))
    f.write(arr("uint64_t", "W1", ["0x%016xULL" % bits(r) for r in m["W1"]]))
    f.write(arr("uint8_t", "TH", [str(t) for t in m["TH"]]))
    f.write(arr("uint32_t", "W2", ["0x%08xU" % bits(r) for r in m["W2"]]))
    f.write(arr("int8_t", "B2", [str(b) for b in m["B"]]))
    f.write(arr("uint64_t", "IMG", ["0x%016xULL" % v for v in x[:20]]))
    f.write(arr("uint8_t", "LABEL", [str(v) for v in m["yte"][:20]]))
    f.write(arr("uint8_t", "GOLDEN", [str(v) for v in m["pred"][:20]]))
