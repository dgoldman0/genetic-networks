"""Build a portable, read-only union from committed genetic-network panels."""
import argparse
from collections import defaultdict
import csv
import fcntl
from hashlib import sha256
import io
import os
from pathlib import Path
import subprocess
import tempfile
import uuid

from schema_v1 import Panel, decode, encode, number, require

HERE = Path(__file__).resolve().parent
SCHEMA_DIGEST = "0680c270b959ffd3d4cb77ac1096dd1285f406315de160e00c09784136123f96"


def digest(data):
    return sha256(data).hexdigest()


def table(data):
    return list(csv.DictReader(io.StringIO(data.decode()), delimiter="\t", strict=True))


def tsv(rows):
    f = io.StringIO()
    w = csv.DictWriter(f, list(rows[0]), delimiter="\t", lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return f.getvalue().encode()


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], timeout=30)


PACIFIC_ROLES = "context/pacific/pedigrees.jsonl"
MERGED_ROLES = "context/merged/pedigrees.jsonl"


def rebind(data, source, merged):
    """Carry reviewed historical context to identical profiles in this particular union."""
    lines, births, arms = [], set(), set()
    for line in data.decode().splitlines():
        row = decode(line)
        require(row["release"] == source.digest, "Outdated pedigree evidence")
        require(isinstance(row["source"],str) and row["source"].strip(), "Missing pedigree reference")
        if row["kind"] == "birth":
            who = row["person"]
            require(set(row) == {"person","source","release","kind","early","late","sex"} and
                    type(row["early"]) is int and type(row["late"]) is int and
                    row["early"] <= row["late"] and row["sex"] in {"?","M","F"}, "Birth range")
            require(who not in births and who in source.people and who not in source.reserved
                    and who not in merged.reserved and merged.people[who]["networks"] == ["pacific"]
                    and merged.people[who]["assay"] == source.people[who]["assay"],
                    "Review pedigree identity")
            births.add(who)
        else:
            require(row["kind"] == "arm" and row["evidence"] in
                    {"recorded","hold","parent_child","lead","screen_segment"}, "Unknown pedigree evidence")
            require(set(row) == {"kind","release","source","a","b","evidence","copy","markers",
                                  "parent","detection"} and type(row["markers"]) is int and
                    row["markers"] >= 0 and row["copy"] == "unknown" and row["detection"] is None,
                    "Review changed Pacific observation fields")
            pair = tuple(sorted((row["a"], row["b"])))
            require(pair[0] != pair[1] and pair not in arms and set(pair) <= source.people.keys(),
                    "Invalid pedigree comparison")
            require(row["parent"] == "unknown" or (row["evidence"] == "parent_child"
                    and row["parent"] in pair), "Invalid parental direction")
            arms.add(pair)
        lines.append(encode(dict(row,release=merged.digest,source="pacific/"+row["source"]))+"\n")
    require(births == source.people.keys() and arms, "Incomplete Pacific context")
    return "".join(lines).encode()


def specifications():
    specs = table((HERE / "sources.tsv").read_bytes())
    require(len({r["file"] for r in specs}) == len(specs), "duplicate destination")
    for r in specs:
        require(r["role"] in {"main", "alternative", "archive", "replay", "context"}, r)
        require(Path(r["repository"]).name == r["repository"], r)
        for k in ("path", "file"):
            p = Path(r[k])
            require(not p.is_absolute() and ".." not in p.parts and "work" not in p.parts, r)
            is_table = r["role"] == "context" and r["file"] != PACIFIC_ROLES
            require(p.suffix == (".tsv" if is_table else ".jsonl"), r)
    return specs


def collect(parent):
    specs = specifications()
    pins = {}
    # Keep new, unclassified panels portable but outside the approved union.
    for repo in sorted({r["repository"] for r in specs} | {"jewish-genetics"}):
        root = parent / repo
        ref = git(root, "rev-parse", "--verify", "refs/heads/main^{commit}").decode().strip()
        known = {r["path"] for r in specs if r["repository"] == repo}
        for path in git(root, "ls-tree", "-r", "--name-only", "-z", ref).decode().split("\0"):
            if (not path.endswith("/outputs/panel.jsonl") or path in known
                    or "work" in Path(path).parts or "baseline" in Path(path).parts):
                continue
            require(all(part.isprintable() and part not in (".", "..") for part in Path(path).parts)
                    and not Path(path).is_absolute(), path)
            name = repo + "/" + path.removesuffix("/outputs/panel.jsonl")
            specs.append(dict(name=name, role="additional", repository=repo, path=path,
                              file="additional/" + name + ".jsonl"))
        paths = [r["path"] for r in specs if r["repository"] == repo]
        if not paths:
            continue
        # Read one committed tree per repository even if a writer commits during collection.
        rev = git(root, "log", "-1", "--format=%H", ref, "--", *paths).decode().strip()
        require(rev, repo)
        pins[repo] = rev
    files = {}
    for row in specs:
        repo = row["repository"]
        rev = pins[repo]
        dest = row["file"]
        data = git(parent / repo, "show", rev + ":" + row["path"])
        require(data, dest)
        row.update(revision=rev, bytes=len(data), sha256=digest(data))
        files[dest] = data
    files["manifest.tsv"] = tsv(specs)
    files["identities.tsv"] = (HERE / "identities.tsv").read_bytes()
    return files


