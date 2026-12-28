"""Reconcile the Study 66/67 family decisions without changing any measured link."""
from collections import defaultdict
from hashlib import sha256

from pair_reviews import (FAMILY, REVIEW, STUDY66, STUDY67, indexed, pair, pair_ab)
from schema_v1 import decode, encode, number, require

RELATIONSHIPS = "context/merged/relationships.tsv"
INPUTS = f"context/{FAMILY}/inputs.tsv"
EARLIER = f"context/{STUDY66}/"
LATER = f"context/{STUDY67}/"
MATERNAL = "CORRUPTED_PUB_MATERNAL_MTDNA_CONFLICT"


# The study used a 13,955-person snapshot. The eight score and evidence
# files are needed for replay. The ninth input is a provenance reference.
INPUTS_SHA256 = "6ae253dfe7782cd73ac155b2217e729872afce2f63028b8e3e37834a0811a951"
PROFILE_INPUT = "66_historical_metadata_and_pedigrees/outputs/unified_historical_profiles.tsv"
LEDGERS = frozenset({
    EARLIER + "module_a1_final_disposition.tsv", EARLIER + "phase2a_first_degree_global.tsv",
    f"evidence/{STUDY66}.jsonl", f"evidence/{STUDY67}.jsonl",
    LATER + "study67_all_scored_first_degree.tsv", LATER + "study67_verified_pc_disposition.tsv",
    LATER + "study67_verified_full_siblings.tsv", LATER + "study67_forensic_anomalies.tsv",
})


def check_inputs(files, table):
    """Verify the nine original study references without consulting current union metadata."""
    require(sha256(files[INPUTS]).hexdigest() == INPUTS_SHA256, "Changed family review inputs")
    inputs = {r["path"]: r["sha256"] for r in table(files[INPUTS])}
    ledgers = [r for r in table(files["manifest.tsv"])
               if r["file"] in LEDGERS and r["repository"] == "adna-cross-site-kinship"]
    require(len(ledgers) == len(LEDGERS) and {r["file"] for r in ledgers} == LEDGERS
            and len(inputs) == len(LEDGERS) + 1 and PROFILE_INPUT in inputs
            and {r["path"]: r["sha256"] for r in ledgers} ==
                {path: value for path, value in inputs.items() if path != PROFILE_INPUT},
            "Changed family review inputs")
    return inputs[PROFILE_INPUT]


def decisions(files, table, parents, old):
    """Reconstruct accepted pairs and exceptions from the studies, including non-promotions."""
    def read(path):
        return table(files[path])

    earlier = indexed(read(EARLIER + "module_a1_final_disposition.tsv"), pair_ab)
    global66 = indexed([r for r in read(EARLIER + "phase2a_first_degree_global.tsv")
                        if r["pair_kind"] == "audited_pc"], pair_ab)
    later = indexed(read(LATER + "study67_verified_pc_disposition.tsv"), pair_ab)
    scores = indexed(read(LATER + "study67_all_scored_first_degree.tsv"), pair_ab)
    siblings = indexed(read(LATER + "study67_verified_full_siblings.tsv"), pair_ab)
    anomalies = read(LATER + "study67_forensic_anomalies.tsv")
    plan = {}

    def add(k, study, kind, basis, decision="accept", conflicts=()):
        require(k not in plan, f"Overlapping family decisions {k}")
        raw = (global66 if study == 66 else scores)[k]
        plan[k] = dict(a=k[0], b=k[1], study=str(study), relationship=kind, decision=decision,
                       basis=basis, incompatible_parent_child_pairs=",".join(sorted(conflicts)),
                       markers=raw["raw_ov_all"])

    for k, row in earlier.items():
        tier, action = row["autosomal_tier"], row["phase3_action"]
        if (tier == "VERIFIED_PC_GLOBAL_STRONG" and action in
                {"KEEP_UNDIRECTED_RECORDED", "KEEP_UNDIRECTED_OR_TIER2_REVIEW"}):
            require(old[k]["evidence"] == row["current_arm_evidence"], f"Changed prior parentage {k}")
            if old[k]["evidence"] != "parent_child":
                add(k, 66, "parent_child", tier)
        if action == "REJECT_NON_PC_AADR_ERROR" and k in old:
            require(old[k]["evidence"] == row["current_arm_evidence"] == "recorded",
                    f"Unexpected prior relationship {k}")
            require(tier in {"REJECTED_NON_PC_DEG2_GRANDPARENT", "REJECTED_NON_PC_DEG2_LOCAL_BASELINE"},
                    f"Unexpected second-degree review {k}")
            add(k, 66, "grandparent_grandchild" if tier.endswith("GRANDPARENT") else "second_degree",
                tier, "revise")
    for k, row in later.items():
        if row["phase5_action"] == "RETAIN_UNDIRECTED_VERIFIED_PC":
            require(row["orientation_tier"] == "VERIFIED_PC_UNORIENTED" and
                    row["autosomal_class"] == scores[k]["autosomal_class"], f"Changed direction review {k}")
            add(k, 67, "parent_child", row["autosomal_class"])
    for k, row in siblings.items():
        score = scores[k]
        require(row["source"] == score["autosomal_class"] and
                all(row[f] == score[f] for f in ("all_delta", "tv_delta", "all_mean_p2", "tv_mean_p2")),
                f"Changed sibling classification {k}")
        if row["source"] == "VERIFIED_FULL_SIB":
            require(min(number(score[f]) for f in ("adj_ratio_all", "adj_ratio_tv")) <= number("0.80"),
                    f"Sibling mismatch threshold {k}")
        else:
            require(row["source"] == "VERIFIED_FULL_SIB_LOCO" and
                    "loco_hold_sib" in score["autosomal_evidence"], f"Missing sibling trio {k}")
        conflicts = []
        for child, sibling in (k, k[::-1]):
            for p in parents[child] - parents[sibling]:
                other = tuple(sorted((p, sibling)))
                if scores.get(other, {}).get("autosomal_class") == "NON_PC_DEG2_OR_DISTANT":
                    conflicts.append("/".join(other))
        add(k, 67, "full_sibling", row["source"], "review" if conflicts else "accept", conflicts)

    flags = {}
    for row in anomalies:
        k = pair_ab(row)
        outcome = row["anomaly_class"]
        if outcome == "AADR_LABELED_SIBLING_REFUTED_AUTOSOMAL":
            basis = scores[k]["autosomal_class"]
            require(basis in {"NON_PC_DEG2_OR_DISTANT", "PC_LOW_TV_CAVEAT"} and
                    old[k]["evidence"] == "recorded", f"Missing refuted sibling record {k}")
            add(k, 67, "unresolved" if basis == "PC_LOW_TV_CAVEAT" else "second_degree_or_more_distant",
                basis, "revise")
        elif outcome == "AADR_EXPLICIT_PC_REFUTED_AUTOSOMAL":
            require(k in siblings, f"Missing replacement sibling record {k}")
        elif outcome == MATERNAL:
            d = later[k]
            p, c = d["final_parent"], d["final_child"]
            require(d["phase5_action"] == "PROMOTE_DIRECTED_PC" and p in parents[c]
                    and d["mt_compat"] == "conflict" and d["mt_a"] != d["mt_b"]
                    and d["sex_a" if d["pair_a"] == p else "sex_b"] == "F",
                    f"Invalid maternal conflict {k}")
            for side in ("a", "b"):
                who = d["pair_" + side]
                require(who not in flags and d["mt_" + side], f"Ambiguous maternal review {who}")
                flags[who] = (row["panel"], d["mt_" + side],
                              f"Study 67 maternal mtDNA conflict between {p} and {c}. "
                              "Both archive calls require review.")
    require(len(flags) == 16, "Incomplete maternal conflict review")
    return plan, flags


