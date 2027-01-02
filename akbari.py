"""Bind the Akbari capture roster and replay observed and imputed evidence separately."""
from collections import defaultdict
from decimal import Decimal
from hashlib import sha256

from schema_v1 import Link, Span, decode, require

CAP = "context/akbari/"
SE = "context/akbari_se/"
BASE = "context/merged/study71_profiles.tsv"
OBSERVED = "grch37_1240k_std"
IMPUTED = "grch37_jewish_imputed"
# Reviewed exports bind the numerical replay tables through the two input manifests.
PINS = {
    BASE: "a7b1c5de1bff27390e68eb55c69acc557569811e2158fe3a9c3defc177e633f6",
    "akbari.jsonl": "1787d3585cc07d11517e7ec010274fc3c49bad82c3e233931b0889efeb4fd7e5",
    "evidence/akbari_links.jsonl": "08666a595f6ed65ab867f578f757aed169dcaff6a32ba901eb55e514fd82cadb",
    CAP + "inputs.tsv": "9bc906bd1b8ac62805f8eacf91aebc791bd813438b54aa0be8544a45cdce9050",
    CAP + "people.tsv": "f6a1a6824b78c6d5404759ac43cac09df230d538eda43476e215d8e7247e2331",
    CAP + "pedigrees.jsonl": "e577534de792ed24d31a6db984811056afd6f518bdd2a4c6cff5805d2ae5e10f",
    CAP + "measurements.tsv": "6047a45b7a1d71f59fb031422a9743f3c01fc9a3d2ec61ce3f059319b763689b",
    CAP + "leads.tsv": "4be25c8c836df6850327025eaeeb78a47f147a3b79f0aa9cc8d1e7b4a2199e9e",
    "evidence/akbari_se.jsonl": "7e30d80fe99ff2e74032b25c611e314f49b200ca6c493001e2cb769fd10c3c35",
    SE + "inputs.tsv": "e13ce169da667d0fca37bc4161ce34d0c85e729a87b0c571ba16aa1aff524fbe",
    SE + "intervals.tsv": "e8d9efae421192d508a447b052edbbb523677d933a3ea52762f426793452a8d2",
    "context/supplemental/prjeb106907.tsv": "eaa4f3d6b728e4f5de179214a41642f3568a5626e735a99c3114136289466a9a",
}


def profiles(files, table, tsv):
    """Preserve Study 71's metadata and recompute link flags across all active panels."""
    for path, digest in PINS.items():
        require(path in files and sha256(files[path]).hexdigest() == digest,
                "Review Akbari input " + path)
    pins = {}
    for base, prefix in ((CAP, "akbari_1240k/"), (SE, "")):
        for row in table(files[base + "inputs.tsv"]):
            pins[prefix + row["input_id"]] = row["sha256"]
    for meta in table(files["manifest.tsv"]):
        if meta["path"] in pins:
            require(pins.pop(meta["path"]) == meta["sha256"], "Akbari source " + meta["file"])
    require(not any("/outputs/" in path and not path.endswith(("/capture.tsv", "/joint_leads.tsv"))
                    for path in pins), "Missing Akbari replay source")

    linked = set()
    for meta in table(files["manifest.tsv"]):
        if meta["role"] not in ("main", "evidence"):
            continue
        for line in files[meta["file"]].splitlines():
            row = decode(line)
            if row["kind"] == "link":
                linked.update((row["a"], row["b"]))
    prior = table(files[BASE])
    roster = table(files[CAP + "people.tsv"])
    excluded = {r["capture"] for r in table(files[CAP + "excluded.tsv"])}
    require(len(excluded) == 55 and len(roster) == 9371 and
            excluded.isdisjoint(r["genetic_id"] for r in roster), "Akbari identity exclusions")
    for row in prior:
        row["has_measured_link"] = "yes" if row["genetic_id"] in linked else "no"
    for r in roster:
        who = r["genetic_id"]
        require(who == "akbari4:" + r["source_genetic_id"] and
                r["master_id"] == "akbari4:" + r["source_master_id"] and
                r["date"] == f"Reported mean {1950 - int(r['mean_ce'])} BP" and not r["site"],
                "Akbari assay or reported mean " + who)
        row = dict.fromkeys(prior[0], "")
        row.update(genetic_id=who, master_id=r["master_id"], primary_panel="akbari",
                   source_networks="akbari", in_aadr="no", date_raw=r["date"],
                   mean_ce=r["mean_ce"], date_method="Published mean only",
                   publication=r["publication"], doi="https://doi.org/10.1038/s41586-026-10358-1",
                   sex_pedigree=r["sex"], mt_branch=r["mt"], attribution_tier="unnamed_burial",
                   has_measured_link="yes" if who in linked else "no")
        prior.append(row)
    return tsv(prior)


