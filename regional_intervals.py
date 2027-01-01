"""Preserve the regional screen behind each selected 12 cM link, outside the graph."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import PurePosixPath
import re

import lead_replay
from schema_v1 import Span, decode, encode, number, require


OUTPUT = "context/merged/regional_intervals.jsonl"
POLICY = "regional-intervals-v1"
WINDOWS = {"main_windows.tsv": "regional-main", "tv_only_windows.tsv": "regional-tv-only"}
EARLY = {"middle_east": ("main.tsv", "main"), "dulan": ("main_pairs.tsv", "dulan_main")}
# Earlier releases lack all three tables. The Dulan pair table was already included.
INPUTS = {"context/middle_east/main.tsv", "context/middle_east/main_draws.tsv",
          "context/dulan/main_draws.tsv"}
MAP = "grch37_1240k_std"
WIDTH, DRAWS, MAJORITY = 12, 20, 11


def screen_owner(name):
    # A supplementary layer references the existing roster and screen.
    return "carpathian_migration" if name == "carpathian_calendar" else name


def intervals(raw):
    """Read the original 0.01 cM grid without imposing a physical span or shifting the map."""
    result = []
    for part in raw.split(","):
        require(re.fullmatch(r"[1-9]\d?:-?\d+\.\d{2}:\d+\.\d{2}", part), f"Bad interval {part}")
        c, a, b = part.split(":")
        chrom, left, right = int(c), number(a), number(b)
        # The standard source map includes a small negative start on chromosome 17.
        require(1 <= chrom <= 22 and (left >= 0 or (chrom == 17 and a == "-0.03"))
                and right-left >= WIDTH, f"Invalid baseline or draw {part}")
        require(not result or (chrom, left) >= (result[-1][0], result[-1][2]),
                f"Unsorted or overlapping intervals at {part}")
        result.append((chrom, left, right))
    return result


def best_window(region, draws):
    """Find the earliest full window with the most votes within this one baseline interval."""
    chrom, left, right = region
    # Each draw can vote once at any start. A maximum first occurs at a left endpoint.
    eligible = [[(max(a, left), min(b, right)-WIDTH) for c, a, b in draw
                 if c == chrom and min(b, right)-max(a, left) >= WIDTH] for draw in draws]
    starts = {a for ranges in eligible for a, _ in ranges}
    if not starts:
        return dict(votes=0, window=None)
    votes, start = min((-sum(any(a <= x <= b for a, b in ranges) for ranges in eligible), x)
                       for x in starts)
    return dict(votes=-votes, window=f"{chrom}:{start:.2f}:{start+WIDTH:.2f}")


def replay(rows, baseline, lead, study):
    """Replay the published pair-wide winners before reporting any per-interval result."""
    arms = {"priority": {}, "density": {}}
    sizes = {}
    for row in rows:
        arm, draw = row["arm"], int(row["draw"])
        require(row["study"] == study and arm in arms and 1 <= draw <= DRAWS
                and draw not in arms[arm], "Repeated or invalid marker selection")
        size = int(row["all_n"]), int(row["tv_n"])
        require(size[0] >= size[1] > 0 and sizes.setdefault(draw, size) == size,
                "Unmatched marker counts in density control")
        spans = [] if row["intervals"] == "none" else intervals(row["intervals"])
        require(row["joint"] == str(int(bool(spans))), "Draw decision disagrees with intervals")
        arms[arm][draw] = spans
    results = [{} for _ in baseline]
    for arm, draws in arms.items():
        require(len(draws) == DRAWS, "Incomplete marker selections")
        for region, result in zip(baseline, results, strict=True):
            result[arm] = best_window(region, draws.values())
        winner = max((r[arm] for r in results), key=lambda r: r["votes"])
        require(winner["window"] == lead[arm+"_window"] and winner["votes"] == int(lead[arm+"_votes"]),
                f"Changed {arm} window or votes")
        if arm+"_passes" in lead:
            require(sum(map(bool, draws.values())) == int(lead[arm+"_passes"]), "Changed passes")
    return results


def measurements(name, w, lead, transversions):
    """Keep genome, window and chromosome-omission statistics at their measured scopes."""
    screen = {k: lead[k] for k in ("ratio", "ratio_tv", "z", "z_tv", "original", "evidence")
              if k in lead}
    screen.update(overlap=int(lead["overlap"]), tv=int(lead["tv"]), trigger=int(lead["trigger"]),
                  joint=int(lead["joint"]))
    require(screen["overlap"] >= screen["tv"] > 0 and screen["trigger"] in (0, 1)
            and screen["joint"] == 1 and screen["original"] == "segment"
            and screen.get("evidence", "stable") == "stable", "Unexpected regional screen")
    for k in ("ratio", "ratio_tv", "z", "z_tv"):
        require(number(screen[k]) >= 0, f"Invalid regional {k}")
    stats = {}
    for marker in ("all", "tv"):
        observed, expected = marker+"_observed", marker+"_expected"
        stats.update({observed: w[observed], expected: w[expected]})
        obs, exp = number(w[observed]), number(w[expected])
        require(0 <= obs < exp, "Invalid mismatch counts")
        if name != "middle_east":
            sites, key = marker+"_sites", marker+"_ratio"
            ratio = number(w[key])
            stats.update({sites: int(w[sites]), key: w[key]})
            # Observed counts, expectations and their ratio are rounded to four places.
            half_unit = number("0.00005")
            require(obs <= stats[sites] <= screen["tv" if marker == "tv" else "overlap"]
                    and 0 <= ratio <= 1 and abs(obs-exp*ratio) <= half_unit*(1+ratio+exp+half_unit),
                    "Inconsistent marker count or mismatch ratio")
    if name == "middle_east":
        # Study 20's drop() omits the selected chromosome, despite the window filename.
        return screen, None, stats
    require(stats["all_sites"] >= stats["tv_sites"] > 0, "Invalid window site counts")
    if transversions:
        require(screen["overlap"] == screen["tv"] and screen["ratio"] == screen["ratio_tv"]
                and screen["z"] == screen["z_tv"] and all(
            stats["all_"+k] == stats["tv_"+k] for k in ("sites", "ratio", "observed", "expected")),
            "Inconsistent transversion-only result")
    for key in ("r00_excess", "r11_excess"):
        stats[key] = str(number(w[key]))
    stats["both_alleles_excess"] = int(w["both_alleles_excess"])
    require(stats["both_alleles_excess"] == int(all(number(stats[k]) > 0 for k in
                                                    ("r00_excess", "r11_excess"))), "Invalid excess flag")
    return screen, stats, None


def selection(w, lead):
    """Normalize the older single schedule and the later forward and reverse schedules."""
    suffix = "_fwd" if "priority_window_fwd" in lead else ""
    votes = int(lead["priority_votes"+suffix])
    require(lead["priority_window"+suffix] == w["window"] and MAJORITY <= votes <= DRAWS,
            "Selected window disagrees with lead or lacks a majority")
    reverse = None
    if "priority_votes_rev" in lead or "priority_window_rev" in lead:
        reverse = int(lead["priority_votes_rev"])
        require(lead["priority_window_rev"] == w["window"] and reverse == votes,
                "Changed reverse schedule")
    density = int(lead["density_votes_fwd"] if "density_votes_fwd" in lead else lead["density_votes"])
    require(0 <= density <= DRAWS, "Invalid density votes")
    for k, v in (("priority_votes", votes), ("priority_votes_fwd", votes),
                 ("priority_votes_rev", reverse), ("density_votes_fwd", density)):
        require(k not in w or int(w[k]) == v, f"Inconsistent window {k}")
    def passes(key, minimum):
        if key not in lead:
            return None
        count = int(lead[key])
        require(minimum <= count <= DRAWS, "Invalid number of marker selection passes")
        return count

    require(lead.get("reproducible", "1") == "1", "Changed source reproducibility decision")
    return dict(priority_votes=votes, reverse_votes=reverse, density_votes=density,
                density_window=lead.get("density_window"), priority_passes=passes("priority_passes"+suffix, votes),
                reverse_passes=passes("priority_passes_rev", votes), density_passes=passes("density_passes", density),
                reproducible=int(lead["reproducible"]) if "reproducible" in lead else None)


def candidates(span, baseline, repeats):
    result = []
    for i, (chrom, a, b) in enumerate(baseline):
        if chrom != span.chrom:
            relation = "other_chromosome"
        elif a <= span.start_cm and b >= span.end_cm:
            relation = "contains_selected"
        else:
            relation = "same_chromosome"
        replayed = repeats[i] if repeats is not None else None
        if relation == "contains_selected":
            support = "selected_window"
        elif replayed is None:
            support = "baseline_only"
        elif replayed["priority"]["votes"] >= MAJORITY:
            support = "recurrent_window"
        else:
            support = "below_threshold"
        result.append(dict(chrom=chrom, start_cm=str(a), end_cm=str(b), relation=relation,
                           support=support, replay=replayed))
    require(sum(r["relation"] == "contains_selected" for r in result) == 1,
            "Missing or ambiguous baseline for selected window")
    return result


def paired(rows, wanted):
    """Match unordered source IDs only within the referenced study and protocol."""
    found = {}
    for line, row in enumerate(rows, 2):
        key = tuple(sorted((row["a"], row["b"])))
        if key in wanted:
            require(key not in found, f"Ambiguous regional pair {key}")
            found[key] = line, row
    require(found.keys() == wanted.keys(), f"Missing regional pair {wanted.keys()-found.keys()}")
    return found


def records(panel, group, name, filename, reviews, read):
    early = EARLY.get(name)
    leads_name = early[0] if early else filename.replace("_windows", "_leads")
    window_path, windows = read(name, filename)
    lead_path, leads = read(name, leads_name)
    draws = defaultdict(list)
    draw_path = None
    if early:
        draw_path, rows = read(name, "main_draws.tsv")
        for r in rows:
            draws[tuple(sorted((r["id1"], r["id2"])))].append(r)
    windows, leads = paired(windows, group), paired(leads, group)
    for ids, link in group.items():
        key = tuple(sorted((link.a, link.b)))
        review = reviews[key]
        require(review["status"] != "held" and link.ref in review["links"],
                f"Held or unbound regional link {link.ref}")
        wline, w = windows[ids]
        lline, lead = leads[ids]
        chrom, a, b = w["window"].split(":")
        span = Span.parse([int(chrom), int(w["start_bp"]), int(w["end_bp"]), a, b])
        require(span == link.span and span.length == WIDTH and
                link.ref == f"{name}/{filename}/{w['a']}/{w['b']}", f"Unbound window {link.ref}")
        baseline = intervals(lead["baseline"])
        repeats = replay(draws[key], baseline, lead, early[1]) if early else None
        screen, markers, omitted = measurements(name, w, lead, filename == "tv_only_windows.tsv")
        yield dict(kind="pair", a=key[0], b=key[1], network=name, map_id=panel.link_maps[link],
                   protocol=WINDOWS[filename], ref=link.ref, pair_status=review["status"],
                   sources=dict(screen=[lead_path, lline], window=[window_path, wline], draws=draw_path),
                   screen=screen, selection=selection(w, lead), outside_chromosome=omitted,
                   selected=dict(span=span.values(), markers=markers),
                   intervals=candidates(span, baseline, repeats))


def build(panel, validation, files, manifest, table):
    require(INPUTS <= files.keys() and panel.build == "GRCh37", "Incomplete regional interval inputs")
    metadata = {r["file"]: r for r in manifest}
    artifacts = {}
    registered = lead_replay.pins(table) if any(r.get("source_sha256") for r in manifest) else {}

    def read(name, filename):
        name = screen_owner(name)
        path = f"context/{name}/{filename}"
        owner = metadata[name+".jsonl"]
        source = metadata.get(path)
        require(source and source["role"] == "context" and owner["role"] == "main"
                and owner["name"] == source["name"] == name
                and source["repository"] == owner["repository"] == "adna-cross-site-kinship"
                and source["revision"] == owner["revision"]
                and source["path"] == str(PurePosixPath(owner["path"]).with_name(filename)),
                f"Invalid regional source {path}")
        if filename in ("main.tsv", "main_pairs.tsv", "main_leads.tsv"):
            header = decode(files[name+".jsonl"].split(b"\n", 1)[0])
            original = lead_replay.measurement_hash(source, registered)
            require(header["measurements"] == original, f"Unbound measurements {path}")
        artifacts[path] = {k: source[k] for k in ("repository", "path", "revision", "sha256")}
        if source.get("source_sha256"):
            artifacts[path]["source_sha256"] = source["source_sha256"]
        return path, table(files[path])

    checks = map(decode, validation.splitlines())
    require(next(checks)["release"] == panel.digest, "Regional interval review binding")
    reviews = {(r["a"], r["b"]): r for r in checks if r["kind"] == "pair"}
    groups = defaultdict(dict)
    for link in panel.links:
        parts = link.ref.split("/")
        if len(parts) < 2 or parts[1] not in WINDOWS:
            continue
        require(len(parts) == 4 and panel.link_sources[link] == parts[0] and panel.link_maps[link] == MAP,
                f"Invalid regional reference or map {link.ref}")
        name, filename, a, b = parts
        ids = tuple(sorted((a, b)))
        persons = (link.a, link.b)
        source = screen_owner(name)
        if source != name:
            layer = metadata[f"evidence/{name}.jsonl"]
            main = metadata[source+".jsonl"]
            require(filename == "main_windows.tsv" and layer["role"] == "evidence"
                    and layer["name"] == name and layer["repository"] == main["repository"]
                    and layer["revision"] == main["revision"]
                    and layer["sha256"] == "fe90968adb27f533f38f3bbc2f82f5a073d59da54e8abbb9e0e710e5541f2cf7",
                    "Unverified Study 37 replay")
        require(all(source in panel.people[p]["source_networks"] for p in persons)
                and ids in (tuple(sorted(persons)), tuple(sorted(panel.people[p]["master_id"] for p in persons))),
                f"Regional identity mismatch {link.ref}")
        group = groups[name, filename]
        require(ids not in group, f"Repeated regional reference {link.ref}")
        group[ids] = link
    pairs = [row for (name, filename), group in sorted(groups.items())
             for row in records(panel, group, name, filename, reviews, read)]
    require(INPUTS <= artifacts.keys(), "Unused regional interval inputs")
    pairs.sort(key=lambda r: (r["a"], r["b"], r["ref"]))
    relation = Counter(i["relation"] for r in pairs for i in r["intervals"])
    support = Counter(i["support"] for r in pairs for i in r["intervals"])
    header = dict(kind="regional_intervals", schema=1, policy=POLICY, release=panel.digest,
                  build=panel.build, validation_sha256=sha256(validation).hexdigest(),
                  pairs=len({(r["a"], r["b"]) for r in pairs}), intervals=sum(relation.values()),
                  relation=relation, support=support, draws=DRAWS, majority=MAJORITY, window_cm=WIDTH,
                  artifacts=artifacts)
    return "".join(encode(r)+"\n" for r in [header, *pairs]).encode()
