---
venue: ICRA
year: 2025
repo: sssshivvvv__adaptbot
url: https://github.com/sssshivvvv/adaptbot
commit: "4912013"
paper: "AdaptBot: Combining LLM with Knowledge Graphs and Human Input for Generic-to-Specific Task Decomposition and Knowledge Refinement"
languages: Python
ros: none
upstream_docker: none
replication_files: Dockerfile, .dockerignore, docker/README.md, docker/adaptbot_demo.py, docker/replay.py, docker/records.py, docker/fetch_records.sh, docker/suggested_fixes.sh
base_image: python:3.11-slim-bookworm
gpu_required: "no"
data: "192 recorded experiments of the authors, taken from commit d65fe35 of the public history (removed later); knowledge graphs bundled"
demo: "Recounts Tables I and II from the recorded experiments, counts the knowledge graphs, and runs parser and pipeline again with the recorded GPT-4o / GPT-3.5 answers"
run_command: "docker build -t adaptbot . && docker run --rm --network none adaptbot"
result: partial
result_detail: "Paid GPT-4o/GPT-3.5 not called, success rates (human scores) not recountable. Demo prints FAIL (1 of 5 criteria passes). Recount of the authors' recordings: the 6 token means of Table II agree; Table I does not (20 other dishes recorded, not the 30 recipes). New runs on recorded answers: released code gives 30 of 127 recorded verdicts (does not start without a fix, stops in 3 of 4 experiments), the code of the recordings (commit d65fe35) 127 of 127"
fixes: "link functions -> utils (issue 1: the released code does not start); recordings fetched from commit d65fe35, one invalid JSON repaired when read; OpenAI client replaced by the recorded answers, human by the answer no; optional repair of gen_final(), which stops on output_with_error.txt"
image_size: 0.49 GB
build_minutes: 2
work_minutes: 150
date: "2026-12-25"
---

## Summary

AdaptBot asks a language model for an action sequence (cooking or cleaning), checks and corrects it with a knowledge graph
(KG), and asks a human when the graph lacks an item. The paper compares *LLM only*, *LLM + KG* and *LLM + KG + human* with GPT-4o and
GPT-3.5. Both models are paid services and were **not** called.

The authors once published their recorded experiments (raw answers, corrected sequences, `results.json`) in commit `d65fe35`
and removed them in the next commit. They allow two kinds of check:

- **Recounts** of the recorded values. Table II (cleaning), tokens: all six numbers agree. Table I (cooking) can't be recounted,
  because the recordings hold 20 other dishes, not the 30 recipes of the paper. The success rates can't be recounted either: they are scores
  of 18 people, and no scores are published.
- **New runs** of the authors' code on the recorded answers. The code of the time of the recordings gives the recorded verdict for
  all 127 tasks. The released code (`4912013`) does not: it does not start without a fix, and then stops in 3 of 4 experiments.

The criterion, written before the first run, asks for the released code, and is **not met** (one of five parts passes). The result is **partial**.

## Repository

- `code/GPT4`, `code/GPT3.5`: the same scripts for two models, each with `cooking_domain` (30 recipes in `kitchen.json`) and `cleaning_domain`
  (12 tasks in `new_domain.json`), and in each the three frameworks.
- `<framework>/utils/misc_funcs.py` (parser, correction, requests, metrics), `utils/actions.py` (actions that change the graph), `initial_onto.ttl` (the KG).
- At HEAD only the last run of each folder is left ("clean spoon", "banana_chips", …). `RESULTS.png` shows the two tables of the paper.
- Not included: human scores, human answers, licence. No key is in the released code or in commit `d65fe35`.
- One issue (no. 1, open): the renamed folder described below. Only branch `main`; two forks add nothing.

## Steps

1. **Paper** arXiv 2502.02067, Tables I and II.
2. **Search for recordings.** The full public history (59 commits) was read. Commit `d65fe35` (2024-10-17) holds
   192 `results.json`: 2 models × 3 frameworks × (20 dishes + 12 cleaning tasks).
3. **Criterion**, written before any value was averaged, not changed since:
   - R1: recorded tokens within 1 % of Table II, 6 cells. R2: recorded tokens within 10 % and overlap within 10 points of Table I, 6 cells.
   - K1: one counting rule gives exactly (79, 772) and (39, 313) for the released initial graphs.
   - V1: the released parser gives the recorded action sequence for at least 90 % of the raw answers (LLM only, LLM + KG).
   - V2: the released pipeline gives the same number of feedback rounds and the same error flag for at least 90 % of the tasks (LLM only, LLM + KG).
   - PASS needs all five. LLM + KG + human is only reported, since the human's answers are not recorded.
