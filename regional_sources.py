"""Validate the reviewed regional panels using only portable files in this release."""
from collections import defaultdict
from decimal import Decimal
from schema_v1 import Panel, decode, require

from lead_replay import pair
from panel_registry import AdditionalLeads, PANELS, Screen, active_regions
from roster_reviews import SEVAN_ROOTS, TWINS


def _is_damage_restricted(gid):
    return "_d." in gid or gid.endswith("_d") or "_d_" in gid


def review_flags(spec, r, held_people):
    """Reproduce the source panel's review text, including approved shared profiles."""
    key = r["master_id"]
    rules = spec.roster
    if key in rules.reviews:
        return rules.reviews[key]
    items = [] if r["assessment"] in rules.accepted else [r["assessment"]]
    if spec.deep_time and _is_damage_restricted(r["genetic_id"]):
        items.append("damage-restricted fallback (tv-gated)")
    missing = ("", "..", "n/a") if spec.screen in (
        Screen.VIKING, Screen.PREHISTORIC, Screen.SURFACE) else ("", "..")
    if r["warnings"] not in missing:
        verbatim = rules.verbatim_external_warnings and r["source_dataset"] != "AADR_v66p1"
        items.append(r["warnings"] if verbatim else "archive warning")
    if key in held_people:
        items.append("identity hold on pairwise check")
    if key in rules.notes:
        items.append(rules.notes[key])
    items.extend(note for flag, note in rules.quality_notes if flag in r["qc_flags"])
    if (spec.screen == Screen.SURFACE or rules.duplicate_clusters) and r["dup_cluster"]:
        items.append(f"collapsed within-cohort duplicate cluster {r['dup_cluster']}")
    if spec.screen == Screen.SURFACE and "mt_discordant" in r["qc_flags"]:
        items.append("mt-discordant duplicate cluster")
    return ", ".join(items) or "none"


def identity_holds(spec, rows, master_ids):
    """Carpathian bridge people qualify by roster membership, including non-focal labels."""
    return {pair(r) for r in rows
            if r["status"] == "hold" and (
                (r["a"] in master_ids and r["b"] in master_ids) if spec.roster.include_bridges
                else r["group_a"] == r["group_b"] == "focal")}


def _surface_links(name, files, roster, table, *, deep_time=False):
    """Reconstruct strict within-site Study 64 / 66B / 71 surface links (Tier 1 main + Tier 2 tv_only rescue)."""
    base = f"context/{name}/"
    focal_ids = set(roster)
    ml = {pair(r): r for r in table(files[base + "main_leads.tsv"])
          if r["a"] in focal_ids and r["b"] in focal_ids}
    mw = {pair(r): r for r in table(files[base + "main_windows.tsv"])
          if r["a"] in focal_ids and r["b"] in focal_ids}
    tl = {pair(r): r for r in table(files[base + "tv_only_leads.tsv"])
          if r["a"] in focal_ids and r["b"] in focal_ids}
    tw = {pair(r): r for r in table(files[base + "tv_only_windows.tsv"])
          if r["a"] in focal_ids and r["b"] in focal_ids}
    comp_main, comp_tv, med_main, med_tv = set(), set(), {}, {}
    for r in table(files[base + "within_site_baselines.tsv"]):
        sk = (r["country"], r["site"])
        if int(r["main_compressed_lt_099"]):
            comp_main.add(sk)
        if int(r["tv_compressed_lt_099"]):
            comp_tv.add(sk)
        if r["main_median_ratio_all"] not in ("", "NA"):
            med_main[sk] = float(r["main_median_ratio_all"])
        if r["tv_only_median_ratio"] not in ("", "NA"):
            med_tv[sk] = float(r["tv_only_median_ratio"])

    def votes_ok(r):
        vf, vr = r["priority_votes_fwd"], r["priority_votes_rev"]
        return (vf not in ("NA", "", "-") and vf == vr
                and r["priority_window_fwd"] == r["priority_window_rev"]
                and int(vf) >= 11)

    def tv_ok_12cm(pk):
        rt, wt = tl.get(pk), tw.get(pk)
        return (rt is not None and wt is not None and votes_ok(rt)
                and wt["both_alleles_excess"] == "1"
                and Decimal(wt["tv_observed"]) < Decimal(wt["tv_expected"]))

    cs_trig = {u for pk, r in ml.items() if r["geo"] == "cross_site" and r["trigger"] == "1" for u in pk}

    def is_deep_paleo(pk):
        return int(roster[pk[0]]["mean_ce"]) < -10050 or int(roster[pk[1]]["mean_ce"]) < -10050

    def pocket_trips(pk, rv, rtv):
        pa, pb = roster[pk[0]], roster[pk[1]]
        if not (int(pa["mean_ce"]) < -6000 or int(pb["mean_ce"]) < -6000 or pk[0] in cs_trig or pk[1] in cs_trig):
            return False
        return not (rv <= 0.85 and rtv <= 0.85)

    expect, linked = {}, set()
    for pk, r in sorted(ml.items()):
        w = mw.get(pk)
        if not (w and r["geo"] == "within_site" and r["trigger"] == "1" and r["joint"] == "1"
                and votes_ok(r) and int(r["date_gap_yr"]) <= 100 and w["both_alleles_excess"] == "1"
                and Decimal(w["all_observed"]) < Decimal(w["all_expected"])
                and Decimal(w["tv_observed"]) < Decimal(w["tv_expected"])):
            continue
        pa = roster[pk[0]]
        sk = (pa["country"], pa["site"])
        both_near = (sk in comp_main and sk in comp_tv
                     and (float(r["ratio"]) > med_main.get(sk, 1.0) - 0.05
                          or float(r["ratio_tv"]) > med_tv.get(sk, 1.0) - 0.05))
        if deep_time and is_deep_paleo(pk):
            continue
        if deep_time and (_is_damage_restricted(pk[0]) or _is_damage_restricted(pk[1])) and not tv_ok_12cm(pk):
            continue
        if pocket_trips(pk, float(r["ratio"]), float(r["ratio_tv"])) or both_near:
            continue
        if sk in comp_main and not tv_ok_12cm(pk):
            continue
        require(roster[pk[0]]["site"] == roster[pk[1]]["site"], f"{name} surface link crosses site")
        c, x, y = w["window"].split(":")
        require(Decimal(x) >= 0 and Decimal(y) - Decimal(x) == 12, f"{name} window changed")
        expect[f"main_windows.tsv/{w['a']}/{w['b']}"] = (pk[0], pk[1], [int(c), int(w["start_bp"]), int(w["end_bp"]), x, y])
        linked.add(pk)
    for pk, rt in sorted(tl.items()):
        if pk in linked:
            continue
        rm, wt = ml.get(pk), tw.get(pk)
        pa = roster[pk[0]]
        sk = (pa["country"], pa["site"])
        main_q = (rm is None) or (rm["trigger"] == "1") or (rm["original"] == "quarantine")
        if not (wt and rt["geo"] == "within_site" and main_q and rt["trigger"] == "1"
                and rt["joint"] == "1" and rt["reproducible"] == "1" and votes_ok(rt)
                and int(rt["date_gap_yr"]) <= 100 and sk not in comp_tv
                and wt["both_alleles_excess"] == "1"
                and Decimal(wt["tv_observed"]) < Decimal(wt["tv_expected"])):
            continue
        if deep_time and is_deep_paleo(pk):
            continue
        if pocket_trips(pk, float(rt["ratio"]), float(rt["ratio_tv"])):
            continue
        require(roster[pk[0]]["site"] == roster[pk[1]]["site"], f"{name} surface tv_only link crosses site")
        c, x, y = wt["window"].split(":")
        require(Decimal(x) >= 0 and Decimal(y) - Decimal(x) == 12, f"{name} tv_only window changed")
        expect[f"tv_only_windows.tsv/{wt['a']}/{wt['b']}"] = (pk[0], pk[1], [int(c), int(wt["start_bp"]), int(wt["end_bp"]), x, y])
        linked.add(pk)
    return expect