def apply(panel, raw, layer, files, table, tsv):
    """Only the reviewed layer can replace an equally ranked archive description."""
    records = [decode(s) for s in raw.decode().splitlines()]
    positions = {pair(r): i for i, r in enumerate(records) if r["kind"] == "arm"}
    old = {k: records[i] for k, i in positions.items()}
    parents = defaultdict(set)
    for (a, b), r in old.items():
        if r["evidence"] == "parent_child" and r["parent"] != "unknown":
            parents[b if r["parent"] == a else a].add(r["parent"])
    plan, flags = decisions(files, table, parents, old)
    require(indexed(table(files[REVIEW]), pair) == plan, "Family review decisions disagree with scores")
    active = {k for k, row in plan.items() if row["decision"] != "review"}
    checks = indexed(layer["checks"], lambda r: r["id"])
    require(not layer["links"] and {k for k, _ in layer["arms"]} == active
            and checks.keys() == {w for k in active for w in k}
            and all(r.get("master_id") == panel.people[w]["master_id"] and w not in panel.reserved
                    for w, r in checks.items()), "Family evidence or identity coverage")
    for k, r in layer["arms"]:
        d = plan[k]
        evidence = "parent_child" if d["relationship"] == "parent_child" else "recorded"
        require((r["a"], r["b"]) == k and r["evidence"] == evidence and r["parent"] == "unknown"
                and r["markers"] == int(d["markers"]) > 0 and
                r["source"] == f"Study {d['study']} {d['relationship']} ({d['basis']})",
                f"Unverified family arm {k}")
        row = dict(r, release=panel.digest, source=FAMILY + "/" + r["source"])
        if k in positions:
            require(old[k]["evidence"] in {"recorded", "screen_segment"}, f"Protected family arm {k}")
            records[positions[k]] = row
        else:
            require(d["decision"] == "accept", f"Unexpected new family arm {k}")
            records.append(row)
    # The portable reader recognizes recorded contacts and either parent-child direction.
    # Keep the exact relationship available independently of free-text source descriptions.
    relations = []
    for r in records:
        if r["kind"] != "arm":
            continue
        k = pair(r)
        if r["evidence"] != "parent_child" and k not in active:
            continue
        d = plan.get(k, {})
        relations.append(dict(release=panel.digest, a=k[0], b=k[1],
                              relationship=d.get("relationship", "parent_child"), parent=r["parent"],
                              decision=d.get("decision", "existing"), source=r["source"]))
    files[RELATIONSHIPS] = tsv(sorted(relations, key=pair))
    return "".join(encode(r) + "\n" for r in records).encode(), flags
