"""Verify the saved union against the original search implementation."""
import argparse
from collections import Counter, defaultdict
import json
import multiprocessing

from pathlib import Path
import sys

import akbari
from lineage_sources import AKBARI_SUPPLEMENT

import combined_lineages as full
import regional_lineages as lineages
from pair_reviews import FAMILY
from catalog import (EXPLORATORY_ROLES, HERE, JEWISH_ROLES, LEVANT_MODERN_ROLES, MERGED_ROLES, PACIFIC_ROLES,
                     compact_context, person_networks, table, tsv, verify)
from schema_v1 import require
from panel_registry import ALL_REGIONAL_ROLES


def check_lineages(folder, merged, annotation, exhaustive, workers=1):
    from genetic_network.lineages import read
    from genetic_network.lineages.evidence import Evidence
    from genetic_network.lineages.projection import project
    from genetic_network.model import Panel

    canonical = (folder / "maps.tsv").exists()
    compact = compact_context(table((folder / "manifest.tsv").read_bytes()))
    mappings = (lineages.regional_view(merged, read(folder / full.MAPPING)) if compact
                else read(folder / lineages.MAPPING))
    sources, expected, holds = {}, {}, set()
    for name in lineages.active_networks(folder):
        panel = Panel.read(folder / (name + ".jsonl"))
        records = read(folder / lineages.path(name))
        original = Evidence(panel, records)
        families = read(folder / f"context/{name}/pedigrees.jsonl")
        blocked = {tuple(sorted((r["a"], r["b"]))) for r in families if r.get("evidence") == "hold"}
        require(original.holds == blocked, "Source lineage holds changed")
        require(expected.keys().isdisjoint(original.observations), "Repeated regional observation")
        sources[name] = panel, records
        expected.update(original.observations)
        holds.update(blocked)
    families = read(folder / MERGED_ROLES)
    reg_sources = None if canonical else sources
    combined = Evidence(merged, mappings, reg_sources)
    owners = {who: name for name, (panel, _) in sources.items() for who in panel.people}
    people = set(owners)
    expected_reg_holds = set(holds)
    if canonical:
        for r in families:
            if r.get("evidence") == "hold" and r["a"] in people and r["b"] in people:
                expected_reg_holds.add(tuple(sorted((r["a"], r["b"]))))
    require(combined.observations == expected and combined.holds == expected_reg_holds and
            {who for who, _ in combined.calls} == people and
            all(sum(expected[k]["method"] == "archive" for k in keys) == 1
                for keys in combined.calls.values()), "Changed regional lineage evidence")
    if annotation is not None:
        aadr_people = {r["person"] for r in expected.values() if r["source_sha256"] == lineages.SHA256}
        raw = tsv(lineages.extract(annotation, aadr_people))
        require(raw == (folder / lineages.ARCHIVE).read_bytes(), "Archive extract mismatch")
        print(f"Reproduced {len(aadr_people)} records from the public annotation file.")
    shared = {w for w in people if len(person_networks(merged.people[w])) > 1}
    replay_labels("regional", merged, mappings, reg_sources, families, combined, shared, exhaustive, owners, workers=workers)
    if (folder / full.MAPPING).exists():
        panel = Panel.read(folder / "jewish.jsonl")
        calls = read(folder / lineages.path("jewish"))
        main = Evidence(panel, calls)
        alt = Panel.read(folder / "alternatives/jewish-exploratory.jsonl")
        other = Evidence(alt, read(folder / full.BASE / "exploratory_lineages.jsonl"))
        require(main.observations == other.observations and not (main.holds or other.holds),
                "Changed exploratory lineage evidence")
        if annotation is not None:
            rows = table((folder / full.BASE / "lineage_annotations.tsv").read_bytes())
            originals = {r["genetic_id"]: r for r in rows if r["input_id"] == lineages.ANNOTATION}
            for r in lineages.extract(annotation, originals.keys()):
                require(all(originals[r["genetic_id"]][k] == v for k,v in r.items()),
                        "Jewish archive disagreement")
            if (folder / "context/supplemental/prjeb55223_norwich_y.tsv").exists():
                import csv as _csv, io as _io
                raw_anno = annotation.read_bytes().decode()
                lib_map = {}
                for arow in _csv.reader(_io.StringIO(raw_anno, newline=""), delimiter="\t", strict=True):
                    if arow and arow[0].strip() in {gid for gid, _ in lineages.AADR_V66P1_LIBRARY_Y_MANUAL}:
                        lib_map[arow[0].strip()] = (
                            arow[34].strip(),
                            arow[36].strip(),
                            {t.strip() for t in arow[45].strip().strip('"').split(",") if t.strip()},
                        )
                for gid, ym in lineages.AADR_V66P1_LIBRARY_Y_MANUAL:
                    y_auto, y_man, libs = lib_map[gid]
                    require(y_auto == ".." and y_man == ym and ym in libs,
                            f"Exempted y_manual {ym!r} failed verbatim Libraries check for {gid}")
                print(f"Verified {len(lineages.AADR_V66P1_LIBRARY_Y_MANUAL)} audited AADR v66.p1 library-token Y exemptions verbatim against Libraries.")
            print(f"Reproduced {len(originals)} Jewish source rows from the public annotation file.")
        replay_labels("Jewish", panel, calls, None, read(folder / JEWISH_ROLES), main, shared, exhaustive, workers=workers)
        sources["jewish"] = panel, calls
        mappings = read(folder / full.MAPPING)
        union_sources = None if canonical else sources
        union = Evidence(merged, mappings, union_sources)
        duplicates = main.observations.keys() & expected.keys()
        expected_union_holds = {tuple(sorted((r["a"], r["b"]))) for r in families if r.get("evidence") == "hold"}
        if canonical:
            require({expected[k]["person"] for k in duplicates} == shared and
                    union.observations == (expected | main.observations) and
                    {w for w, _ in union.calls} == merged.people.keys()
                    and all(sum(union.observations[k]["method"] == "archive" for k in v) == 1
                            for v in union.calls.values()) and union.holds == expected_union_holds,
                    "Canonical merged lineage records or holds changed")
        else:
            require({expected[k]["person"] for k in duplicates} == shared and
                    all((len(origins) == (2 if k in duplicates else 1)) for k, origins in union.origins.items())
                    and union.observations == (expected | main.observations) and
                    {w for w, _ in union.calls} == merged.people.keys()
                    and all(sum(union.observations[k]["method"] == "archive" for k in v) == 1
                            for v in union.calls.values()) and union.holds == holds,
                    "Merged lineage records, origins or holds changed")
        if (folder / "context/merged/projection.jsonl").exists():
            proj_rows = read(folder / "context/merged/projection.jsonl")
            project(merged, union, proj_rows)
            n_cw = len(getattr(union, "crosswalked", {}))
            print(f"Validated {len(union.projected)} reference placements"
                  + (f" ({n_cw} via audited crosswalk)." if n_cw else "."))
            if (folder / "context/merged/y_crosswalk.tsv").exists():
                from genetic_network.lineages import report
                # Live projected search on a crosswalked Poseidon male (KDS-138_MNT -> R-YP1269 vs unflagged AADR R2211.SG)
                cw_probe = report(merged, mappings, sources=union_sources, start="KDS-138_MNT",
                                  system="Y", records=families, projection=proj_rows)
                r2211_hits = [r for r in cw_probe["comparisons"][0] if r["b"] == "R2211.SG"]
                require(len(r2211_hits) == 1 and r2211_hits[0]["state"] == "same_branch"
                        and r2211_hits[0]["branch_a"] == "R1a1a1b2a2b2b2~"
                        and r2211_hits[0]["branch_b"] == "R-YP1269"
                        and r2211_hits[0]["same_label"] == 0,
                        "Expected crosswalked Y match KDS-138_MNT -> R2211.SG preserving raw labels")
                roq4_probe = report(merged, mappings, sources=union_sources, start="ROQ4",
                                    system="Y", records=families, projection=proj_rows)
                roq4_proj = [r for r in roq4_probe["projection"][0]
                             if r["projected_branch"] == "G-PH1944" and r["mapped_via"] == "crosswalk"]
                require(len(roq4_proj) == 1, "Expected ROQ4 crosswalk projection onto G-PH1944")
                print("Verified live crosswalked Y projection (KDS-138_MNT -> R2211.SG same_branch R-YP1269; ROQ4 -> G-PH1944).")
            if (folder / "context/supplemental").exists():
                from genetic_network.lineages import report
                # Live projected search on a BAM-recovered mtDNA profile (R9919.SG U4a2 -> ROQ2)
                probe = report(merged, mappings, sources=union_sources, start="R9919.SG",
                               system="mt", records=families, projection=proj_rows)
                matched = {r["b"] for r in probe["comparisons"][0]
                           if r["finding"] in ("compatible", "label_only")}
                require("ROQ2" in matched, "Expected projected BAM-recovered mt match R9919.SG -> ROQ2")
                print(f"Verified live projected search on BAM-recovered mtDNA (R9919.SG: {len(matched)} compatible profiles incl. ROQ2).")
                if (folder / "context/supplemental/prjeb55223_norwich_y.tsv").exists():
                    for gid, branch, expected_anc in (
                        ("SB604.SG", "J-ZS4306", "R1549.SG"),
                        ("SB676.SG", "E-FGC56002", "I14847.SG"),
                    ):
                        y_probe = report(merged, mappings, sources=union_sources, start=gid,
                                         system="Y", records=families, projection=proj_rows)
                        y_compat = {r["b"] for r in y_probe["comparisons"][0]
                                    if r["branch_a"] == branch
                                    and r["finding"] in ("compatible", "label_only")}
                        require(len(y_compat) > 0 and len(y_probe["groups"][0]) > 0,
                                f"Expected live Y auto-grouping for {gid} ({branch})")
                        if gid == "SB604.SG":
                            require("R1549.SG" in y_compat and "I22254.AG" in y_compat and "ALA035.AG" in y_compat,
                                    "Expected projected Y auto-grouped matches for SB604.SG")
                        print(f"Verified live Y auto-grouping on BAM-recovered Y-DNA "
                              f"({gid} {branch}: {len(y_compat)} compatible profiles across "
                              f"{len(y_probe['groups'][0])} groups).")
                elif (folder / "context/supplemental/prjeb55223_sb604_y.tsv").exists():
                    y_probe = report(merged, mappings, sources=union_sources, start="SB604.SG",
                                     system="Y", records=families, projection=proj_rows)
                    y_tree_states = {r["b"] for r in y_probe["comparisons"][0]
                                     if r["branch_a"] == "J-ZS4306"
                                     and r["state"] in ("same_branch", "ancestor", "descendant")}
                    require("ALA035.AG" in y_tree_states and len(y_tree_states) > 0,
                            "Expected projected BAM-recovered Y tree states for SB604.SG")
                    require(all(r["finding"] == "review" for r in y_probe["comparisons"][0]),
                            "Expected conservative review gating for flagged archive Y placeholder on SB604.SG")
                    print(f"Verified live projected search on BAM-recovered Y-DNA "
                          f"(SB604.SG J-ZS4306: {len(y_tree_states)} projected tree-state matches, "
                          f"conservatively gated at review by archive manual-Y flag).")
                if (folder / "context/supplemental/study66_lak009_y.tsv").exists():
                    lak_probe = report(merged, mappings, sources=union_sources, start="LAK009.AG",
                                       system="Y", records=families, projection=proj_rows)
                    lak_proj = [r for r in lak_probe["projection"][0] if r["key"] in {
                        o["key"] for o in lak_probe["observations"][0] if o["person"] == "LAK009.AG"
                    }]
                    require(len(lak_proj) == 1 and lak_proj[0]["branch"] == "I-Z58",
                            "Expected only BAM-verified I-Z58 projected for LAK009.AG (flagged archive R-S16185 excluded)")
                    lak2_hits = [r for r in lak_probe["comparisons"][0] if r["b"] == "LAK002.AG" and r["branch_a"] == "I-Z58"]
                    require(len(lak2_hits) == 1 and lak2_hits[0]["state"] == "same_branch"
                            and all(r["finding"] == "review" for r in lak_probe["comparisons"][0]),
                            "Expected LAK009.AG I-Z58 same_branch with father LAK002.AG and conservative review gating")
                    print("Verified live projected search on BAM-recovered LAK009.AG Y-DNA "
                          "(I-Z58 same_branch with LAK002.AG; flagged AADR R-S16185 excluded from projection & auto-grouping).")
        replay_labels("combined", merged, mappings, union_sources, families, union, shared, exhaustive, workers=workers)
        print(f"Verified {len(union.observations)} distinct observations and "
              f"{len(duplicates)} duplicate exports for {len(shared)} reviewed people.")
    print(f"Verified {len(expected)} regional lineage records for {len(people)} people "
          f"including {len(holds)} held {'pair' if len(holds) == 1 else 'pairs'}.")


