# Short technical reports by Rishi Sangare: code and data

Plans, code, raw records and results of small studies. Each folder stands alone.

## Reports

- [File names in issues and BM25 file search](leaky-localization/README.md), December 2026. The one planned test did not show that the two ways of measuring the worth of a file name differ: 10.6 points, 95% interval -1.0 to 22.3.
- [Article selection by an LLM agreement filter](noise-balance/README.md), December 2026. In one setup on AG News, training on articles that the judge model agrees with scored 2.9 points lower than training on random articles of the same classes, 95% interval 1.3 to 4.4. This is one judge, one student and one data set.
- [Escalation Rate on Request Kinds Hidden from Training](cascade-shift/README.md), December 2026. Hiding a kind of request from training raised its escalation rate by 47.9 points on average, 95% interval 26.3 to 69.4, over ten kinds, from 0.0 to 85.5. This is in this task only, with one training seed.
- [Prompt Edits Meant to Keep the Meaning, and a Merge Gate](flaky-gate/README.md), December 2026. Twelve edits of a toy shop agent's system prompt, meant to keep its meaning, added 1.14 points of disagreement between runs, 95% interval 0.01 to 2.60, on top of 5.59 points from reruns. The size is not pinned down. This is one toy agent, with Qwen2.5-7B at temperature 0.7.
- [After the Exploit Stops Working](fixbench/README.md), December 2026. Of 386 security patches by four small local models that pass a replay of the original exploit, 39 still fall to a variant (mean share per flaw 9.7%, 95% interval 2.8 to 18.9) and 116 block the variants but break the endpoint (35.7%, 24.1 to 48.2). These are 27 seeded flaws in one toy app. It is a small replication in a new setting. The app is vulnerable on purpose: run it only on your own machine, in the sandbox.
- [Forty Examples of a New Query Operator, in One Frame or in Four](query-shapes/README.md), December 2026. A small model learned three search operators from 40 examples each. With the examples spread over four query frames it got 23.7% of queries right on new frames, with one frame 12.4%. The difference is 11.3 points, 95% interval 2.4 to 20.2, so the gain may be small, and it leans on a few of the runs. This is one 1.5B model with one adapter setting, one query language and three operators.

## How the work was done

Claude, an AI assistant made by Anthropic, did much of the work. This includes code, checks and first drafts. The frozen plans, review logs and rechecks speak of "independent" reviews and rechecks. These were done by separate AI agents, not by people. Rishi Sangare is responsible for the content.

The plan of each study was fixed before its main run. The record of this is a file with hashes or a commit in a private repository, so an outsider cannot prove the date.

## What is in each folder

- `PROTOCOL.md`: the plan, unchanged since the freeze. `REVIEW-LOG.md`: what the AI review before the freeze changed.
- The code, the tests and the run script.
- The raw record of every item, without texts of others.
- The results, and the recheck by a separate AI agent (`recheck/`).
- The report as a PDF in `paper/`.
- A `README.md` with the steps to repeat the work, and a list of what is left out and why.

`MANIFEST.tsv` lists every file with its size, its hash and whether it is a plain copy. `_env/gpu` is a small lock script that the run scripts call.

## Quick start

This repeats the analysis from the raw records. It needs Python 3.12, no graphics chip and no download of data.

    python3.12 -m venv .venv
    .venv/bin/pip install -r requirements-analysis.txt

Then follow "Repeat the analysis" in the README of a report.

## Licences

The code is under the MIT licence, see [LICENSE](LICENSE). The text and figures of the reports are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Neither covers the sources below. No texts, source code or weights from them are in this package. Ids, row numbers, labels, file paths, short names and model answers are.
One addition: the search requests in [cascade-shift](cascade-shift/README.md) quote single error messages from the searched repositories, of at most 70 characters each.
A second addition: [flaky-gate](flaky-gate/README.md) holds a changed copy of the source code of the author's own shop agent, with its MIT licence.
A third addition: [fixbench](fixbench/README.md) holds a changed copy of the author's own toy app, which is vulnerable on purpose, and the patches that the models wrote for it.
A fourth addition: the search requests in [query-shapes](query-shapes/README.md) also quote single error messages from the searched repositories, of at most 70 characters each.