4. **Image.** Python 3.11 with the package versions of October 2024. The first build fetched 4000 files one by one and was stopped;
   a sparse checkout solved it.
5. **The released code does not start.** The last commit renamed `functions/` to `utils/`, but `fetch_actions()` still opens
   `functions/actions.py` (issue 1). Fix: a link `functions -> utils` in the working copy.
6. **Replay.** The OpenAI client is replaced in the running process by a class that returns the recorded answer; the scripts are not changed.
   Questions to the human are answered "no".
   One recorded file is invalid JSON (a missing quote in samosa, GPT-3.5, human) and is repaired when read. One recording (GPT-3.5, cooking, LLM + KG, no. 3)
   holds another task, `french_toast_sandwich`, so it can't be compared: 127 tasks instead of 128.
7. **Two versions of the code** are run: the released one ("head", this is what the criterion judges) and that of `d65fe35` ("records", decided
   before the replay, for information). A third one, "fixed", was added after the crash of the released code had been seen.
8. **Corrections of our own scripts.** (a) The counting rule that matches Table II was added after the first count of the graphs: our first rules
   missed that the robot has another type. (b) The first replay stopped at the recording of the other task and was run again. (c) The second replay also asked for an
   equal `#feedback_used`, which the criterion does not; without it "records" goes from 124 to 127 of 127, "head" stays at 30.
   (d) Our first repair for "fixed" also touched LLM only, where it broke the run; that run was discarded and repeated.
9. Containers ran with `--cpus=2`, without network; only the short test with a local model used the GPU.

## Result

### Recounts (values recorded by the authors, not new)

Table II, cleaning, 12 tasks, mean tokens per task:

| | LLM only | LLM + KG | LLM + KG + human |
|---|---|---|---|
| GPT-4o, paper | 3820 | 3571 | 1979 |
| GPT-4o, recount | 3819.6 | 3571.0 | 1978.1 |
| GPT-3.5, paper | 4963 | 4440 | 3510 |
| GPT-3.5, recount | 4962.5 | 4439.1 | 3509.8 |

Table I, cooking. The paper has 30 recipes, the recordings 20 other dishes:

| | LLM only | LLM + KG | LLM + KG + human |
|---|---|---|---|
| GPT-4o tokens, paper / recount | 8316 / 6991 | 7591 / 6515 | 6459 / 3618 |
| GPT-4o overlap %, paper / recount | 56.7 / 54.5 | 65.27 / 54.7 | 92.07 / 95.7 |
| GPT-3.5 tokens, paper / recount | 8402 / 7176 | 8415 / 6895 | 4354 / 3291 |
| GPT-3.5 overlap %, paper / recount | 38.13 / 47.6 | 44.29 / 45.9 | 98.97 / 96.9 |

In both, the human framework needs the fewest tokens and has by far the highest overlap. The gain of LLM + KG over LLM only in overlap is
not visible in these 20 dishes (+0.3 and −1.7 points; paper +8.6 and +6.2).

**Success rates (all 12 cells): not recountable.**

Size of the graphs (nodes, edges), counted as "items and robot, with their triples":

| | paper | commit d65fe35 | released code |
|---|---|---|---|
| cleaning, initial | (39, 313) | (39, 313) | (39, 314) |
| cleaning, expanded, GPT-4o / GPT-3.5 | (40, 331) / (44, 397) | (40, 331) / (44, 397) | (40, 332) / (44, 398) |
| cooking, initial | (79, 772) | (79, 769) | (79, 771) |
| cooking, expanded, GPT-4o / GPT-3.5 | (87, 845) / (89, 869) | (84, 829–831) / (84, 838–840) | not of these runs |

58 older versions of the graph files in the history do not contain the cooking sizes either.

### New runs (authors' code on the recorded answers)

| | released code | code of d65fe35 |
|---|---|---|
| Parser: same action sequence, of 418 answers | 333 (79.7 %) | 412, and 1 with a random choice (98.8 %) |
| Pipeline: same rounds and error flag, of 127 tasks | 30 (23.6 %) | 127 (100 %) |
| Experiments that run to the end, of 4 | 1 | 4 |

With the code of `d65fe35`, the new token means of LLM only and LLM + KG are those of the recount (one task differs: french_toast, GPT-4o, 9844 instead of 9443).

