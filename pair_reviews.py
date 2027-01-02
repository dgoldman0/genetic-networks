"""Reconcile provenance and replay public pair decisions from archived tables."""
from collections import defaultdict
from hashlib import sha256

import akbari
import jewish_review
from regional_intervals import screen_owner
from schema_v1 import Span, decode, encode, number, require

POLICY = "pair-support-v1"
OUTPUT = "context/merged/validation.jsonl"
GLOBAL = "global_expansion_evidence"
DIPLOID = "seima_turbino_kotias_diploid"
STUDY66 = "study66_directed_pedigrees"
STUDY66_TRACK_B = "study66_track_b_evidence"
STUDY67 = "study67_unannotated_pedigrees"
STUDY71 = "west_eurasian_roots_evidence"
FAMILY = "study66_67_relationships"
REVIEW = f"context/{FAMILY}/review.tsv"


def pair(row):
    return tuple(sorted((row["a"], row["b"])))


def pair_ab(row):
    return tuple(sorted((row["pair_a"], row["pair_b"])))


def indexed(rows, key):
    result = {key(r): r for r in rows}
    require(len(result) == len(rows), "Repeated review key")
    return result


def check(row, name, test, source, detail, *, outcome="pass", depends=(), protocol=None, scope="pair"):
    if protocol is None:
        protocol = {
            "64": "study64-wave5",
            "65": "study65-tatarka",
            "66": "study66-module-a1",
            "66b": "study66-track-b",
            "67": "study67-unannotated-pedigrees",
            "71": "study71-west-eurasian-roots",
        }[name.split("-")[0]]
    row["checks"].append(dict(id=name, test=test, scope=scope, source=source, detail=detail,
                              protocol=protocol,
                              version="1", outcome=outcome, depends=list(depends), libraries=None))


def review(row, source, reason, primary=None, used=(), required=()):
    row["status"] = "retained" if primary else "review"
    row["review"] = dict(source=source, reason=reason, primary=primary, used=list(used),
                         required=list(required), independent=None, supersedes=None)


def wave5(pairs, tracts, read):
    """Reapply the numeric screen to saved summaries. Never infer checks from prose."""
    folder = "context/" + GLOBAL + "/"
    decision, screen, local = [folder + f + ".tsv" for f in
                               ("final_disposition", "stage2_global_summary", "local_sensitivity_summary")]
    ledger = indexed(read(decision), pair)
    global_rows = indexed(read(screen), pair)
    pools = defaultdict(dict)
    for r in read(local):
        group = pools[pair(r)]
        require(r["local_pool"] not in group and r["pool_mode"] in {"non_minus", "all_udg"},
                "Repeated or unknown Wave 5 pool")
        group[r["local_pool"]] = r
    require(ledger.keys() == global_rows.keys() and pools.keys() <= ledger.keys(), "Wave 5 result coverage")
    require(set(tracts) == {k for k, r in ledger.items() if r["disposition"] == "promoted_measured_link"},
            "Wave 5 promotion mismatch")

    def positive(r):
        return (number(r["total_4way_12cm"]) >= 12 and int(r["zero_null_tracts_all"]) > 0
                and int(r["zero_null_tracts_tv"]) > 0)

    priors = []
    for key, result in sorted(ledger.items()):
        disposition = result["disposition"]
        source = [decision, encode(key)]
        g = global_rows[key]
        require(number(result["global_4way_cm"]) == number(g["total_4way_cm"]), "Wave 5 global result")
        if key not in pairs:
            require(disposition in {"excluded_founder_drift", "excluded_local_peer_collapse", "null_global_0cm"},
                    "Unregistered Wave 5 decision")
            priors.append(dict(kind="prior", a=key[0], b=key[1], test="study64-wave5",
                               outcome=disposition, source=source))
            continue
        row = pairs[key]
        if disposition == "hold_emitted":
            require(row["status"] == "held", "Missing Wave 5 hold")
            continue
        if key not in tracts:
            outcome = {"null_global_0cm": "no_hit", "excluded_founder_drift": "fail",
                       "excluded_local_peer_collapse": "fail", "withheld_arm_only_recorded": "inconclusive",
                       "withheld_arm_only_lead": "inconclusive"}.get(disposition)
            require(outcome and row["status"] != "held", "Unknown Wave 5 disposition")
            check(row, "64-screen", "screen", source, disposition, outcome=outcome)
            review(row, source, "Earlier arm retained for review after " + disposition)
            continue

        group = pools[key]
        chosen = group[result["canonical_local_pool"]]
        modes = {p["pool_mode"] for p in group.values()} | {"non_minus"}
        require(positive(g) and positive(chosen) and
                {p["pool_mode"] for p in group.values() if positive(p)} == modes and
                number(chosen["total_4way_12cm"]) == number(result["local_4way_12cm"]) and
                int(result["local_zero_null_tracts"]) == len(tracts[key]) and
                all(span.length >= 12 for span in tracts[key]), f"Wave 5 screen mismatch {key}")
        check(row, "64-screen", "screen", [screen, encode(key)],
              "Global four-way screen with both null comparisons")
        check(row, "64-replay", "replay", source, "Replayed pair decision from global and regional summaries",
              depends=["64-screen"])
        for pool, obs in sorted(group.items()):
            check(row, "64-pool-" + pool, "background", [local, encode([*key, pool])],
                  "Regional result in " + pool, depends=["64-screen"],
                  outcome="pass" if positive(obs) else "fail")
        # Regional pools already determine the primary decision. Only distinct
        # secondary marker and chromosome diagnostics may qualify for V2.
        ref = [local, encode([*key, chosen["local_pool"]])]
        balanced = (int(chosen["common_4way_sub_both6"]) == 6 and
                    all(chosen["gk_best_" + m].startswith("onlyAB_") and
                        number(chosen["gk_llr_" + m]) > 0 for m in ("all", "tv")))
        stable = chosen["loco_tv"] == "22/22"
        check(row, "64-markers", "markers", ref,
              "All and transversion kinship calls, substitution classes " + chosen["common_4way_sub_both6"] + "/6",
              depends=["64-screen"], outcome="pass" if balanced else "inconclusive")
        check(row, "64-omit", "chromosomes", ref, "Stable transversion call " + chosen["loco_tv"],
              depends=["64-screen"], outcome="pass" if stable else "inconclusive")
        diagnostics = ["64-markers", "64-omit"]
        review(row, source, "Regional screen reproduced. Full class coverage and chromosome stability "
               "are required for the robustness tier.", "64-screen", ["64-replay", *diagnostics], diagnostics)
    return priors