| Source | Used in | Licence stated by the source, looked up on 30 December 2026 |
|---|---|---|
| [Loc-Bench V1](https://huggingface.co/datasets/czlll/Loc-Bench_V1) | leaky-localization | None on the data set page. The LocAgent code repository is under Apache 2.0 |
| [SWE-bench Verified](https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified) | leaky-localization | None on the data set page. The SWE-bench code repository is under MIT |
| [sleuth](https://github.com/rishi-sangare/sleuth), an older project of the author | leaky-localization, cascade-shift, query-shapes | None. It holds issue texts from public repositories |
| GitHub issues and the searched repositories | leaky-localization | Issues belong to their writers. Each repository has its own licence |
| [Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) | leaky-localization | Apache 2.0 |
| [AG News, copy by fancyzhx](https://huggingface.co/datasets/fancyzhx/ag_news) | noise-balance | Listed as unknown |
| [Qwen2.5-0.5B-Instruct, 4-bit](https://huggingface.co/mlx-community/Qwen2.5-0.5B-Instruct-4bit) | noise-balance | Apache 2.0 |
| [Qwen2.5-3B-Instruct, 4-bit](https://huggingface.co/mlx-community/Qwen2.5-3B-Instruct-4bit) | noise-balance, flaky-gate | Qwen Research License, non-commercial use only |
| [label-noise-lora](https://github.com/rishi-sangare/label-noise-lora), the author's first report | noise-balance | MIT |
| Searched repositories: [kubernetes](https://github.com/kubernetes/kubernetes), [prometheus](https://github.com/prometheus/prometheus), [etcd](https://github.com/etcd-io/etcd), [containerd](https://github.com/containerd/containerd), [grpc-go](https://github.com/grpc/grpc-go), [caddy](https://github.com/caddyserver/caddy), [hugo](https://github.com/gohugoio/hugo), [cobra](https://github.com/spf13/cobra) | cascade-shift, query-shapes | Apache 2.0 |
| Searched repositories: [cli](https://github.com/cli/cli), [gin](https://github.com/gin-gonic/gin), [hono](https://github.com/honojs/hono), [vitest](https://github.com/vitest-dev/vitest) | cascade-shift, query-shapes | MIT |
| [Qwen2.5-Coder-1.5B-Instruct, bf16](https://huggingface.co/mlx-community/Qwen2.5-Coder-1.5B-Instruct-bf16) | cascade-shift, query-shapes | Apache 2.0 |
| [Qwen2.5-7B-Instruct, 4-bit](https://huggingface.co/mlx-community/Qwen2.5-7B-Instruct-4bit) | cascade-shift, flaky-gate, fixbench, query-shapes | Apache 2.0 |
| [text2buy-agent-evals](https://github.com/rishi-sangare/text2buy-agent-evals), the author's toy shop agent | flaky-gate | MIT |
| [codeant-fixbench](https://github.com/rishi-sangare/codeant-fixbench), the author's toy app with seeded flaws | fixbench | MIT |
| [Express](https://github.com/expressjs/express) and [sql.js](https://github.com/sql-js/sql.js), with the packages they need, installed by npm | fixbench | MIT, and ISC or BSD-3-Clause for 3 of the 69 packages |
| [Qwen2.5-Coder-7B-Instruct, 4-bit](https://huggingface.co/lmstudio-community/Qwen2.5-Coder-7B-Instruct-MLX-4bit) | fixbench | Apache 2.0 |
| [Qwen3-8B, 4-bit](https://huggingface.co/Qwen/Qwen3-8B-MLX-4bit) | fixbench | Apache 2.0 |
| [Llama 3.1 8B Instruct, 4-bit](https://huggingface.co/mlx-community/Meta-Llama-3.1-8B-Instruct-4bit) | fixbench | Llama 3.1 Community License. It has a rule for using outputs to train other models, see [fixbench](fixbench/README.md) |