_REPLAY_CTX = None


def expected_replicate_pair(a, b):
    """Accept the reviewed capture library plus the separately reported read call."""
    if a["method"] == "markers":
        a, b = b, a
    if (a["method"], b["method"]) != ("archive", "markers"):
        return False
    if (a["branch"] is None and a["support"] == "uncertain") or a["flags"]:
        return True
    return (a["person"] == b["person"] and a["system"] == b["system"] == "mt"
            and a["source_sha256"] == AKBARI_SUPPLEMENT
            and b["source_sha256"] == akbari.PINS["context/supplemental/prjeb106907.tsv"]
            and (a["branch"] == b["branch"] or bool(b["flags"])))


def _replay_chunk(chunk):
    from genetic_network.lineages.evidence import SYSTEMS
    from genetic_network.lineages.search import comparisons, grouped, scope

    merged, evidence, layer, blocked, trees, by_person, by_label, owners, exhaustive = _REPLAY_CTX
    expected = evidence.observations

    pairs = Counter()
    for person in chunk:
        scoped, scoped_pairs = scope(merged, evidence, SYSTEMS, person, None, False, blocked)
        res, _, reps = comparisons(evidence, scoped, scoped_pairs, SYSTEMS, False, layer)
        grps = list(grouped(evidence, res))
        matches = {
            (other, sys_name)
            for label in by_person[person]
            for other, sys_name in by_label[label]
            if other != person and tuple(sorted((person, other))) not in blocked
            and len(trees[person, sys_name] | trees[other, sys_name]) <= 1
        }
        actual = {(r["b"], r["system"]) for r in res if r["finding"] == "label_only"}
        grouped_set = {(other, r["system"]) for r in grps for other in json.loads(r["members"])}
        bad_reps = [r for r in reps if not expected_replicate_pair(expected[r["left"]], expected[r["right"]])]
        require(grouped_set == actual == matches and not bad_reps,
                "Changed lineage search for " + person)
        if exhaustive and owners:
            for other, system in actual:
                if person < other and owners[person] != owners[other]:
                    pairs[(*sorted((owners[person], owners[other])), system)] += 1
    return pairs