def parsed(data):
    rows = [decode(line) for line in data.decode().splitlines()]
    return rows, Panel(rows)


def counts(name, role, panel):
    pairs = {tuple(sorted((s.a, s.b))) for s in panel.links}
    return dict(name=name, role=role, historical=len(panel.people), origins=len(panel.roots),
                participants=len(panel.modern), entries=len(panel.entries), linked_pairs=len(pairs),
                segments=len(panel.links), proposals=len(panel.candidates))


def validate_id(who, members, approved, evidence):
    """The same spelling alone cannot authorize collapsing people across studies."""
    names = sorted(members)
    if len(names) == 1:
        return
    identity = approved.get(who)
    require(identity and identity["networks"].split(",") == names,
            f"Unreviewed shared identifier {who} in {names}")
    for field in ("site", "mean_ce", "assay", "date", "review", "reserved"):
        values = {r[field] for r in members.values()}
        require(len(values) == 1, f"{who} differs in {field}")
        if field in identity:
            require(values == {identity[field]}, f"{who} changed {field}")
    for field in ("master_id", "skeletal_code"):
        require(evidence[who][field] == identity[field], f"{who} changed {field}")
    require(all(x.get("master_id", identity["master_id"]) == identity["master_id"]
                for x in members.values()), f"Conflicting master ID for {who}")


def merge(panels, approved, evidence):
    members = defaultdict(dict)
    modern, seeds = set(), set()
    records, origins, links, provenance = [], [], [], {}
    active = defaultdict(set)
    for name, (meta, rows, panel) in panels.items():
        require(panel.build == "GRCh37" and panel.minimum == 4, "incompatible build or overlap")
        provenance[name] = dict(sha256=meta["sha256"], revision=meta["revision"],
                                panel=rows[0]["name"], repository=meta["repository"],
                                source=meta["path"])
        for who, person in panel.people.items():
            members[who][name] = person
        require(not modern.intersection(panel.modern), "unreviewed modern participant collision")
        modern.update(panel.modern)
        seed_ids = {e.seed for e in panel.entries}
        require(not seeds.intersection(seed_ids), "unreviewed starting interval collision")
        seeds.update(seed_ids)
        for row in rows:
            kind = row["kind"]
            if kind == "participant":
                records.append(dict(row, network=name))
            elif kind == "entry":
                active[row["origin"]].add(name)
                origins.append(dict(row, network=name))
            elif kind == "link":
                active[row["a"]].add(name)
                active[row["b"]].add(name)
                links.append(dict(row, ref=name + "/" + row["ref"], network=name))
    # Cross-study coordinate equivalence has not been established. Never allow a
    # new path to silently compare cM from two sources at a common endpoint.
    for who, sources in active.items():
        require(len(sources) == 1, f"Review genetic maps before joining evidence at {who}")
    people, membership = [], []
    for who, group in sorted(members.items()):
        validate_id(who, group, approved, evidence)
        roots = sorted(k for k, v in group.items() if v["root"])
        person = dict(next(iter(group.values())), networks=sorted(group),
                      root=bool(roots), root_in=roots)
        if len(group) > 1:
            person["master_id"] = approved[who]["master_id"]
        people.append(person)
        membership.append(dict(id=who, panels=",".join(sorted(group)), roots=",".join(roots),
                               segment_or_entry_source=",".join(sorted(active[who]))))
    header = dict(kind="panel", name="Public networks / primary evidence", build="GRCh37",
                  schema=1, min_cm="4", sources=provenance, protocol="source-labelled-union-v1")
    merged = [header, *people, *records, *origins, *links]
    panel = Panel(merged)
    require(len(panel.links) == sum(len(p.links) for _, _, p in panels.values()), "lost links")
    require(not panel.candidates, "work requests must stay in the source panels")
    return "".join(encode(r) + "\n" for r in merged).encode(), membership, panel


