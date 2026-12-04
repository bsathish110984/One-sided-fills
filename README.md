# One-sided fills: bad luck or adverse selection?

A **simulated case study** from a Quant Trader's point of view. A market maker's fills turn one-sided just before the price moves against it. All data is synthetic.

![Cumulative P&L and markout](one_sided_fills.png)

## Setup
- Quotes a $0.02 half spread around the mid, 100 shares per fill, 300 steps, 5,000 paths, seed 42
- Uninformed traders arrive randomly and fill less often when quotes are wider
- Informed traders know the next price jump and trade only if it exceeds the spread
- Normal regime: 3% informed arrivals, 50% of them buyers. Toxic regime: 25% informed arrivals, 90% of them buyers
- Defences: a wider spread, quotes skewed against inventory, and an inventory limit of 500 shares

## Diagnosis (baseline quotes)
| Check | Normal | Toxic |
|---|---|---|
| Fills per path | 93.4 | 117.8 |
| Share of fills where we sold | 50.0% | 67.1% |
| Markout 5 steps after fill (per share) | +$0.016 | -$0.027 |
| Mean P&L | $141 | -$6,134 |
| Average peak inventory (shares) | 1,166 | 4,130 |

## Response in the toxic regime
| Quotes | Mean P&L ($) | Std dev ($) | 5th percentile ($) | Avg peak inventory |
|---|---|---|---|---|
| Baseline | -6,134 | 2,622 | -10,731 | 4,130 |
| Wider (5c) | -3,258 | 1,779 | -6,420 | 2,316 |
| Skew + limit | -336 | 143 | -593 | 335 |
| Wider (4c) + skew + limit | -214 | 120 | -432 | 292 |

## Reading
Fills that are one-sided and followed by adverse moves point to informed flow. Widening alone helps but leaves inventory building up on one side. Controlling inventory made the biggest difference. Losses shrink, they do not disappear: the next step would be to pause quoting or hedge.

## Run it
```bash
pip install -r requirements.txt
python one_sided_fills_sim.py
```

## Limits
No inventory hedging, no queue position, no fees or rebates, constant parameters, one-step price impact. The regime is known to the simulator, but a real desk must detect it from data. The defence settings were chosen by hand, not optimised.

## Possible extensions
Detect the regime with a rolling imbalance test, optimise skew and spread, add hedging and fees, compare pausing with widening.

*For learning purposes, not financial advice.*
