# Signal gate

Fixed criteria are in `scripts/signal_gate.py`. Pre- and post-migration trades, 7.0M wallets in the dictionary.

## G1: size of each signal

| signal | distinct pairs | wallets in any pair | share of all wallets |
|---|---|---|---|
| funder | 5,663,461 | 369,513 | 5.3% |
| bundle | 805,332 | 186,782 | 2.7% |
| swap | 741,479 | 480,664 | 6.8% |
| transfer | 1,498,846 | 335,033 | 4.8% |

Funder clusters: 656,973 signers (median 1, 90th pct 2, 99th pct 10, largest 130,206); 69,276 are tight (2-100) and cover 369,513 wallets; wallets in larger non-exchange clusters (not used as edges): 413,853; exchange signers: 35 covering 347,922 wallets.
Excluded as too large: 0 swap rows and 629 transfer rows with more than 20 wallets; 7,154 bundles with more than 20 wallets.

**G1 PASS**: 4 of 4 signals have >= 50,000 pairs (need 3).

## G2: do independent signals agree beyond chance?

| signal X | signal Y | wallets in both | overlapping pairs | expected if independent | lift |
|---|---|---|---|---|---|
| funder | bundle | 61,929 | 278,946 | 106.72 | 2,613.7 |
| funder | swap | 61,983 | 84,776 | 23.53 | 3,602.3 |
| funder | transfer | 90,629 | 197,501 | 129.92 | 1,520.2 |
| bundle | swap | 62,670 | 94,825 | 21.64 | 4,381.1 |
| bundle | transfer | 57,149 | 94,917 | 30.33 | 3,129.1 |
| swap | transfer | 42,906 | 19,022 | 2.65 | 7,171.8 |

**G2 PASS**: 6 of 6 signal pairs clear lift >= 5 with >= 1,000 overlapping pairs (need 4).

## G3: known negatives (wallets funded by the same exchange) vs same-funder pairs

| pair group | pairs tested | linked by bundle | by swap | by transfer | by any of the three |
|---|---|---|---|---|---|
| same-funder tight pairs (both wallets can be linked) | 3,113,477 | 278,946 (8.959%) | 84,776 (2.723%) | 197,501 (6.343%) | 485,476 (15.593%) |
| same-EXCHANGE pairs (known unrelated) | 17,321,728 | 1,190 (0.007%) | 277 (0.002%) | 386 (0.002%) | 1,722 (0.010%) |
| random pairs among linkable wallets | 4,999,994 | 12 (0.000%) | 9 (0.000%) | 17 (0.000%) | 33 (0.001%) |

Linkable wallets (at least one bundle/swap/transfer edge): 865,900. Same-funder rate / same-exchange rate = 1,568.5x; same-funder rate / random rate = 23,625.3x.
**G3 PASS**: need >= 5x and >= 10,000 negative pairs tested (tested 17,321,728).

## Supplementary: a tougher baseline than random pairs

Pairs of linkable wallets that bought the same token within 30 s of each other (4,000 random tokens): 2,577,571 pairs. 96,388 (3.739%) are linked by bundle/swap/transfer and 56,535 (2.193%) by shared funder, against 15.6% (bundle/swap/transfer) for same-funder pairs: 4x the co-trader rate.

## Verdict: PASS, all three gates
