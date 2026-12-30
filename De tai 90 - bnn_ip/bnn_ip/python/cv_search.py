"""Kiểm định chéo 5 khối liền nhau trên hai phần huấn luyện. Không đụng tới hai tập kiểm tra. Chạy khoảng 10 phút."""
import json, os
from train_bnn import ROOT, CFG, PEN_VARY, ProcessPoolExecutor, acc, chuan_hoa, load, load_pen, net_thang, np, tinh_chinh, train

X, y, _, _ = load()
P, c = load_pen("pendigits.tra", PEN_VARY)
FX, FP = np.array_split(np.arange(len(y)), 5), np.array_split(np.arange(len(c)), 5)


def job(a):
    cfg, f, s = a
    cfg = dict(cfg); pre = chuan_hoa if cfg.pop("chuan_hoa", True) else (lambda q: q.astype(float)); but = cfg.pop("but", True)
    k = {**CFG, **cfg}
    tx, tp = np.setdiff1d(np.arange(len(y)), FX[f]), np.setdiff1d(np.arange(len(c)), FP[f])
    if not but: tp = tp[:0]
    L, l1 = net_thang(k["thang"] if but else 0, 1); L = L.reshape(-1, 64)
    D, t = pre(np.vstack([X[tx], P[tp], L])), np.r_[y[tx], c[tp], l1]
    w = np.r_[np.ones(len(tx)), np.full(len(tp) + len(l1), k["pen_w"])]
    net, _ = train(D, t, w, s, **cfg)
    if k["tinh"]: net = tinh_chinh(net, D, t, w, s, **cfg)
    return acc(net, D, t, k["T"]), acc(net, pre(X[FX[f]]), y[FX[f]], k["T"]), acc(net, pre(P[FP[f]]), c[FP[f]], k["T"])


def search(cfgs, seeds=(0,)):
    out = []
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        for q in cfgs:
            t = np.array(list(ex.map(job, [(q, f, s) for f in range(5) for s in seeds]))); m = t[:, 1:].mean(1)
            out.append(dict(cfg=q, train=float(t[:, 0].mean()), val_giay=float(t[:, 1].mean()), val_but=float(t[:, 2].mean()), val=float(m.mean()), val_sd=float(m.std())))
            print("%-45s học %.4f  giấy %.4f  bút %.4f  trung bình %.4f ± %.4f" % ((q,) + tuple(list(out[-1].values())[1:])), flush=True)
    return out


if __name__ == "__main__":
    grid = [dict(chuan_hoa=False, tinh=0, but=False), dict(chuan_hoa=False, tinh=0), dict(tinh=0), dict(), dict(noise=0.0, tinh_noise=0.0), dict(thang=0)]
    grid += [dict(T=t) for t in (3, 5, 9, 11)] + [dict(tinh=0, H=64), dict(tinh=0, H=128)]
    with open(os.path.join(ROOT, "results", "cv_log.json"), "w") as f:
        json.dump(dict(base=CFG, folds=5, runs=search(grid)), f, indent=1)