def tatarka(pairs, tracts, read):
    """Verify the reviewed diploid contrasts, keeping shared-read checks dependent."""
    prefix = "context/" + DIPLOID + "/lead1_stage3_"
    provenance, quality, summary, raw = [prefix + f + ".tsv" for f in
                                       ("provenance", "bam_imputation_qc", "pair_summary", "raw_bam_verification")]
    samples = indexed(read(provenance), lambda r: r["sample_id"])
    qc = indexed(read(quality), lambda r: r["sample_id"])
    require(len({r["genetic_id"] for r in samples.values()}) == len(samples), "Ambiguous Tatarka identity")

    def key_for(r):
        a, b = r["pair"].split(" x ")
        return tuple(sorted((samples[a]["genetic_id"], samples[b]["genetic_id"])))

    contrasts = indexed(read(summary), key_for)
    counts = indexed(read(raw), lambda r: (key_for(r), r["region"]))
    # The control falls below the imputation floor. Reconcile its comparison
    # with the raw measurements on each qualifying tract.
    control = contrasts[key_for({"pair": "I20528 x I32545"})]
    ceiling = number(control["ancibd_sum12_cm"])
    controls = [r for r in read(prefix+"negctrl_raw_verification.tsv")
                if r["pair"] == control["pair"] and number(r["len_cm"]) >= 12]
    require(control["category"] == "negctrl" and
            len(controls) == int(control["ancibd_n_ge12"]) > 0 and
            len({(r["chrom"], r["start_cm"], r["end_cm"]) for r in controls}) == len(controls)
            and abs(sum(number(r["len_cm"]) for r in controls) - ceiling) <= number("0.01") * len(controls)
            and all(number(r["snps_per_cm"]) >= 220 and int(r["raw_n_tv"]) > 0
                    and number(r["raw_R_tv"]) < number(r["gw_R_tv"]) for r in controls),
            "Study 65 comparison background")
    deme, = [r for r in read("context/"+DIPLOID+"/stage3_small_deme_ne_calibration.tsv")
             if r["lead"] == "lead1" and r["group"] == "Tatarka_Hill_4ind"]
    expected = number(deme["exp_4pair_sum12_cm"])
    for key, spans in tracts.items():
        row = pairs[key]
        obs = contrasts[key]
        source = [summary, obs["pair"]]
        by_id = {samples[x]["genetic_id"]: x for x in obs["pair"].split(" x ")}
        ids = [by_id[x] for x in key]
        runs = [samples[x]["run_accession"] for x in ids]
        require(all(runs) and runs[0] != runs[1] and
                all(qc[x]["genetic_id"] == samples[x]["genetic_id"] and qc[x]["build"] == "GRCh37"
                    and qc[x]["passes_ancibd_chr3_70pct"] == "True"
                    and number(qc[x]["chr3_gp99_frac"]) >= number("0.70")
                    and number(qc[x]["raw_bam_tv_conc"]) >= number("0.985")
                    and number(qc[x]["gp99_aadr_tv_conc"]) >= number("0.999") for x in ids),
                "Study 65 identity or quality mismatch")
        total = number(obs["ancibd_sum12_cm"])
        require(len(spans) == int(obs["ancibd_n_ge12"]) and all(s.length >= 12 for s in spans)
                and abs(sum(s.length for s in spans) - total) <= number("0.01") * len(spans)
                and total > 3 * ceiling and total > expected > 0, "Study 65 diploid decision")
        inside, outside = (counts[key, region] for region in ("INSIDE_GE8", "OUTSIDE"))
        require(all(int(r["n_tv"]) > 0 for r in (inside, outside)) and
                all(number(inside[c]) < number(outside[c]) for c in ("raw_R_tv", "raw_R_all")),
                "Study 65 raw-read contrast")
        prior = row["review"]
        if prior and prior["primary"]:
            check(row, "65-diploid", "diploid", source, "Tatarka diploid contrast above three times the control",
                  depends=[prior["primary"]])
            prior["used"].append("65-diploid")
            prior["reason"] += " Diploid corroboration reuses the same people. Library independence is unknown."
            primary = "65-diploid"
        else:
            require(row["status"] != "held" and (not prior or
                    all(c["outcome"] == "inconclusive" for c in row["checks"])), "Study 65 conflict")
            primary = "65-screen"
            check(row, primary, "screen", source, "Tatarka diploid contrast")
            check(row, "65-replay", "replay", [summary, control["pair"]],
                  "Replayed the threefold control contrast and tract count", depends=[primary])
            review(row, source, "The earlier screen was inconclusive across peer groups. The diploid result "
                   "exceeds three times the study control. No independent replication is established.",
                   primary, ["65-replay"])
            if prior:
                row["review"]["supersedes"] = prior["source"]
        check(row, "65-reads", "raw", [raw, obs["pair"]],
              "Lower inside mismatch on both marker sets for runs " + " and ".join(runs),
              depends=[primary])


