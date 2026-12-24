# Estimated delay (sized STA, no wires) against the fixed 8 steps (`f8|dch`)

| flow | seen 8 | held-out | all: delay | median | better/tie/worse | area | circuits |
|---|---|---|---|---|---|---|---|
| `|dch` | +49.2% | +82.9% | +67.9% | +34.4% | 2/1/16 | -7.9% | 19 |
| `|emo` | +4.7% | +11.3% | +8.3% | +6.0% | 5/1/12 | +33.4% | 18 |
| `|orfs` | +9.1% | +1.7% | +4.8% | +5.4% | 7/0/12 | +8.2% | 19 |
| `f8|dch` | +0.0% | +0.0% | +0.0% | +0.0% | 0/19/0 | +0.0% | 19 |
| `sop|dch` | +5.7% | +15.7% | +11.4% | +7.8% | 4/2/13 | +29.3% | 19 |
| `esop|dch` | +15.6% | +30.2% | +23.8% | +19.6% | 2/1/16 | +25.7% | 19 |
| `xagbal|dch` | +51.3% | +75.2% | +64.7% | +32.1% | 2/2/15 | -9.9% | 19 |
| `xag|dch` | +7.4% | +20.0% | +14.5% | +7.0% | 2/2/15 | +24.9% | 19 |
| `mig|dch` | +17.0% | +19.9% | +18.7% | +11.9% | 2/1/16 | +22.3% | 19 |
| `xmg|dch` | +10.8% | +21.6% | +16.9% | +8.3% | 1/3/15 | +8.3% | 19 |
| `sop>f8|dch` | +0.4% | +8.9% | +5.2% | +0.0% | 8/3/8 | +19.2% | 19 |
| `esop>f8|dch` | +9.8% | +23.0% | +17.3% | +9.6% | 4/2/13 | +13.6% | 19 |
| `xagbal>f8|dch` | +0.2% | +1.7% | +1.1% | +0.0% | 6/8/5 | +2.2% | 19 |
| `xag>f8|dch` | +4.9% | +15.6% | +11.0% | +3.9% | 3/3/13 | +23.0% | 19 |
| `mig>f8|dch` | +12.4% | +20.9% | +17.2% | +9.5% | 3/1/15 | +24.5% | 19 |
| `xmg>f8|dch` | +8.6% | +7.3% | +7.8% | +0.9% | 4/6/9 | +16.0% | 19 |
| `f8>sop|dch` | +1.5% | +1.1% | +1.3% | +0.6% | 5/5/9 | +21.0% | 19 |
| `f8>esop|dch` | +2.4% | +4.1% | +3.4% | +0.8% | 4/6/9 | +11.0% | 19 |
| `f8>xagbal|dch` | -0.3% | +1.5% | +0.7% | +0.0% | 3/12/4 | +1.5% | 19 |
| `f8>xag|dch` | -0.5% | -0.3% | -0.4% | +0.4% | 6/5/8 | +16.3% | 19 |
| `f8>mig|dch` | +6.0% | +1.2% | +3.2% | +4.0% | 6/2/11 | +9.5% | 19 |
| `f8>xmg|dch` | +1.6% | +0.0% | +0.7% | +0.3% | 7/3/9 | +7.3% | 19 |
| `|map` | +59.5% | +104.5% | +84.2% | +28.1% | 0/2/17 | -2.9% | 19 |
| `|emap` | +66.3% | +115.3% | +93.2% | +39.0% | 0/1/18 | -8.6% | 19 |
| `f8|map` | -0.8% | +7.0% | +3.7% | +0.1% | 8/3/8 | +1.4% | 19 |
| `f8|emap` | +2.8% | +10.4% | +7.2% | +3.7% | 3/3/13 | +0.2% | 19 |
| `xag|map` | +9.6% | +28.3% | +20.1% | +8.5% | 0/3/16 | +68.9% | 19 |
| `xag|emap` | +14.3% | +25.9% | +20.9% | +13.0% | 2/1/16 | +64.0% | 19 |
| `f8>xag|emap` | +5.5% | +11.1% | +8.7% | +5.2% | 1/3/15 | +37.0% | 19 |

Best of several flows, picked by the estimate, against the best of the four known recipes (`|dch`, `|emo`, `|orfs`, `f8|dch`):

- + all new structures: -3.3%, better on 12 of 18
- + `sop|dch`: -0.6%, better on 2 of 18
- + `esop|dch`: -0.4%, better on 1 of 18
- + `xagbal|dch`: -0.7%, better on 2 of 18
- + `xag|dch`: +0.0%, better on 0 of 18
- + `mig|dch`: +0.0%, better on 0 of 18
- + `xmg|dch`: +0.0%, better on 0 of 18
- + `sop>f8|dch`: -0.6%, better on 4 of 18
- + `esop>f8|dch`: -0.0%, better on 0 of 18
- + `xagbal>f8|dch`: -0.4%, better on 3 of 18
- + `xag>f8|dch`: +0.0%, better on 0 of 18
- + `mig>f8|dch`: -0.1%, better on 1 of 18
- + `xmg>f8|dch`: -0.2%, better on 2 of 18
- + `f8>sop|dch`: -0.7%, better on 2 of 18
- + `f8>esop|dch`: +0.0%, better on 0 of 18
- + `f8>xagbal|dch`: -0.2%, better on 2 of 18
- + `f8>xag|dch`: -1.9%, better on 5 of 18
- + `f8>mig|dch`: -0.1%, better on 1 of 18
- + `f8>xmg|dch`: -0.7%, better on 3 of 18
- + `|map`: +0.0%, better on 0 of 18
- + `|emap`: +0.0%, better on 0 of 18
- + `f8|map`: -0.4%, better on 4 of 18
- + `f8|emap`: -0.2%, better on 1 of 18
- + `xag|map`: +0.0%, better on 0 of 18
- + `xag|emap`: -0.3%, better on 1 of 18
- + `f8>xag|emap`: +0.0%, better on 0 of 18

Equivalence: 543 proved, 7 not finished in time, 0 failed.
