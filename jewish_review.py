"""Replay archived Jewish comparisons without changing measured links or family records."""
from collections import Counter, defaultdict
from schema_v1 import Span, decode, encode, number, require

PREFIX = "context/jewish/review/"
SCREENS = "context/merged/jewish_screens.jsonl"
FILES = {PREFIX + name + ".tsv" for name in (
    "backward chr6_conditional chr6_geometry chr6_intersections chr6_samples cross_panel "
    "decisions entries erfurt identity identity_counts identity_samples inputs quartets "
    "reads reference regional rejected replay reserved").split()}
HISTORY = {PREFIX + name + ".tsv" for name in
           ("window_index", "phase_review_primary", "phase_review_sensitivity",
            "holdout_allele_audit", "validation_gates")}
FAMILY = "context/jewish/relationships.tsv"
EAST = "context/jewish/reviews.tsv"
ALT = "alternatives/jewish-exploratory.jsonl"
PROTOCOL = "reserved-autosomal-ibd1-v1"


def key(r):
    return tuple(sorted((r["a"], r["b"])))


def span(r):
    return Span.parse([int(r[k]) for k in ("chrom", "start_bp", "end_bp")] +
                      [r["start_cm"], r["end_cm"]])


def vote(row, prefix):
    """Apply the two strict rate comparisons to counts, without rounding."""
    n, t, d, v, m, u, e, w = (number(row[prefix + pos + "_" + col])
                             for pos in ("in", "out") for col in ("n", "tv", "diff", "diff_tv"))
    require(all(x == int(x) for x in (n, t, m, u)) and 0 <= v <= t <= n and
            0 <= d-v <= n-t and 0 <= w <= u <= m and 0 <= e-w <= m-u, "Invalid reserved counts")
    if n < 30 or t < 6 or m < 300 or u < 60 or not e or not w:
        return "sparse"
    return "pass" if 10*d*m < 9*e*n and v*u < w*t else "fail"


def reserved(panel, rows):
    measured = {l.ref: l for l in panel.links if l.ref.startswith("jewish/")}
    accepted, failed, seen = defaultdict(list), defaultdict(list), set()
    for i, r in enumerate(rows, 2):
        ref = "jewish/" + r["ref"]
        s = span(r)
        require(ref not in seen and s.chrom <= 22 and s.length >= 12 and r["strict"] in ("0", "1")
                and not any(c == s.chrom and lo <= s.end_bp and hi >= s.start_bp for c, lo, hi in
                            [(6, 25000000, 35000000), (8, 7000000, 13000000)]), ref)
        seen.add(ref)
        for p in ("check", "audit"):
            require(vote(r, p + "_") == r[p], f"Reserved decision changed at {ref}")
        source = [PREFIX + "reserved.tsv", str(i)]
        if r["check"] == r["audit"] == "pass":
            link = measured.pop(ref, None)
            require(link and (link.a, link.b) == key(r) and link.span == s and
                    panel.link_maps[link] == "grch37_jewish_imputed", f"Unbound Jewish segment {ref}")
            accepted[key(r)].append((link, r["strict"] == "1", source))
        else:
            failed[key(r)].append((r, source))
    require(not measured and len(seen) == 421 and len(accepted) == 94 and
            sum(map(len, accepted.values())) == 197, "Incomplete Jewish segment replay")
    return accepted, failed


def raw_results(rows, family):
    tests = defaultdict(dict)
    for i, r in enumerate(rows, 2):
        k = key(r)
        label = r["pair_audit"], r["stratum"]
        ratio = number(r["ratio_in_out"])
        require(k == tuple(sorted((r["iid1"], r["iid2"]))) and k in family
                and label not in tests[k] and r["domain"] == "AUT" and r["metric_type"] == "READ_P0"
                and r["stratum"] in ("ALL_TRIM2", "ALL_TRIM2_TV") and min(int(r["n_in"]), int(r["n_out"])) > 0
                and 0 < ratio < 1 and number(r["val_out"]) > 0 and
                abs(number(r["val_in"])/number(r["val_out"]) - ratio) < number(".0001"),
                f"Invalid Jewish read evidence {k}")
        tests[k][label] = (r["ratio_in_out"], [PREFIX + "reads.tsv", str(i)])
    require(len(tests) == 5 and len(rows) == 12, "Incomplete read evidence")
    for k, results in tests.items():
        names = {name for name, _ in results}
        require(len(results) == 2*len(names) and any(
            (results[name, "ALL_TRIM2"][0], results[name, "ALL_TRIM2_TV"][0]) ==
            (family[k]["read_ratio"], family[k]["read_ratio_tv"]) for name in names),
            "Unmatched autosomal read comparison")
    return tests