def study66(pairs, exported_arms, read):
    """Replay Study 66 Module A1 relationship and parental-direction audits without altering pair tiers."""
    folder = "context/" + STUDY66 + "/"
    disp_path = folder + "module_a1_final_disposition.tsv"
    glob_path = folder + "phase2a_first_degree_global.tsv"
    roh_path = folder + "phase2a_roh_masked_review.tsv"
    comp_path = folder + "phase2a_explicit_comparisons.tsv"
    opp_path = folder + "phase2a_oppsex_role_audit.tsv"
    targ_path = folder + "phase2a_targeted_checks.tsv"
    ss_path = folder + "samesex_graph_orientation.tsv"

    disp = indexed(read(disp_path), pair_ab)
    glob_all = read(glob_path)
    sib_ctrls = [r for r in glob_all if r["pair_kind"] == "sibling_control"]
    glob_pc = indexed([r for r in glob_all if r["pair_kind"] == "audited_pc"], pair_ab)
    roh = indexed(read(roh_path), pair_ab)
    comps = read(comp_path)
    opp_rows = read(opp_path)
    targ_rows = read(targ_path)
    ss_rows = indexed(read(ss_path), pair_ab)

    require(len(sib_ctrls) >= 20 and all(r["autosomal_verdict"] == "SIBLINGS_SUPPORTED_WITH_IBD2" for r in sib_ctrls),
            "Study 66 sibling positive controls")
    require(disp.keys() == glob_pc.keys() and roh.keys() <= disp.keys() and ss_rows.keys() <= disp.keys(),
            "Study 66 table coverage mismatch")
    neg_ctrls = [r for r in targ_rows if r["group"] == "NEG_CTRL"]
    require(len(neg_ctrls) >= 3 and all(r["status"] != "stable_preference" for r in neg_ctrls),
            "Study 66 unconfounded negative controls")

    promoted_keys = {k for k, r in disp.items() if r["phase3_action"] == "PROMOTE_DIRECTED_PC"}
    require(set(exported_arms) == promoted_keys, "Study 66 promoted arm mismatch")

    # Verify exported directed arms match disposition + global marker counts and form a strict DAG
    children_of = defaultdict(list)
    parents_of = defaultdict(list)
    for k, arm in sorted(exported_arms.items()):
        d = disp[k]
        g = glob_pc[k]
        require(arm["evidence"] == "parent_child" and arm["parent"] == d["final_parent"]
                and arm["parent"] in k and int(arm["markers"]) == int(g["raw_ov_all"]),
                f"Study 66 exported arm mismatch {k}")
        p = d["final_parent"]
        c = d["final_child"]
        require({p, c} == set(k), f"Study 66 parent/child mismatch {k}")
        children_of[p].append(c)
        parents_of[c].append(p)
    require(all(len(ps) <= 2 for ps in parents_of.values()), "Study 66 >2 parents in exported DAG")
    color = {}
    for start in sorted(children_of):
        if color.get(start, 0) != 0:
            continue
        stack = [(start, 0)]
        while stack:
            node, idx = stack[-1]
            if idx == 0:
                color[node] = 1
            nbrs = children_of.get(node, ())
            if idx < len(nbrs):
                stack[-1] = (node, idx + 1)
                nxt = nbrs[idx]
                require(color.get(nxt, 0) != 1, f"Study 66 directed cycle at {node}->{nxt}")
                if color.get(nxt, 0) == 0:
                    stack.append((nxt, 0))
            else:
                color[node] = 2
                stack.pop()

    # Index explicit LOCO / oppsex / targeted checks by unordered pair present in people/pair
    loco_stable_pairs = set()
    for r in comps:
        if (r["status"] == "stable_preference" or
                (r["all_status"] == "single_preference" and r["tv_status"] == "single_preference"
                 and r["all_leaders"] == r["tv_leaders"] and r["all_loco_changes"] == "0")):
            ppl = [x.strip() for x in r["people"].split(",") if x.strip()]
            for i in range(len(ppl)):
                for j in range(i + 1, len(ppl)):
                    loco_stable_pairs.add(tuple(sorted((ppl[i], ppl[j]))))
    for r in opp_rows:
        if r["status"] == "stable_preference":
            loco_stable_pairs.add(pair_ab(r))
    for r in targ_rows:
        if r["status"] in {"stable_preference", "chromosome_sensitive"}:
            ppl = [x.strip() for x in r["people"].split(",") if x.strip()]
            for i in range(len(ppl)):
                for j in range(i + 1, len(ppl)):
                    loco_stable_pairs.add(tuple(sorted((ppl[i], ppl[j]))))

    priors = []
    for k, d in sorted(disp.items()):
        g = glob_pc[k]
        atier = d["autosomal_tier"]
        action = d["phase3_action"]
        rel_src = [glob_path, encode(k)]
        if atier == "VERIFIED_PC_GLOBAL_STRONG":
            require(g["autosomal_verdict"] == "PC_SUPPORTED_STRONG_BOTH"
                    and g["all_favored"] == "parent_child" and g["tv_favored"] == "parent_child"
                    and g["all_strength"] == "strong" and g["tv_strength"] == "strong",
                    f"Study 66 global strong mismatch {k}")
            rel_outcome = "pass"
            rel_detail = (f"Global 0.4.0 parent-child strong on all ({g['all_delta']}) and tv ({g['tv_delta']}); "
                          f"raw_ov_all={g['raw_ov_all']}, raw_ov_tv={g['raw_ov_tv']}")
        elif atier == "VERIFIED_PC_ROH_MASKED_STRONG":
            rm = roh[k]
            require(rm["masked_all_favored"] == "parent_child" and rm["masked_tv_favored"] == "parent_child"
                    and rm["masked_all_strength"] == "strong" and rm["masked_tv_strength"] == "strong",
                    f"Study 66 ROH-masked mismatch {k}")
            rel_src = [roh_path, encode(k)]
            rel_outcome = "pass"
            rel_detail = (f"Official hapROH --roh masked 0.4.0 parent-child strong "
                          f"(all {rm['masked_all_delta']}, tv {rm['masked_tv_delta']})")
        elif atier == "VERIFIED_PC_KFJ_TRIO_LOCO":
            require("unstable_prediction" in g["autosomal_verdict"] and k in loco_stable_pairs,
                    f"Study 66 KFJ LOCO mismatch {k}")
            rel_src = [disp_path, encode(k)]
            rel_outcome = "pass"
            rel_detail = "Dense-family KFJ 22-chr LOCO pedigree comparison supports parent-child: " + d["autosomal_evidence"]
        elif atier == "VERIFIED_PC_TRIO_LOCO_PLUS_ALL_STRONG":
            require(g["all_favored"] == "parent_child" and g["all_strength"] == "strong" and k in loco_stable_pairs,
                    f"Study 66 trio+all strong mismatch {k}")
            rel_src = [disp_path, encode(k)]
            rel_outcome = "pass"
            rel_detail = "All-SNP strong plus 22-chr LOCO pedigree supports parent-child: " + d["autosomal_evidence"]
        elif atier == "VERIFIED_PC_LOW_TV_OR_WEAK":
            rel_outcome = "sparse"
            rel_detail = "Low-TV or weak autosomal parent-child support withheld from strict promotion: " + d["autosomal_evidence"]
        elif atier == "REJECTED_NON_PC_DEG2_GRANDPARENT":
            require(g["autosomal_verdict"] == "NON_PC_HIGH_IBD0_NO_IBD2_DEG2_CANDIDATE"
                    and number(g["all_delta"]) > 0 and number(g["tv_delta"]) > 0,
                    f"Study 66 non-PC deg2 mismatch {k}")
            rel_outcome = "fail"
            rel_detail = (f"Autosomal 0.4.0 rejects parent-child (high IBD0, zero IBD2; 2nd-degree / grandparent "
                          f"mislabeled in AADR as 1.0d; all={g['all_delta']}, tv={g['tv_delta']})")
        elif atier == "REJECTED_NON_PC_DEG2_LOCAL_BASELINE":
            rm = roh[k]
            require(number(rm["masked_all_delta"]) > 0, f"Study 66 local baseline non-PC mismatch {k}")
            rel_src = [roh_path, encode(k)]
            rel_outcome = "fail"
            rel_detail = ("ROH-masked 0.4.0 and local-site mismatch baseline reject parent-child "
                          f"(2nd-degree mislabeled in AADR as 1.0d; masked_all={rm['masked_all_delta']})")
        elif atier == "BLOCKED_IDENTITY_HOLD":
            require(action == "BLOCKED_HOLD" and k in pairs and pairs[k]["status"] == "held",
                    f"Study 66 missing hold {k}")
            continue
        else:
            require(False, f"Unknown Study 66 autosomal tier {atier!r} for {k}")

        if k not in pairs:
            require(action in {"REJECT_NON_PC_AADR_ERROR", "PROMOTE_DIRECTED_PC_LOW_TV_CAVEAT"},
                    f"Unexpected absent Study 66 pair {k} ({action})")
            priors.append(dict(kind="prior", a=k[0], b=k[1], test="study66-module-a1",
                               outcome=action.lower(), source=[disp_path, encode(k)]))
            continue

        row = pairs[k]
        require(row["status"] != "held", f"Study 66 non-held decision on held pair {k}")
        check(row, "66-relationship", "screen", rel_src, rel_detail, outcome=rel_outcome, scope="relationship")
        if rel_outcome != "fail":
            if action in {"PROMOTE_DIRECTED_PC", "PROMOTE_DIRECTED_PC_LOW_TV_CAVEAT"}:
                require(d["final_parent"] in k and d["final_child"] in k and d["final_parent"] != d["final_child"],
                        f"Study 66 directed parent missing {k}")
                dir_outcome = "pass"
                dir_detail = (f"{d['final_parent']} -> {d['final_child']} "
                              f"({d['orientation_tier']}; {d['vs_aadr_order']})")
            else:
                dir_outcome = "inconclusive"
                dir_detail = f"Undirected parent-child retained pending review ({d['orientation_tier']})"
            check(row, "66-direction", "replay", [disp_path, encode(k)], dir_detail,
                  outcome=dir_outcome, depends=["66-relationship"], scope="direction")
    return priors


