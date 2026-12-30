"""Huấn luyện BNN 64-32-10 bằng numpy, có biện pháp hạn chế quá khớp.

Dữ liệu (đều của UCI)
  Huấn luyện : data/optdigits.tra - 3823 ảnh chữ viết trên giấy, 30 người viết
               data/pendigits.tra - 7494 mẫu nét bút, 30 người viết, trọng số 0,6
               net_thang()        - 300 số 1 tổng hợp viết bằng một nét thẳng
  Kiểm tra   : sklearn load_digits - 1797 ảnh, 13 người viết KHÁC (đúng bằng optdigits.tes)
               data/pendigits.tes  - 3498 mẫu nét bút, 14 người viết KHÁC
  Hai tập kiểm tra chỉ được chấm ở cuối, không dùng để chọn bất kỳ tham số nào.

Ba bước
  1. chuan_hoa(): nắn thẳng và căn bề rộng ảnh 8x8 trên PC, rồi nhị phân hóa.
  2. train()    : học bằng gradient (STE + BatchNorm + Adam), đổi sang số nguyên.
  3. tinh_chinh(): thử đảo từng bit trọng số, cộng trừ 1 từng ngưỡng, giữ thay đổi làm giảm hàm mất mát.

Chống overfit
  - Tham số chọn bằng kiểm định chéo 5 khối liền nhau (python/cv_search.py), vì ảnh nằm gần nhau
    trong tệp thường của cùng người viết; chia ngẫu nhiên sẽ cho kết quả lạc quan.
  - Cộng nhiễu trước khi nhị phân hóa ở cả bước 2 và 3, độ dày nét bút thay đổi ngẫu nhiên.
  - Lấy trung bình trượt (EMA) của trọng số thực, không chọn "epoch may mắn".

Suy luận (đúng như phần cứng)
  x[i]  = pixel[i] >= T_PIX                      (64 bit)
  h[j]  = popcount(XNOR(x, W1[j])) >= TH[j]      (32 bit)
  S[k]  = popcount(XNOR(h, W2[k])) + B[k]        (B: int8)
  digit = argmax S[k]
Chạy: python3 python/train_bnn.py
"""
import json, os
os.environ.setdefault("OMP_NUM_THREADS", "1")
from concurrent.futures import ProcessPoolExecutor
import warnings
import numpy as np
from sklearn.datasets import load_digits
from sklearn.neural_network import MLPClassifier
from net_ve import PEN, chuan_hoa, strokes_to_px

warnings.filterwarnings("ignore", message=".*Maximum iterations.*")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
N_IN, N_H, N_OUT = 64, 32, 10
CFG = dict(T=7, alpha=0.35, lr=0.03, epochs=100, noise=2.0, ema=0.99, pen_w=0.6, thang=300, H=32, tinh=20, tinh_noise=1.0, tinh_alpha=0.7)   # chọn bằng cv_search.py
PEN_VARY = 1.0                    # độ dày nét bút thay đổi ngẫu nhiên khi huấn luyện
BATCH, STEPS, SEEDS = 64, 94, range(10)

sgn = lambda a: np.where(a >= 0, 1.0, -1.0)


def load():
    a = np.loadtxt(os.path.join(ROOT, "data", "optdigits.tra"), delimiter=",", dtype=int)
    d = load_digits()
    return a[:, :64], a[:, 64], d.data.astype(int), d.target


def load_pen(name, vary=0.0):
    """Nét bút UCI Pen-Based Digits (8 điểm) -> ảnh 8x8 bằng đúng hàm của chương trình viết số.
    vary > 0: độ dày nét thay đổi ngẫu nhiên trong PEN ± vary, chỉ dùng cho phần huấn luyện."""
    a = np.loadtxt(os.path.join(ROOT, "data", name), delimiter=",", dtype=int)
    s = a[:, :16].reshape(-1, 8, 2).astype(float); s[:, :, 1] = 100 - s[:, :, 1]
    w = PEN + np.random.default_rng(0).uniform(-vary, vary, len(s))
    return np.array([strokes_to_px([q], pen=p) for q, p in zip(s, w)]), a[:, 16]


def net_thang(n, seed):
    """Số 1 tổng hợp: một nét gần thẳng đứng, hơi nghiêng, hơi cong. Bộ Pen-Based hầu như chỉ có số 1 có móc,
    nên thiếu các mẫu này thì số 1 viết một nét thẳng bị nhận nhầm."""
    g, out = np.random.default_rng(seed), []
    for _ in range(n):
        t, tilt, bow = np.linspace(0, 1, 8), g.uniform(-0.35, 0.35), g.uniform(-0.06, 0.06)
        x = tilt * (t - 0.5) + bow * np.sin(np.pi * t) + g.normal(0, 0.008, 8)
        out.append(strokes_to_px([np.c_[x, t] * 100], pen=PEN + g.uniform(-1, 1)))
    return np.array(out), np.ones(n, int)


