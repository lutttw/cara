# RES1 live gate

| config | k | mean | SD | t crit | lower bound | gate | truncated | empty-parse |
|---|---|---|---|---|---|---|---|---|
| qwen2.5-7b | 60 | 0.688 | 0.349 | 1.671 | 0.613 | REJECT | 0 | 0 |
| qwen3-8b | 60 | 0.712 | 0.337 | 1.671 | 0.639 | REJECT | 0 | 0 |
| llama3.1-8b | 60 | 0.772 | 0.290 | 1.671 | 0.710 | REJECT | 0 | 0 |
| falcon3-7b | 60 | 0.639 | 0.348 | 1.671 | 0.564 | REJECT | 0 | 2 |
| fused(mv>=2/4) | 60 | 0.775 | 0.283 | 1.671 | 0.714 | REJECT | 0 | 2 |