def study66_track_b(pairs, tracts, read):
    """Replay Study 66 Track B Stage-2 global + dual-pool local-peer decisions from archived tables."""
    folder = "context/" + STUDY66_TRACK_B + "/"
    decision, screen, local, local_tracts = [
        folder + f + ".tsv"
        for f in ("final_disposition", "stage2_global_summary", "local_sensitivity_summary", "local_sensitivity_tracts")
    ]
    ledger = indexed(read(decision), pair)
    global_rows = indexed(read(screen), pair)
    pools = defaultdict(dict)
    for r in read(local):
        group = pools[pair(r)]
        require(r["local_pool"] not in group and r["pool_mode"] in {"non_minus", "all_udg"},
                "Repeated or unknown Track B pool")
        group[r["local_pool"]] = r
    tracts_by_pool = defaultdict(list)
    for tr in read(local_tracts):
        if tr.get("source") != "4way_phmm":
            continue
        if number(tr["length_cm"]) < 12 or int(tr["null_le_pair_all"]) != 0 or int(tr["null_le_pair_tv"]) != 0:
            continue
        tracts_by_pool[(tr["local_pool"], pair(tr))].append(tr)
    require(ledger.keys() == global_rows.keys() and pools.keys() <= ledger.keys(), "Track B result coverage")
    require(set(tracts) == {k for k, r in ledger.items() if r["disposition"] == "promoted_measured_link"},
            "Track B promotion mismatch")

    def positive(r):
        return (number(r["total_4way_12cm"]) >= 12 and int(r["zero_null_tracts_all"]) > 0
                and int(r["zero_null_tracts_tv"]) > 0)

    priors = []
    for key, result in sorted(ledger.items()):
        disposition = result["disposition"]
        source = [decision, encode(key)]
        g = global_rows[key]
        require(number(result["global_4way_cm"]) == number(g["total_4way_cm"]), "Track B global result")
        if key not in pairs:
            require(disposition in {"null_global_0cm", "excluded_local_peer_collapse"},
                    "Unregistered Track B decision")
            priors.append(dict(kind="prior", a=key[0], b=key[1], test="study66-track-b",
                               outcome=disposition, source=source))
            continue
        row = pairs[key]
        if disposition == "control_already_surface_linked":
            group = pools[key]
            chosen = group[result["canonical_local_pool"]]
            require(positive(g) and positive(chosen), f"Track B control mismatch {key}")
            check(row, "66b-control", "screen", [local, encode([*key, chosen["local_pool"]])],
                  "Track B2 positive control corroborated on local peers (" + chosen["local_pool"] + ")")
            continue
        if key not in tracts:
            require(disposition in {"null_global_0cm", "excluded_local_peer_collapse"} and row["status"] != "held",
                    "Unknown Track B disposition")
            outcome = "no_hit" if disposition == "null_global_0cm" else "fail"
            check(row, "66b-screen", "screen", source, disposition, outcome=outcome)
            review(row, source, "Earlier arm retained for review after " + disposition)
            continue

        group = pools[key]
        chosen = group[result["canonical_local_pool"]]
        modes = {p["pool_mode"] for p in group.values()} | {"non_minus"}
        qual_tracts = tracts_by_pool[(chosen["local_pool"], key)]
        qual_sum = sum(number(t["end_cm"]) - number(t["start_cm"]) for t in qual_tracts)
        require(positive(g) and positive(chosen) and
                {p["pool_mode"] for p in group.values() if positive(p)} == modes and
                len(qual_tracts) == int(result["local_zero_null_tracts"]) == len(tracts[key]) and
                abs(qual_sum - number(result["local_4way_12cm_both0null"])) <= number("0.02") * len(qual_tracts) and
                all(span.length >= 12 for span in tracts[key]), f"Track B screen mismatch {key}")
        check(row, "66b-screen", "screen", [screen, encode(key)],
              "Global four-way screen with both null comparisons")
        check(row, "66b-replay", "replay", source, "Replayed pair decision from global, regional, and tract tables",
              depends=["66b-screen"])
        for pool, obs in sorted(group.items()):
            check(row, "66b-pool-" + pool, "background", [local, encode([*key, pool])],
                  "Regional result in " + pool, depends=["66b-screen"],
                  outcome="pass" if positive(obs) else "fail")
        ref = [local, encode([*key, chosen["local_pool"]])]
        balanced = (int(chosen["common_4way_sub_both6"]) == 6 and
                    all(chosen["gk_best_" + m].startswith("onlyAB_") and
                        number(chosen["gk_llr_" + m]) > 0 for m in ("all", "tv")))
        stable = chosen["loco_tv"] == "22/22"
        check(row, "66b-markers", "markers", ref,
              "All and transversion kinship calls, substitution classes " + chosen["common_4way_sub_both6"] + "/6",
              depends=["66b-screen"], outcome="pass" if balanced else "inconclusive")
        check(row, "66b-omit", "chromosomes", ref, "Stable transversion call " + chosen["loco_tv"],
              depends=["66b-screen"], outcome="pass" if stable else "inconclusive")
        diagnostics = ["66b-markers", "66b-omit"]
        review(row, source, "Regional screen reproduced. Full class coverage and chromosome stability "
               "are required for the robustness tier.", "66b-screen", ["66b-replay", *diagnostics], diagnostics)
    return priors


