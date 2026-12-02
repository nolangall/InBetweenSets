# Benchmark results

Machine: Linux x86_64, Python 3.10.12, SQLite 3.37.2

Save one set (INSERT + COMMIT, file on disk): 7.63 ms

| Logged sets | Index | History query | Stats | Bench Press sets |
|---:|---|---:|---:|---:|
| 1,000 | no | 0.38 ms | 0.14 ms | 96 |
| 1,000 | yes | 0.28 ms | 0.26 ms | 96 |
| 10,000 | no | 2.46 ms | 1.70 ms | 968 |
| 10,000 | yes | 2.62 ms | 1.55 ms | 968 |
| 100,000 | no | 29.75 ms | 22.15 ms | 10,126 |
| 100,000 | yes | 28.99 ms | 20.02 ms | 10,126 |

Rest timer tick (check + format + progress): 1.68 us
Parse an 80-video Pexels response: 0.25 ms
