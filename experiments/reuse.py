"""Independent, read-only reuse counts for the supplied synthetic catalog."""
from collections import defaultdict
import json
from pathlib import Path
import sys

DOMAIN = Path(__file__).resolve().parents[1] / "domain"


def family(row):
    return tuple(row[k] for k in ("product", "source", "locale", "component", "control"))


def meaning(row):
    return row["scope"], row["effect"]


def inspect(group, surface, version):
    def active(row):
        return row["first"] <= version <= row["last"]

    local = [r for r in group if r["kind"] == "action" and r["surface"] == surface]
    actions = [r for r in local if active(r)]
    meanings = {meaning(r) for r in actions}
    terms = [r for r in group if r["kind"] == "term" and meaning(r) in meanings]
    live = [r for r in terms if active(r)]
    positive = {r["target"] for r in live if r["status"] == "approved"}
    withdrawn = {r["target"] for r in live if r["status"] == "revoked"}
    unique = len(meanings) == 1
    surviving = positive - withdrawn if unique else set()

    # Count context separately from permission. At a gap, keep both sides.
    context = {r["id"] for r in actions or local}
    if unique:
        context.update(r["id"] for r in terms if r["first"] <= version or not live)
    return unique, positive, surviving, context


def ratio(a, b):
    return f"{a}/{b}" if b else "undefined"


def main():
    groups = defaultdict(list)
    for path in sorted((DOMAIN / "records").glob("*.md")):
        record = json.loads(path.read_bytes())
        groups[family(record)].append(record)
    requests = json.loads((DOMAIN / "requests.json").read_bytes())
    periods = {(r["from"], r["version"]) for r in requests}
    (start, end), = periods
    shown = {(family(r), r["surface"]) for r in requests}
    positive_only, one_meaning, eligible = set(), set(), set()
    links = []
    for r in requests:
        group, place, old = groups[family(r)], r["surface"], r["old"]
        _, _, earlier, history = inspect(group, place, start)
        if earlier != {old}:
            raise ValueError("Unconfirmed old text for " + r["id"])
        unique, positive, surviving, current = inspect(group, place, end)
        if old in positive:
            positive_only.add(r["id"])
            if unique:
                one_meaning.add(r["id"])
        if surviving == {old}:
            eligible.add(r["id"])
        links.extend([history, history | current])

    stops = len(requests) - len(eligible)
    print(f"v{end} | {len(requests)} requests | {len(eligible)} eligible | {stops} stops")
    for label, keeps in (("Any matching approval", positive_only),
                         ("Also require one meaning", one_meaning)):
        errors = sorted(keeps - eligible)
        print(f"{label} | keeps {len(keeps)} | wrong / kept {ratio(len(errors), len(keeps))}"
              f" | missed / stops {ratio(len(errors), stops)} | {', '.join(errors) or 'none'}")

    print(f"Both versions | {len(links)} decisions | {sum(map(len, links))} context links"
          f" | {len(set().union(*links))} distinct cards")
    print(f"Other surfaces in these families | v{start} to v{end}")
    for key in sorted(groups):
        group = groups[key]
        for place in sorted({r["surface"] for r in group if r["kind"] == "action"}):
            if (key, place) in shown:
                continue
            _, _, earlier, _ = inspect(group, place, start)
            _, _, later, _ = inspect(group, place, end)
            keep = len(earlier) == 1 and earlier == later
            print(place, "keep" if keep else "hold", ", ".join(sorted(earlier)), sep=" | ")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