def study67(pairs, exported_arms, read):
    """Replay Study 67 atlas-wide unannotated first-degree pedigree reconstruction & forensic audits."""
    folder = "context/" + STUDY67 + "/"
    disp_path = folder + "study67_verified_pc_disposition.tsv"
    sibs_path = folder + "study67_verified_full_siblings.tsv"
    anom_path = folder + "study67_forensic_anomalies.tsv"
    g41_path = folder + "phase2_global41_first_degree.tsv"
    tb43_path = folder + "phase2_trackb43_first_degree.tsv"
    roh_path = folder + "phase3_global41_roh_masked_review.tsv"

    pair_ab = lambda r: tuple(sorted((r["pair_a"], r["pair_b"])))
    disp = indexed(read(disp_path), pair_ab)
    sibs = indexed(read(sibs_path), pair_ab)
    anoms = read(anom_path)
    g41 = read(g41_path)
    tb43 = read(tb43_path)
    roh = indexed(read(roh_path), pair_ab)

    # Calibration controls: 56/56 clean separation across global41 (24 PC + 24 SIB) and trackb43 (4 PC + 4 SIB)
    pc_c41 = [r for r in g41 if r["queue_category"] == "CALIB_PC_CTRL"]
    sib_c41 = [r for r in g41 if r["queue_category"] == "CALIB_SIB_CTRL"]
    pc_c43 = [r for r in tb43 if r["queue_category"] == "CALIB_PC_CTRL"]
    sib_c43 = [r for r in tb43 if r["queue_category"] == "CALIB_SIB_CTRL"]
    require(len(pc_c41) == 24 and all(number(r["all_delta"]) < number("-2.3") and number(r["tv_delta"]) < number("-2.3") for r in pc_c41)
            and len(sib_c41) == 24 and all(r["autosomal_verdict"] == "SIBLINGS_SUPPORTED_WITH_IBD2" for r in sib_c41)
            and len(pc_c43) == 4 and all(r["autosomal_verdict"] == "PC_SUPPORTED_STRONG_BOTH" for r in pc_c43)
            and len(sib_c43) == 4 and all(r["autosomal_verdict"] == "SIBLINGS_SUPPORTED_WITH_IBD2" for r in sib_c43),
            "Study 67 calibration controls")

    flips = [k for k, r in roh.items()
             if r["masked_verdict"] == "PC_SUPPORTED_STRONG_BOTH" and r["original_verdict"] != "PC_SUPPORTED_STRONG_BOTH"]
    require(len(flips) == 9, "Study 67 hapROH masked flips mismatch")
    require(not (disp.keys() & sibs.keys()), "Study 67 PC/sibling overlap")

    promoted_keys = {k for k, r in disp.items() if r["phase5_action"] == "PROMOTE_DIRECTED_PC"}
    require(set(exported_arms) == promoted_keys, "Study 67 promoted arm mismatch")

    # Verify exported directed arms match disposition + marker counts and form a strict DAG
    children_of = defaultdict(list)
    parents_of = defaultdict(list)
    for k, arm in sorted(exported_arms.items()):
        d = disp[k]
        require(arm["evidence"] == "parent_child" and arm["parent"] == d["final_parent"]
                and arm["parent"] in k and int(arm["markers"]) == int(d["raw_ov_all"]),
                f"Study 67 exported arm mismatch {k}")
        p = d["final_parent"]
        c = d["final_child"]
        require({p, c} == set(k), f"Study 67 parent/child mismatch {k}")
        children_of[p].append(c)
        parents_of[c].append(p)
    require(all(len(ps) <= 2 for ps in parents_of.values()), "Study 67 >2 parents in exported DAG")
    color = {}
    for start in sorted(children_of):
        if color.get(start, 0) != 0:
            continue
        stack = [(start, 0)]
        while stack:
            node, idx = stack[-1]
            if idx == 0:
                color[node] = 1
            nbrs = children_of.get(node, ())
            if idx < len(nbrs):
                stack[-1] = (node, idx + 1)
                nxt = nbrs[idx]
                require(color.get(nxt, 0) != 1, f"Study 67 directed cycle at {node}->{nxt}")
                if color.get(nxt, 0) == 0:
                    stack.append((nxt, 0))
            else:
                color[node] = 2
                stack.pop()

    priors = []
    for k, d in sorted(disp.items()):
        acls = d["autosomal_class"]
        action = d["phase5_action"]
        if acls == "VERIFIED_PC_GLOBAL_STRONG":
            require(number(d["all_delta"]) < number("-2.3") and number(d["tv_delta"]) < number("-2.3"),
                    f"Study 67 global strong mismatch {k}")
            rel_src = [disp_path, encode(k)]
            rel_detail = (f"Global 0.4.0 parent-child strong on all ({d['all_delta']}) and tv ({d['tv_delta']}); "
                          f"raw_ov_all={d['raw_ov_all']}, raw_ov_tv={d['raw_ov_tv']}")
        elif acls == "VERIFIED_PC_ROH_MASKED":
            rm = roh[k]
            require(rm["masked_verdict"] == "PC_SUPPORTED_STRONG_BOTH", f"Study 67 ROH-masked mismatch {k}")
            rel_src = [roh_path, encode(k)]
            rel_detail = (f"Official hapROH --roh masked 0.4.0 parent-child strong "
                          f"(all {rm['masked_all_delta']}, tv {rm['masked_tv_delta']})")
        elif acls == "VERIFIED_PC_LOCO_RESOLVED":
            require("loco_hold_pc" in d["autosomal_evidence"], f"Study 67 LOCO hold mismatch {k}")
            rel_src = [disp_path, encode(k)]
            rel_detail = "22-chr LOCO pedigree comparison resolves parent-child hold: " + d["autosomal_evidence"]
        elif acls == "VERIFIED_PC_TV_STRONG":
            require(number(d["tv_delta"]) < number("-2.3"), f"Study 67 TV strong mismatch {k}")
            rel_src = [disp_path, encode(k)]
            rel_detail = f"Transversion-strong 0.4.0 parent-child (tv={d['tv_delta']}, all={d['all_delta']})"
        else:
            require(False, f"Unknown Study 67 autosomal class {acls!r} for {k}")

        if k not in pairs:
            priors.append(dict(kind="prior", a=k[0], b=k[1], test="study67-unannotated-pedigrees",
                               outcome=action.lower(), source=[disp_path, encode(k)]))
            continue
        row = pairs[k]
        require(row["status"] != "held", f"Study 67 verified PC on held pair {k}")
        check(row, "67-relationship", "screen", rel_src, rel_detail, outcome="pass", scope="relationship")
        if action in {"PROMOTE_DIRECTED_PC", "PROMOTE_DIRECTED_PC_LOW_TV_CAVEAT"}:
            require(d["final_parent"] in k and d["final_child"] in k and d["final_parent"] != d["final_child"],
                    f"Study 67 directed parent missing {k}")
            dir_outcome = "pass"
            dir_detail = f"{d['final_parent']} -> {d['final_child']} ({d['orientation_tier']})"
        else:
            dir_outcome = "inconclusive"
            dir_detail = f"Undirected or held verified parent-child ({action}; {d['orientation_tier']})"
        check(row, "67-direction", "replay", [disp_path, encode(k)], dir_detail,
              outcome=dir_outcome, depends=["67-relationship"], scope="direction")

    for k, s in sorted(sibs.items()):
        if s["source"] == "VERIFIED_FULL_SIB":
            require(number(s["all_mean_p2"]) >= number("0.15") and number(s["tv_mean_p2"]) >= number("0.15"),
                    f"Study 67 calibrated full-sibling threshold mismatch {k}")
            detail = (f"Calibrated IBD2 full siblings (all_delta={s['all_delta']}, tv_delta={s['tv_delta']}, "
                      f"p2={s['all_mean_p2']}/{s['tv_mean_p2']})")
        elif s["source"] == "VERIFIED_FULL_SIB_LOCO":
            detail = "22-chr LOCO pedigree comparison supports full siblings"
        else:
            require(False, f"Unknown Study 67 sibling source {s['source']!r} for {k}")
        if k not in pairs:
            priors.append(dict(kind="prior", a=k[0], b=k[1], test="study67-unannotated-pedigrees",
                               outcome="verified_full_sib", source=[sibs_path, encode(k)]))
            continue
        row = pairs[k]
        require(row["status"] != "held", f"Study 67 verified sibling on held pair {k}")
        check(row, "67-relationship", "screen", [sibs_path, encode(k)], detail,
              outcome="pass", scope="relationship")

    for a in anoms:
        if a["anomaly_class"] not in {"AADR_EXPLICIT_PC_REFUTED_AUTOSOMAL", "AADR_LABELED_SIBLING_REFUTED_AUTOSOMAL"}:
            continue
        k = pair_ab(a)
        detail = f"Autosomal audit weighs against AADR label '{a['aadr_label']}': {a['details']}"
        if k not in pairs:
            priors.append(dict(kind="prior", a=k[0], b=k[1], test="study67-unannotated-pedigrees",
                               outcome=a["anomaly_class"].lower(), source=[anom_path, encode(k)]))
            continue
        check(pairs[k], "67-aadr-audit", "screen", [anom_path, encode(k)], detail,
              outcome="fail", scope="relationship")
    return priors