def regional_rosters(files, main, approved, table):
    regions = active_regions(main)
    require(set(main) == {"jewish", "pacific", *regions}, "Review primary panel inventory")
    rosters, masters, specimens, shared = {}, {}, {}, defaultdict(dict)
    for name, (_, _, panel) in main.items():
        col = {"jewish":"id", "pacific":"person"}.get(name, "genetic_id")
        spec = PANELS.get(name)
        rows = [r for r in table(files[f"context/{name}/people.tsv"]) if not spec or spec.roster.select(r)]
        roster = {r[col]:r for r in rows}
        require(len(rows) == len(roster) and roster.keys() == panel.people.keys(), name+" roster")
        rosters[name] = roster
        held_people = set()
        if spec and spec.uses_identity_table:
            identity = table(files[f"context/{name}/identity.tsv"])
            holds = identity_holds(spec, identity, {r["master_id"] for r in rows})
            held_people = {who for pair in holds for who in pair}
        for who, r in roster.items():
            p = panel.people[who]
            key, code = r["master_id"], r["skeletal_code"]
            require(key not in {"", "..", "NA"} and masters.setdefault(key, who)==who,
                    "Repeated master ID "+key)
            site = r.get("locality", r.get("site"))
            if code not in ("", "..", "NA"):
                specimen = (site.casefold(), code.casefold())
                if not spec or specimen not in spec.roster.shared_lots:
                    require(specimens.setdefault(specimen, who) == who, "Repeated specimen " + who)
            shared[who][name] = r
            if name not in regions:
                continue
            require((code not in ("", "..", "NA")
                     or (spec.roster.missing_code_publication and r["publication"] == spec.roster.missing_code_publication)
                     or key in spec.roster.missing_codes)
                    and p["master_id"] == key, "Regional identity " + who)
            require(p["site"]==site and p["date"]==r["date"] and p["mean_ce"]==r["mean_ce"],
                    "Regional site or date "+who)
            require(p["assay"]==(who if spec.screen == Screen.SEVAN else r["assay"]), "Regional assay "+who)
            if spec.screen == Screen.SEVAN:
                root = key in SEVAN_ROOTS or r.get("group") == "outside"
            elif spec.screen == Screen.MEDITERRANEAN:
                root = r["root"] == "1"
            else:
                require(p["archive_assessment"] == r["assessment"] and
                        p["review"] == review_flags(spec, r, held_people), f"{name} review {who}")
                root = True
            require(p["root"]==root and not p["reserved"], "Regional starting role "+who)
    for who, group in shared.items():
        if len(group)<2:
            continue
        require(who in approved and sorted(group)==approved[who]["networks"].split(","),
                "Unreviewed shared identifier "+who)
        require("jewish" in group and len(group)==2 and "pacific" not in group,
                "Review cross-panel family evidence "+who)
        for field in ("master_id", "skeletal_code"):
            require({r[field] for r in group.values()}=={approved[who][field]}, "Review "+field+" "+who)
        require(len({{"U": "?"}.get(r["sex"], r["sex"]) for r in group.values()})==1,"Review sex "+who)
    require(set(approved)=={k for k,v in shared.items() if len(v)>1}, "Stale identity approval")
    return rosters