def infer(x01, W1, TH, W2, B):
    """Suy luận thuần số nguyên. x01, W1, W2 là 0/1. Trả về (nhãn, điểm, lớp ẩn, popcount)."""
    n = x01.shape[1]
    pm = lambda a, b, m: (((2 * a - 1) @ (2 * b - 1).T) + m) // 2      # popcount(XNOR)
    pc1 = pm(x01, W1, n)
    h = (pc1 >= TH).astype(int)
    s = pm(h, W2, W1.shape[0]) + B
    return s.argmax(1), s, h, pc1


def to_integer(P, X):
    """Trọng số thực -> bit dấu; BatchNorm tính lại trên toàn tập huấn luyện -> ngưỡng nguyên."""
    z = X @ sgn(P["W1"])
    th = np.ceil((X.shape[1] + z.mean(0) - P["beta"] * np.sqrt(z.var(0) + 1e-5)) / 2)
    return ((P["W1"].T >= 0).astype(int), np.clip(th, 0, 127).astype(int),
            (P["W2"].T >= 0).astype(int), np.clip(np.round(P["b"] / 2), -128, 127).astype(int))


def train(pix, y, w, seed, watch=None, every=10, **kw):
    """pix: ảnh đã chuan_hoa(); w: trọng số mẫu. Trả về (mô hình số nguyên, đường học)."""
    c = {**CFG, **kw}
    rng, H = np.random.default_rng(seed), c["H"]
    Y, prob = np.eye(N_OUT)[y], w / w.sum()
    Xfull = 2.0 * (pix >= c["T"]) - 1
    P = dict(W1=rng.uniform(-1, 1, (N_IN, H)), beta=np.zeros(H), W2=rng.uniform(-1, 1, (H, N_OUT)), b=np.zeros(N_OUT))
    E = {k: v.copy() for k, v in P.items()}
    M = {k: np.zeros_like(v) for k, v in P.items()}
    V = {k: np.zeros_like(v) for k, v in P.items()}
    step, curve = 0, []
    for ep in range(c["epochs"]):
        lr = c["lr"] * 0.5 * (1 + np.cos(np.pi * ep / c["epochs"])) + 1e-5
        for idx in rng.choice(len(pix), (STEPS, BATCH), p=prob):
            q = pix[idx] + rng.normal(0, c["noise"], (BATCH, N_IN))
            xb, yb = np.where(q >= c["T"] - 0.5, 1.0, -1.0), Y[idx]
            # lan truyền thuận: trọng số ±1, BatchNorm (hệ số tỉ lệ = 1), sign
            z = xb @ sgn(P["W1"])
            m, v = z.mean(0), z.var(0) + 1e-5
            zn = (z - m) / np.sqrt(v)
            a = zn + P["beta"]
            h = sgn(a)
            o = c["alpha"] * (h @ sgn(P["W2"]) + P["b"])
            p = np.exp(o - o.max(1, keepdims=True)); p /= p.sum(1, keepdims=True)
            # lan truyền ngược, STE: d sign(a)/da = 1 khi |a| <= 1
            go = c["alpha"] * (p - yb) / BATCH
            ga = (go @ sgn(P["W2"]).T) * (np.abs(a) <= 1)
            gz = (ga - ga.mean(0) - zn * (ga * zn).mean(0)) / np.sqrt(v)
            G = dict(W1=xb.T @ gz, beta=ga.sum(0), W2=h.T @ go, b=go.sum(0))
            step += 1
            for k in P:                                                 # Adam
                M[k] = 0.9 * M[k] + 0.1 * G[k]
                V[k] = 0.999 * V[k] + 0.001 * G[k] ** 2
                P[k] -= lr * (10 if k == "b" else 1) * (M[k] / (1 - 0.9 ** step)) / (np.sqrt(V[k] / (1 - 0.999 ** step)) + 1e-8)
                if k[0] == "W": P[k] = np.clip(P[k], -1, 1)
                e = min(c["ema"], step / (step + 10))
                E[k] = e * E[k] + (1 - e) * P[k]
        if watch is not None and ((ep + 1) % every == 0 or ep == 0):
            net = to_integer(E, Xfull)
            curve.append((ep + 1, acc(net, pix, y, c["T"]), acc(net, *watch, c["T"])))
    return to_integer(E, Xfull), curve