def replay_labels(name, merged, mappings, sources, families, evidence, examples, exhaustive, owners=None, workers=1):
    from genetic_network.lineages import report
    from genetic_network.lineages.evidence import Evidence, SYSTEMS, blank_archive
    from genetic_network.lineages.search import comparisons, grouped, scope
    from genetic_network.pedigrees.search import Layer

    # project() mutates evidence.projected in place; unprojected label replay matches report() without --projection.
    if evidence.projected:
        evidence = Evidence(merged, mappings, sources)
    expected, holds = evidence.observations, evidence.holds
    people = {r["person"] for r in expected.values()}
    # Search without the optional family file as well. Holds must still apply.
    empty_layer = Layer(merged, ())
    for idx, (a, b) in enumerate(sorted(holds)):
        if idx == 0:
            results = report(merged, mappings, sources=sources, start=a)
            require(b not in {r["b"] for r in results["comparisons"][0]}, "Held comparison returned")
        h_people, h_pairs = scope(merged, evidence, SYSTEMS, a, None, False, holds)
        h_res, _, _ = comparisons(evidence, h_people, h_pairs, SYSTEMS, False, empty_layer)
        require(b not in {r["b"] for r in h_res}, "Held comparison returned")

    # Two clean concordant calls have the same effect as one for label searches.
    def needs_review(x, y):
        if blank_archive(x) != blank_archive(y):
            return False
        return not (x["branch"] and x["branch"] == y["branch"] and
                    all(not r["flags"] and r["support"] != "uncertain" for r in (x, y)))

    reviewed = {(who, sys_name) for (who, sys_name), keys in evidence.calls.items()
                if len(keys) > 1 and any(needs_review(expected[x], expected[y])
                                         for i, x in enumerate(keys) for y in keys[i + 1:])}
    by_person = defaultdict(set)
    by_label = defaultdict(set)
    # Raw labels on two named, different tree versions are incomparable.
    # The separate projected search uses the reviewed crosswalk where available.
    trees = defaultdict(set)
    for r in expected.values():
        if r["branch"] and not r["flags"] and (r["person"], r["system"]) not in reviewed:
            label = (r["system"], r["branch"])
            if r["tree"]:
                trees[r["person"], r["system"]].add((r["tree"], r["version"]))
            by_person[r["person"]].add(label)
            by_label[label].add((r["person"], r["system"]))

    layer = Layer(merged, list(families))
    blocked = holds | {k for k in layer.evidence if layer.held(k)}
    targets = sorted(people) if exhaustive else [p for p in sorted(people) if p in examples]
    if targets:
        # Spot-check full end-to-end report() parity against pre-built scope/comparisons/grouped.
        probe = targets[0]
        full_res = report(merged, mappings, sources=sources, start=probe, records=families)
        p_actual = {(r["b"], r["system"]) for r in full_res["comparisons"][0] if r["finding"] == "label_only"}
        p_grouped = {(o, r["system"]) for r in full_res["groups"][0] for o in json.loads(r["members"])}
        p_bad = [r for r in full_res["replicates"][0] if not expected_replicate_pair(expected[r["left"]], expected[r["right"]])]
        scoped, scoped_pairs = scope(merged, evidence, SYSTEMS, probe, None, False, blocked)
        f_res, _, f_reps = comparisons(evidence, scoped, scoped_pairs, SYSTEMS, False, layer)
        f_grps = list(grouped(evidence, f_res))
        f_actual = {(r["b"], r["system"]) for r in f_res if r["finding"] == "label_only"}
        f_grouped = {(o, r["system"]) for r in f_grps for o in json.loads(r["members"])}
        f_bad = [r for r in f_reps if not expected_replicate_pair(expected[r["left"]], expected[r["right"]])]
        require(p_actual == f_actual and p_grouped == f_grouped and p_bad == f_bad,
                "Fast replay diverged from report() for " + probe)

    global _REPLAY_CTX
    _REPLAY_CTX = (merged, evidence, layer, blocked, trees, by_person, by_label, owners, exhaustive)
    pairs = Counter()
    try:
        use_workers = min(max(int(workers), 1), len(targets))
        if use_workers > 1 and "fork" in multiprocessing.get_all_start_methods():
            chunks = [targets[i::use_workers] for i in range(use_workers)]
            with multiprocessing.get_context("fork").Pool(use_workers) as pool:
                for sub in pool.map(_replay_chunk, chunks):
                    pairs.update(sub)
        else:
            pairs.update(_replay_chunk(targets))
    finally:
        _REPLAY_CTX = None
    if exhaustive:
        print(f"Replayed all {len(people)} {name} lineage searches.")
        if pairs:
            print("Cross-panel label matches by system")
        for (a, b, system), count in sorted(pairs.items()):
            print(f"  {a} / {b}   {system}   {count}")