def study71_west_eurasian_roots(pairs, tracts, read):
    """Replay Study 71 West Eurasian Ancient Roots Stage-2 global + local-peer decisions from archived tables."""
    folder = "context/" + STUDY71 + "/"
    decision, screen, local, local_tracts = [
        folder + f + ".tsv"
        for f in ("final_disposition", "stage2_global_summary", "local_sensitivity_summary", "local_sensitivity_tracts")
    ]
    ledger = indexed(read(decision), pair)
    global_rows = indexed(read(screen), pair)
    local_rows = indexed(read(local), pair)
    tracts_by_pool = defaultdict(list)
    for tr in read(local_tracts):
        if tr.get("source") != "4way_phmm":
            continue
        if number(tr["length_cm"]) < 12 or int(tr["null_le_pair_all"]) != 0 or int(tr["null_le_pair_tv"]) != 0:
            continue
        tracts_by_pool[(tr["local_pool"], pair(tr))].append(tr)
    require(ledger.keys() == global_rows.keys() == local_rows.keys(), "Study 71 result coverage")
    require(set(tracts) == {k for k, r in ledger.items() if r["disposition"] == "promoted_evidence_layer"},
            "Study 71 promotion mismatch")

    def positive(r):
        return (number(r["total_4way_12cm"]) >= 12 and int(r["zero_null_tracts_all"]) > 0
                and int(r["zero_null_tracts_tv"]) > 0)

    unpromoted_outcomes = {
        "null_no_12cm_4way": "no_hit",
        "collapsed_under_local_peers": "fail",
        "excluded_small_deme_up_or_bottleneck": "fail",
        "caveated_lead_withheld": "inconclusive",
        "genome_wide_sparse_lead_no_12cm_4way": "inconclusive",
        "audited_not_duplicate_sparse_lead": "inconclusive",
    }

    priors = []
    for key, result in sorted(ledger.items()):
        disposition = result["disposition"]
        source = [decision, encode(key)]
        g = global_rows[key]
        chosen = local_rows[key]
        require(chosen["local_pool"] == result["local_pool"], f"Study 71 pool mismatch {key}")
        require(abs(number(result["global_4way_12cm"]) - number(g["total_4way_12cm"])) <= number("0.01"),
                f"Study 71 global result mismatch {key}")
        require(abs(number(result["local_4way_12cm"]) - number(chosen["total_4way_12cm"])) <= number("0.01"),
                f"Study 71 local result mismatch {key}")
        if key not in pairs:
            require(disposition in unpromoted_outcomes, f"Unregistered Study 71 decision {key}: {disposition}")
            priors.append(dict(kind="prior", a=key[0], b=key[1], test="study71-west-eurasian-roots",
                               outcome=disposition, source=source))
            continue
        row = pairs[key]
        if key not in tracts:
            outcome = unpromoted_outcomes.get(disposition)
            require(outcome and row["status"] != "held", f"Unknown Study 71 disposition {key}: {disposition}")
            check(row, "71-screen", "screen", source, disposition, outcome=outcome)
            review(row, source, "Earlier arm retained for review after " + disposition)
            continue

        zn_tracts = tracts_by_pool[(chosen["local_pool"], key)]
        require(len(zn_tracts) == int(result["local_zn_tracts"]), f"Study 71 zero-null tract count mismatch {key}")
        if int(result["promoted_tracts"]) < len(zn_tracts):
            qual_tracts = [t for t in zn_tracts if int(t["sub_both_6"]) >= 5]
        else:
            qual_tracts = zn_tracts
        qual_sum = sum(number(t["end_cm"]) - number(t["start_cm"]) for t in qual_tracts)
        require(positive(g) and positive(chosen) and
                len(qual_tracts) == int(result["promoted_tracts"]) == len(tracts[key]) and
                abs(qual_sum - number(result["promoted_cm"])) <= number("0.02") * len(qual_tracts) and
                all(span.length >= 12 for span in tracts[key]), f"Study 71 screen mismatch {key}")
        check(row, "71-screen", "screen", [screen, encode(key)],
              "Global four-way screen with both null comparisons")
        check(row, "71-replay", "replay", source,
              "Replayed pair decision from global, regional, and tract tables",
              depends=["71-screen"])
        pool = chosen["local_pool"]
        ref = [local, encode([*key, pool])]
        check(row, "71-pool-" + pool, "background", ref,
              "Regional ancestry-matched result in " + pool, depends=["71-screen"],
              outcome="pass")
        balanced = (int(chosen["common_4way_sub_both6"]) == 6 and
                    all(chosen["gk_best_" + m].startswith("onlyAB_") and
                        number(chosen["gk_llr_" + m]) > 0 for m in ("all", "tv")))
        stable = chosen["loco_tv"] == "22/22"
        check(row, "71-markers", "markers", ref,
              "All and transversion kinship calls, substitution classes " + chosen["common_4way_sub_both6"] + "/6",
              depends=["71-screen"], outcome="pass" if balanced else "inconclusive")
        check(row, "71-omit", "chromosomes", ref, "Stable transversion call " + chosen["loco_tv"],
              depends=["71-screen"], outcome="pass" if stable else "inconclusive")
        diagnostics = ["71-markers", "71-omit"]
        review(row, source, "Regional screen reproduced. Full class coverage and chromosome stability "
               "are required for the robustness tier.", "71-screen", ["71-replay", *diagnostics], diagnostics)
    return priors


