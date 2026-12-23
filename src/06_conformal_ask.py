"""Conformal prediction quyết định KHI NÀO phải hỏi lại: tập ứng viên 1 phần tử -> làm; nhiều hơn -> hỏi.
Chia hiệu chỉnh/kiểm tra theo tên thuốc (cùng một thuốc không nằm ở cả hai phần), lặp 200 lần."""
from pathlib import Path
import numpy as np, pandas as pd
z = np.load(Path(__file__).resolve().parents[1] / "data/processed/link_scores.npz"); F = z["R"].astype(np.float32); gold, grp = z["gold"], z["group"]
T = 0.03
P = np.exp((F - F.max(1, keepdims=True)) / T); P /= P.sum(1, keepdims=True)
s = 1 - P[np.arange(len(P)), gold]; M = P.max(1, keepdims=True); tie = (P >= M - 1e-9).sum(1); top1 = (P[np.arange(len(P)), gold] >= M[:, 0] - 1e-9) / tie; rng = np.random.default_rng(0); G = np.unique(grp); out = []
print("Luôn lấy ứng viên đầu: đúng", round(float(top1.mean()), 3), "| tỷ lệ câu có hòa điểm ở hạng nhất:", round(float((tie > 1).mean()), 3))
for a in (0.05, 0.10, 0.20):
    R = []
    for _ in range(200):
        cal = np.isin(grp, rng.choice(G, len(G) // 2, replace=False)); n = cal.sum()
        q = np.quantile(s[cal], min(1, np.ceil((n + 1) * (1 - a)) / n), method="higher")
        S = (1 - P[~cal]) <= q; k = S.sum(1); hit = S[np.arange(len(S)), gold[~cal]]; one = k == 1
        R.append((hit.mean(), k.mean(), np.median(k), (~one).mean(), hit[one].mean() if one.any() else np.nan, ((k > 1) & (k <= 4)).mean()))
    out.append([1 - a, *np.nanmean(R, 0)])
print(pd.DataFrame(out, columns=["mục tiêu phủ", "phủ thực tế", "cỡ tập TB", "trung vị", "tỷ lệ phải hỏi", "đúng khi tự làm", "hỏi với 2-4 lựa chọn"]).round(3).to_string(index=False))
