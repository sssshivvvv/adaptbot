"""Read the recorded experiments of AdaptBot (folders experiment_results/results_<n>)."""
import json
import re
from pathlib import Path

MODELS = ("GPT4", "GPT3.5")
DOMAINS = ("cooking_domain", "cleaning_domain")
FRAMEWORKS = ("LLM_only", "LLM_KG", "LLM_KG_Human")


def read(path):
    return path.read_text() if path.exists() else ""


def read_result(path):
    # One recorded file (GPT3.5, cooking, LLM_KG_Human, samosa) has lost a quotation mark: "salt
    return json.loads(re.sub(r'"salt\n', '"salt"\n', path.read_text()))


def load_records(folder):
    """{framework: {task: record}} in the order in which the tasks were run.

    The scripts of the authors never empty the folder feedback/ between two tasks. A recorded feedback answer that is
    equal to the one of the task before is therefore a left-over, and "rounds" counts only the new ones.
    """
    records = {}
    for framework in FRAMEWORKS:
        runs = Path(folder, framework, "experiment_results").glob("results_*")
        before = {}
        records[framework] = {}
        for run in sorted(runs, key=lambda p: int(p.name.split("_")[1])):
            result = read_result(run / "results.json")
            answers = [read(p) for p in run.glob("LLM_outputs_*/LLM_orig_output.txt")]
            clean = [read(p) for p in run.glob("LLM_outputs_*/LLM_output.txt")]
            rounds = 0
            for i in (1, 2, 3):
                for path in run.glob(f"LLM_outputs_*/LLM_updated_orig_output_{i}.txt"):
                    answers.append(read(path))
                    clean.append(read(path.with_name(f"LLM_updated_output_{i}.txt")))
                    if answers[i] != before.get(i):
                        rounds = i
                    before[i] = answers[i]
            executed = [read(p) for name in ("final_output.txt", "output.txt")
                        for p in run.glob(f"Execution_outputs_*/{name}")]
            records[framework][result["dish_name"]] = {
                "folder": str(run), "result": result, "answers": answers, "clean": clean, "rounds": rounds,
                "executed": executed[0] if executed else ""}
    return records
