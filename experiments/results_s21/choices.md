# Several structures merged as choices, against `f8|dch` (sized STA, 10 circuits, all equivalent)

| structures | mapper | delay | median | better/tie/worse | area |
|---|---|---|---|---|---|
| original + 4 steps + 8 steps | `map` | +8.0% | +1.6% | 2/2/6 | +7.2% |
| original + 4 steps + 8 steps | `dch; map` | +66.0% | +11.3% | 2/2/6 | -5.3% |
| 8 steps + its XAG | `map` | +6.7% | +1.3% | 3/1/6 | +10.6% |
| 8 steps + its XAG | `dch; map` | +4.5% | +0.0% | 3/4/3 | -0.3% |
| 8 steps + 2 others | `map` | -0.1% | -3.2% | 6/1/3 | +11.4% |
| 8 steps + 2 others | `dch; map` | +3.0% | +2.4% | 1/3/6 | +10.1% |
| 8 steps + 4 others | `map` | +2.9% | +2.1% | 4/1/5 | +16.5% |
| 8 steps + 4 others | `dch; map` | +15.2% | +5.4% | 2/2/6 | +17.0% |