def pair(r):
    return tuple(sorted((r["a"], r["b"])))


def cited(rows, line):
    n = int(line)
    require(2 <= n <= len(rows) + 1, "Invalid Akbari row reference")
    return rows[n - 2]


def span(r):
    return Span.parse([int(r["chrom"]), int(r["start_bp"]), int(r["end_bp"]),
                       r["start_cm"], r["end_cm"]])


def observed(read, held, members):
    """Recover the pair test and local nulls for each reported four-way interval."""
    tests = {f: read(CAP + f) for f in ("validation.tsv", "tests.tsv")}
    intervals = {f: read(CAP + f) for f in ("tracts.tsv", "local_tracts.tsv")}
    for n, r in enumerate(read(CAP + "measurements.tsv"), 2):
        key = pair(r)
        local = r["run"] != "joint"
        field = "run" if local else "screen"
        path = "tests.tsv" if local else "validation.tsv"
        f, line = r["ref"].split("/")
        t = cited(tests[path], r["test_line"])
        x = cited(intervals[f], line)
        require(f == ("local_tracts.tsv" if local else "tracts.tsv") and
                pair(x) == pair(t) == key and held.isdisjoint(key) and
                r["run"] == t[field] == x[field] and span(x) == span(r) and
                r["joint"] == t["ov_all"] and r["damage_flag"] == t["damage_flag"] and
                t["numerical_pass"] == x["interval_pass"] == "1" and x["source"] == "4way_phmm" and
                span(r).length >= 12 and int(x["sub_both_6"]) >= 5 and
                t["loco_tv"] == "22/22" and float(t["gk_llr_tv"]) > 0 and
                t["gk_best_tv"] != "unrelated" and
                all(x["null_n_" + m] == "135" and x["null_le_pair_" + m] == "0"
                    for m in ("all", "tv")), "Akbari observed interval " + r["ref"])
        internal = set(key) <= members
        require((r["action"] == "panel") == internal and members.intersection(key) and
                r["action"] in {"panel", "bridge", "map_review"}, "Akbari placement")
        owner = "akbari" if internal else "akbari_links"
        yield (Link(*key, span(r), owner + "/" + r["ref"]), r["action"],
               [CAP + "measurements.tsv", str(n)], [CAP + path, r["test_line"]])


def imputed(read, held, names):
    """Reapply the distinct internal and cross-cohort read tests on the imputed map."""
    for r in read(SE + "i34375_people.tsv"):
        if r["person"] != "I34375":
            names[r["imputed"]] = r["observed"]
    positions = {(r["chrom"], r["bp"]): r["cm"] for r in read(SE + "positions.tsv")
                 if len(set(r["sources"].split(","))) == 3}
    sources = {f: read(SE + f) for f in ("stage2_internal_ancibd_segments.tsv",
                                        "stage5b_followup_ancibd_raw2m_audit.tsv")}
    for n, r in enumerate(read(SE + "intervals.tsv"), 2):
        key = pair(r)
        x = cited(sources[r["table"]], r["line"])
        s = span(r)
        require(key == tuple(sorted(names[x[col]] for col in ("id1", "id2"))) and
                held.isdisjoint(key) and x["passes_qc"] == x["euchromatic"] == "1" and
                float(x["snp_per_cm"]) >= 150 and x["ch"] == r["chrom"] and
                all(r[k + "_bp"] == x[k + "_bp"] and
                    r[k + "_cm"] == positions[x["ch"], x[k + "_bp"]] for k in ("start", "end")) and
                abs(s.length - Decimal(x["length_cm"])) <= Decimal("0.0051") and
                s.length >= 8 and r["role"] == ("primary" if s.length >= 12 else "short"),
                "Akbari imputed interval " + str(n))
        if r["table"].startswith("stage2_"):
            require(r["markers"] == x["raw2x_in_n"] and
                    all(int(x["raw2x_in_" + k + "n"]) > 0 and
                        0 <= float(x["raw2x_in_" + k + "ibs0"]) < float(x["raw2x_out_" + k + "ibs0"])
                        for k in ("", "tv_")), "Akbari internal read support")
        else:
            require(r["markers"] == x["raw2m_in_n"] and
                    min(float(x["gp99_1"]), float(x["gp99_2"])) >= 0.70 and
                    int(x["raw2m_tv_n"]) > 0 and int(x["raw2m_in_n"]) > 0 and
                    all(0 <= float(x[k]) <= 0.78 for k in ("raw2m_ratio", "raw2m_tv_ratio")),
                    "Akbari follow-up read support")
        yield (Link(*key, s, "akbari_se/intervals.tsv/" + str(n)), r["role"],
               [SE + "intervals.tsv", str(n)], [SE + r["table"], r["line"]])


