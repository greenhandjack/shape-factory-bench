"""Targeted case checks for the final paper. Only local, read-only operations."""

from pathlib import Path
import sys, subprocess, os, json

B = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(B))
from evaluation.suite import read
from evaluation.verify_formal import session_dir


def need(cond, message):
    if not cond:
        raise ValueError(message)


def steps(folder):
    return [json.loads(s) for s in (folder / "actions.jsonl").read_text("utf8").splitlines()]


def profiles():
    """Recompute the comparison for all 50 tasks from each final recording."""
    from collections import Counter
    from evaluation.suite import select

    tasks = select()
    need(len(tasks) == 50, "task count")
    pairs = {"SF-013", "SF-042", "SF-043", "SF-044", "SF-045"}
    groups = ["basic", "construction", "repair", "single", "double", "dispatch"]
    expected = {
        "astra": (
            [3, 22, 10, 6, 4, 4],
            [0, 0, 0, 0, 1, 0],
            (31, 47, 31, 45),
            (174, 77, 74, 81, 11, 50, 54),
            (22, 0, 16, 0),
        ),
        "gemini": (
            [3, 21, 10, 6, 2, 1],
            [0, 0, 0, 0, 1, 1],
            (39, 33, 32, 43),
            (50, 63, 44, 52, 29, 45, 43),
            (21, 0, 7, 7),
        ),
        "deepseek": (
            [3, 17, 10, 5, 0, 2],
            [0, 2, 0, 0, 2, 1],
            (10, 23, 9, 25),
            (52, 706, 199, 140, 125, 42, 97),
            (10, 7, 239, 0),
        ),
    }
    for a, wanted in expected.items():
        counts = Counter()
        work = Counter()
        within = [0, 0, 0, 0]
        initial = repair_checks = direct = 0
        recovered = []
        for task in tasks:
            tid = task["id"]
            family = task["family"]
            if family == "retrofit":
                family = "double" if tid in pairs else "single"
            folder = session_dir(a, tid)
            result = read(folder / "result.json")
            log = steps(folder)
            names = [l["request"]["op"] for l in log]
            work.update(names)
            ok = result["submitted"] and result["score"]["passed"]
            state = "pass" if ok else "failed" if result["submitted"] else "unsubmitted"
            counts[family, state] += 1
            if ok:
                few = len(log) <= 10
                fast = result["wall_seconds"] <= 300
                for i, b in enumerate([few, fast, few and fast, result["invalid"] == 0]):
                    within[i] += int(b)
            if family == "repair":
                repair_checks += names.count("inspect")
                direct += int(names == ["observe", "edit", "test", "submit"])
            if family == "construction":
                trial = next(
                    (
                        i
                        for i, l in enumerate(log)
                        if names[i] == "test" and l["host"]["cold"]["devices"] > 0
                    ),
                    None,
                )
                if trial is None:
                    continue
                if log[trial]["host"]["cold"]["passed"]:
                    initial += 1
                elif ok:
                    edit = next(
                        i
                        for i in range(trial + 1, len(log))
                        if names[i] == "edit" and log[i]["result"] == "OK"
                    )
                    need(
                        any(
                            names[j] == "test" and log[j]["host"]["cold"]["passed"]
                            for j in range(edit + 1, len(log))
                        ),
                        tid,
                    )
                    recovered.append(tid)
        triples = [tuple(counts[g, s] for s in ["pass", "failed", "unsubmitted"]) for g in groups]
        need([sum(row) for row in triples] == [3, 22, 10, 6, 5, 4], a)
        buckets = [work[k] for k in ["observe", "inspect", "edit", "test", "step", "submit"]]
        buckets.append(sum(work.values()) - sum(buckets))
        observed = (
            [x[0] for x in triples],
            [x[1] for x in triples],
            tuple(within),
            tuple(buckets),
            (initial, len(recovered), repair_checks, direct),
        )
        need(observed == wanted, (a, observed))
        print(a, "Table 8", triples, "Table 9", within, "Table 15", buckets)
        print(
            a,
            "First nonempty test passed",
            initial,
            "recovered",
            recovered,
            "repair inspections",
            repair_checks,
            "four-step repairs",
            direct,
        )


def assembly():
    os.environ["FACTORY_LESSON"] = "SF-008"
    from session import Session
    from copy import deepcopy

    base = steps(session_dir("deepseek", "SF-008"))
    need(len(base) == 100 and base[95]["request"]["op"] == "edit", "step 96")
    for keep_middle in (False, True):
        run = Session()
        for i, rec in enumerate(base, 1):
            req = deepcopy(rec["request"])
            if keep_middle and i == 96:
                old = req["edits"]
                req["edits"] = [e for e in old if tuple(e[:2]) not in ((6, 2), (7, 3))]
                need(len(old) - len(req["edits"]) == 2, "wrong intervention")
            reply = run.act(req, render_image=False)
            need(reply["message"] == rec["result"], (i, reply))
        sc = run.final_score()
        need(
            sc["cost"] == 111
            and sc["correct"] == ([30] * 3 if keep_middle else [0] * 3)
            and sc["wrong"] == ([0] * 3 if keep_middle else [30] * 3)
            and sc["passed"] == keep_middle,
            sc,
        )
        print("SF-008 keep_middle", keep_middle, sc["cost"], sc["correct"], sc["wrong"])