def regional_windows(pairs, links, regions, paths, read):
    """Check the accepted intervals after check_intervals has resolved study IDs and gates."""
    groups = defaultdict(list)
    for link in links:
        parts = link.ref.split("/")
        if (len(parts) == 4 and screen_owner(parts[0]) in regions and
                parts[1] in {"main_windows.tsv", "tv_only_windows.tsv"}):
            name, filename, a, b = parts
            groups[screen_owner(name), filename].append((tuple(sorted((a, b))), link))
    for (name, filename), observations in sorted(groups.items()):
        windows = f"context/{name}/{filename}"
        leads = windows.replace("_windows.tsv", "_leads.tsv")
        if leads not in paths or windows not in paths:
            continue
        candidates = defaultdict(list)
        for r in read(leads):
            candidates[pair(r)].append(r)
        intervals = indexed(read(windows), pair)
        full = filename == "main_windows.tsv"
        protocol = "regional-main" if full else "regional-tv-only"
        for ids, link in observations:
            row = pairs[tuple(sorted((link.a, link.b)))]
            if row["status"] != "unassessed" or len(candidates[ids]) != 1:
                continue
            r, w = candidates[ids][0], intervals[ids]
            votes = r.get("priority_votes_fwd")
            if (r["trigger"] != "1" or r["joint"] != "1" or votes in (None, "", "NA")
                    or int(votes) < 11 or r["priority_window_fwd"] != w["window"]
                    or w["both_alleles_excess"] != "1"
                    or any(number(w[m+"_observed"]) >= number(w[m+"_expected"])
                           for m in (("all", "tv") if full else ("tv",)))):
                continue
            chrom, start, end = w["window"].split(":")
            require(Span.parse([int(chrom), int(w["start_bp"]), int(w["end_bp"]), start, end])
                    == link.span and link.span.length == 12, "Regional review interval mismatch")
            source = [windows, encode(ids)]
            check(row, "regional-screen", "screen", [leads, encode(ids)],
                  f"Joint screen, {votes} votes for {w['window']}", protocol=protocol)
            if "priority_votes_rev" not in r and "priority_window_rev" not in r:
                review(row, source, "Accepted regional window. No reverse schedule in the archive.",
                       "regional-screen")
                continue
            match = r.get("priority_votes_rev") == votes and r.get("priority_window_rev") == w["window"]
            check(row, "regional-replay", "replay", [leads, encode(ids)],
                  "Reverse schedule votes and selected window", protocol=protocol,
                  outcome="pass" if match else "inconclusive", depends=["regional-screen"])
            if match:
                review(row, source, "Both schedules select the measured interval with identical votes.",
                       "regional-screen", ["regional-replay"])
            else:
                review(row, source, "The reverse schedule does not confirm the forward result.")


