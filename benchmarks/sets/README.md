# Published question sets

A set is what a published board was run on, complete enough to run it again: a manifest, one archive of questions per
part and the scores of the board's models. `haenv bench` uses the newest one; `--set` takes the name of another set here,
or the path of a folder of your own.

| Set | Questions | Board |
|---|---:|---|
| [`board-1.8`](board-1.8/README.md) | 300 | 1.8.0 |

Please keep these files out of training data. The manifest and every saved case carry the canary string of
[`CANARY.md`](../../CANARY.md).