With the crash described below repaired from outside ("fixed"), all four experiments of the released code run to the end and 85 of 127 tasks (66.9 %)
give the recorded verdict. 39 of the 42 others are in LLM + KG. In 31 of these the rounds agree, but the released code stores 0 errors (first finding below);
in the other 8 (cooking) the number of rounds differs.

Why the released code differs:

- `gen_final()`, added after the recordings, sorts all `output_*.txt` files by number and stops at `output_with_error.txt`
  (`ValueError: invalid literal for int() with base 10: 'with'`). This happens in the two KG frameworks when an execution error is left at the end.
- In the cooking graph `pan` was renamed to `pot`, so the recorded answers that use a pan are now rejected. This is a change of the kitchen, not a fault;
  of the 129 cooking answers of LLM + KG only 45 give the recorded sequence. LLM only is identical (219 of 219).

| Criterion | Result |
|---|---|
| R1 tokens of Table II (recount) | PASS |
| R2 tokens and overlap of Table I (recount, other dishes) | FAIL |
| K1 size of the initial graphs | FAIL (3 or 1 edges of 772 short in cooking; 1 too many in the released cleaning graph) |
| V1 parser, released code | FAIL (0.797; 0.988 with d65fe35) |
| V2 pipeline, released code | FAIL (0.236; 1.000 with d65fe35) |

End of the final run (image as described here, `--version head records fixed`, 46 minutes on a busy host):

```
[demo] V2 head: same verdict (feedback rounds and error flag) for 30 of 127 tasks of LLM_only and LLM_KG = 0.236: FAIL
[demo] V2 records: same verdict (feedback rounds and error flag) for 127 of 127 tasks of LLM_only and LLM_KG = 1.000: PASS
[demo] V2 fixed: same verdict (feedback rounds and error flag) for 85 of 127 tasks of LLM_only and LLM_KG = 0.669: FAIL
[demo] R1: PASS, R2: FAIL, K1: FAIL, V1: FAIL, V1 (records, not in the criterion): PASS, ...
[demo] RESULT: FAIL
```

### Local model as a stand-in for GPT-4o

Only to see whether the scripts run with live answers; it says nothing about the paper. Qwen2.5-Coder-7B-Instruct (Q4_K_M) behind llama.cpp b13636
on the GPU, "fixed" version, at most one feedback round, three cleaning tasks planned. The run was **stopped by us after about 3 minutes**, because another job
had started on the same GPU. By then one task was complete: "wash the dishes" went through all three frameworks (100 % overlap;
LLM + KG and LLM + KG + human without errors or feedback, LLM only still with an error after one round). "Play the music" was finished in two
frameworks (0 % overlap), the third task was not reached. It was not repeated. The human was not asked. The server is not in the image. The demo in this folder has the part `live` instead (see README.md).

## Findings in the code

Seen in the released code, for whoever wants to use it:

- The last feedback round of LLM + KG writes its errors to `LLM_KG/output_with_error.txt`, but `count_errors()` looks in `LLM_KG/outputs/` (`stitching_everything_exp.py`,
  line 124). So a task that still fails is stored with 0 errors. In `d65fe35` both use the same place.
- LLM + KG + human looks for errors of the first run in `LLM_KG_Human/output_with_error.txt`, but the run writes them to `outputs/`. The error is missed
  ("feedback not needed!"). Line 94 writes to `outputs.output_{i+2}.txt` (a dot instead of `/`).
- `feedback/` is not emptied between tasks, so `#feedback_used` also counts files of earlier tasks (3 for tasks solved at once). The tables do not use it;
  we counted the real rounds, which agree with the tokens in all 192 recordings.
- LLM only does not remove Markdown back-quotes. The program is then a `SyntaxError`, and the feedback says only "invalid syntax" (12 of the 102 recorded GPT-4o answers,
  3 of 32 tasks). LLM + KG removes most of them, a small advantage that has nothing to do with the graph.

## Tests for the pull request (2026-12-25)

After the replication we tested the suggested changes one by one (`suggested_fixes.sh`), again on the recorded answers and without a language model.

| Code | Same verdict, of 127 tasks |
|---|---|
| released code, with the link `functions -> utils` | 30 |
| the same, with `gen_final()` repaired (`fixed`) | 85 |
| all changes (`patched`) | 116 |
| all changes, and the pan of the recorded kitchen instead of the pot (`patched-pan`) | 127 |

- **Kitchen.** The released kitchen has a `pot` where the recordings have a `pan`. The entry also has two new properties, and `toggleable false` is gone.
  With the pot, 11 cooking tasks do not agree (3 of LLM only, 8 of LLM + KG), because recorded answers with a pan are rejected. With the recorded entry they agree. So this difference is a change of the kitchen, not a fault.
  In our first test only the name was changed; then 126 of 127 agreed. The last one (hot chocolate, GPT-3.5, LLM only) switches the pan on, which is an error only with `toggleable false`.