def permitted_change(record, current, reviewed):
    """Check the direction of a change after the catalog has replayed its source."""
    old, new = record["evidence"], current["evidence"]
    if not reviewed:
        return (old in {"lead", "recorded"} and new in {"screen_segment", "hold"}
                and record["parent"] == current["parent"] == "unknown")
    if old == new == "recorded":
        # verify() already compared every replacement with its archived decision.
        return (current["source"].startswith(FAMILY + "/")
                and record["parent"] == current["parent"] == "unknown")
    if old == "parent_child" and new == old:
        return record["parent"] == "unknown" and current["parent"] != "unknown"
    order = ("lead", "screen_segment", "recorded", "parent_child", "hold")
    return order.index(new) > order.index(old)


def supplemental_contact(layer, key, prefixes):
    """An interval can add a contact without asserting a family relationship."""
    if key in layer.evidence:
        return layer.evidence[key]["source"].startswith(prefixes)
    links = layer.links.get(key, ())
    if not links or layer.validation is None or key in layer.holds:
        return False
    review = layer.validation.pairs.get(key)
    return (review is not None and review["status"] == "retained"
            and all(link.ref.startswith(prefixes) and link.ref in review["links"]
                    for link in links))


def compare(folder, tool, annotation=None, exhaustive=False, workers=1):
    sys.path.insert(0, str(tool.resolve()))
    from genetic_network.model import Panel
    from genetic_network.engine import routes

    verify(folder)
    merged = Panel.read(folder / "merged.jsonl")
    if (folder / lineages.PACIFIC_INPUTS).exists():
        check_lineages(folder, merged, annotation, exhaustive, workers=workers)
    else:
        require(annotation is None and not exhaustive, "Release predates the regional lineage records")
    if (folder / PACIFIC_ROLES).exists():
        from genetic_network.model import decode
        from genetic_network.pedigrees.search import Layer
        def layer(panel, name):
            return Layer(panel, [decode(r) for r in (folder / name).read_text().splitlines()])

        validation = folder / "context/merged/validation.jsonl"
        if validation.is_file():
            records = [decode(r) for r in (folder / MERGED_ROLES).read_text().splitlines()]
            combined = Layer(merged, records, validation=validation)
            print(f"Verified {len(combined.validation.pairs)} pair assessments.")
        else:
            combined = layer(merged, MERGED_ROLES)
        date_ov = folder / "context/merged/date_overrides.tsv"
        if date_ov.is_file():
            from genetic_network.chronology import calendar, read_dates
            ov_rows = read_dates(date_ov)
            times, _ = calendar(merged.people, combined.births, ov_rows, merged.digest)
            require(len(ov_rows) > 0 and all(times[r["person"]] is not None for r in ov_rows),
                    "Invalid merged date overrides")
            print(f"Verified {len(ov_rows)} release-bound calendar date overrides.")
        contexts = [("pacific", PACIFIC_ROLES)]
        if (folder / JEWISH_ROLES).exists():
            contexts.append(("jewish", JEWISH_ROLES))
            alt = Panel.read(folder / "alternatives/jewish-exploratory.jsonl")
            layer(alt, EXPLORATORY_ROLES)
        if (folder / LEVANT_MODERN_ROLES).exists():
            lm_alt = Panel.read(folder / "alternatives/levant_modern.jsonl")
            lm_layer = layer(lm_alt, LEVANT_MODERN_ROLES)
            lm_routes = list(routes(lm_alt, {}, all_entries=True))
            require(len(lm_layer.births) == len(lm_alt.people) and len(lm_routes) >= len(lm_alt.entries),
                    "Unexpected Levant modern alternative pedigree or placement routes")
            print(f"Verified Levant modern alternative panel ({len(lm_alt.people)} historical, "
                  f"{len(lm_alt.modern)} participants, {len(lm_alt.entries)} entries, {len(lm_routes)} routes).")
        contexts.extend((network,path) for network,path in ALL_REGIONAL_ROLES.items() if (folder/path).exists())
        expected_births, expected_pairs = set(), set()
        deferred_jewish = {}
        if (folder / "roman_iberia.jsonl").exists():
            deferred_jewish[("R10499.SG", "R10501.SG")] = "roman_iberia"
        if (folder / "roman_balkans.jsonl").exists():
            deferred_jewish[("I33810.TW", "I33886.TW")] = "roman_balkans"
            deferred_jewish[("I33886.TW", "I33888.TW")] = "roman_balkans"
        manifest_rows = table((folder / "manifest.tsv").read_bytes())
        evidence_prefixes = tuple(r["name"] + "/" for r in manifest_rows if r["role"] == "evidence")
        has_evidence = bool(evidence_prefixes)
        for network, name in contexts:
            source = Panel.read(folder / (network+".jsonl"))
            original = layer(source, name)
            own_evidence = ({k: v for k, v in original.evidence.items() if k not in deferred_jewish}
                            if network == "jewish" else original.evidence)
            require(expected_births.isdisjoint(original.births) and expected_pairs.isdisjoint(own_evidence),
                    "Conflicting evidence owners")
            expected_births.update(original.births)
            expected_pairs.update(own_evidence)
            for person in source.people:
                # A reviewed shared person or evidence layer may also add contacts across or within sources.
                contacts = combined.adj[person]
                if len(person_networks(merged.people[person])) > 1 or has_evidence:
                    contacts = contacts & source.people.keys()
                if has_evidence:
                    extra = contacts - original.adj[person]
                    dropped = original.adj[person] - contacts
                    require(
                        all(
                            supplemental_contact(combined, tuple(sorted((person, other))), evidence_prefixes)
                            for other in extra
                        ) and all(
                            combined.evidence[tuple(sorted((person, other)))]["evidence"] == "hold"
                            and combined.evidence[tuple(sorted((person, other)))]["source"].startswith(evidence_prefixes)
                            for other in dropped
                        ),
                        "Changed family contacts",
                    )
                else:
                    require(original.adj[person] == contacts, "Changed family contacts")
            for key, record in original.births.items():
                require(combined.births[key] == dict(record, release=merged.digest,
                        source=network + "/" + record["source"]), "Changed family record")
            for key, record in own_evidence.items():
                expected_rec = dict(record, release=merged.digest,
                                    source=network + "/" + record["source"])
                cur = combined.evidence[key]
                if cur == expected_rec:
                    continue
                require(
                    has_evidence
                    and permitted_change(record, cur, validation.is_file())
                    and cur["source"].startswith(evidence_prefixes),
                    "Changed family record",
                )
            if network == "jewish":
                for key, owner in deferred_jewish.items():
                    require(key in original.evidence and key in combined.evidence
                            and original.evidence[key]["evidence"] == combined.evidence[key]["evidence"] == "recorded"
                            and original.evidence[key]["parent"] == combined.evidence[key]["parent"] == "unknown"
                            and combined.evidence[key]["source"].startswith(owner + "/"),
                            "Deferred shared family record changed")
            print(f"Verified {len(original.births)} {network} birth ranges and "
                  f"{len(original.evidence)} comparisons in both releases.")
        extra_pairs = combined.evidence.keys() - expected_pairs
        require(expected_births == combined.births.keys() and
                (expected_pairs <= combined.evidence.keys()
                 and all(combined.evidence[k]["source"].startswith(evidence_prefixes) for k in extra_pairs)
                 if has_evidence else expected_pairs == combined.evidence.keys()),
                "Unexpected evidence in union")
    observed = {(r.entry, r.people, r.span, r.references)
                for r in routes(merged, {}, all_entries=True)}
    expected, starts, registered, tested = set(), set(), set(), 0
    rows = table((folder / "manifest.tsv").read_bytes())
    evidence_prefixes = tuple(r["name"] + "/" for r in rows if r["role"] == "evidence")
    has_evidence = bool(evidence_prefixes)
    for row in rows:
        if row["role"] in ("context", "evidence"):
            continue
        panel = Panel.read(folder / row["file"])
        tested += 1
        if row["role"] != "main":
            continue
        prefix = row["name"] + "/"
        registered |= panel.modern
        for r in routes(panel, {}, all_entries=True):
            expected.add((r.entry, r.people, r.span, tuple(prefix + x for x in r.references)))
        for who in panel.roots:
            before_r = list(routes(panel, {}, root=who))
            after_r = list(routes(merged, {}, root=who))
            before = {(r.people, tuple(prefix + x for x in r.references)) for r in before_r}
            after = {(r.people, r.references) for r in after_r}
            if has_evidence:
                b_dist = {r.last: len(r.people) - 1 for r in before_r}
                a_dist = {r.last: len(r.people) - 1 for r in after_r}
                a_by_target = {r.last: r for r in after_r}
                require(
                    all(t in a_dist and a_dist[t] <= d for t, d in b_dist.items())
                    and all(
                        (a_by_target[t].people, a_by_target[t].references) in before
                        or any(ref.startswith(evidence_prefixes) for ref in a_by_target[t].references)
                        for t in b_dist
                    ),
                    f"Historical reach changed at {who}",
                )
            else:
                require(before == after, f"Historical reach changed at {who}")
            starts.add(who)
    require(starts == merged.roots and registered == merged.modern, "Starting people changed")
    require(expected <= observed if has_evidence else observed == expected, "Placement routes changed")
    print(f"Verified {tested} source panels, {len(starts)} historical starts, "
          f"{len(registered)} participants and {len(observed)} placement routes.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tool", type=Path, default=HERE.parent / "genetic-network-discovery")
    parser.add_argument("--folder", type=Path, default=HERE / "current")
    parser.add_argument("--annotation", type=Path, help="also reproduce the regional AADR v66.p1 extract")
    parser.add_argument("--all-lineages", action="store_true", help="replay every original and combined lineage search")
    parser.add_argument("--workers", type=int, default=1, help="worker processes for lineage replay (Linux fork)")
    args = parser.parse_args()
    compare(args.folder.resolve(), args.tool, args.annotation, args.all_lineages, workers=args.workers)