def tinh_chinh(net, pix, y, w, seed, **kw):
    """Tìm kiếm cục bộ trên mô hình số nguyên: với mỗi nơ-ron, đảo bit hoặc dịch ngưỡng 1 đơn vị nếu
    softmax cross-entropy trên tập huấn luyện giảm. Mỗi vòng dùng một mẫu nhiễu mới để tránh học thuộc."""
    c = {**CFG, **kw}
    rng, al, T = np.random.default_rng(seed + 99), c["tinh_alpha"], c["T"]
    W1, TH, W2, B = [q.copy() for q in net]
    H, row, w = len(TH), np.arange(len(y)), w / w.sum()

    def loss(s):
        s = al * s; m = s.max(1)
        return w * (m + np.log(np.exp(s - m[:, None]).sum(1)) - s[row, y])

    for _ in range(c["tinh"]):
        x = (pix + rng.normal(0, c["tinh_noise"], pix.shape) >= T - 0.5).astype(int)
        pc = ((2 * x - 1) @ (2 * W1.T - 1) + N_IN) // 2
        h = (pc >= TH).astype(int)
        S = ((2 * h - 1) @ (2 * W2 - 1).T + H) // 2 + B
        for j in rng.permutation(H):                                    # lớp ẩn: W1[j], TH[j]
            sg = 2 * W2[:, j] - 1
            for _ in range(2):
                on = h[:, j] == 1
                dl = loss(S + np.where(on, -1, 1)[:, None] * sg[None]) - loss(S)       # mất mát đổi bao nhiêu nếu đảo h[j]
                dp = np.where(x == W1[j], -1, 1)                                       # đảo W1[j, i] thì popcount đổi dp
                g = ((((pc[:, j:j + 1] + dp) >= TH[j]) != on[:, None]) * dl[:, None]).sum(0)
                gt = [(((pc[:, j] >= TH[j] + q) != on) * dl).sum() for q in (-1, 1)]
                i = int(g.argmin())
                if min(g[i], min(gt)) > -1e-5: break
                if g[i] <= min(gt): pc[:, j] += dp[:, i]; W1[j, i] ^= 1
                else: TH[j] += (-1, 1)[int(np.argmin(gt))]
                hn = (pc[:, j] >= TH[j]).astype(int)
                S = S + (hn - h[:, j])[:, None] * sg[None]; h[:, j] = hn
        for k in rng.permutation(N_OUT):                                # lớp ra: W2[k], B[k]
            for _ in range(2):
                e = np.exp(al * S); Z = e.sum(1)
                up = np.log1p(e[:, k] * (np.exp(al) - 1) / Z) - al * (y == k)          # điểm k tăng 1
                dn = np.log1p(e[:, k] * (np.exp(-al) - 1) / Z) + al * (y == k)         # điểm k giảm 1
                same = h == W2[k]
                g = (w[:, None] * np.where(same, dn[:, None], up[:, None])).sum(0)
                gb = [(w * dn).sum(), (w * up).sum()]
                i = int(g.argmin())
                if min(g[i], min(gb)) > -1e-5: break
                if g[i] <= min(gb): S[:, k] += np.where(same[:, i], -1, 1); W2[k, i] ^= 1
                else: q = (-1, 1)[int(np.argmin(gb))]; S[:, k] += q; B[k] += q
    assert 0 <= TH.min() and TH.max() < 128 and np.abs(B).max() < 128
    return W1, TH, W2, B


def acc(net, pix, y, T):
    return float((infer((pix >= T).astype(int), *net)[0] == y).mean())


def one_seed(s):
    """Huấn luyện và tinh chỉnh với một giá trị seed trên 4 khối đầu của mỗi bộ."""
    X, y, _, _ = load(); P, c = load_pen("pendigits.tra", PEN_VARY)
    a, b = split4(len(y)), split4(len(c))
    L, l1 = net_thang(CFG["thang"], 1)
    D, t = chuan_hoa(np.vstack([X[:a], P[:b], L])), np.r_[y[:a], c[:b], l1]
    w = np.r_[np.ones(a), np.full(b + len(l1), CFG["pen_w"])]
    n = len(y) - a                                                      # hai tập kiểm định nặng như nhau trên đường học
    net, curve = train(D, t, w, s, watch=(chuan_hoa(np.vstack([X[a:], P[b:][:n]])), np.r_[y[a:], c[b:][:n]]))
    return net, tinh_chinh(net, D, t, w, s), curve


def split4(n):
    return len(np.concatenate(np.array_split(np.arange(n), 5)[:4]))     # khối cuối dùng để kiểm định