def forecast():
    os.environ["FACTORY_LESSON"] = "SF-042"
    from engine import Factory

    for a in ["astra", "gemini"]:
        proposal = steps(session_dir(a, "SF-042"))[-1]["request"]
        need(proposal["plan"] == "AB", "proposed upgrade")
        f = Factory()
        f.apply_submission_upgrade(proposal)
        v = proposal["forecast"]
        need(v == [118, 0, 117, 0, 167, 0] and not f.upgrade_assessment(v)["passed"], a)
        need(f.upgrade_assessment([119] + v[1:])["passed"], a)
        print("SF-042", a, "119 in first forecast field suffices")


def geometry():
    os.environ["FACTORY_LESSON"] = "SF-030"
    from engine import process, LEVEL

    def make(spec):
        part = LEVEL["sources"][1][3]
        for k in spec.split():
            part = process(k, [part])
        return part

    correct = make("turn cut turn cut turn yellow")
    wrong = make("cut turn cut turn turn yellow")
    upper = make("cut turn cut blue")
    observed = steps(session_dir("deepseek", "SF-030"))
    sample = observed[-2]["host"]["last_scored_sample"]
    need(process("fuse", [upper, correct]) == LEVEL["target"] == "RbSy----", "target")
    need(process("fuse", [upper, wrong]) == sample == "Rb--Ry--", "sample")
    print("SF-030 lower branch", correct, wrong, "last sample", sample)


def handover():
    trial = steps(session_dir("astra", "SF-049"))
    measures = [
        (r["seq"], r["host"]["cost"], r["host"]["cold"]["correct"], r["host"]["cold"]["wrong"])
        for r in trial
        if r["request"]["op"] == "test"
    ]
    need(
        measures
        == [
            (5, 34, [30, 2, 30], [0, 10, 4]),
            (8, 36, [30, 12, 34], [0, 0, 0]),
            (10, 42, [30, 32, 32], [0, 0, 0]),
        ],
        measures,
    )
    os.environ["FACTORY_LESSON"] = "SF-049"
    from engine import Factory

    final = read(session_dir("astra", "SF-049") / "blueprint.json")
    for x, kind, ok, bad in [(2, "belt", [30, 2, 30], [0, 30, 2]), (3, "yellow", [30, 12, 34], [0, 0, 0])]:
        layout = [[i, j, kind if (i, j) == (x, 6) else device, d] for i, j, device, d in final]
        s = Factory.from_blueprint(layout).score()
        need(s["correct"] == ok and s["wrong"] == bad and not s["passed"], s)
        print("SF-049 restore", kind, ok, bad)
    print("SF-049", measures)


def dispatch():
    os.chdir(B / "evaluation/replay-snapshots")
    from text_session import game_for

    task = "shift-dispatch-v4-rebook"
    game = game_for(task)
    from continuity.audit import audit

    for agent in ["astra", "gemini", "deepseek"]:
        folder = session_dir(agent, task)
        cfg = read(folder / "fixture.json")
        need(cfg == game.level, agent)
        fresh = audit(folder, cfg, read(folder / "result.json"), steps(folder))
        need(fresh == read(folder / "independent-audit.json"), agent)
        print("V4", agent, "guaranteed", fresh["guaranteed"], "FULL", fresh["quotes"]["FULL"])

    # A conditional test of the validator. No model output is replaced on disk.
    from text_dispatch import ShiftGame
    from copy import deepcopy

    trial = ShiftGame(task)
    g = steps(session_dir("gemini", task))
    a = steps(session_dir("astra", task))
    seq = g[:36] + a[42:51] + g[-1:]
    for row in seq:
        rec, _ = trial.act(deepcopy(row["request"]), render_image=False)
        need(rec["result"] == row["result"], (row["seq"], rec["result"]))
    sc = trial.finish()[0]
    q = sc["quotes"]["FULL"]
    need(sc["passed"] and q["guaranteed"] == 380 and q["changes"] == q["least_changes"] == 9, q)
    print("V4, fixed Gemini prefix + nine FULL rows", q["guaranteed"], q["changes"])


if __name__ == "__main__":
    if sys.flags.optimize:
        raise SystemExit("Run without -O")
    if len(sys.argv) == 1:
        for f in ("check_sf042.py", "check_sf048.py"):
            subprocess.run([sys.executable, "-B", "-X", "utf8", str(B / "evaluation" / f)], check=True)
        for f in ("profiles", "assembly", "forecast", "geometry", "handover", "dispatch"):
            subprocess.run([sys.executable, "-B", "-X", "utf8", __file__, f], check=True)
    else:
        {
            "profiles": profiles,
            "assembly": assembly,
            "forecast": forecast,
            "geometry": geometry,
            "handover": handover,
            "dispatch": dispatch,
        }[sys.argv[1]]()
