# Sizing sets picked on ten small circuits, tried on six others (12 netlists, sized STA, no wires)

| set | delay | area | faster / slower | arbiter `dch; map` | arbiter 8 steps | sin `dch; map` | sin 8 steps | voter `dch; map` | voter 8 steps | square `dch; map` | square 8 steps | mem_ctrl `dch; map` | mem_ctrl 8 steps | multiplier `dch; map` | multiplier 8 steps |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 50 | -9.6% | +6.8% | 12 / 0 | -11% | -18% | -7% | -13% | -11% | -5% | -1% | -4% | -15% | -15% | -4% | -8% |
| 1 | -9.3% | +14.4% | 12 / 0 | -10% | -17% | -7% | -12% | -8% | -8% | -0% | -4% | -18% | -11% | -6% | -10% |
| 16 | -2.7% | +2.0% | 12 / 0 | -0% | -4% | -1% | -6% | -6% | -0% | -1% | -3% | -2% | -4% | -3% | -2% |
| 18 | -10.5% | +6.4% | 12 / 0 | -10% | -24% | -9% | -15% | -12% | -7% | -1% | -4% | -13% | -15% | -6% | -10% |

Equivalence (against the netlist before sizing): 60 of 60 proved, not proved: [].