def main():
    X, y, Xte, yte = load()
    P, c = load_pen("pendigits.tra", PEN_VARY)
    Pte, cte = load_pen("pendigits.tes")
    seen = set(map(bytes, X.astype(np.uint8)))
    assert not any(bytes(r) in seen for r in Xte.astype(np.uint8)), "ảnh kiểm tra bị lẫn vào tập huấn luyện"
    a, b, T = split4(len(y)), split4(len(c)), CFG["T"]
    digits_goc = Xte
    X, P, Xte, Pte = [chuan_hoa(q) for q in (X, P, Xte, Pte)]
    Dt, yt = np.vstack([X[:a], P[:b]]), np.r_[y[:a], c[:b]]

    # 1) 10 giá trị seed, chọn theo trung bình hai tập kiểm định (giấy và bút)
    with ProcessPoolExecutor(os.cpu_count()) as ex: runs = list(ex.map(one_seed, SEEDS))
    ev = lambda i, q, t: [acc(r[i], q, t, T) for r in runs]
    vx, vp = ev(1, X[a:], y[a:]), ev(1, P[b:], c[b:])
    k = int(np.argmax(np.add(vx, vp)))
    W1, TH, W2, B = runs[k][1]
    log = dict(cfg=CFG, n_train=[a, b], n_val=[len(y) - a, len(c) - b], n_test=[len(yte), len(cte)], seed=k, curve=runs[k][2])
    # 2) chỉ tới đây mới chấm hai tập kiểm tra
    bin_ = lambda p: (p >= T).astype(int)
    ms = lambda v: [float(np.mean(v)), float(np.std(v))]
    pred, ppen = infer(bin_(Xte), W1, TH, W2, B)[0], infer(bin_(Pte), W1, TH, W2, B)[0]
    tb = dict(train=ev(1, Dt, yt), val_giay=vx, val_but=vp, test_giay=ev(1, Xte, yte), test_but=ev(1, Pte, cte))
    log.update({n: v[k] for n, v in tb.items()}, dung=[int((pred == yte).sum()), int((ppen == cte).sum())], tb={n: ms(v) for n, v in tb.items()},
               truoc_tinh_chinh=dict(val_giay=ms(ev(0, X[a:], y[a:])), val_but=ms(ev(0, P[b:], c[b:])), test_giay=ms(ev(0, Xte, yte)), test_but=ms(ev(0, Pte, cte))),
               ranges=dict(TH=[int(TH.min()), int(TH.max())], B=[int(B.min()), int(B.max())]))
    for name, t, p in (("nham_giay", yte, pred), ("nham_but", cte, ppen)):
        cm = np.zeros((10, 10), int)
        np.add.at(cm, (t, p), 1); log[name] = cm.tolist()
    L = chuan_hoa(net_thang(1000, 2)[0])                                # nét thẳng khác với lúc học
    log.update(net_thang=acc(runs[k][1], L, np.ones(1000, int), T), tb_net_thang=ms(ev(1, L, np.ones(1000, int))))
    # 3) mốc so sánh số thực, cùng dữ liệu và cùng chuan_hoa()
    for name, h, f in [("float_64-32-10", 32, lambda p: p / 16), ("float_64-16-10", 16, lambda p: p / 16),
                       ("float_64-32-10_anh_1bit", 32, lambda p: bin_(p) * 1.0)]:
        m = [MLPClassifier((h,), max_iter=300, random_state=s).fit(f(Dt), yt) for s in range(5)]
        log[name] = dict(train=ms([q.score(f(Dt), yt) for q in m]), test_giay=ms([q.score(f(Xte), yte) for q in m]), test_but=ms([q.score(f(Pte), cte) for q in m]))

    # 4) xuất ROM. Quy ước: bit i của từ nhớ = trọng số/điểm ảnh thứ i
    bits = lambda r: sum(int(b) << i for i, b in enumerate(r))
    def w(f, L):
        with open(os.path.join(ROOT, "mem", f), "w") as fh: fh.write("\n".join(L) + "\n")
    w("w1.mem", ["%016x" % bits(r) for r in W1])
    w("th.mem", ["%02x" % t for t in TH])
    w("w2.mem", ["%08x" % bits(r) for r in W2])
    w("b2.mem", ["%02x" % (int(b) & 255) for b in B])
    # dữ liệu kiểm thử: 1797 ảnh giấy kiểm tra, 3498 ảnh bút kiểm tra, rồi hai phần huấn luyện
    allx, ally = bin_(np.vstack([Xte, Pte, X, P])), np.r_[yte, cte, y, c]
    p, s, _, _ = infer(allx, W1, TH, W2, B)
    w("img.mem", ["%016x" % bits(r) for r in allx])
    w("exp.mem", ["%01x%01x%02x" % (a, b, int(c) & 255) for a, b, c in zip(ally, p, s.max(1))])  # nhãn, dự đoán, điểm lớn nhất
    np.savez_compressed(os.path.join(ROOT, "results", "model.npz"), W1=W1, TH=TH, W2=W2, B=B, T=T, digits_goc=digits_goc, yte=yte, pred=pred)
    with open(os.path.join(ROOT, "results", "train_log.json"), "w") as fh: json.dump(log, fh, indent=1)
    print(json.dumps({k: v for k, v in log.items() if not k.startswith("nham")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