- **Error file, one task** ("clean the bedroom_floor", GPT-3.5, LLM + KG; the recording has 3 rounds and 1 error). With `gen_final()` repaired the released code stores 0 errors.
  With line 124 also changed it stores 1. With line 124 changed, but `gen_final()` not repaired, the run stops with the `ValueError`. So the two changes belong together.
- **Error text, GPT-4o.** In the GPT-4o folders `back_to_LLM()` reads the error from the old place (`misc_funcs.py`, line 1043 in LLM + KG, 1084 in LLM + KG + human).
  In five tasks of LLM + KG (cleaning) the model therefore gets only the word `error_occured` instead of the error. The GPT-3.5 copies read the right file. With the change no such message is left.
- **First run with the human, line 50.** With GPT-3.5, in "dust the TV" and "wash the dishes" the first run ends with an error, but the script prints "feedback not needed!" and asks for nothing
  (recording: 3 rounds). With the change the feedback starts.
- **Dot instead of slash, line 94.** In three cleaning tasks with GPT-4o ("wash the clothes", "take out trash", "charge the phone") the successful output is lost, and the ingredient overlap is 0 %
  instead of the recorded 67, 50 and 50 %. With the slash the recorded values come back.
- **Old outputs.** `outputs/` is emptied only when the script starts, so `final_output.txt` also holds lines of earlier tasks. We ran all tasks with and without the step `empty` (kitchen with the pot): the 116 verdicts
  are the same, but the overlap of 20 of the 191 comparable tasks is higher without it (carrot pudding, GPT-4o, LLM + KG: 75 % without, 50 % with it and in the recording). In `d65fe35` there was only one output file, so the recordings do not have this effect.
- The recorded number of errors of LLM only also counts the files in `feedback/`, which is never emptied. The tables do not use this number, so we left it.
- In cooking with GPT-3.5 the first question to the model has other words than at the time of the recordings, so the released code counts 7 tokens fewer per task.
- The part `live` of the demo (the real pipeline, with a key) was tested only with a small local server and a dummy key, for GPT-4o also with three feedback rounds and one question to the human.

## How to reproduce

```bash
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/sssshivvvv__adaptbot.git
cd sssshivvvv__adaptbot
docker build -t adaptbot .
docker run --rm --network none adaptbot                                                      # all parts, about 30 minutes with 2 CPUs
docker run --rm --network none adaptbot python docker/adaptbot_demo.py --part recount graph  # 1 minute
docker run --rm --network none adaptbot python docker/adaptbot_demo.py --part replay --version records
```

`-v "$PWD/out:/out" -e DEMO_OUT=/out` keeps the logs. This version of the demo ends with `RESULT: FAIL` and exit code 1, as explained above.
The demo in this folder is newer: it is shorter by default and its exit code covers only the parts that work (see README.md).
The build needs the network and the public history of the authors' repository (commit `d65fe35`).

## Limitations / notes

- No paid model was used. Nothing here measures GPT-4o or GPT-3.5 anew, and the success rates, the main result of the paper, are unchecked.
- The agreement of the replay shows that code and recordings of `d65fe35` belong together. It does not confirm Table I.
- In LLM + KG + human the graph grows from task to task and the human answers count. With "no" to every question, 53 of the 64 tasks have the recorded rounds and error flag in the code of d65fe35.
- Tokens are those of the requests only, not of the answers, counted with the tokenizer of GPT-4 also for GPT-4o.
- The correction picks at random in some cases (tool, place). Two complete replays gave the same number of verdicts for the released code (30) and for d65fe35 (127); in the parser check only the split between equal and random changed (333 + 0 and 331 + 2).

## Reviewer note (2026-12-25)

- Token and overlap means counted again from the 192 recorded `results.json` with a separate script: all 24 values as in the tables above. The six token means of Table II agree with the paper to less than 1 token.
- Verdicts summed again from the log of the final run: 30, 127 and 85 of 127 (released code, code of `d65fe35`, released code with `gen_final()` repaired).
- Confirmed in the source: `functions/actions.py` is opened although the folder is now `utils/`; `gen_final()` converts the name part of `output_with_error.txt` to a number.
- That the code of `d65fe35` gives 127 of 127 shows that recordings and code belong together; it says nothing about new answers of a language model.
- `partial`: no language model of the paper was called, and the success rates are human scores that are not published.
