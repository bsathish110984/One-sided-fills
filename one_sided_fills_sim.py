"""Simulated case: a market maker's fills turn one-sided just before the price moves.
Is it bad luck or adverse selection, and what should the trader change? All data is synthetic."""
import numpy as np
import matplotlib.pyplot as plt

STEPS, PATHS, SEED = 300, 5000, 42
SIZE = 100                    # shares per fill
H0 = 0.02                     # baseline half spread ($)
LAM, K = 0.30, 20.0           # uninformed arrival prob per step at H0, sensitivity to quoting wider
SIGMA, J_MEAN = 0.01, 0.05    # noise per step; mean size of an informed price jump
HORIZON = 5                   # markout horizon in steps
REGIMES = {"normal": (0.03, 0.50), "toxic": (0.25, 0.90)}   # (informed arrival prob, share of informed buyers)

def simulate(regime, h, skew=0.0, limit=10**9, seed=SEED):
    p_inf, p_up = REGIMES[regime]
    rng = np.random.default_rng(seed)             # same random numbers for every strategy
    u_inf, u_side, u_unf, u_unf_side = (rng.random((PATHS, STEPS)) for _ in range(4))
    jump = rng.exponential(J_MEAN, (PATHS, STEPS))
    noise = SIGMA * rng.standard_normal((PATHS, STEPS))
    d = np.where(u_side < p_up, 1, -1)            # direction of informed news
    informed = u_inf < p_inf
    mid = 100 + np.cumsum(noise + informed * d * jump, axis=1)
    mid_prev = np.hstack([np.full((PATHS, 1), 100.0), mid[:, :-1]])
    cash, inv = np.zeros(PATHS), np.zeros(PATHS)
    side = np.zeros((PATHS, STEPS))               # +1: we sold at the ask, -1: we bought at the bid
    price = np.zeros((PATHS, STEPS))
    peak = np.zeros(PATHS)
    equity = np.zeros((PATHS, STEPS))
    for t in range(STEPS):
        ask_off = np.maximum(h - skew * inv, 0.005)   # long inventory: lower both quotes
        bid_off = np.maximum(h + skew * inv, 0.005)
        can_sell, can_buy = inv > -limit, inv < limit
        m = mid_prev[:, t]
        inf_buy = informed[:, t] & (d[:, t] == 1) & (jump[:, t] > ask_off) & can_sell
        inf_sell = informed[:, t] & (d[:, t] == -1) & (jump[:, t] > bid_off) & can_buy
        unf_buy = ~informed[:, t] & (u_unf_side[:, t] < 0.5) & can_sell & \
                  (u_unf[:, t] < LAM * np.exp(-K * (ask_off - H0)))
        unf_sell = ~informed[:, t] & (u_unf_side[:, t] >= 0.5) & can_buy & \
                   (u_unf[:, t] < LAM * np.exp(-K * (bid_off - H0)))
        sold, bought = inf_buy | unf_buy, inf_sell | unf_sell
        cash += SIZE * (sold * (m + ask_off) - bought * (m - bid_off))
        inv += SIZE * (bought.astype(float) - sold)
        side[:, t] = sold.astype(float) - bought
        price[:, t] = np.where(sold, m + ask_off, np.where(bought, m - bid_off, 0))
        equity[:, t] = cash + inv * mid[:, t]
        peak = np.maximum(peak, np.abs(inv))
    return dict(mid=mid, side=side, price=price, equity=equity, peak=peak)

def stats(r):
    s, p, mid = r["side"], r["price"], r["mid"]
    fills = s != 0
    imbalance = (s == 1).sum() / fills.sum()       # share of fills where we sold
    ok = fills[:, :-HORIZON]
    markout = (s[:, :-HORIZON] * (p[:, :-HORIZON] - mid[:, HORIZON:]))[ok].mean()
    final = r["equity"][:, -1]
    return dict(fills=fills.sum(axis=1).mean(), sell_share=imbalance, markout=markout,
                mean=final.mean(), std=final.std(), p5=np.percentile(final, 5), peak=r["peak"].mean())

rows = {
    "Normal day, baseline":      stats(simulate("normal", H0)),
    "Toxic, baseline":           stats(simulate("toxic", H0)),
    "Toxic, wider (5c)":         stats(simulate("toxic", 0.05)),
    "Toxic, skew + limit":       stats(simulate("toxic", H0, skew=0.0004, limit=500)),
    "Toxic, wider + skew + limit": stats(simulate("toxic", 0.04, skew=0.0004, limit=500)),
}
print(f"{'':28}{'fills':>7}{'sell%':>7}{'markout $':>11}{'mean P&L':>10}{'std':>8}{'5th pct':>9}{'peak inv':>9}")
for k, v in rows.items():
    print(f"{k:28}{v['fills']:7.1f}{v['sell_share']:7.1%}{v['markout']:11.3f}{v['mean']:10.0f}{v['std']:8.0f}{v['p5']:9.0f}{v['peak']:9.0f}")

BG, INK, MUTED = "#0B1220", "#F4F6FB", "#A9B6CF"
C = {"Normal day, baseline": "#199e70", "Toxic, baseline": "#d95926", "Toxic, wider (5c)": "#3987e5",
     "Toxic, wider + skew + limit": "#a9b6cf"}
plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG, "text.color": INK,
    "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": "#33415E",
    "axes.spines.top": False, "axes.spines.right": False, "font.size": 13})
fig, (a, b) = plt.subplots(2, 1, figsize=(8, 10), dpi=135)
fig.suptitle("One-sided fills: simulated case study", fontsize=20, fontweight="bold")
sims = {"Normal day, baseline": simulate("normal", H0), "Toxic, baseline": simulate("toxic", H0),
        "Toxic, wider (5c)": simulate("toxic", 0.05),
        "Toxic, wider + skew + limit": simulate("toxic", 0.04, skew=0.0004, limit=500)}
for k, r in sims.items():
    a.plot(r["equity"].mean(axis=0), color=C[k], lw=2.5, label=k)
a.axhline(0, color="#33415E", lw=1)
a.set(title="Average cumulative P&L ($, 5,000 paths)", xlabel="Step", ylabel="$")
a.legend(frameon=False, fontsize=11)
names = ["Normal day, baseline", "Toxic, baseline", "Toxic, wider (5c)"]
vals = [rows[n]["markout"] * 100 for n in names]
bars = b.bar(["Normal day\nbaseline", "Toxic\nbaseline", "Toxic\nwider (5c)"], vals,
             color=[C[n] for n in names], width=0.55)
b.bar_label(bars, fmt="%.1f¢", padding=4, color=INK)
b.axhline(0, color="#33415E", lw=1)
b.set(title=f"Average markout per share, {HORIZON} steps after the fill", ylabel="Cents (positive = good)")
b.margins(y=0.25)
fig.tight_layout()
fig.savefig("one_sided_fills.png")