def decisions(panel, pairs, read, check):
    family = {key(r):r for r in read(FAMILY)}
    accepted, failed = reserved(panel, read(PREFIX + "reserved.tsv"))
    tests = raw_results(read(PREFIX + "reads.tsv"), family)
    seen = set()
    required = {k for k,r in family.items() if r["medieval_starts"] == "2" and
                r["evidence"] in {"parent_child", "recorded", "screen_segment", "lead"}}
    for i, r in enumerate(read(PREFIX + "decisions.tsv"), 2):
        k = key(r)
        require(k not in seen and k in pairs and pairs[k]["status"] == "unassessed" and k in family,
                f"Unresolved conflict in Jewish review {k}")
        seen.add(k)
        row = pairs[k]
        f = family[k]
        refs = accepted.get(k, [])
        source = [PREFIX + "decisions.tsv", str(i)]
        require(int(r["accepted"]) == int(f["main_segments"]) == len(refs)
                and int(r["strict"]) == sum(strict for _, strict, _ in refs), f"Segment totals {k}")
        primary, used = None, []
        status = "retained"
        if refs:
            require(r["basis"] == "reserved", "Unexpected screen basis")
            primary = "jewish-screen"
            check(row, primary, "screen", [FAMILY, encode(k)],
                  f'{len(refs)} primary intervals met the study criteria.', protocol=PROTOCOL)
            check(row, "jewish-replay", "replay", source,
                  "Both reserved marker decisions reproduced on each accepted interval.",
                  depends=[primary], protocol=PROTOCOL)
            used.append("jewish-replay")
            reason = (f'{len(refs)} accepted intervals reproduced. {r["strict"]} also met the '
                      'region and density sensitivity filter. The two partitions define the primary test.')
            for link, strict, src in refs:
                check(row, "jewish-density-" + link.ref, "markers", src,
                      "Secondary region and density filter on this interval only.",
                      outcome="pass" if strict else "fail", protocol="jewish-region-density",
                      scope="interval")
                row["checks"][-1].update(link=link.ref, map_id=panel.link_maps[link], span=link.span.values())
        elif r["basis"] == "documented":
            require(f["family"].startswith("1.0d") and f["recurring_screen"] == "1" and
                    f["evidence"] in {"recorded","parent_child"}, "Family nomination")
            reason = "Documented first-degree relationship with recurring genome-wide support. Degree and direction are separate."
            row["sources"].append([FAMILY, encode(k)])
        elif r["basis"] == "reads":
            require(k == ("ROQ12", "ROQ2") and k in tests and f["replay"] == "NA", "Read nomination")
            reason = "Both autosomal read fits support investigation. ROQ12 has no primary imputed segment."
        else:
            require(r["basis"] == "conflicting" and k in tests and f["replay"] == "fail" and
                    any("fail" in (s["check"], s["audit"]) for s, _ in failed[k]), "Missing contrary result")
            status = "review"
            reason = "Read support and exploratory sharing coexist with a failed primary replay."
            for s, src in failed[k]:
                check(row, "jewish-" + s["ref"], "screen", src,
                      f'{s["ref"]} check {s["check"]}, audit {s["audit"]}.',
                      outcome="fail" if "fail" in (s["check"], s["audit"]) else "sparse", protocol=PROTOCOL)
        for j, ((name, markers), (value, src)) in enumerate(sorted(tests.get(k, {}).items())):
            check(row, f"jewish-read-{j}", "raw", src,
                  f"{name} {markers} mismatch ratio {value}. Shared library history is possible.",
                  protocol="stage3b-autosomal-read-p0")
        row.update(status=status, review=dict(source=source, reason=reason, primary=primary,
                                             used=used, required=[], independent=None, supersedes=None))
    require(seen == (required | set(accepted)) and len(seen) == 98 and tests.keys() <= seen,
            "Incomplete Jewish family review")


