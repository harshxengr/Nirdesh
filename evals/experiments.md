# Retrieval experiments: chunk size

Measured on 51 verified questions. A hit means the right document and page is among the top-k retrieved chunks.
Retrieval only: no LLM was used. Best row (by hit@5, then MRR) is marked with a star.

| Chunk size (words) | Step | Chunks | hit@1 | hit@3 | hit@5 | hit@10 | MRR |
|---|---|---|---|---|---|---|---|
| 80 ★ | 60 | 2189 | 25/51 | 44/51 | 46/51 | 49/51 | 0.672 |
| 120 | 100 | 1391 | 26/51 | 40/51 | 44/51 | 47/51 | 0.655 |
| 200 | 170 | 904 | 24/51 | 38/51 | 46/51 | 47/51 | 0.630 |
| 300 | 260 | 720 | 24/51 | 37/51 | 39/51 | 44/51 | 0.602 |
| 400 | 350 | 525 | 21/51 | 36/51 | 37/51 | 44/51 | 0.574 |

Current setting in the app: 200 words, step 170.