def _focal_family(spec, roster, rows):
    """Rebuild the family records for the forward-vote screens using study master IDs."""
    masters = {who: r["master_id"] for who, r in roster.items()}
    ids = set(masters.values())

    def included(r):
        if spec.screen == Screen.STAGE3:
            return r["a"] in ids and r["b"] in ids
        return r["group_a"] == r["group_b"] == "focal"

    def focal(r):
        if spec.screen == Screen.FOCAL:
            return r["pair_role"] == "focal"
        return r.get("pair_role", "focal") == "focal"

    held = {pair(r) for r in rows("identity") if r["status"] == "hold" and included(r)}
    expected = {pair(r): "unknown" for r in rows("relationships") if included(r)}
    expected.update(dict.fromkeys(held, "hold"))
    windows = {pair(r): r for r in rows("main_windows") if focal(r)}
    for r in rows("main_leads"):
        if not focal(r):
            continue
        if spec.focal_groups and (r["group_a"] != "focal" or r["group_b"] != "focal"):
            continue
        if spec.screen == Screen.REGIONAL and any(r.get(field, "focal") != "focal" for field in ("group_a", "group_b")):
            continue
        if spec.require_stable and r["regional_result"] != "stable":
            continue
        key = pair(r)
        w = windows.get(key)
        if key in expected or not w or r["trigger"] != "1" or r["joint"] != "1":
            continue
        if r["priority_votes_fwd"] == "NA" or int(r["priority_votes_fwd"]) < 11:
            continue
        gap = r["date_gap_yr"]
        contemporaries = int(gap) <= 100 if spec.screen == Screen.REGIONAL else gap == "0"
        if (contemporaries and w["both_alleles_excess"] == "1"
                and Decimal(w["all_observed"]) < Decimal(w["all_expected"])
                and Decimal(w["tv_observed"]) < Decimal(w["tv_expected"])):
            expected[key] = "screen_segment"

    if spec.screen == Screen.STAGE3:
        for r in rows("stage3_validation_summary"):
            if Decimal(r["ancibd_sum_ge12_cm"]) >= 20:
                a, b = [x.strip() for x in r["pair"].split(" x ")]
                if a in ids and b in ids:
                    expected.setdefault(tuple(sorted((a, b))), "lead")
    if spec.additional_leads == AdditionalLeads.STEPPE:
        for r in rows("regional_stage2_audit"):
            if (r["screen"] == spec.name and r["a"] in masters and r["b"] in masters
                    and r["loco_tv"] not in ("", "NA") and int(r["loco_tv"]) >= 20
                    and Decimal(r["gk_all_llr"]) >= 20 and Decimal(r["gk_tv_llr"]) >= 7):
                expected.setdefault(tuple(sorted((masters[r["a"]], masters[r["b"]]))), "lead")
    if spec.additional_leads:
        for r in rows("stage3_pair_summary"):
            # The two insular/cemetery panels exclude Pleistocene Taforalt from this rule.
            if (spec.additional_leads == AdditionalLeads.ISLAND
                    and not r["pair_label"].startswith(("focal_lead:canaries", "focal_lead:kulubnarti"))):
                continue
            if Decimal(r["sum_ge12_cm"]) >= 20 and r["id1"] in masters and r["id2"] in masters:
                expected.setdefault(tuple(sorted((masters[r["id1"]], masters[r["id2"]]))), "lead")
    return expected


def _assay_family(spec, roster, rows, measured):
    """Combine verified assay pairs, duplicate representatives and the independent family audit."""
    representatives = {r["genetic_id"]: r["primary_rep"] for r in rows("people")}

    def master_pair(key):
        return tuple(sorted(roster[who]["master_id"] for who in key))

    def focal_pairs(stem):
        return {pair(r): r for r in rows(stem) if r["a"] in roster and r["b"] in roster}

    expected = {master_pair(key): "screen_segment" for key in measured}
    main, tv = focal_pairs("main_leads"), focal_pairs("tv_only_leads")
    audit = {}
    if spec.screen == Screen.PREHISTORIC:
        audit = {pair(r): r["verdict"] for r in rows("stage2_audit")
                 if r["scope"] == "within_cohort" and r["a"] in roster and r["b"] in roster}
    for r in rows("aadr_family_edges"):
        a, b = (representatives.get(who, who) for who in pair(r))
        if a == b or a not in roster or b not in roster:
            continue
        key = tuple(sorted((a, b)))
        records = (main.get(key), tv.get(key))
        triggered = any(row and row["trigger"] == "1" for row in records)
        if spec.trigger_only:
            recorded = triggered or audit.get(key) == "validated_cross_site_recorded_arm"
        else:
            reproduced = any(row and row["reproducible"] == "1" for row in records)
            recorded = triggered or reproduced or audit.get(key) == "validated_aadr_recorded_arm"
        if recorded:
            expected.setdefault(master_pair(key), "unknown")
    for key, verdict in audit.items():
        if verdict == "validated_cross_site_recorded_arm":
            expected.setdefault(master_pair(key), "unknown")
        elif verdict in ("validated_within_site_lead_arm", "validated_cross_site_lead_arm"):
            expected.setdefault(master_pair(key), "lead")
    if spec.screen == Screen.SURFACE:
        for r in rows("distant_leads"):
            key = pair(r)
            require(key[0] in roster and key[1] in roster and key not in measured,
                    f"{spec.name} invalid distant_leads pair {key}")
            expected.setdefault(master_pair(key), "lead")
    return expected