def entry_tests(panel, read):
    entries = {(e.seed, e.origin): e for e in panel.entries}
    triples = set()
    for r in read(PREFIX + "entries.tsv"):
        k = r["seed"], r["norwich"]
        e = entries.get(k)
        require(k not in triples and e and {e.a,e.b} == {r["mod_a"],r["mod_b"]} and e.span == span(r),
                "Norwich entry mismatch")
        triples.add(k)
    totals = Counter()
    for r in read(PREFIX + "quartets.tsv"):
        for col in ("origin_a", "origin_b"):
            e = entries.get((r["seed"], r[col]))
            require(e and {e.a,e.b} == set(key(r)), "Norwich quartet mismatch")
        positive = min(number(r["dip4_llr_1v2"]),number(r["dip4_llr_1vs"])) > 0
        require(int(r["both_positive"]) == positive and r["dip4_matched"] == "1", "Quartet outcome")
        totals[r["panel"], positive] += 1
    require(len(triples) == 352 and totals == {("main",True):10, ("main",False):1,
            ("exploratory",True):53, ("exploratory",False):2}, "Norwich replication totals")


def erfurt_tests(read):
    """Report each two-part test together, keeping the capture result explicitly separate."""
    cases = defaultdict(dict)
    path = PREFIX + "erfurt.tsv"
    for i, r in enumerate(read(path), 2):
        item = r["ref"], r["assay"], r["span"]
        require(vote(r, "") == r["result"] and r["partition"] not in cases[item],
                "Erfurt control mismatch")
        cases[item][r["partition"]] = (i, r)
    require(len(cases) == 9 and all(set(v) == {"check", "audit"} for v in cases.values()),
            "Incomplete Erfurt audit")
    metadata = {r["id"]:r for r in read(PREFIX + "identity_samples.tsv")}
    require(metadata["I14847.AG"]["libraries"] == metadata["I14847.SG"]["libraries"] ==
            "S14847.Y1.E1.L1", "Check Erfurt library provenance")
    for (ref, assay, span_name), parts in cases.items():
        if assay != "registered" or span_name == "added_left":
            continue
        i, r = parts["check"]
        j, t = parts["audit"]
        require(all(r[k] == t[k] for k in ("first","second","chrom","start_bp","end_bp"))
                and (r["result"], t["result"]) == ("pass","fail"), "Review changed Erfurt result")
        detail = f'chr{r["chrom"]}:{r["start_bp"]}-{r["end_bp"]} check pass, audit fail'
        if r["first"] == "I14847.SG":
            contrast = cases[ref, "supplement", span_name]
            x, y = [contrast[p][1] for p in ("check", "audit")]
            require(all(s["first"] == "I14847.AG" and all(s[k] == r[k] for k in
                        ("second","chrom","start_bp","end_bp")) for s in (x,y)), "Erfurt assay contrast")
            detail += f'. Separate I14847.AG check {x["result"]}, audit {y["result"]} (same library ID)'
        yield (tuple(sorted((r["first"],r["second"]))), "jewish-erfurt-" + span_name,
               detail, [path, encode([i,j])])


