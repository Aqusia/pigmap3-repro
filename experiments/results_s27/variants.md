# Every textbook variant routed (ps, sizing set 50, P&R seeds 0, 2, 3)

| circuit | variants | tau, estimate vs routed | lowest estimate: routed | picked on seed 0, scored on seeds 2+3 | best of 4 recipes, seeds 2+3 | search, seeds 2+3 |
|---|---|---|---|---|---|---|
| adder | 28 | +0.14 | koggestone-map: 254 (334) | sklansky-dch: **222 (185)** | 249 | 251 |
| max | 24 | +0.75 | onehot3-map: 312 (531) | onehot2-dch: **323 (473)** | 557 | 517 |
| priority | 20 | +0.74 | tree-f8: 144 (47) | tree-f8: **144 (47)** | 209 | 137 |

In brackets: cell area after routing.

## adder

| variant | estimate | routed | area |
|---|---|---|---|
| sklansky-dch | 162 | 221 | 185 |
| sklansky-map | 167 | 228 | 200 |
| knowles3-dch | 163 | 229 | 233 |
| sklansky-emo2 | 153 | 230 | 232 |
| knowles3-map | 166 | 233 | 286 |
| knowles1-map | 155 | 239 | 319 |
| knowles3-f8 | 168 | 239 | 240 |
| koggestone-emo2 | 152 | 239 | 367 |
| knowles3-emo2 | 183 | 241 | 258 |
| brentkung-emo2 | 174 | 241 | 209 |
| hancarlson-emo2 | 165 | 242 | 285 |
| knowles2-map | 164 | 242 | 305 |
| knowles2-dch | 169 | 244 | 241 |
| sklansky-f8 | 182 | 244 | 213 |
| knowles1-emo2 | 163 | 244 | 308 |
| brentkung-f8 | 179 | 244 | 186 |
| hancarlson-dch | 159 | 244 | 210 |
| knowles2-f8 | 180 | 245 | 262 |
| knowles2-emo2 | 174 | 246 | 274 |
| hancarlson-map | 162 | 246 | 250 |
| koggestone-f8 | 159 | 246 | 307 |
| knowles1-dch | 166 | 249 | 269 |
| hancarlson-f8 | 172 | 250 | 242 |
| brentkung-map | 197 | 253 | 158 |
| koggestone-dch | 163 | 254 | 289 |
| koggestone-map | 146 | 254 | 334 |
| brentkung-dch | 196 | 255 | 147 |
| knowles1-f8 | 167 | 255 | 285 |

## max

| variant | estimate | routed | area |
|---|---|---|---|
| onehot2-f8 | 180 | 302 | 485 |
| onehot4-map | 182 | 303 | 443 |
| onehot3-f8 | 191 | 305 | 415 |
| onehot3-map | 180 | 312 | 531 |
| onehot2-dch | 187 | 314 | 473 |
| onehot2-emo2 | 200 | 321 | 515 |
| onehot3-dch | 195 | 322 | 510 |
| onehot2-map | 190 | 322 | 502 |
| onehot4-emo2 | 209 | 322 | 493 |
| onehot4-f8 | 203 | 323 | 477 |
| onehot3-emo2 | 196 | 331 | 505 |
| onehot4-dch | 212 | 331 | 467 |
| tournament4-map | 352 | 504 | 417 |
| tournament3-emo2 | 357 | 511 | 513 |
| tournament4-emo2 | 356 | 512 | 555 |
| tournament4-f8 | 347 | 516 | 532 |
| tournament2-map | 358 | 521 | 445 |
| tournament2-emo2 | 370 | 524 | 530 |
| tournament3-dch | 360 | 524 | 458 |
| tournament2-f8 | 356 | 524 | 569 |
| tournament3-f8 | 357 | 526 | 419 |
| tournament3-map | 369 | 528 | 403 |
| tournament2-dch | 349 | 530 | 468 |
| tournament4-dch | 383 | 534 | 426 |

## priority

| variant | estimate | routed | area |
|---|---|---|---|
| tree-f8 | 97 | 146 | 47 |
| tree-dch | 105 | 153 | 45 |
| tree-map | 116 | 153 | 47 |
| tree-emo2 | 113 | 158 | 42 |
| sklansky-f8 | 130 | 176 | 59 |
| sklansky-emo2 | 132 | 179 | 63 |
| brentkung-f8 | 146 | 189 | 77 |
| sklansky-dch | 148 | 196 | 63 |
| brentkung-emo2 | 153 | 208 | 79 |
| knowles2-f8 | 150 | 219 | 106 |
| sklansky-map | 171 | 222 | 81 |
| knowles2-emo2 | 162 | 223 | 118 |
| knowles2-dch | 163 | 225 | 117 |
| koggestone-dch | 156 | 228 | 137 |
| knowles2-map | 175 | 229 | 102 |
| koggestone-emo2 | 156 | 230 | 155 |
| koggestone-f8 | 150 | 233 | 142 |
| koggestone-map | 153 | 235 | 109 |
| brentkung-dch | 180 | 238 | 89 |
| brentkung-map | 184 | 243 | 83 |
