# AdaptBot in Docker

The demo runs without a key, a GPU or a network. It uses the experiments that the authors recorded in October 2024 (raw answers of
GPT-4o and GPT-3.5 and `results.json`). They are not in this branch: the build downloads them from commit `d65fe35` of the public history.

```bash
docker build -t adaptbot .
docker run --rm --network none adaptbot                 # short demo, a few minutes
docker run --rm --network none adaptbot python docker/adaptbot_demo.py --full      # all recorded tasks, about 45 minutes with 2 CPUs
```

Add `-v "$PWD/out:/out" -e DEMO_OUT=/out` to keep the results (the folder must be writable for the user of the container).

## Parts (`--part`)

| Part | What it does |
|---|---|
| `recount` | Averages the recorded `results.json` and compares them with Tables I and II. This is a recount, not a new experiment. |
| `graph` | Counts nodes and edges of the knowledge graphs. |
| `parser` | Corrects the recorded raw answers again and compares the action sequences. |
| `replay` | Runs the whole pipeline again. A small class returns the recorded answers instead of the paid service. Questions to the human get the answer "no". |
| `live` | The real pipeline, with your key (see below). |

## Versions of the code (`--version`)

| Version | Code |
|---|---|
| `head` | The released code, with a link `functions -> utils`, because it does not start without it. |
| `records` | The code of the recordings (commit `d65fe35`). |
| `patched` | A copy of the released code after `docker/suggested_fixes.sh`. |
| `patched-pan` | The same, with the pan of the recordings in the kitchen instead of the new pot. |
| `fixed` | Only the step `gen_final` of `suggested_fixes.sh`. |

The short demo uses `head`, `records` and `patched`, and the first six cleaning tasks of both models. `--models`, `--domains`, `--tasks` and `--jobs` change this.

## Exit code

The demo prints each of our five criteria, with the limits that we set before the first run. With all tasks, the
released code meets one of them. The exit code only covers the parts that work: the tokens of Table II, the code of the recordings, `patched-pan`, and
`patched` in cleaning.
`-e STRICT=1` asks for all five criteria.

## Real pipeline with GPT-4o and your own key

This calls a paid service. Each task needs up to ten requests with a long prompt; the paper counts about 2000 to 8000 tokens per task and framework.

```bash
export OPENAI_API_KEY=...            # in your shell; the key is passed when the container starts and is not stored in the image
docker run --rm -it -e OPENAI_API_KEY adaptbot python docker/adaptbot_demo.py --part live --domains cleaning_domain --tasks 1
```

- `--tasks 0` runs all tasks of `new_domain.json` or `kitchen.json`; `--domains cooking_domain` runs the recipes.
- The third framework asks you questions in the terminal. `-e HUMAN=no` answers "no" to all of them.
- `-e FEEDBACK=1` changes the number of feedback rounds (3 by default).
- The code is the version `patched`; `--version head` runs the released code.
- `--models GPT3.5` uses Azure OpenAI, as the released code does: pass `AZURE_OPENAI_API_KEY` and `AZURE_OPENAI_ENDPOINT`. The deployment must be called `first`.
- `-e OPENAI_BASE_URL=http://...` uses another server with the same interface.

We have no key. We tested this part only with a small local server and a dummy key.