def check_family(name, files, bound, roster, table, measured):
    """Verify recorded pairs and parental directions against their source tables."""
    def rows(stem):
        return table(files[f"context/{name}/{stem}.tsv"])

    ids = {r["master_id"]:who for who,r in roster.items()}
    spec = PANELS[name]
    if spec.screen == Screen.CAPTURE:
        def masters(key):
            return tuple(sorted(roster[w]["master_id"] for w in key))
        expected = {masters((r["a"], r["b"])): "lead" for r in rows("leads")}
        expected.update({masters(k): "screen_segment" for k in measured})
        for r in rows("identity"):
            key = masters((r["a"], r["b"]))
            require(key not in expected, "Akbari evidence on hold")
            expected[key] = "hold"
    elif spec.screen == Screen.MEDITERRANEAN:
        records = rows("controls")
        expected = {(r["a"],r["b"]):"unknown" for r in records}
        expected["QED-2","QED-7"] = "unknown"
    elif spec.screen == Screen.DULAN:
        expected = {}
        for r in rows("main_pairs"):
            if (r["pair_role"] == "focal" and r["trigger"] == "1" and r["joint"] == "1"
                    and r["priority_votes"] != "NA" and int(r["priority_votes"]) >= 11):
                expected[pair(r)] = "screen_segment"
    elif spec.screen == Screen.XINJIANG:
        expected = {pair(r): "unknown"
                    for r in rows("relationships")}
        wins = {pair(r): r for r in rows("main_windows")}
        for r in rows("main_leads"):
            key = pair(r)
            w = wins.get(key)
            if (w and r["trigger"] == "1" and r["joint"] == "1"
                    and r["priority_votes_fwd"] != "NA" and int(r["priority_votes_fwd"]) >= 11
                    and r["date_gap_yr"] == "0" and w["both_alleles_excess"] == "1"
                    and Decimal(w["all_observed"]) < Decimal(w["all_expected"])
                    and Decimal(w["tv_observed"]) < Decimal(w["tv_expected"])):
                expected.setdefault(key, "screen_segment")
    elif spec.uses_identity_table:
        expected = _focal_family(spec, roster, rows)
    elif spec.screen == Screen.SLAVIC:
        expected = {}
        wins = {pair(r): r for r in rows("main_windows")}
        main_tr = set()
        for r in rows("main_leads"):
            key = pair(r)
            if r["trigger"] == "1":
                main_tr.add(key)
            w = wins.get(key)
            if (w and r["trigger"] == "1" and r["joint"] == "1"
                    and r["priority_votes_fwd"] != "NA" and r["priority_votes_fwd"] == r["priority_votes_rev"]
                    and r["priority_window_fwd"] == r["priority_window_rev"]
                    and int(r["priority_votes_fwd"]) >= 11 and int(r["date_gap_yr"]) <= 100
                    and w["both_alleles_excess"] == "1"
                    and Decimal(w["all_observed"]) < Decimal(w["all_expected"])
                    and Decimal(w["tv_observed"]) < Decimal(w["tv_expected"])):
                expected.setdefault(key, "screen_segment")
        tv_wins = {pair(r): r for r in rows("tv_only_windows")}
        for r in rows("tv_only_leads"):
            key = pair(r)
            if key in expected or key in main_tr:
                continue
            w = tv_wins.get(key)
            if (w and r["trigger"] == "1" and r["joint"] == "1"
                    and r["priority_votes_fwd"] != "NA" and r["priority_votes_fwd"] == r["priority_votes_rev"]
                    and r["priority_window_fwd"] == r["priority_window_rev"]
                    and int(r["priority_votes_fwd"]) >= 11 and int(r["date_gap_yr"]) <= 100
                    and w["both_alleles_excess"] == "1"
                    and Decimal(w["tv_observed"]) < Decimal(w["tv_expected"])):
                expected.setdefault(key, "screen_segment")
        for sr in rows("cross_panel_and_stage2"):
            if sr["verdict"] == "validated_cross_site_kin" and sr["a"] in ids and sr["b"] in ids:
                expected.setdefault(tuple(sorted((sr["a"], sr["b"]))), "lead")
    elif spec.screen == Screen.VIKING:
        gid_to_mid = {who: rr["master_id"] for who, rr in roster.items()}
        expected = {}
        wins = {pair(r): r for r in rows("main_windows")
                if r["a"] in gid_to_mid and r["b"] in gid_to_mid}
        for r in rows("main_leads"):
            if r["a"] not in gid_to_mid or r["b"] not in gid_to_mid:
                continue
            gkey = pair(r)
            w = wins.get(gkey)
            if (w and r["trigger"] == "1" and r["joint"] == "1"
                    and r["priority_votes_fwd"] != "NA" and r["priority_votes_fwd"] == r["priority_votes_rev"]
                    and r["priority_window_fwd"] == r["priority_window_rev"]
                    and int(r["priority_votes_fwd"]) >= 11 and int(r["date_gap_yr"]) <= 100
                    and w["both_alleles_excess"] == "1"
                    and Decimal(w["all_observed"]) < Decimal(w["all_expected"])
                    and Decimal(w["tv_observed"]) < Decimal(w["tv_expected"])):
                expected.setdefault(tuple(sorted((gid_to_mid[gkey[0]], gid_to_mid[gkey[1]]))), "screen_segment")
        for sr in rows("stage2_audit"):
            if sr["scope"] != "within_cohort" or sr["a"] not in gid_to_mid or sr["b"] not in gid_to_mid:
                continue
            mkey = tuple(sorted((gid_to_mid[sr["a"]], gid_to_mid[sr["b"]])))
            if sr["verdict"] in ("validated_within_cohort_cross_site_link", "validated_within_cohort_4way_link"):
                expected.setdefault(mkey, "screen_segment")
            elif sr["verdict"] == "validated_within_cohort_recorded_low_ov":
                expected.setdefault(mkey, "unknown")
            elif sr["verdict"] == "validated_within_cohort_lead":
                expected.setdefault(mkey, "lead")
    elif spec.screen in (Screen.PREHISTORIC, Screen.SURFACE):
        expected = _assay_family(spec, roster, rows, measured)
    elif spec.screen in (Screen.SEVAN, Screen.MIDDLE_EAST):
        records = rows("relationships")
        expected = {(r["a"],r["b"]):r["parent"] for r in records if r.get("group","core")=="core"}
        if spec.screen == Screen.SEVAN and "archive/lake-sevan-original.jsonl" in files:
            expected = {(r["a"],r["b"]): r["parent"] for r in records
                        if r["group"] in ("sevan","outside")}
            between = {(r["a"],r["b"]) for r in records if r["group"]=="between"}
            require(between == {("I18467","R11536"),("I18470","R11675")}, "Armenian date holds")
            expected.update({k:"hold" for k in between})
        if spec.screen == Screen.MIDDLE_EAST:
            expected[TWINS] = "hold"
    else:
        raise ValueError(f"Missing family protocol for {name}")
    for row in map(decode, bound.decode().splitlines()):
        if row["kind"] != "arm":
            continue
        key = tuple(sorted(roster[row[k]]["master_id"] for k in ("a","b")))
        parent = expected.pop(key, None)
        require(parent is not None and (parent in ids or parent in ("hold","unknown","-","screen_segment","lead")),
                "Unexpected regional relationship")
        kind = ("hold" if parent=="hold" else "screen_segment" if parent=="screen_segment"
                else "lead" if parent=="lead"
                else "parent_child" if parent in ids else "recorded")
        require(row["evidence"]==kind and row["parent"]==ids.get(parent,"unknown"), "Family evidence changed")
    require(not expected, "Incomplete regional relationships")