def assemble(files):
    files = dict(files)
    require(digest((HERE / "schema_v1.py").read_bytes()) == SCHEMA_DIGEST, "schema reader changed")
    inventories, main = [], {}
    for meta in table(files["manifest.tsv"]):
        data = files[meta["file"]]
        require(digest(data) == meta["sha256"] and len(data) == int(meta["bytes"]), meta["file"])
        if meta["role"] == "context":
            continue
        rows, panel = parsed(data)
        name = meta["name"]
        inventories.append(counts(name, meta["role"], panel))
        if meta["role"] == "main":
            require(name not in main, name)
            main[name] = (meta, rows, panel)
    require({"pacific", "mediterranean", "jewish"} <= main.keys(), "missing primary panel")
    rules = table(files["identities.tsv"])
    approved = {r["id"]: r for r in rules}
    require(len(approved) == len(rules), "duplicate identity review")
    med = {r["id"]: r for r in table(files["context/mediterranean/people.tsv"])}
    pac = {r["person"]: r for r in table(files["context/pacific/people.tsv"])}
    require(med.keys() == main["mediterranean"][2].people.keys(), "Mediterranean roster")
    require(pac.keys() == main["pacific"][2].people.keys(), "Pacific roster")
    require(not {r["master_id"] for r in pac.values()} & {r["master_id"] for r in med.values()},
            "Review duplicate master IDs across studies")
    merged, people, panel = merge(main, approved, med)
    inventories.append(counts("merged", "union", panel))
    files["merged.jsonl"] = merged
    files["membership.tsv"] = tsv(people)
    files["counts.tsv"] = tsv(inventories)
    index = ["# Portable genetic networks", "",
             "Open [the combined graph](merged.jsonl) for supported historical links and the "
             "original modern starting observations. Use the separate panels for proposals and "
             "measurement requests. A shared profile alone creates no connection.", "",
             "| Panel | Use | Historical people | Linked pairs | Segments | Proposals |",
             "|---|---|---:|---:|---:|---:|"]
    paths = {r["name"]: r["file"] for r in table(files["manifest.tsv"]) if r["role"] != "context"}
    paths["merged"] = "merged.jsonl"
    for item in inventories:
        link = paths[item["name"]].replace(" ", "%20")
        index.append("| [{name}](".format(**item) + link +
                     ") | {role} | {historical} | {linked_pairs} | {segments} | {proposals} |".format(**item))
    index.extend(["", "The union includes only the main panels. Each link retains the "
                  "source method and interval through its panel name and reference. "
                  "The sources use different evidence rules and genetic maps. "
                  "The union keeps their original coordinates and blocks unreviewed "
                  "connections across maps. Historical profile counts include people without links.",
                  "", "[Full counts](counts.tsv) · [Membership](membership.tsv) · "
                  "[Reviewed identities](identities.tsv) · [Sources](manifest.tsv) · "
                  "[File checksums](checksums.tsv)", "",
                  "[Pacific map offsets](context/pacific/map.tsv) · "
                  "[Mediterranean leads at the handoff](context/mediterranean/pending.tsv) · "
                  "[Mediterranean family evidence](context/mediterranean/segments.tsv)", ""])
    if PACIFIC_ROLES in files:
        files[MERGED_ROLES] = rebind(files[PACIFIC_ROLES], main["pacific"][2], panel)
        index.extend(["[Pacific family records](context/pacific/pedigrees.jsonl) · "
                      "[The same records for the merged panel](context/merged/pedigrees.jsonl)", "",
                      "Use the matching file with the pedigree search. It includes recorded roles, "
                      "birth ranges and separate screening leads for Pacific people only. "
                      "Each search uses its own panel digest. Inferred histories stay in the study.", ""])
    files["README.md"] = "\n".join(index).encode()
    files["checksums.tsv"] = tsv([dict(file=f, bytes=len(data), sha256=digest(data))
                                  for f, data in sorted(files.items())])
    return files


def verify(folder, files=None):
    """Validate a copied folder offline or compare byte-for-byte with the sources."""
    if files is None:
        files = {"manifest.tsv": (folder / "manifest.tsv").read_bytes(),
                 "identities.tsv": (folder / "identities.tsv").read_bytes()}
        for row in table(files["manifest.tsv"]):
            path = Path(row["file"])
            require(not path.is_absolute() and ".." not in path.parts, path)
            files[row["file"]] = (folder / path).read_bytes()
        files = assemble(files)
    for path, expected in files.items():
        require((folder / path).read_bytes() == expected, f"Changed or incomplete file {path}")
    return digest(files["checksums.tsv"])


def publish(root, files):
    """Install a complete immutable generation first, then swap a single relative pointer."""
    current = root / "current"
    require(current.is_symlink() or not current.exists(), "current must be a managed symlink")
    key = digest(files["checksums.tsv"])
    folder = root / "releases" / key
    folder.parent.mkdir(exist_ok=True)
    if not folder.exists():
        with tempfile.TemporaryDirectory(dir=folder.parent) as d:
            tmp = Path(d)
            for name, data in files.items():
                path = tmp / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            verify(tmp, files)
            tmp.rename(folder)
    verify(folder, files)
    if current.resolve() == folder.resolve():
        return False
    new = root / (".next-" + uuid.uuid4().hex)
    new.symlink_to(folder.relative_to(root), target_is_directory=True)
    new.replace(current)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent", type=Path, default=HERE.parent, help="directory of source repositories")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="compare current with committed sources")
    mode.add_argument("--verify", type=Path, help="verify a release without source repositories")
    args = parser.parse_args()
    if args.verify:
        print("Verified", verify(args.verify))
        return
    if args.check:
        print("Current", verify(HERE / "current", assemble(collect(args.parent))))
        return
    with (HERE / ".refresh.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        files = assemble(collect(args.parent))
        if publish(HERE, files):
            print("Published local collection", digest(files["checksums.tsv"]))
            print(files["counts.tsv"].decode().strip())


if __name__ == "__main__":
    main()