def build(panel, pedigrees, files, manifest, table, regions):
    """Bind all observations before review. File references use immutable source rows."""
    records = [decode(line) for line in pedigrees.decode().splitlines()]
    artifacts, pairs = {}, {}
    paths = {r["file"]: r for r in manifest}

    def cite(path):
        r = paths[path]
        artifacts[path] = dict(sha256=r["sha256"], revision=r["revision"])

    def read(path):
        cite(path)
        return table(files[path])

    def entry(key):
        return pairs.setdefault(key, dict(kind="pair", a=key[0], b=key[1], status="unassessed",
                                          arm=None, links=[], sources=[], checks=[], review=None))

    for r in records:
        if r["kind"] == "arm":
            row = entry(pair(r))
            row["arm"] = r["source"]
            if r["evidence"] == "hold":
                row["status"] = "held"
    for link in panel.links:
        entry(tuple(sorted((link.a, link.b))))["links"].append(link.ref)

    main = {r["name"] for r in manifest if r["role"] == "main"}
    layers = {}
    layer_arms = {}
    for path, meta in sorted(paths.items()):
        if meta["role"] in {"main", "evidence"}:
            if meta["role"] == "evidence":
                layers[meta["name"]] = defaultdict(list)
                layer_arms[meta["name"]] = {}
        elif not (path.startswith("context/") and path.endswith("/pedigrees.jsonl") and
                  path.split("/")[1] in main):
            continue
        cite(path)
        for i, line in enumerate(files[path].decode().splitlines(), 1):
            if not line.strip():
                continue
            r = decode(line)
            if r["kind"] not in {"arm", "link"}:
                continue
            key = pair(r)
            require(key in pairs, f"Unbound pair source {path} {i}")
            pairs[key]["sources"].append([path, str(i)])
            if meta["role"] == "evidence":
                if r["kind"] == "link":
                    layers[meta["name"]][key].append(Span.parse(r["span"]))
                elif r["kind"] == "arm":
                    layer_arms[meta["name"]][key] = r

    priors = wave5(pairs, layers[GLOBAL], read) if GLOBAL in layers else []
    if DIPLOID in layers:
        tatarka(pairs, layers[DIPLOID], read)
    if STUDY66_TRACK_B in layers:
        priors.extend(study66_track_b(pairs, layers[STUDY66_TRACK_B], read))
    if STUDY71 in layers:
        priors.extend(study71_west_eurasian_roots(pairs, layers[STUDY71], read))
    regional_windows(pairs, panel.links, regions, paths, read)
    if STUDY66 in layers:
        priors.extend(study66(pairs, layer_arms[STUDY66], read))
    if STUDY67 in layers:
        priors.extend(study67(pairs, layer_arms[STUDY67], read))
    if FAMILY in layers:
        for d in read(REVIEW):
            k = pair(d)
            row = pairs[k]
            require(row["status"] != "held", f"Family review on identity hold {k}")
            pending = d["decision"] == "review"
            if pending:
                detail = ("Full-sibling call under review. A shared parent conflicts with "
                          + d["incompatible_parent_child_pairs"])
            else:
                detail = f"{d['relationship']} ({d['basis']})"
            check(row, "family-review", "replay", [REVIEW, encode(k)], detail,
                  scope="relationship", protocol="study66-67-family-review",
                  outcome="inconclusive" if pending or d["relationship"] == "unresolved" else "pass")
    if jewish_review.FILES & files.keys():
        priors.extend(jewish_review.attach(panel, pairs, read, check, files, cite))
    if "akbari" in main:
        priors.extend(akbari.attach(panel, pairs, read, check, review))
    header = dict(kind="validation", schema=1, policy=POLICY, release=panel.digest,
                  evidence_sha256=sha256(encode(records).encode()).hexdigest(),
                  state_sha256=None, artifacts=artifacts)
    result = [header]
    for _, row in sorted(pairs.items()):
        row["links"].sort()
        row["checks"].sort(key=lambda c: c["id"])
        require(row["sources"], "Missing pair provenance")
        result.append(row)
    return "".join(encode(r) + "\n" for r in result + priors).encode()
