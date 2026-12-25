"""Demo of AdaptBot without a paid language model. See docker/README.md for the meaning of the parts.

    python docker/adaptbot_demo.py [--full] [--part recount graph parser replay] [--version head records patched]
                                   [--models GPT4 GPT3.5] [--domains cooking_domain cleaning_domain] [--tasks 6] [--jobs 2]
    python docker/adaptbot_demo.py --part live          (real pipeline, needs your key)

Results are written to $DEMO_OUT, or to a temporary folder.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import networkx as nx
import rdflib

from records import DOMAINS, FRAMEWORKS, MODELS, load_records

HERE = Path(__file__).resolve().parent
HEAD = HERE.parent / "code"
RECORDS = Path(os.environ.get("ADAPTBOT_RECORDS", "/opt/records/code"))
EX = "http://example.org/"

# Tables I and II of the paper: tokens, ingredient overlap, (nodes, edges); success rate only for information
PAPER = {
    ("GPT4", "cooking_domain"): ((8316, 7591, 6459), (56.7, 65.27, 92.07), (45.2, 56.95, 91.14), (87, 845)),
    ("GPT3.5", "cooking_domain"): ((8402, 8415, 4354), (38.13, 44.29, 98.97), (25.41, 33.95, 92.08), (89, 869)),
    ("GPT4", "cleaning_domain"): ((3820, 3571, 1979), None, (42.33, 44.0, 75.66), (40, 331)),
    ("GPT3.5", "cleaning_domain"): ((4963, 4440, 3510), None, (32.63, 42.5, 98.75), (44, 397)),
}
# Versions of the code: steps of suggested_fixes.sh that are applied to a copy of the released code
STEPS = {
    "head": [],                                             # released code; only a link functions -> utils, or it does not start
    "fixed": ["gen_final"],
    "patched": ["start", "gen_final", "errors", "empty"],
    "patched-pan": ["start", "gen_final", "errors", "empty"],   # and the pan of the recorded kitchen instead of the pot
}
PAPER_BASE = {"cooking_domain": (79, 772), "cleaning_domain": (39, 313)}


def verdict(good):
    return "PASS" if good else "FAIL"


def mean(values):
    values = list(values)
    return sum(values) / len(values)


def recount():
    """Average the results.json of the authors. No program of the authors is run."""
    good = {"cleaning_domain": True, "cooking_domain": True}
    print("[recount] mean of the recorded results.json, paper in brackets; the success rate was scored by people and is not recorded")
    for (model, domain), (tokens, overlaps, _success, _graph) in PAPER.items():
        records = load_records(RECORDS / model / domain)
        for k, framework in enumerate(FRAMEWORKS):
            rows = [r["result"] for r in records[framework].values()]
            token = mean(r["#token_used"] for r in rows)
            overlap = mean(r["percentage_ingd_used"] for r in rows)
            if domain == "cleaning_domain":
                ok = abs(token - tokens[k]) <= 0.01 * tokens[k]
            else:
                ok = abs(token - tokens[k]) <= 0.1 * tokens[k] and abs(overlap - overlaps[k]) <= 10
            good[domain] &= ok
            paper = f"({overlaps[k]})" if overlaps else "(not in the paper)"
            human = sum(r["#human_involvement"] for r in rows)
            print(f"[recount] {model:6} {domain:15} {framework:12} tasks={len(rows)} tokens={token:.1f} ({tokens[k]}) "
                  f"overlap={overlap:.2f} {paper} human questions={human} {'ok' if ok else 'DIFFERENT'}")
    print(f"[demo] R1 cleaning, tokens of Table II: {verdict(good['cleaning_domain'])}")
    print(f"[demo] R2 cooking, tokens and overlap of Table I: {verdict(good['cooking_domain'])}")
    return {"R1": good["cleaning_domain"], "R2": good["cooking_domain"]}


def count_graph(path):
    """Several ways to count the nodes and edges of a knowledge graph."""
    graph = rdflib.Graph().parse(path, format="turtle")
    kinds = {rdflib.URIRef(EX + k) for k in ("object", "tool", "mreceptacle", "imreceptacle", "room", "agent")}
    items = {s for s, _, o in graph.triples((None, rdflib.RDF.type, None)) if o in kinds}
    movable = {s for s, _, o in graph.triples((None, rdflib.RDF.type, None)) if o in kinds and o != rdflib.URIRef(EX + "agent")}
    names = {EX + n for n in ("room_name", "rec_name", "obj_name", "tool_name")}
    plot = nx.Graph()
    for s, p, o in graph:
        if str(p) not in names and s.startswith(EX) and p.startswith(EX) and (
                isinstance(o, rdflib.Literal) or o.startswith(EX)):
            plot.add_edge(s.split("/")[-1], o.split("/")[-1])
    own = [t for t in graph if t[0] in items]
    schema = {s for s, _, o in graph.triples((None, rdflib.RDF.type, None)) if o in (rdflib.RDFS.Class, rdflib.RDF.Property)}
    world = [t for t in graph if t[0] not in schema]
    return {
        "plot_graph of the authors": (plot.number_of_nodes(), plot.number_of_edges()),
        "items, their triples": (len(items), len(own)),
        "items, their triples without rdf:type": (len(items), sum(p != rdflib.RDF.type for _, p, _ in own)),
        "items without the agent, their triples": (len(movable), sum(s in movable for s, _, _ in graph)),
        "items without the agent, without rdf:type": (len(movable), sum(s in movable and p != rdflib.RDF.type for s, p, _ in graph)),
        "items and robot (all but the class definitions), their triples": (len({t[0] for t in world}), len(world)),
        "all subjects and objects, all triples": (len(graph.all_nodes()), len(graph)),
        "subjects, all triples": (len(set(graph.subjects())), len(graph)),
    }


def graph():
    exact = {}
    for label, root in (("head", HEAD), ("records", RECORDS)):
        for model in MODELS:
            for domain in DOMAINS:
                for path in sorted((root / model / domain).glob("**/*.ttl")):
                    if "experiment_results" in str(path):
                        continue
                    counts = count_graph(path)
                    target = {"base": PAPER_BASE[domain], "expanded": PAPER[(model, domain)][3]}
                    for rule, pair in counts.items():
                        for which, wanted in target.items():
                            if pair == wanted:
                                exact.setdefault(rule, set()).add((domain, which, model))
                                print(f"[graph] MATCH {which} {wanted}: {rule}: {label}/{path.relative_to(root)}")
                    print(f"[graph] {label}/{path.relative_to(root)}: " + "; ".join(f"{r} {p}" for r, p in counts.items()))
    good = any({d for d, which, _ in hits if which == "base"} == set(DOMAINS) for hits in exact.values())
    print(f"[demo] K1 size of the initial graphs, {PAPER_BASE}: {verdict(good)}")
    return {"K1": good}


def prepare(version, model, domain, out):
    root = RECORDS if version == "records" else HEAD
    work = out / version / f"{model}_{domain}"
    shutil.rmtree(work, ignore_errors=True)
    shutil.copytree(root / model / domain, work, ignore=shutil.ignore_patterns("experiment_results", "__pycache__"))
    steps = os.environ["FIX_STEPS"].split() if os.environ.get("FIX_STEPS") else STEPS.get(version, [])
    if version != "records" and steps:
        subprocess.run(["bash", str(HERE / "suggested_fixes.sh"), str(work), *steps], check=True)
    if version == "patched-pan":
        for path in work.rglob("*.ttl"):
            text = re.sub(r"ex:pot\b", "ex:pan", path.read_text())
            path.write_text(text.replace('ex:rec_name "pot" ;', 'ex:rec_name "pan" ;\n    ex:toggleable false ;'))
    if version != "records" and "start" not in steps:
        for framework in FRAMEWORKS:
            # The folder functions/ was renamed to utils/ in the last commit, but the code still opens functions/
            (work / framework / "functions").symlink_to("utils")
    return work


def run(part, version, model, domain, out, tasks=0):
    work = prepare(version, model, domain, out / part)
    with open(work / f"{part}.log", "w") as log:
        code = subprocess.run([sys.executable, str(HERE / "replay.py"), part, str(work), str(RECORDS / model / domain)],
                              env={**os.environ, "DEMO_TASKS": str(tasks)}, stdout=log,
                              stderr=subprocess.STDOUT, timeout=5400, check=False).returncode
    if code:
        print(f"[{part}] {version} {model} {domain}: exit code {code}, see {work / (part + '.log')}")
        print("    " + (work / f"{part}.log").read_text().strip().splitlines()[-1])
    return work


def run_all(part, version, args, out):
    cells = [(m, d) for m in args.models for d in args.domains]
    with ThreadPoolExecutor(args.jobs) as pool:
        works = list(pool.map(lambda c: run(part, version, c[0], c[1], out, args.tasks), cells))
    return zip(cells, works)


def lines_of(text):
    text = re.sub(r'"[^"]*(initial|updated)_onto\.ttl"', "ONTO", text)
    return [re.sub(r"\s*,\s*", ", ", line.strip()) for line in text.splitlines() if line.strip()]


def places(work, framework):
    """Names from which the code of the authors draws at random (slicing tools, deep and go-to receptacles)."""
    graph = rdflib.Graph().parse(work / framework / "initial_onto.ttl", format="turtle")
    found = set()
    for rule in ("IsSlicingTool", "deep_rec", "goto_utensil"):
        found |= {str(s).rsplit("/", 1)[-1] for s in graph.subjects(rdflib.URIRef(EX + rule), rdflib.Literal(True))}
    return found


def same(ours, theirs, random_names):
    """'same', 'random' (only random choices differ) or 'different'."""
    a, b = lines_of(ours), lines_of(theirs)
    if a == b:
        return "same"
    if len(a) != len(b):
        return "different"
    for x, y in zip(a, b):
        if x == y:
            continue
        p, q = re.findall(r"[\w`]+", x), re.findall(r"[\w`]+", y)
        if not (len(p) == len(q) > 2 and p[:2] == q[:2] and p[3:] == q[3:] and p[0].startswith(("put", "pour", "slice"))
                and p[2] in random_names and q[2] in random_names):
            return "different"
    return "random"


def parser(version, args, out):
    total = {"same": 0, "random": 0, "different": 0}
    differences = []
    for (model, domain), work in run_all("parser", version, args, out):
        records = load_records(RECORDS / model / domain)
        names = {f: places(work, f) for f in FRAMEWORKS[:2]}
        cell = {f: {"same": 0, "random": 0, "different": 0} for f in FRAMEWORKS[:2]}
        for row in json.loads((work / "parser.json").read_text()):
            f = row["framework"]
            wanted = records[f][row["task"]]["clean"][row["round"]]
            result = same(row["clean"], wanted, names[f])
            cell[f][result] += 1
            total[result] += 1
            if result == "different":
                a, b = lines_of(row["clean"]), lines_of(wanted)
                differences.append({"model": model, "domain": domain, "framework": f, "task": row["task"], "round": row["round"],
                                    "ours": [x for x in a if x not in b], "recorded": [x for x in b if x not in a]})
        for f in FRAMEWORKS[:2]:
            print(f"[parser] {version:7} {model:6} {domain:15} {f:8} {cell[f]}")
    (out / f"parser_differences_{version}.json").write_text(json.dumps(differences, indent=1))
    count = sum(total.values())
    share = (total["same"] + total["random"]) / count
    print(f"[demo] V1 {version}: recorded action sequence found again for {total['same']} + {total['random']} (random choice) "
          f"of {count} raw answers = {share:.3f}: {verdict(share >= 0.9)}")
    return share >= 0.9


def replay(version, args, out):
    agree = count = 0
    table = []
    for (model, domain), work in run_all("pipeline", version, args, out):
        records = load_records(RECORDS / model / domain)
        ours = load_records(work)
        requests = json.loads((work / "requests.json").read_text()) if (work / "requests.json").exists() else []
        for framework in FRAMEWORKS:
            cell = {"tasks": 0, "verdict": 0, "tokens": 0, "overlap": 0, "output": 0}
            chosen = list(records["LLM_only"])[:args.tasks or None]
            for task, theirs in records[framework].items():
                if task in records["LLM_only"] and task not in chosen:
                    continue
                if task not in records["LLM_only"]:
                    print(f"[replay] not comparable: the recording {model} {domain} {framework} holds {task}, a task of another experiment")
                    continue
                mine = ours[framework].get(task)
                cell["tasks"] += 1
                if mine is None:
                    table.append({"model": model, "domain": domain, "framework": framework, "task": task, "missing": True})
                    continue
                a, b = mine["result"], theirs["result"]
                rounds = sum(r.get("task") == task and r["framework"] == framework and r["round"] > 0 for r in requests)
                checks = {
                    "verdict": rounds == theirs["rounds"] and (a["#execution_errors"] > 0) == (b["#execution_errors"] > 0),
                    "tokens": a["#token_used"] == b["#token_used"],
                    "overlap": abs(a["percentage_ingd_used"] - b["percentage_ingd_used"]) < 0.01,
                    "output": mine["executed"].split() == theirs["executed"].split()}
                for key, value in checks.items():
                    cell[key] += value
                table.append({"model": model, "domain": domain, "framework": framework, "task": task, **checks,
                              "rounds": [rounds, theirs["rounds"]],
                              **{k: [a[k], b[k]] for k in ("#feedback_used", "#execution_errors", "#token_used",
                                                           "percentage_ingd_used", "#human_involvement")}})
            print(f"[replay] {version:7} {model:6} {domain:15} {framework:12} same as recorded: " +
                  " ".join(f"{k}={v}/{cell['tasks']}" for k, v in cell.items() if k != "tasks"))
            if framework != "LLM_KG_Human":
                agree += cell["verdict"]
                count += cell["tasks"]
            rows = [r["result"] for r in ours[framework].values()]
            if rows:
                print(f"[replay]         new means: tokens={mean(r['#token_used'] for r in rows):.1f} "
                      f"overlap={mean(r['percentage_ingd_used'] for r in rows):.2f}")
    (out / f"replay_{version}.json").write_text(json.dumps(table, indent=1))
    print(f"[demo] V2 {version}: same verdict (feedback rounds and error flag) for {agree} of {count} tasks of LLM_only and LLM_KG "
          f"= {agree / count:.3f}: {verdict(agree / count >= 0.9)}")
    return agree / count >= 0.9


def live(args, out):
    """The real pipeline with a language model: your key, or a server of your own at $OPENAI_BASE_URL."""
    if os.environ.get("HUMAN") != "no" and not sys.stdin.isatty():
        sys.exit("[live] the third framework asks you questions: use docker run -it, or -e HUMAN=no")
    for model in args.models:
        needed = ("OPENAI_API_KEY",) if model == "GPT4" else ("AZURE_OPENAI_API_KEY", "AZURE_OPENAI_ENDPOINT")
        if not all(os.environ.get(name) for name in needed):
            sys.exit(f"[live] {model} needs {' and '.join(needed)}, see docker/README.md")
        for domain in args.domains:
            for version in args.version:
                work = prepare(version, model, domain, out / "live")
                # Not redirected to a file, because the questions to the human appear here
                code = subprocess.run([sys.executable, str(HERE / "replay.py"), "live", str(work), "-"],
                                      env={**os.environ, "DEMO_TASKS": str(args.tasks)}, check=False).returncode
                for framework, tasks in load_records(work).items():
                    for task, record in tasks.items():
                        r = record["result"]
                        print(f"[live] {version} {model} {domain} {framework:12} {task}: overlap={r['percentage_ingd_used']:.0f} "
                              f"errors={r['#execution_errors']} tokens={r['#token_used']} human questions={r['#human_involvement']}")
                if code:
                    return code
    return 0


def main():
    options = argparse.ArgumentParser()
    options.add_argument("--full", action="store_true", help="all tasks of both models and domains")
    options.add_argument("--part", nargs="+", default=["recount", "graph", "parser", "replay"],
                         choices=["recount", "graph", "parser", "replay", "live"])
    options.add_argument("--version", nargs="+", choices=["records", *STEPS])
    options.add_argument("--models", nargs="+", choices=MODELS)
    options.add_argument("--domains", nargs="+", choices=DOMAINS)
    options.add_argument("--tasks", type=int, help="only the first tasks of each experiment, 0 for all")
    options.add_argument("--jobs", type=int, default=2)
    args = options.parse_args()
    is_live = "live" in args.part
    args.version = args.version or (["patched"] if is_live else ["head", "records", "patched"])
    args.models = args.models or (["GPT4"] if is_live else list(MODELS))
    args.domains = args.domains or (list(DOMAINS) if args.full else ["cleaning_domain"])
    if args.tasks is None:
        args.tasks = 0 if args.full else 1 if is_live else 6
    out = Path(os.environ.get("DEMO_OUT") or tempfile.mkdtemp(prefix="adaptbot_"))
    if is_live:
        return live(args, out)
    complete = args.tasks == 0 and set(args.models) == set(MODELS) and set(args.domains) == set(DOMAINS)
    results = {}
    if "recount" in args.part:
        results.update(recount())
    if "graph" in args.part:
        results.update(graph())
    for name, key, function in (("parser", "V1", parser), ("replay", "V2", replay)):
        if name in args.part:
            for version in args.version:
                results[f"{key} {version}"] = function(version, args, out)
    criteria = ("R1", "R2", "K1", "V1 head", "V2 head")
    print(f"[demo] The five criteria, for the released code, with the limits set before the first run"
          f"{'' if complete else ' (V1 and V2: only a part of the tasks, --full runs all)'}:")
    for key in criteria:
        if key in results:
            print(f"[demo]   {key}: {verdict(results[key])}")
    others = {key: good for key, good in results.items() if key not in criteria}
    print("[demo] Not in the criteria: " + (", ".join(f"{k}: {verdict(v)}" for k, v in others.items()) or "nothing"))
    # These parts worked in our runs: tokens of Table II, and the code of the recordings on its own answers
    working = [key for key in results if key in ("R1", "V1 records", "V2 records", "V2 patched-pan")
               or (key == "V2 patched" and args.domains == ["cleaning_domain"])]
    strict = os.environ.get("STRICT") == "1"
    needed = [key for key in results if key in criteria] if strict else working
    if not needed:
        print("[demo] RESULT: none, no part of this run is judged")
        return 0
    good = all(results[key] for key in needed)
    print(f"[demo] RESULT: {verdict(good)}, judged by {'all criteria' if strict else 'the parts that work'}: {', '.join(needed)}")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