def window_history(read, pairs):
    """Recover missing-pair screens. Keep sparse windows and failed checks distinct."""
    raw = read(PREFIX + "reserved.tsv")
    entries = read(PREFIX + "window_index.tsv")
    missing = {i:r for i,r in enumerate(raw, 2) if key(r) not in pairs}
    require(len(entries) == len(missing) == 33, "Incomplete reserved window history")
    rechecked = {r["ref"]:r for r in read(PREFIX + "erfurt.tsv")
                 if r["span"] == "previous" and r["assay"] == "registered"}
    for row in entries:
        i = int(row["line"])
        r = missing.pop(i, None)
        require(r and all(row[k] == r[k] for k in ("ref","a","b","chrom","start_bp","end_bp","check","audit"))
                and (r["check"],r["audit"]) != ("pass","pass"),
                "Unmatched reserved window")
        if r["ref"] in rechecked:
            t = rechecked[r["ref"]]
            require(row["source"] == "erfurt" and key(r) == tuple(sorted((t["first"],t["second"])))
                    and all(r[k] == t[k] for k in ("chrom","start_bp","end_bp")), "Repeated Erfurt window")
            continue
        require(row["source"] == "reserved", "Unknown window source")
        detail = (f'chr{r["chrom"]}:{r["start_bp"]}-{r["end_bp"]} check {r["check"]}, '
                  f'audit {r["audit"]}. Applies only to this interval.')
        yield (key(r), "jewish-reserved", detail, PREFIX+"reserved.tsv", i)


def attach(panel, pairs, read, check, files, cite):
    decisions(panel, pairs, read, check)
    entry_tests(panel, read)
    people = panel.people.keys() - panel.reserved
    priors = []
    def prior(k, study, outcome, path, line):
        if k not in pairs and set(k) <= people:
            priors.append(dict(kind="prior", a=k[0], b=k[1], test=study, outcome=outcome,
                               source=[path, str(line)]))

    tests = read(PREFIX + "cross_panel.tsv")
    require(len(tests) == 876 and len({key(r) for r in tests}) == 572, "Cross-panel coverage")
    for i, r in enumerate(tests, 2):
        require(r["study"] in ("16","17") and r["joint"] == r["trigger"] == "0" and
                r["pair_role"].startswith("cross_panel:"), "Unreviewed cross-panel outcome")
        prior(key(r), "jewish-" + r["study"], "no_joint_trigger_" + r["evidence"], PREFIX+"cross_panel.tsv", i)
    for i, r in enumerate(read(PREFIX + "rejected.tsv"), 2):
        require(r["outcome"] in ("REJECTED_ARTIFACT","REJECTED_HIGH_OH"), "Unexpected window disposition")
        prior(key(r), "jewish-" + r["study"] + "-window",
              r["window_cm"]+" "+r["outcome"], PREFIX+"rejected.tsv", i)
    for i, r in enumerate(read(EAST), 2):
        prior(key(r), "jewish-eastern", f'{r["window"]} {r["result"]} proposal {r["proposal"]}', EAST, i)
    for i, r in enumerate(read(PREFIX+"regional.tsv"), 2):
        s = span(r)
        prior(key(r), "jewish-" + r["test"], f'chr{s.chrom}:{s.start_bp}-{s.end_bp} {r["interpretation"]}',
              PREFIX+"regional.tsv", i)
    for k, name, outcome, source in erfurt_tests(read):
        prior(k, name, outcome, *source)
    if HISTORY <= files.keys():
        for item in window_history(read, pairs):
            prior(*item)
    # A shorter alternative stays visible without becoming an observed primary pair.
    cite(ALT)
    for i, line in enumerate(files[ALT].decode().splitlines(), 1):
        r = decode(line)
        if r["kind"] == "link":
            prior(key(r), "jewish-exploratory", r["ref"] + " alternative only", ALT, i)
    return priors


def screens(panel, rows):
    """Unmeasured, protocol-separated intervals only. Never use these as graph edges."""
    people = panel.people.keys() - panel.reserved
    seen, result = set(), []
    for i, r in enumerate(rows, 2):
        require(r["test"] in {"levant22","extension22","sidon23","hesi24","chr6_unjoined"},
                "Unknown regional protocol")
        a,b = key(r)
        s = span(r)
        if r["test"] == "hesi24" or not {a,b} <= people:
            continue
        item = r["test"], a, b, s
        require(a != b and item not in seen and s.chrom <= 22, "Repeated or invalid regional span")
        seen.add(item)
        result.append(dict(release=panel.digest, build=panel.build, source="jewish-" + r["test"],
                           a=a, b=b, span=s.values(), ref=f"regional.tsv/{i}"))
    return "".join(encode(r)+"\n" for r in result).encode()
