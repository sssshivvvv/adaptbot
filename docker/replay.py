"""Run the AdaptBot scripts of one model and domain with recorded answers instead of a paid language model.

Called by adaptbot_demo.py, in a separate process, because the scripts work with paths relative to the current folder:

    replay.py pipeline <work folder> <records folder>
    replay.py parser   <work folder> <records folder>
    replay.py live     <work folder> <records folder>     (real requests with your key, no recordings)

<work folder> is a copy of code/<model>/<domain>, <records folder> the same folder with experiment_results/.
"""
import builtins
import importlib
import inspect
import json
import os
import runpy
import shutil
import sys
from types import SimpleNamespace

import openai

from records import FRAMEWORKS, load_records


class Recorded:
    """Takes the place of openai.OpenAI and openai.AzureOpenAI. Returns the recorded answer of the task."""

    records = {}
    log = []

    def __init__(self, *_args, **_kwargs):
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    @classmethod
    def create(cls, messages, **_kwargs):
        caller = inspect.currentframe().f_back
        question = messages[1]["content"]
        framework, number = "LLM_only", 0
        if len(messages) > 2:
            framework = caller.f_globals["__name__"].split(".")[0]
            number = caller.f_locals["i"] + 1
        task = next(t for t in cls.records["LLM_only"] if f" {t}. The minimum" in question)
        # One recording (GPT3.5, cooking, LLM_KG, number 3) belongs to another task, so french_toast is missing there
        record = cls.records[framework].get(task, {"answers": [], "rounds": 0})
        answers = record["answers"]
        text = answers[number] if number < len(answers) else ""
        cls.log.append({"framework": framework, "task": task, "round": number, "recorded_rounds": record["rounds"],
                        "beyond_recording": number > record["rounds"]})
        return Reply(text)


class Reply:
    """An answer that can be read as a stream or as a whole."""

    def __init__(self, text):
        self.text = text
        self.choices = [SimpleNamespace(message=SimpleNamespace(content=text))]

    def __iter__(self):
        yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=self.text))])


def say_no(question=""):
    """Stand-in for the human: the item or action is not present. The real answers were not recorded."""
    Recorded.log.append({"framework": "LLM_KG_Human", "question": question.strip()})
    return "no"


def first_tasks(tasks):
    """The first $DEMO_TASKS tasks, or all of them."""
    number = int(os.environ.get("DEMO_TASKS") or 0)
    return dict(list(tasks.items())[:number or None])


def start(feedback="3"):
    sys.argv = ["stitching_everything.py", feedback, "initial_onto.ttl"]
    runpy.run_path("stitching_everything.py", run_name="__main__")


def pipeline(records):
    tasks = first_tasks({name: record["result"]["dish_ingd"] for name, record in records["LLM_only"].items()})
    for name in ("kitchen.json", "new_domain.json"):
        with open(name, "w") as file:
            json.dump(tasks, file, indent=4)
    Recorded.records = records
    openai.OpenAI = openai.AzureOpenAI = Recorded
    builtins.input = say_no
    try:
        start()
    finally:
        with open("requests.json", "w") as file:
            json.dump(Recorded.log, file, indent=1)


def live():
    """The scripts set the key to "ENTER-KEY". Give yours to the client instead, so that it is not written to any file."""
    for name in ("kitchen.json", "new_domain.json"):
        if os.path.exists(name):
            with open(name) as file:
                tasks = first_tasks(json.load(file))
            with open(name, "w") as file:
                json.dump(tasks, file, indent=4)
    service, azure = openai.OpenAI, openai.AzureOpenAI
    key, azure_key = os.environ.pop("OPENAI_API_KEY", ""), os.environ.pop("AZURE_OPENAI_API_KEY", "")
    endpoint = os.environ.pop("AZURE_OPENAI_ENDPOINT", "")
    openai.OpenAI = lambda **options: service(**{**options, "api_key": key})
    openai.AzureOpenAI = lambda **options: azure(**{**options, "api_key": azure_key, "azure_endpoint": endpoint})
    if os.environ.get("HUMAN") == "no":
        builtins.input = say_no
    start(os.environ.get("FEEDBACK", "3"))


def parser(records):
    """Correct every recorded raw answer again, with the initial knowledge graph."""
    result = []
    package = "utils" if os.path.isdir("LLM_KG/utils") else "functions"
    for framework in FRAMEWORKS[:2]:
        misc = importlib.import_module(f"{framework}.{package}.misc_funcs")
        for task, record in first_tasks(records[framework]).items():
            for number in range(record["rounds"] + 1):
                shutil.copy(f"{framework}/initial_onto.ttl", f"{framework}/updated_onto.ttl")
                with open("raw.txt", "w") as file:
                    file.write(record["answers"][number])
                if framework == "LLM_only":
                    misc.correct_LLM_output("raw.txt", "clean.txt", int(number > 0), number)
                else:
                    misc.correct_LLM_output("raw.txt", "clean.txt", int(number > 0))
                    misc.refine_block_op("clean.txt", int(number > 0))
                with open("clean.txt") as file:
                    result.append({"framework": framework, "task": task, "round": number, "clean": file.read()})
    with open("parser.json", "w") as file:
        json.dump(result, file, indent=1)


if __name__ == "__main__":
    part, work, source = sys.argv[1:4]
    os.chdir(work)
    sys.path.insert(0, work)
    if part == "live":
        live()
    elif part == "pipeline":
        pipeline(load_records(source))
    else:
        parser(load_records(source))
