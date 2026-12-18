"""Selected measurements for instrumented play. The ordinary player sees pictures."""
import json
import re
from math import isfinite

from .project import digest, require


FIELDS = "tick hash view subtitle sounds input bodies dialogue selected values level local state event raw contacts outcome".split()


def selection(request):
    require(isinstance(request, str), "Use comma-separated values or body:ID in --watch")
    keys = request.split(",")
    require(1 <= len(keys) <= 24 and len(set(keys)) == len(keys) and
            all(re.fullmatch(r"[a-z_][a-z_0-9]{0,62}|body:(?:0|[1-9][0-9]{0,19})", k) for k in keys),
            "Choose 1–24 distinct values or dynamic bodies, e.g. --watch speed,body:2")
    return keys


def fields(stream):
    return stream.readline().rstrip("\r\n").split("\t")


def start(stream):
    require(fields(stream) == FIELDS, "Unexpected state table")


def decode(row, keys, tick):
    require(len(row) == len(FIELDS) and row[0] == str(tick), "Missing state sample")
    data = dict(zip(FIELDS, row))
    values = dict(pair.split("=", 1) for pair in data["values"].split())
    words = data["bodies"].split()
    require(len(words) % 8 == 0, "Invalid body sample")
    poses = {"body:"+words[i]: words[i+1:i+8] for i in range(0, len(words), 8)}
    selected = {}
    for key in keys:
        if key in poses:
            numbers = list(map(float, poses[key]))
            require(all(map(isfinite, numbers)), "Nonfinite body pose")
            selected[key] = dict(position=numbers[:3], rotation=numbers[3:])
        elif key in values:
            selected[key] = float(values[key])
            require(isfinite(selected[key]), "Nonfinite value")
        else:
            selected[key] = None
    return dict(picture=tick, hash=data["hash"], stage=data["level"], local=int(data["local"]),
                outcome=data["outcome"] or None, event=data["event"] or None, readings=selected)


def verify(folder, report, replay):
    """Compare every sampled field to a separate replay, including the first observation."""
    meta = report["instrumented"]
    keys = selection(meta["watch"])
    table = folder/"samples.tsv"
    require(table.is_file() and not table.is_symlink() and digest(table)==meta["sha256"],
            "State samples changed or missing")
    steps = report["actions"]
    tick = report.get("handoff", {}).get("picture", 0)
    require(isinstance(steps, list) and 2 <= len(steps) <= report["ticks"]+1,
            "Invalid instrumented action count")
    with table.open() as samples, replay.open() as reference:
        start(samples)
        require(fields(reference)[:len(FIELDS)] == FIELDS, "Unexpected replay table")
        current = -1
        for i, step in enumerate(steps):
            require(isinstance(step, dict) and "png" not in step, "Expected an instrumented action")
            if not i:
                require(step["action"]=="observe" and "ticks" not in step, "Expected initial state")
            else:
                n = step["ticks"]
                minimum = 3 if step["action"] in ("tap", "click") else 1
                require(step["action"] in ("hold","tap","click","wait","mouse","pad") and
                        type(n) is int and minimum <= n <= 600, "Invalid instrumented move")
                tick += n
            require(step["picture"] == tick <= report["ticks"], "Invalid state sample sequence")
            while current < tick:
                current += 1
                expected = fields(reference)
                require(expected[0] == str(current), "Non-contiguous state replay")
            row = fields(samples)
            require(row == expected[:len(FIELDS)] and decode(row, keys, tick) == step["sample"],
                    f"State sample differs from replay at picture {tick}")
        require(not samples.readline() and tick == report["ticks"], "Incomplete state sample sequence")


def review_page(folder, report):
    from html import escape
    rows = []
    for action in report["actions"]:
        sample = action["sample"]
        keys = " ".join(action.get("keys", []))
        if action["action"]=="mouse":
            dx,dy = action.get("travel",(action["dx"],action["dy"]))
            keys = f"{dx}, {dy} " + " ".join([*(b+" button" for b in action["buttons"]),keys])
        elif action["action"]=="pad":
            keys = (f"L {action['lx']}, {action['ly']} · R {action['rx']}, {action['ry']} · "
                    f"L2 {action['l2']} · R2 {action['r2']} " + " ".join(action["buttons"]))
        values = [sample["picture"], sample["stage"], sample["local"], action["action"]+" "+keys,
                  sample["event"] or sample["outcome"] or ""]
        for v in sample["readings"].values():
            values.append(json.dumps(v, separators=(",",":")) if isinstance(v, dict) else v)
        rows.append("<tr>"+"".join("<td>"+escape(str(v))+"</td>" for v in values)+"</tr>")
    columns = ["Picture","Stage","Local","Input","Event"]+selection(report["instrumented"]["watch"])
    headers = "".join("<th>"+escape(key)+"</th>" for key in columns)
    title = escape(report["title"])
    (folder/"index.html").write_text(f"""<!doctype html><meta charset="utf-8">
<title>{title} · Instrumented run</title>
<style>body{{margin:2rem;color:#eff4f9;background:#15202b;font:15px system-ui}}
table{{border-collapse:collapse;font:13px monospace}}th,td{{padding:.5rem .85rem;text-align:left;white-space:nowrap}}
th{{position:sticky;top:0;background:#295148}}tr:nth-child(even){{background:#1b2c3c}}</style>
<h1>{title} · Instrumented run</h1>
<p>Verified {report["states"]} states. The driver had access to the measurements below.</p>
<table><thead><tr>{headers}</tr></thead><tbody>{''.join(rows)}</tbody></table>""", encoding="utf-8")