def check_intervals(files, main, rosters, table):
    """Reconstruct regional links without converting between independent genetic maps."""
    old = [decode(r) for r in files["archive/mediterranean-original.jsonl"].decode().splitlines()]
    med = main["mediterranean"][1]
    if "archive/mediterranean-bronze.jsonl" in files:
        bronze = [decode(r) for r in files["archive/mediterranean-bronze.jsonl"].decode().splitlines()]
        require(med[0]["original"] == Panel(bronze).digest and med[1:len(bronze)] == bronze[1:],
                "Mediterranean Bronze Age baseline")
        med = bronze
    require(med[0]["original"]==Panel(old).digest and old[1:]==med[1:len(old)], "Mediterranean baseline")
    measured = {}
    for name in active_regions(main):
        spec = PANELS[name]
        base = "context/"+name+"/"
        def rows(stem):
            return table(files[base+stem+".tsv"])
        ids = {r["master_id"]:who for who,r in rosters[name].items()}
        expect = {}
        if spec.screen == Screen.CAPTURE:
            for r in rows("measurements"):
                if r["action"] == "panel":
                    span = [int(r["chrom"]), int(r["start_bp"]), int(r["end_bp"]),
                            r["start_cm"], r["end_cm"]]
                    expect[r["ref"]] = (r["a"], r["b"], span)
        elif spec.screen == Screen.DULAN:
            qual = {(r["a"], r["b"]) for r in rows("main_pairs")
                    if r["pair_role"] == "focal" and r["trigger"] == "1" and r["joint"] == "1"
                    and r["priority_votes"] != "NA" and int(r["priority_votes"]) >= 11}
            for r in rows("main_windows"):
                a, b = r["a"], r["b"]
                if r["pair_role"] != "focal" or (a, b) not in qual:
                    continue
                c, x, y = r["window"].split(":")
                require(Decimal(x) >= 0 and Decimal(y) - Decimal(x) == 12
                        and Decimal(r["all_observed"]) < Decimal(r["all_expected"])
                        and Decimal(r["tv_observed"]) < Decimal(r["tv_expected"]), "Dulan window changed")
                expect[f"main_windows.tsv/{a}/{b}"] = (ids[a], ids[b], [int(c), int(r["start_bp"]), int(r["end_bp"]), x, y])
        elif spec.screen == Screen.XINJIANG:
            qual = {(r["a"], r["b"]) for r in rows("main_leads")
                    if r["trigger"] == "1" and r["joint"] == "1"
                    and r["priority_votes_fwd"] != "NA" and int(r["priority_votes_fwd"]) >= 11
                    and r["date_gap_yr"] == "0"}
            for r in rows("main_windows"):
                a, b = r["a"], r["b"]
                if (a, b) not in qual or r["both_alleles_excess"] != "1":
                    continue
                c, x, y = r["window"].split(":")
                if Decimal(x) < 0 or any(Decimal(r[m+"_observed"]) >= Decimal(r[m+"_expected"]) for m in ("all", "tv")):
                    continue
                require(Decimal(y) - Decimal(x) == 12, "Xinjiang window changed")
                expect[f"main_windows.tsv/{a}/{b}"] = (ids[a], ids[b], [int(c), int(r["start_bp"]), int(r["end_bp"]), x, y])
        elif spec.uses_identity_table:
            held = identity_holds(spec, rows("identity"), ids)
            max_gap = 100 if spec.screen == Screen.REGIONAL else 0
            qual = {pair(r) for r in rows("main_leads")
                    if (r.get("pair_role", "focal") == "focal")
                    and (not spec.focal_groups or r["group_a"] == r["group_b"] == "focal")
                    and (not spec.require_stable or r["regional_result"] == "stable")
                    and r["trigger"] == "1" and r["joint"] == "1"
                    and r["priority_votes_fwd"] != "NA" and int(r["priority_votes_fwd"]) >= 11
                    and int(r["date_gap_yr"]) <= max_gap} - held
            for r in rows("main_windows"):
                a, b = r["a"], r["b"]
                if r.get("pair_role", "focal") != "focal" or tuple(sorted((a, b))) not in qual or r["both_alleles_excess"] != "1":
                    continue
                c, x, y = r["window"].split(":")
                if Decimal(x) < 0 or any(Decimal(r[m+"_observed"]) >= Decimal(r[m+"_expected"]) for m in ("all", "tv")):
                    continue
                require(Decimal(y) - Decimal(x) == 12, f"{name} window changed")
                expect[f"main_windows.tsv/{a}/{b}"] = (ids[a], ids[b], [int(c), int(r["start_bp"]), int(r["end_bp"]), x, y])
        elif spec.screen == Screen.SLAVIC:
            main_tr = set()
            qual = set()
            for r in rows("main_leads"):
                key = pair(r)
                if r["trigger"] == "1":
                    main_tr.add(key)
                if (r["trigger"] == "1" and r["joint"] == "1"
                        and r["priority_votes_fwd"] != "NA" and r["priority_votes_fwd"] == r["priority_votes_rev"]
                        and r["priority_window_fwd"] == r["priority_window_rev"]
                        and int(r["priority_votes_fwd"]) >= 11 and int(r["date_gap_yr"]) <= 100):
                    qual.add(key)
            main_kept = set()
            for r in rows("main_windows"):
                a, b = r["a"], r["b"]
                key = tuple(sorted((a, b)))
                if key not in qual or r["both_alleles_excess"] != "1":
                    continue
                c, x, y = r["window"].split(":")
                if Decimal(x) < 0 or any(Decimal(r[m + "_observed"]) >= Decimal(r[m + "_expected"]) for m in ("all", "tv")):
                    continue
                require(Decimal(y) - Decimal(x) == 12, f"{name} window changed")
                p0, p1 = sorted((ids[a], ids[b]))
                expect[f"main_windows.tsv/{a}/{b}"] = (p0, p1, [int(c), int(r["start_bp"]), int(r["end_bp"]), x, y])
                main_kept.add(key)
            tv_qual = set()
            for r in rows("tv_only_leads"):
                key = pair(r)
                if key in main_kept or key in main_tr:
                    continue
                if (r["trigger"] == "1" and r["joint"] == "1"
                        and r["priority_votes_fwd"] != "NA" and r["priority_votes_fwd"] == r["priority_votes_rev"]
                        and r["priority_window_fwd"] == r["priority_window_rev"]
                        and int(r["priority_votes_fwd"]) >= 11 and int(r["date_gap_yr"]) <= 100):
                    tv_qual.add(key)
            for r in rows("tv_only_windows"):
                a, b = r["a"], r["b"]
                key = tuple(sorted((a, b)))
                if key not in tv_qual or r["both_alleles_excess"] != "1":
                    continue
                c, x, y = r["window"].split(":")
                if Decimal(x) < 0 or Decimal(r["tv_observed"]) >= Decimal(r["tv_expected"]):
                    continue
                require(Decimal(y) - Decimal(x) == 12, f"{name} tv_only window changed")
                p0, p1 = sorted((ids[a], ids[b]))
                expect[f"tv_only_windows.tsv/{a}/{b}"] = (p0, p1, [int(c), int(r["start_bp"]), int(r["end_bp"]), x, y])
        elif spec.screen == Screen.VIKING:
            focal_ids = set(rosters[name])
            qual = set()
            for r in rows("main_leads"):
                if r["a"] not in focal_ids or r["b"] not in focal_ids:
                    continue
                if (r["trigger"] == "1" and r["joint"] == "1"
                        and r["priority_votes_fwd"] != "NA" and r["priority_votes_fwd"] == r["priority_votes_rev"]
                        and r["priority_window_fwd"] == r["priority_window_rev"]
                        and int(r["priority_votes_fwd"]) >= 11 and int(r["date_gap_yr"]) <= 100):
                    qual.add(pair(r))
            for r in rows("main_windows"):
                a, b = r["a"], r["b"]
                key = tuple(sorted((a, b)))
                if key not in qual or r["both_alleles_excess"] != "1":
                    continue
                c, x, y = r["window"].split(":")
                if Decimal(x) < 0 or any(Decimal(r[m + "_observed"]) >= Decimal(r[m + "_expected"]) for m in ("all", "tv")):
                    continue
                require(Decimal(y) - Decimal(x) == 12, f"{name} window changed")
                expect[f"main_windows.tsv/{a}/{b}"] = (key[0], key[1], [int(c), int(r["start_bp"]), int(r["end_bp"]), x, y])
            s2_rows = rows("stage2_audit")
            cs_pairs = {pair(r) for r in s2_rows
                        if r["scope"] == "within_cohort" and r["verdict"] == "validated_within_cohort_cross_site_link"}
            for r in rows("tv_only_windows"):
                a, b = r["a"], r["b"]
                key = tuple(sorted((a, b)))
                if key not in cs_pairs:
                    continue
                require(r["both_alleles_excess"] == "1" and Decimal(r["tv_observed"]) < Decimal(r["tv_expected"]),
                        f"{name} tv_only cross-site gate changed")
                c, x, y = r["window"].split(":")
                require(Decimal(x) >= 0 and Decimal(y) - Decimal(x) == 12, f"{name} tv_only window changed")
                expect[f"tv_only_windows.tsv/{a}/{b}"] = (key[0], key[1], [int(c), int(r["start_bp"]), int(r["end_bp"]), x, y])
            w4_pairs = {pair(r) for r in s2_rows
                        if r["scope"] == "within_cohort" and r["verdict"] == "validated_within_cohort_4way_link"}
            tracts = rows("stage2_tracts")
            best_tract = {}
            for pool in ("global_non_minus", "nordic_viking_bundle"):
                for tr in tracts:
                    if tr["peer_pool"] != pool or int(tr["null_le_pair_tv"]) != 0 or Decimal(tr["length_cm"]) < 12:
                        continue
                    key = tuple(sorted((tr["a"], tr["b"])))
                    if key not in w4_pairs:
                        continue
                    if pool == "nordic_viking_bundle" and key in best_tract:
                        continue
                    prev = best_tract.get(key)
                    if prev is None or Decimal(tr["length_cm"]) > Decimal(prev["length_cm"]):
                        best_tract[key] = tr
            for key in sorted(w4_pairs):
                tr = best_tract[key]
                expect[f"stage2_tracts.tsv/{key[0]}/{key[1]}/chr{tr['chrom']}"] = (
                    key[0], key[1], [int(tr["chrom"]), int(tr["start_bp"]), int(tr["end_bp"]), tr["start_cm"], tr["end_cm"]]
                )
        elif spec.screen == Screen.PREHISTORIC:
            focal_ids = set(rosters[name])
            ml = {pair(r): r for r in rows("main_leads")
                  if r["a"] in focal_ids and r["b"] in focal_ids}
            mw = {pair(r): r for r in rows("main_windows")
                  if r["a"] in focal_ids and r["b"] in focal_ids}
            tl = {pair(r): r for r in rows("tv_only_leads")
                  if r["a"] in focal_ids and r["b"] in focal_ids}
            tw = {pair(r): r for r in rows("tv_only_windows")
                  if r["a"] in focal_ids and r["b"] in focal_ids}
            linked = set()
            for key, r in ml.items():
                w = mw.get(key)
                if (w and r["trigger"] == "1" and r["joint"] == "1"
                        and r["priority_votes_fwd"] not in ("NA", "", "-")
                        and r["priority_votes_fwd"] == r["priority_votes_rev"]
                        and r["priority_window_fwd"] == r["priority_window_rev"]
                        and int(r["priority_votes_fwd"]) >= 11 and int(r["date_gap_yr"]) <= 100
                        and w["both_alleles_excess"] == "1"
                        and Decimal(w["all_observed"]) < Decimal(w["all_expected"])
                        and Decimal(w["tv_observed"]) < Decimal(w["tv_expected"])):
                    c, x, y = w["window"].split(":")
                    require(Decimal(x) >= 0 and Decimal(y) - Decimal(x) == 12, f"{name} window changed")
                    expect[f"main_windows.tsv/{w['a']}/{w['b']}"] = (
                        key[0], key[1], [int(c), int(w["start_bp"]), int(w["end_bp"]), x, y]
                    )
                    linked.add(key)
            for key, r in tl.items():
                if key in linked or key in ml:
                    continue
                if spec.rescue_site and not r["site_a"] == r["site_b"] == spec.rescue_site:
                    continue
                w = tw.get(key)
                if (w and r["reproducible"] == "1" and w["both_alleles_excess"] == "1"
                        and Decimal(w["tv_observed"]) < Decimal(w["tv_expected"])
                        and int(r["date_gap_yr"]) <= 100):
                    c, x, y = w["window"].split(":")
                    require(Decimal(x) >= 0 and Decimal(y) - Decimal(x) == 12, f"{name} tv_only window changed")
                    expect[f"tv_only_windows.tsv/{w['a']}/{w['b']}"] = (
                        key[0], key[1], [int(c), int(w["start_bp"]), int(w["end_bp"]), x, y]
                    )
                    linked.add(key)
            for key, rt in tl.items():
                if key in linked or key not in ml:
                    continue
                rm = ml[key]
                wt = tw.get(key)
                if (wt and rm["trigger"] == "1" and rm["reproducible"] == "1"
                        and rt["reproducible"] == "1" and wt["both_alleles_excess"] == "1"
                        and Decimal(wt["tv_observed"]) < Decimal(wt["tv_expected"])
                        and int(rt["date_gap_yr"]) <= 100):
                    c, x, y = wt["window"].split(":")
                    require(Decimal(x) >= 0 and Decimal(y) - Decimal(x) == 12, f"{name} tv_only window changed")
                    expect[f"tv_only_windows.tsv/{wt['a']}/{wt['b']}"] = (
                        key[0], key[1], [int(c), int(wt["start_bp"]), int(wt["end_bp"]), x, y]
                    )
                    linked.add(key)
            t3_pairs = {
                pair(r) for r in rows("stage2_audit")
                if r["scope"] == "within_cohort" and r["a"] in focal_ids and r["b"] in focal_ids
                and r["verdict"] in ("validated_within_site_link", "validated_cross_site_link")
            } - linked
            pools = spec.peer_pools
            tracts_by_pool = defaultdict(list)
            for tr in rows("stage2_tracts"):
                if int(tr["null_le_pair_tv"]) == 0 and Decimal(tr["length_cm"]) >= 12:
                    tracts_by_pool[(tr["peer_pool"], tuple(sorted((tr["a"], tr["b"]))))].append(tr)
            for key in sorted(t3_pairs):
                chosen = None
                for pool in pools:
                    cands = tracts_by_pool.get((pool, key), [])
                    if cands:
                        chosen = (pool, max(cands, key=lambda t: Decimal(t["length_cm"])))
                        break
                require(chosen is not None, f"{name} missing Stage-2 tract for {key}")
                pool, tr = chosen
                expect[f"stage2_tracts.tsv/{key[0]}/{key[1]}/{pool}/chr{tr['chrom']}"] = (
                    key[0], key[1], [int(tr["chrom"]), int(tr["start_bp"]), int(tr["end_bp"]), tr["start_cm"], tr["end_cm"]]
                )
        elif spec.screen == Screen.SURFACE:
            expect = _surface_links(
                name, files, rosters[name], table, deep_time=spec.deep_time
            )
        elif spec.screen == Screen.SEVAN:
            shifts = {int(r["chrom"]):Decimal(r["offset_cm"]) for r in rows("map")}
            require(set(shifts)==set(range(1,23)), "Missing map shift")
            records = rows("relationships")
            sections = [("segments", {(r["a"], r["b"]) for r in records
                                      if r.get("group","sevan") == "sevan"})]
            if "archive/lake-sevan-original.jsonl" in files:
                require(rows("map") == rows("measurements/map"), "Regional interval map changed")
                added = {(r["a"], r["b"]) for r in records if r["group"] == "outside"}
                decisions = [r for r in rows("review") if r["fit"] == "main" and r["action"] == "add"]
                require(len(decisions) == len(added) == 5 and
                        {(r["a"], r["b"]) for r in decisions if r["stable_lead"] == "1"
                         and r["status"] == "scored" and r["group"] == "outside"} == added,
                        "Armenian interval decisions")
                sections.append(("measurements/segments", added))
            for stem, recorded in sections:
                for r in rows(stem):
                    a,b = r["a"],r["b"]
                    if r["mode"]!="all" or (a,b) not in recorded:
                        continue
                    c = int(r["chrom"])
                    x,y = (Decimal(r[k])+shifts[c] for k in ("start_cm","end_cm"))
                    if y-x>=8:
                        ref = f"{stem}.tsv/{a}/{b}/all/{r['segment']}"
                        require(ref not in expect, "Duplicate interval")
                        expect[ref] = (ids[a],ids[b],[c,int(r["first_bp"]),int(r["last_bp"]),str(x),str(y)])
        elif spec.screen in (Screen.MEDITERRANEAN, Screen.MIDDLE_EAST):
            regional = spec.screen == Screen.MIDDLE_EAST
            stem = "main" if regional else "local"
            relations = rows("relationships" if regional else "controls")
            recorded = {(r["a"],r["b"]) for r in relations if r.get("group","core")=="core"}
            leads = {(r["a"],r["b"]) for r in rows("comparisons" if regional else "families")
                     if r[stem+"_stable_lead"]=="1"}
            for r in rows(stem+"_windows"):
                a,b = r["a"],r["b"]
                if (a,b) not in recorded or (a,b) not in leads:
                    continue
                c,x,y = r["window"].split(":")
                if Decimal(x)<0 or any(Decimal(r[m+"_observed"])>=Decimal(r[m+"_expected"]) for m in ("all","tv")):
                    continue
                require(Decimal(y)-Decimal(x)==12 and (regional or int(c)!=18), "Window or mask changed")
                ref = f"{stem}_windows.tsv/{a}/{b}"
                expect[ref] = (ids[a],ids[b],[int(c),int(r["start_bp"]),int(r["end_bp"]),x,y])
        else:
            raise ValueError(f"Missing interval protocol for {name}")
        measured[name] = {tuple(sorted((a, b))) for a, b, _ in expect.values()}
        data = main[name][1]
        if spec.screen == Screen.MEDITERRANEAN:
            data = data[len(old):]
        for r in data:
            if r["kind"]=="link":
                require(expect.pop(r["ref"],None)==(r["a"],r["b"],r["span"]), "Regional interval "+r["ref"])
        require(not expect, "Missing regional intervals")
    return measured