def attach(panel, pairs, read, check, review):
    """Keep prior failures searchable. A dependent replay supplies no independent support."""
    roster = read(CAP + "people.tsv")
    members = {r["genetic_id"] for r in roster}
    names = {r["source_master_id"]: r["genetic_id"] for r in roster}
    holds = {pair(r) for r in read(CAP + "identity.tsv")}
    held = {w for k in holds for w in k}
    require(len(holds) == 8 and len(held) == 13 and
            all(pairs[k]["status"] == "held" for k in holds), "Akbari holds")
    actual = {link: panel.link_maps[link] for link in panel.links
              if members.intersection((link.a, link.b))}
    expected, groups, pending = {}, defaultdict(list), {}
    priors = {}

    # The follow-up names the cleaned observed assay. Keep that spelling in the
    # interval table and bind only the two reviewed prior comparisons by master.
    aliases = {"SB605.SG_clean": "SB605.SG", "SB676.SG_clean": "SB676.SG"}
    for assay, who in aliases.items():
        require(panel.people[who]["master_id"] == assay.split(".")[0], "Norwich assay identity")

    def prior(key, name, outcome, ref):
        require(set(key) <= panel.people.keys(), "Unbound Akbari comparison")
        if key not in pairs:
            priors.setdefault((key, name), dict(kind="prior", a=key[0], b=key[1], test=name,
                                                outcome=outcome, source=ref))

    shared = read(CAP + "shared.tsv")
    for r in read(CAP + "leads.tsv"):
        key = pair(r)
        line = r["source_line_1based"]
        require(pair(cited(shared, line)) == key and held.isdisjoint(key), "Akbari lead")
        if not pairs[key]["links"]:
            pending[key] = ([CAP + "shared.tsv", line],
                            "Three observed screens agree. No qualifying interval in this release.")
    for map_id, measurements in ((OBSERVED, observed(read, held, members)),
                                 (IMPUTED, imputed(read, held, names))):
        for link, action, ref, test in measurements:
            key = link.a, link.b
            if action == "short":
                canonical = tuple(sorted(aliases.get(w, w) for w in key))
                require(all(names[aliases[w]] == w for w in key if w in aliases), "Norwich prior")
                prior(canonical, "akbari-imputed", "below_12cm", ref)
            elif action == "map_review":
                require(not pairs[key]["links"], "Akbari map conflict")
                pending[key] = (ref, "Existing Armenian links use a different map. Coordinates kept for review.")
            else:
                expected[link] = map_id
                groups[key].append((ref, test, map_id))
    require(actual == expected and len(actual) == 610 and len(groups) == 55 and
            len(pending) == 1396, "Akbari measured evidence or map mismatch")
    for key, (source, reason) in pending.items():
        review(pairs[key], source, reason)
    for key, group in groups.items():
        ref, test, map_id = group[0]
        observed_map = map_id == OBSERVED
        protocol = "akbari-capture" if observed_map else "akbari-ancibd"
        detail = ("Four-way interval with all-site and transversion peer controls" if observed_map
                  else "Imputed interval with all-site and transversion read support")
        row = pairs[key]
        check(row, "akbari-screen", "screen", test, detail, protocol=protocol)
        check(row, "akbari-replay", "replay", ref,
              f"Verified source coordinates and numerical criteria for {len(group)} interval(s)",
              depends=("akbari-screen",), protocol=protocol)
        review(row, ref, "Dependent interval checks. Relationship and date remain unresolved.",
               "akbari-screen", ("akbari-replay",))

    for n, r in enumerate(read(CAP + "tests.tsv"), 2):
        if r["run"] == "southwest" and r["role"] == "lead":
            require(r["numerical_pass"] == "0", "Revisit southwest comparison")
            prior(pair(r), "akbari-southwest", "local_criteria_unmet", [CAP + "tests.tsv", str(n)])
    for n, r in enumerate(read(CAP + "carthage.tsv"), 2):
        if r["local_support"] == "0":
            prior((r["historical"], r["capture"]), "akbari-carthage",
                  "inconclusive_across_peer_sets", [CAP + "carthage.tsv", str(n)])
    for n, r in enumerate(read(SE + "oppositions.tsv"), 2):
        if (r["group"], r["span"], r["markers"]) == ("AC", "intersection", "all"):
            require(r["corroborated"] == "15", "Review chromosome 4 read oppositions")
            prior(tuple(sorted((names["I34375"], names["I26624"]))), "akbari-chr4",
                  "oppositions_across_full_intersection", [SE + "oppositions.tsv", str(n)])
    return list(priors.values())
