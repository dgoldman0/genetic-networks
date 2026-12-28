"""Reproduce the historical release indexes byte for byte. New indexes use catalog.release_readme."""
from pathlib import Path

import combined_lineages as combined
import extensions
import regional_lineages as lineages
import supplemental_lineages as supplemental


def render(inventories, paths, files, main, table):
    expanded = "lake_sevan" in main
    index = ["# Portable genetic networks", "",
             "Open [the combined graph](merged.jsonl) for supported historical links and the "
             "original modern starting observations. Use the separate panels for proposals and "
             "measurement requests. A shared profile alone creates no connection.", "",
             "| Panel | Use | Historical people | Linked pairs | Segments | Proposals |",
             "|---|---|---:|---:|---:|---:|"]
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
    if "context/jewish/pedigrees.jsonl" in files:
        index.extend(["## Family searches", "",
                      "Choose the file for the panel you search. "
                      "[Jewish](context/jewish/pedigrees.jsonl) · "
                      "[Jewish exploratory](context/jewish/exploratory.jsonl) · "
                      "[Pacific](context/pacific/pedigrees.jsonl) · "
                      "[Merged](context/merged/pedigrees.jsonl)", "",
                      "Recorded roles and screened contacts can suggest whom to check. "
                      "Only measured intervals support placement. The merged file carries " +
                      ("records from all five panels. The original Mediterranean panel is archived."
                       if expanded else "the Jewish and Pacific records, including their comparison families."), "",
                      "[Jewish evidence by pair](context/jewish/relationships.tsv) · "
                      "[Eastern reviews](context/jewish/reviews.tsv) · "
                      "[Shared chromosome 3 test](context/jewish/intersection.tsv) · "
                      "[Study inputs](context/jewish/inputs.tsv)", ""])
    elif "context/pacific/pedigrees.jsonl" in files:
        # Keep the original index byte-identical for offline verification of older releases.
        index.extend(["[Pacific family records](context/pacific/pedigrees.jsonl) · "
                      "[The same records for the merged panel](context/merged/pedigrees.jsonl)", "",
                      "Use the matching file with the pedigree search. It includes recorded roles, "
                      "birth ranges and separate screening leads for Pacific people only. "
                      "Each search uses its own panel digest. Inferred histories stay in the study.", ""])
    if expanded:
        index.extend(["## Regional records", "",
                      "[Mediterranean families](context/mediterranean/pedigrees.jsonl) · "
                      "[Lake Sevan families](context/lake_sevan/pedigrees.jsonl) · "
                      "[Middle East families](context/middle_east/pedigrees.jsonl)", "",
                      "[Lake Sevan map offsets](context/lake_sevan/map.tsv) · "
                      "[Regional comparison](context/middle_east/mediterranean_summary.tsv) · "
                      "[Hajji Firuz follow-up](context/middle_east/hajji_firuz.tsv)", "",
                      "The Mediterranean and Middle East study rosters include reference samples. "
                      "Use membership.tsv for the people in the union. A shared person retains each "
                      "source membership. Each family record comes from one source.", "",
                      "The regional comparison and lower-coverage Hajji Firuz tables give "
                      "study results for review. Neither table adds links to the network.", ""])
    if lineages.MAPPING in files:
        index.extend(["## Regional Y and mitochondrial searches", "",
                      "[Pacific](context/pacific/lineages.jsonl) · "
                      "[Mediterranean](context/mediterranean/lineages.jsonl) · "
                      "[Lake Sevan](context/lake_sevan/lineages.jsonl) · "
                      "[Middle East](context/middle_east/lineages.jsonl)", "",
                      "Use each file with its own panel in Discovery 0.8.0. For a combined search, "
                      "supply all four sources and the [regional mapping](context/merged/regional_lineages.jsonl) "
                      "with merged.jsonl. People present only in the Jewish panel and modern participants " +
                      ("are outside the four-source mapping." if combined.TABLES & files.keys() else
                       "have no lineage observations in this release."), "",
                      "[Coverage](context/lineage_counts.tsv) distinguishes reported and unflagged labels. "
                      "The [public archive extract](regional_annotations.tsv) preserves warnings and manual Y "
                      "annotations. Only unflagged, identical labels can match. A match alone cannot establish "
                      "a family relationship or a shared autosomal segment.", ""])
    if combined.TABLES & files.keys():
        index.extend(["## Five-panel lineage searches", "",
                      "Use the [Jewish main file](context/jewish/lineages.jsonl) with jewish.jsonl "
                      "or its [exploratory counterpart](context/jewish/exploratory_lineages.jsonl) "
                      "with the alternative panel. For all historical people supply the four regional "
                      "sources and the Jewish main source with the [five-source mapping](context/merged/lineages.jsonl). "
                      "Repeated exports of one observation retain both origins and count once. "
                      "Modern participants have no lineage records.", "",
                      "[Combined coverage](context/merged/lineage_counts.tsv) · "
                      "[Source records](context/jewish/lineage_inputs.tsv) · "
                      "[Family comparisons](context/jewish/lineage_connections.tsv) · "
                      "[Erfurt archive and publication labels](context/jewish/erfurt_labels.tsv) · "
                      "[Reviewed intervals](context/jewish/erfurt_reviews.tsv) · "
                      "[Chromosome 5 overlap](context/jewish/erfurt_overlap.tsv)", ""])
    if extensions.TREES in files:
        index = [line.replace("Only unflagged, identical labels can match.",
                              "The default search requires unflagged, identical labels.")
                     .replace("[Lake Sevan families]", "[Armenian families]")
                     .replace("[Lake Sevan](context/", "[Armenia](context/") for line in index]
        index.extend(["## Armenia and the Iron Age Levant", "",
            "The lake_sevan file now contains all 121 Armenian profiles. The earlier "
            "[Lake Sevan](archive/lake-sevan-original.jsonl) and [Bronze Age](archive/mediterranean-bronze.jsonl) "
            "releases overlap the primary panels. Keep them separate. Both Noratus–Beniamin "
            "comparisons remain on hold for date review.", "",
            "[Armenian decisions](context/lake_sevan/review.tsv) · "
            "[Additional Levantine people](context/mediterranean/additions.tsv) · "
            "[Provisional Iranian labels](context/middle_east/iran_lineages.tsv)", "",
            "The Iranian labels, [Hazor marker checks](context/merged/hazor_placements.tsv), "
            "[Armenian Y observations](context/lake_sevan/y_matrix.tsv), "
            "[Ashkelon and Noratus reads](context/mediterranean/mt_sites.tsv) and "
            "[external Chinese queries](context/merged/external_runs.tsv) are review material. "
            "They contribute no additional automatic calls or measured links.", ""])
        if combined.MAPPING in files:
            index.extend(["For branch-aware searches supply the [reviewed tree projection]"
                          "(context/merged/projection.jsonl) with the five-source mapping. "
                          "This optional comparison includes nested branches. The exact search "
                          "remains available without the projection.", ""])
    if "dulan" in main:
        index = [line.replace("records from all five panels.", "records from all seven panels.")
                     .replace("all four sources", "all six regional sources")
                     .replace("four-source mapping", "six-source regional mapping")
                     .replace("## Five-panel lineage searches", "## Seven-panel lineage searches")
                     .replace("the four regional sources", "the six regional sources")
                     .replace("five-source mapping", "seven-source mapping") for line in index]
        index.extend(["## Silk Road additions (Dulan and Xinjiang)", "",
            "Two public Silk Road panels from Study 28 extend the merged collection to 1,000 "
            "distinct historical profiles: [Dulan](dulan.jsonl) (10 Tubo-period Qinghai burials, "
            "1 reproducible-segment pair) and [Xinjiang](xinjiang.jsonl) (153 Bronze Age through "
            "Historical burials across 38 sites, 13 reproducible-segment pairs and 14 reviewed "
            "family records). Neither panel overlaps earlier sources.", "",
            "[Dulan families](context/dulan/pedigrees.jsonl) · "
            "[Dulan lineages](context/dulan/lineages.jsonl) · "
            "[Xinjiang families](context/xinjiang/pedigrees.jsonl) · "
            "[Xinjiang lineages](context/xinjiang/lineages.jsonl) · "
            "[Xinjiang era/edge audit](context/xinjiang/targeted_audit.tsv)", ""])
    if "xiongnu_mongolia" in main:
        index = [line.replace("records from all seven panels.", "records from all nine panels.")
                     .replace("all six regional sources", "all eight regional sources")
                     .replace("six-source regional mapping", "eight-source regional mapping")
                     .replace("## Seven-panel lineage searches", "## Nine-panel lineage searches")
                     .replace("the six regional sources", "the eight regional sources")
                     .replace("seven-source mapping", "nine-source mapping") for line in index]
        index.extend(["## Eurasian Steppe additions (Xiongnu Mongolia and Iron Age Kazakhstan)", "",
            "Two public Eurasian Steppe panels from Study 15 extend the merged collection to 1,160 "
            "distinct historical profiles: [Xiongnu-period Mongolia](xiongnu_mongolia.jsonl) (77 "
            "burials across 38 sites, 11 reproducible-segment pairs and 12 reviewed family records) "
            "and [Iron Age Kazakhstan](iron_age_kazakhstan.jsonl) (86 burials across 45 sites, 11 "
            "reproducible-segment pairs, 14 recorded pairs and 1 cross-study duplicate-skeleton "
            "identity hold on MJ-51.SG × TAL003.AG). Three Iron Age Kazakhstan Sarmatian profiles "
            "(SBL001.AG, SGZ001.AG, SGZ002.AG) overlap the Jewish comparison set and carry zero "
            "active intervals in either panel.", "",
            "[Xiongnu Mongolia families](context/xiongnu_mongolia/pedigrees.jsonl) · "
            "[Xiongnu Mongolia lineages](context/xiongnu_mongolia/lineages.jsonl) · "
            "[Iron Age Kazakhstan families](context/iron_age_kazakhstan/pedigrees.jsonl) · "
            "[Iron Age Kazakhstan lineages](context/iron_age_kazakhstan/lineages.jsonl) · "
            "[Nearest-ancestry audits](context/merged/steppe_audits.tsv)", ""])
    if "roman_iberia" in main:
        index = [line.replace("records from all nine panels.", "records from all ten panels.")
                     .replace("all eight regional sources", "all nine regional sources")
                     .replace("eight-source regional mapping", "nine-source regional mapping")
                     .replace("## Nine-panel lineage searches", "## Ten-panel lineage searches")
                     .replace("the eight regional sources", "the nine regional sources")
                     .replace("nine-source mapping", "ten-source mapping") for line in index]
        index.extend(["## Roman and Visigothic Iberia addition", "",
            "Study 32 integrates the public Carrión et al. Cell 2026 release with Roman, Late Antique, "
            "and Early Medieval Iberian burials from AADR v66.p1 into [roman_iberia.jsonl](roman_iberia.jsonl) "
            "(296 focal burials, 36 measured 12 cM links including the 568.5 km Castelló–Mérida control "
            "I22103.AGTW × I23273.AG and unannotated-in-AADR Las Gobas link ldo040.SG × ldo257.SG, 172 "
            "reviewed family records, and 3 within-site 22-autosome identity holds: I3983.AG × I4054.AG, "
            "ldo048.SG × ldo249.SG, and ldo058.SG × ldo263.SG), extending the merged graph to 1,447 distinct "
            "historical profiles. Nine AADR Iberian profiles overlap the Jewish comparison set and carry zero "
            "active intervals in the Jewish panel.", "",
            "[Roman Iberia families](context/roman_iberia/pedigrees.jsonl) · "
            "[Roman Iberia lineages](context/roman_iberia/lineages.jsonl) · "
            "[Distant kinship review](context/roman_iberia/distant_leads.tsv) · "
            "[Lucena f4 benchmark](context/roman_iberia/lucena_f4_contrasts.tsv) · "
            "[Release coverage audit](context/roman_iberia/carrion_coverage_audit.tsv)", ""])
    if "roman_italy" in main:
        index = [line.replace("records from all ten panels.", "records from all eleven panels.")
                     .replace("all nine regional sources", "all ten regional sources")
                     .replace("nine-source regional mapping", "ten-source regional mapping")
                     .replace("## Ten-panel lineage searches", "## Eleven-panel lineage searches")
                     .replace("the nine regional sources", "the ten regional sources")
                     .replace("ten-source mapping", "eleven-source mapping") for line in index]
        index.extend(["## Roman and Late Antique Italy addition", "",
            "Study 34 adds 187 focal Roman, Late Antique, and Early Medieval Italian burials "
            "(200 BCE–1000 CE, AADR v66.p1) in [roman_italy.jsonl](roman_italy.jsonl) (22 measured "
            "12 cM links, 25 reviewed family records, and 0 identity holds), extending the merged "
            "graph to 1,607 distinct historical profiles. Two Italian burials already assigned to the "
            "mediterranean panel (R68.SG and VEN015.AG) remain owned by mediterranean (0 links to "
            "roman_italy focal burials), while 27 AADR Italian profiles overlap the Jewish comparison "
            "set and carry zero active intervals in the Jewish panel.", "",
            "[Roman Italy families](context/roman_italy/pedigrees.jsonl) · "
            "[Roman Italy lineages](context/roman_italy/lineages.jsonl) · "
            "[Distant kinship review](context/roman_italy/distant_leads.tsv)", ""])
    if "roman_balkans" in main:
        index = [line.replace("records from all eleven panels.", "records from all twelve panels.")
                     .replace("all ten regional sources", "all eleven regional sources")
                     .replace("ten-source regional mapping", "eleven-source regional mapping")
                     .replace("## Eleven-panel lineage searches", "## Twelve-panel lineage searches")
                     .replace("the ten regional sources", "the eleven regional sources")
                     .replace("eleven-source mapping", "twelve-source mapping") for line in index]
        index.extend(["## Roman and Late Antique Balkans addition", "",
            "Phase 2 (04_eastern_mediterranean/balkans/) adds 186 focal Roman and Late Antique "
            "Balkan/Adriatic burials (200 BCE–1000 CE, AADR v66.p1) in "
            "[roman_balkans.jsonl](roman_balkans.jsonl) (12 measured 12 cM links, 16 reviewed "
            "family records, and 0 identity holds), extending the merged graph to 1,765 distinct "
            "historical profiles. Two Balkan burials already owned by mediterranean (I26709.AG, "
            "I26753.AG) and three anchored in jewish (I33809.TW, I33893.TW, ASZK-1.SG) remain in "
            "their existing panels, while 28 AADR Balkan profiles overlap the Jewish comparison set "
            "(with the shared Hvar recorded arms I33810.TW × I33886.TW and I33886.TW × I33888.TW "
            "owned once by roman_balkans).", "",
            "[Roman Balkans families](context/roman_balkans/pedigrees.jsonl) · "
            "[Roman Balkans lineages](context/roman_balkans/lineages.jsonl) · "
            "[Distant kinship & Croatian benchmark audit](context/roman_balkans/distant_leads.tsv)", ""])
    if "roman_anatolia" in main:
        index = [line.replace("records from all twelve panels.", "records from all thirteen panels.")
                     .replace("all eleven regional sources", "all twelve regional sources")
                     .replace("eleven-source regional mapping", "twelve-source regional mapping")
                     .replace("## Twelve-panel lineage searches", "## Thirteen-panel lineage searches")
                     .replace("the eleven regional sources", "the twelve regional sources")
                     .replace("twelve-source mapping", "thirteen-source mapping") for line in index]
        index.extend(["## Roman and Byzantine Anatolia, Levant, and North Africa addition", "",
            "Phase 3 (04_eastern_mediterranean/anatolia/) completes the contiguous Roman and Late "
            "Antique Mediterranean corridor by adding 79 focal burials (200 BCE–1000 CE, AADR v66.p1, "
            "across Turkey, Lebanon, Syria, and Algeria) in [roman_anatolia.jsonl](roman_anatolia.jsonl) "
            "(3 measured 12 cM links, 6 reviewed family records, and 0 identity holds), extending the "
            "merged graph to 1,832 distinct historical profiles. Three burials already owned by "
            "mediterranean (NEV021.AG, QED-2.SG, QED-7.SG) remain in mediterranean, while 12 AADR "
            "profiles overlap the Jewish comparison set with zero active intervals in the Jewish panel.", "",
            "[Roman Anatolia/EastMed families](context/roman_anatolia/pedigrees.jsonl) · "
            "[Roman Anatolia/EastMed lineages](context/roman_anatolia/lineages.jsonl) · "
            "[Distant kinship review](context/roman_anatolia/distant_leads.tsv)", ""])
    if "punic_greek_med" in main:
        index = [line.replace("records from all thirteen panels.", "records from all fourteen panels.")
                     .replace("all twelve regional sources", "all thirteen regional sources")
                     .replace("twelve-source regional mapping", "thirteen-source regional mapping")
                     .replace("## Thirteen-panel lineage searches", "## Fourteen-panel lineage searches")
                     .replace("the twelve regional sources", "the thirteen regional sources")
                     .replace("thirteen-source mapping", "fourteen-source mapping") for line in index]
        index.extend(["## Phoenician, Punic, Greek, and Etruscan Mediterranean addition", "",
            "Study 36 (36_punic_greek_med/) adds 396 focal Archaic and Classical Mediterranean burials "
            "(950–201 BCE, AADR v66.p1, across 92 sites and 24 publications) in "
            "[punic_greek_med.jsonl](punic_greek_med.jsonl) (26 measured 12 cM links, 44 reviewed "
            "family records, and 1 unannotated Monteriggioni duplicate hold on EV19.SG × EV7A.SG), "
            "extending the merged graph to 2,198 distinct historical profiles. Three earlier overlaps "
            "(I2201.AG, I35325.TW, I7221.SG) remain owned by mediterranean and 23 late-Punic/"
            "Hellenistic burials (-200..-140 BCE) remain owned by the Roman panels, while 30 AADR "
            "profiles overlap the Jewish comparison set with zero active intervals in the Jewish panel.", "",
            "[Punic-Greek Mediterranean families](context/punic_greek_med/pedigrees.jsonl) · "
            "[Punic-Greek Mediterranean lineages](context/punic_greek_med/lineages.jsonl) · "
            "[Distant kinship review](context/punic_greek_med/distant_leads.tsv)", ""])
    if "carpathian_migration" in main:
        index = [line.replace("records from all fourteen panels.", "records from all fifteen panels.")
                     .replace("all thirteen regional sources", "all fourteen regional sources")
                     .replace("thirteen-source regional mapping", "fourteen-source regional mapping")
                     .replace("## Fourteen-panel lineage searches", "## Fifteen-panel lineage searches")
                     .replace("the thirteen regional sources", "the fourteen regional sources")
                     .replace("fourteen-source mapping", "fifteen-source mapping") for line in index]
        index.extend(["## Carpathian Basin, Danube, and Volga-Ural migration addition", "",
            "Study 37 (37_carpathian_migration/) adds 1,611 Early Medieval Central European, Danube, "
            "and Volga-Ural migration-horizon burials (400–1200 CE, AADR v66.p1, across 206 sites and "
            "26 publications) in [carpathian_migration.jsonl](carpathian_migration.jsonl) (1,532 measured "
            "12 cM links including the 118.77 km Tisza Avar pair SZOD1-829.SG × TMH-199.SG, 4,010 reviewed "
            "family records including two Stage 3 raw-BAM/GLIMPSE2 diploid-validated cross-site leads "
            "CGG_2_018927.SG × MGS231.AG and HMSZ-231.SG × SP-2.SG, and one cross-publication duplicate "
            "hold on KFP-7.SG × KUP004.AG), extending the merged graph to 3,721 distinct historical profiles. "
            "Twenty-nine burials carrying existing family arms in jewish remain owned solely by jewish, while "
            "88 arm-free AADR profiles overlap the Jewish comparison set with zero active intervals in the "
            "Jewish panel.", "",
            "[Carpathian migration families](context/carpathian_migration/pedigrees.jsonl) · "
            "[Carpathian migration lineages](context/carpathian_migration/lineages.jsonl) · "
            "[Stage 3 raw-BAM diploid validation](context/carpathian_migration/stage3_validation_summary.tsv) · "
            "[Distant kinship review](context/carpathian_migration/distant_leads.tsv)", ""])
    if "archive/jewish-erfurt-tarrega.jsonl" in files:
        if "ROQ12" in main["jewish"][2].people:
            index.extend(["## Medieval Norwich + ROQ12 Jewish network update", "",
                "Studies 14, 17, and 18, medieval_jewish_kinship, and network_registry/norwich_release "
                "promote the three-Norwich-root + ROQ12 12 cM panel with protocol-matched direct "
                "Norwich modern entries ([jewish.jsonl](jewish.jsonl): 383 profiles, 32 medieval roots "
                "including SB604.SG, SB605.SG, SB676.SG, and un-imputed ROQ12, 197 measured links "
                "across 94 pairs, 1,918 modern starting entries [1,566 Erfurt/Tàrrega + 352 direct "
                "Norwich]) to the primary Jewish panel and the expanded 8 cM panel "
                "([alternatives/jewish-exploratory.jsonl](alternatives/jewish-exploratory.jsonl): 367 "
                "measured links across 161 pairs) to its exploratory counterpart. ROQ12 (FS 164 UE 1213, "
                "0.0072x) enters with 0 imputed segment links and 0 modern entries alongside the "
                "raw-BAM-validated ROQ12 × ROQ2 screen_segment family arm and mtDNA K1a1b1a. Both "
                "Norwich males carry direct BAM YFull 12.03 supplemental marker records in "
                "[prjeb55223_norwich_y.tsv](context/supplemental/prjeb55223_norwich_y.tsv) (SB604.SG "
                "basal J-ZS4306*, SB676.SG basal E-FGC56002*) paired with an audited AADR v66.p1-pinned "
                "Libraries-token exemption clearing their pasted manual-Y library IDs so both auto-group "
                "on Y in Discovery. Direct Norwich entries apply the exact single-allele screening rule "
                "used on Erfurt/Tàrrega; in Study 15/18 3-way GP>=0.99 diploid audits, 175/320 Bray BB "
                "entries and 0/32 Behar AA entries showed positive single-copy LLR_1vs, so downstream "
                "diploid or dual-carrier verification remains required for cross-community inferences. "
                "Earlier 379-profile Jewish baselines remain preserved under "
                "[archive/jewish-erfurt-tarrega.jsonl](archive/jewish-erfurt-tarrega.jsonl) and "
                "[archive/jewish-exploratory-erfurt-tarrega.jsonl](archive/jewish-exploratory-erfurt-tarrega.jsonl); "
                "SB696.SG stays retained as a Questionable research lead and SB606.SG/SB671.SG remain "
                "excluded as archived duplicates of SB605.SG.", "",
                "[Norwich cohort leads](context/jewish/norwich_leads.tsv) · "
                "[Archived pre-Norwich primary](archive/jewish-erfurt-tarrega.jsonl) · "
                "[Archived pre-Norwich exploratory](archive/jewish-exploratory-erfurt-tarrega.jsonl)", ""])
        elif "SB604.SG" in main["jewish"][2].people:
            index.extend(["## Medieval Norwich Jewish network update (including SB604.SG)", "",
                "Studies 14 and 17 and network_registry/norwich_release promote the three-Norwich-root "
                "12 cM panel ([jewish.jsonl](jewish.jsonl): 382 profiles, 31 medieval roots adding "
                "SB604.SG alongside SB605.SG and SB676.SG, 197 measured links across 94 pairs) to the "
                "primary Jewish panel and the expanded three-Norwich-root 8 cM panel "
                "([alternatives/jewish-exploratory.jsonl](alternatives/jewish-exploratory.jsonl): 367 "
                "measured links across 161 pairs) to its exploratory counterpart, alongside SB604.SG's "
                "direct BAM YFull J-ZS4306* supplemental lineage record "
                "([prjeb55223_sb604_y.tsv](context/supplemental/prjeb55223_sb604_y.tsv)). The pre-Norwich "
                "379-profile primary ([archive/jewish-erfurt-tarrega.jsonl](archive/jewish-erfurt-tarrega.jsonl)) "
                "and exploratory ([archive/jewish-exploratory-erfurt-tarrega.jsonl](archive/jewish-exploratory-erfurt-tarrega.jsonl)) "
                "panels remain archived alongside earlier releases. In the Norwich cohort table, SB696.SG "
                "(Questionable AADR assessment) remains retained as a documented research lead pending "
                "separate investigation, and SB606.SG/SB671.SG remain excluded following Study 05's "
                "archived-genome duplication finding against SB605.SG.", "",
                "[Norwich cohort leads](context/jewish/norwich_leads.tsv) · "
                "[Archived pre-Norwich primary](archive/jewish-erfurt-tarrega.jsonl) · "
                "[Archived pre-Norwich exploratory](archive/jewish-exploratory-erfurt-tarrega.jsonl)", ""])
        else:
            index.extend(["## Medieval Norwich Jewish network update", "",
                "Study 14 and network_registry/norwich_release promote the Norwich-inclusive 12 cM panel "
                "([jewish.jsonl](jewish.jsonl): 381 profiles, 30 medieval roots, 164 measured links across "
                "84 pairs) to the primary Jewish panel and the expanded Norwich-inclusive 8 cM panel "
                "([alternatives/jewish-exploratory.jsonl](alternatives/jewish-exploratory.jsonl): 318 measured "
                "links across 149 pairs, combining Study 13's 110 calibrated 8-12 cM Erfurt/Tàrrega links "
                "with 64 Norwich links) to its exploratory counterpart, bringing the fifteen-panel union to "
                "3,723 distinct historical profiles, 3,330 historical starts, 1,893 linked pairs and 4,473 "
                "measured intervals. The pre-Norwich 379-profile primary "
                "([archive/jewish-erfurt-tarrega.jsonl](archive/jewish-erfurt-tarrega.jsonl)) and exploratory "
                "([archive/jewish-exploratory-erfurt-tarrega.jsonl](archive/jewish-exploratory-erfurt-tarrega.jsonl)) "
                "panels remain archived alongside earlier releases. In the Norwich cohort table, SB696.SG "
                "(Questionable AADR assessment) is retained as a documented research lead pending separate "
                "investigation, SB604.SG remains outstanding for recovery, and SB606.SG/SB671.SG remain "
                "excluded following Study 05's archived-genome duplication finding against SB605.SG.", "",
                "[Norwich cohort leads](context/jewish/norwich_leads.tsv) · "
                "[Archived pre-Norwich primary](archive/jewish-erfurt-tarrega.jsonl) · "
                "[Archived pre-Norwich exploratory](archive/jewish-exploratory-erfurt-tarrega.jsonl)", ""])
    if "aegean_anatolia_ba" in main:
        index = [line.replace("records from all fifteen panels.", "records from all sixteen panels.")
                     .replace("all fourteen regional sources", "all fifteen regional sources")
                     .replace("fourteen-source regional mapping", "fifteen-source regional mapping")
                     .replace("## Fifteen-panel lineage searches", "## Sixteen-panel lineage searches")
                     .replace("the fourteen regional sources", "the fifteen regional sources")
                     .replace("fifteen-source mapping", "sixteen-source mapping") for line in index]
        index.extend(["## Bronze Age Aegean, Anatolia, and Eastern Mediterranean addition", "",
            "Study 41 (41_aegean_anatolia_ba/) adds 203 disjoint Bronze Age Aegean, Anatolian, and "
            "Eastern Mediterranean burials (3000–951 BCE, AADR v66.p1, across 12 publications) in "
            "[aegean_anatolia_ba.jsonl](aegean_anatolia_ba.jsonl) (30 measured 12 cM links, 42 reviewed "
            "family records including the Mycenaean Mygdalia bridge and a 15-person three-publication "
            "Minoan kindred at Lasithi, and 0 identity holds), with zero profile overlap against existing "
            "panels.", "",
            "[Bronze Age Aegean/Anatolia families](context/aegean_anatolia_ba/pedigrees.jsonl) · "
            "[Bronze Age Aegean/Anatolia lineages](context/aegean_anatolia_ba/lineages.jsonl) · "
            "[Distant kinship review](context/aegean_anatolia_ba/distant_leads.tsv)", ""])
    if "iron_age_nw_europe" in main:
        index = [line.replace("records from all sixteen panels.", "records from all seventeen panels.")
                     .replace("all fifteen regional sources", "all sixteen regional sources")
                     .replace("fifteen-source regional mapping", "sixteen-source regional mapping")
                     .replace("## Sixteen-panel lineage searches", "## Seventeen-panel lineage searches")
                     .replace("the fifteen regional sources", "the sixteen regional sources")
                     .replace("sixteen-source mapping", "seventeen-source mapping") for line in index]
        index.extend(["## Iron Age and Roman-era Northwestern and Central Europe addition", "",
            "Study 42 (42_iron_age_nw_europe/) adds 1,188 Iron Age and Roman-era Northwestern and "
            "Central European burials (950 BCE–450 CE, AADR v66.p1, across 22 countries) in "
            "[iron_age_nw_europe.jsonl](iron_age_nw_europe.jsonl) (136 measured 12 cM links, 158 reviewed "
            "family records including nine unannotated duplicate/identical-twin identity holds across "
            "Radovesice, Alken Enge, Valkenburg Marktveld, and Bilsk Hillfort plus two Stage 3 raw-BAM/"
            "GLIMPSE2 diploid-validated southern-Scandinavian cross-site leads CGG_2_105934.SG × "
            "CGG_2_106749.SG and CGG_2_106718.SG × CGG_2_107501.SG), bringing the seventeen-panel union "
            "to 5,058 distinct historical profiles, 4,721 historical starts, 2,059 linked pairs and 4,639 "
            "measured intervals. Fifty-six arm-free AADR profiles overlap the Jewish comparison set with "
            "zero active intervals in the Jewish panel.", "",
            "[Iron Age NW/Central Europe families](context/iron_age_nw_europe/pedigrees.jsonl) · "
            "[Iron Age NW/Central Europe lineages](context/iron_age_nw_europe/lineages.jsonl) · "
            "[Stage 3 raw-BAM diploid validation](context/iron_age_nw_europe/stage3_validation_summary.tsv) · "
            "[Distant kinship review](context/iron_age_nw_europe/distant_leads.tsv)", ""])
    if "medieval_mediterranean" in main:
        index = [line.replace("records from all seventeen panels.", "records from all eighteen panels.")
                     .replace("all sixteen regional sources", "all seventeen regional sources")
                     .replace("sixteen-source regional mapping", "seventeen-source regional mapping")
                     .replace("## Seventeen-panel lineage searches", "## Eighteen-panel lineage searches")
                     .replace("the sixteen regional sources", "the seventeen regional sources")
                     .replace("seventeen-source mapping", "eighteen-source mapping") for line in index]
        index.extend(["## High and Late Medieval Mediterranean addition", "",
            "Study 44 (44_medieval_mediterranean/) closes the post-1000 CE Mediterranean gap across "
            "170 High and Late Medieval/Early Modern burials (1001–1850 CE, AADR v66.p1, 13 countries) "
            "in [medieval_mediterranean.jsonl](medieval_mediterranean.jsonl) (11 measured 12 cM links "
            "including three unannotated-in-AADR Portuguese churchyard pairs resolving the São Miguel de "
            "Odrinhas trio to LP114_3:separate_1_3, 11 reviewed family records, and 0 identity holds; one "
            "arm-free profile I20571.AG overlaps the Jewish comparison set).", "",
            "[Medieval Mediterranean families](context/medieval_mediterranean/pedigrees.jsonl) · "
            "[Medieval Mediterranean lineages](context/medieval_mediterranean/lineages.jsonl) · "
            "[Distant kinship review](context/medieval_mediterranean/distant_leads.tsv)", ""])
    if "medieval_nw_europe" in main:
        index = [line.replace("records from all eighteen panels.", "records from all nineteen panels.")
                     .replace("all seventeen regional sources", "all eighteen regional sources")
                     .replace("seventeen-source regional mapping", "eighteen-source regional mapping")
                     .replace("## Eighteen-panel lineage searches", "## Nineteen-panel lineage searches")
                     .replace("the seventeen regional sources", "the eighteen regional sources")
                     .replace("eighteen-source mapping", "nineteen-source mapping") for line in index]
        index.extend(["## Medieval and Early Modern Northwestern Europe addition", "",
            "Study 45 (45_medieval_nw_europe/) adds 879 Medieval and Early Modern Northwestern European "
            "burials (400–1850 CE, AADR v66.p1, across Belgium, United Kingdom, Netherlands, Ireland, and "
            "France; excluding Norwich Jewish well burials) in [medieval_nw_europe.jsonl](medieval_nw_europe.jsonl) "
            "(50 measured 12 cM links including seven unannotated-in-AADR links at Sint-Truiden, Eastry, "
            "Cambridgeshire, and Ely, 72 reviewed family records including 11 unannotated cross-publication "
            "duplicate-skeleton holds at Sint-Truiden pairing Sasso 2024 OLV* with Beneker 2025 ST*, and "
            "18 arm-free profiles overlapping the Jewish comparison set), bringing the nineteen-panel union "
            "to 6,088 distinct historical profiles, 5,770 historical starts, 2,120 linked pairs and 4,700 "
            "measured intervals.", "",
            "[Medieval NW Europe families](context/medieval_nw_europe/pedigrees.jsonl) · "
            "[Medieval NW Europe lineages](context/medieval_nw_europe/lineages.jsonl) · "
            "[Distant kinship review](context/medieval_nw_europe/distant_leads.tsv)", ""])
    if "maghreb_canaries" in main:
        index = [line.replace("records from all nineteen panels.", "records from all twenty panels.")
                     .replace("all eighteen regional sources", "all nineteen regional sources")
                     .replace("eighteen-source regional mapping", "nineteen-source regional mapping")
                     .replace("## Nineteen-panel lineage searches", "## Twenty-panel lineage searches")
                     .replace("the eighteen regional sources", "the nineteen regional sources")
                     .replace("nineteen-source mapping", "twenty-source mapping") for line in index]
        index.extend(["## Maghreb and Canary Islands Amazigh addition", "",
            "Study 47A (47_north_africa/maghreb_canaries/) adds 47 disjoint North African and pre-Hispanic "
            "Canary Islands Amazigh burials (AADR v66.p1: Canary Islands 21, Morocco 17, Tunisia 8, "
            "Algeria 1; 0 reproducible 12 cM panel links, 3 sparse <22-autosome identity holds with 0 "
            "duplicate skeletons, and 1 Stage 3 raw-BAM diploid-validated Gran Canaria founder/community "
            "lead gun005.SG × gun008.SG at 380.1 cM >=4 cM / 169.4 cM >=8 cM / 85.5 cM >=12 cM vs. "
            "36.5-69.4 cM inter-island Tenerife controls; one arm-free profile gun011.SG overlaps the "
            "Jewish comparison set).", "",
            "[Maghreb/Canaries families](context/maghreb_canaries/pedigrees.jsonl) · "
            "[Maghreb/Canaries lineages](context/maghreb_canaries/lineages.jsonl) · "
            "[Stage 3 raw-BAM diploid validation](context/maghreb_canaries/stage3_pair_summary.tsv) · "
            "[Distant kinship review](context/maghreb_canaries/distant_leads.tsv)", ""])
    if "nubia_kulubnarti" in main:
        index = [line.replace("records from all twenty panels.", "records from all twenty-one panels.")
                     .replace("all nineteen regional sources", "all twenty regional sources")
                     .replace("nineteen-source regional mapping", "twenty-source regional mapping")
                     .replace("## Twenty-panel lineage searches", "## Twenty-one-panel lineage searches")
                     .replace("the nineteen regional sources", "the twenty regional sources")
                     .replace("twenty-source mapping", "twenty-one-source mapping") for line in index]
        index.extend(["## Medieval Christian Nubia (Kulubnarti) addition", "",
            "Study 47B (47_north_africa/nubia_kulubnarti/) adds 65 UDG-treated Medieval Christian Nubian "
            "burials from Kulubnarti (711-960 CE, Sudan, Sirak et al. Nat Commun 2021; 4 reproducible "
            "12 cM links, 18 reviewed family records including three Stage 3 raw-BAM diploid-validated "
            "21-S-46 leads I6324.AG × I6336.AG [390.2 cM >=8 cM], I18521.AG × I18522.AG [292.1 cM], and "
            "I18518.AG × I6336.AG [254.5 cM] exceeding all 22 cemetery background pairs [max 166.7 cM], "
            "and 0 identity holds; zero overlap with earlier panels).", "",
            "[Kulubnarti Nubia families](context/nubia_kulubnarti/pedigrees.jsonl) · "
            "[Kulubnarti Nubia lineages](context/nubia_kulubnarti/lineages.jsonl) · "
            "[Stage 3 raw-BAM diploid validation](context/nubia_kulubnarti/stage3_pair_summary.tsv) · "
            "[Distant kinship review](context/nubia_kulubnarti/distant_leads.tsv)", ""])
    if "steppe_altai" in main:
        index = [line.replace("records from all twenty-one panels.", "records from all twenty-two panels.")
                     .replace("all twenty regional sources", "all twenty-one regional sources")
                     .replace("twenty-source regional mapping", "twenty-one-source regional mapping")
                     .replace("## Twenty-one-panel lineage searches", "## Twenty-two-panel lineage searches")
                     .replace("the twenty regional sources", "the twenty-one regional sources")
                     .replace("twenty-one-source mapping", "twenty-two-source mapping") for line in index]
        index.extend(["## Iron Age and Early Migration Eurasian Steppe, Altai, and Tian Shan addition", "",
            "Study 48 (48_steppe_altai/) adds 280 unowned Iron Age and Early Migration Steppe, Altai, "
            "and Tian Shan burials (1200 BCE-600 CE, AADR v66.p1, across 8 countries) in "
            "[steppe_altai.jsonl](steppe_altai.jsonl) (18 measured 12 cM links including the 5-person "
            "Boz-Barmak Saka kindred and two-publication Omsk Sargat link BGD001.AG × I30387.TW, 21 "
            "reviewed family records, 0 focal identity holds, and 17 arm-free profiles overlapping the "
            "Jewish comparison set). Stage 3 raw-BAM diploid validation resolves the 160.5 km cross-border "
            "Kazakhstan-Russia seam bridge BSB002.AG (iron_age_kazakhstan) × MJ-56.SG (steppe_altai) as a "
            "2nd-degree pair (1,622.5 cM >=8 cM, 43 tracts >=12 cM, max 105.2 cM) and classifies the "
            "385.3 km Yenisei pair RISE497.SG × RISE554_alt.SG as sub-12 cM Cisbaikal_LNBA founder IBD "
            "(112.3 cM >=4 cM, 19.5 cM >=8 cM, 0 >=12 cM), bringing the twenty-two-panel union to 6,463 "
            "distinct historical profiles, 6,163 historical starts, 2,152 linked pairs and 4,755 measured "
            "intervals.", "",
            "[Steppe/Altai families](context/steppe_altai/pedigrees.jsonl) · "
            "[Steppe/Altai lineages](context/steppe_altai/lineages.jsonl) · "
            "[Stage 3 raw-BAM diploid validation](context/steppe_altai/stage3_pair_summary.tsv) · "
            "[Cross-panel Steppe seam bridges](context/steppe_altai/seam_bridges.tsv) · "
            "[Distant kinship review](context/steppe_altai/distant_leads.tsv)", ""])
    if "oceania_isea" in main:
        index = [line.replace("records from all twenty-two panels.", "records from all twenty-three panels.")
                     .replace("all twenty-one regional sources", "all twenty-two regional sources")
                     .replace("twenty-one-source regional mapping", "twenty-two-source regional mapping")
                     .replace("## Twenty-two-panel lineage searches", "## Twenty-three-panel lineage searches")
                     .replace("the twenty-one regional sources", "the twenty-two regional sources")
                     .replace("twenty-two-source mapping", "twenty-three-source mapping") for line in index]
        index.extend(["## Oceania and Island Southeast Asia addition", "",
            "Study 50 (50_oceania_americas_panels/oceania_isea/) packages all 182 primary Pacific and "
            "Island Southeast Asia burials from Studies 2 and 3 not already owned by pacific.jsonl "
            "(61 Poseidon 2026_Feldman_Oceania profiles from Fiji, Vanuatu, Tonga, and the Solomon "
            "Islands plus 121 AADR v66.p1 profiles across Papua New Guinea, Taiwan, Palau, Vanuatu, "
            "Micronesia/Pohnpei, Indonesia, Malaysia, French Polynesia, the Philippines, early Guam, "
            "and the Solomon Islands) into [oceania_isea.jsonl](oceania_isea.jsonl) (55 within-site "
            "measured 12 cM links, 62 reviewed family records including 19 AADR/Feldman S1Q controls, "
            "0 focal identity holds, and 0 profile overlaps with earlier panels). Multi-branch "
            "pathPhynder Y assignments from Feldman et al. Cell 2026 remain preserved as flagged "
            "uncertain records pending single-branch resolution.", "",
            "[Oceania/ISEA families](context/oceania_isea/pedigrees.jsonl) · "
            "[Oceania/ISEA lineages](context/oceania_isea/lineages.jsonl) · "
            "[Oceania/ISEA clusters](context/oceania_isea/clusters.tsv)", ""])
    if "americas" in main:
        index = [line.replace("records from all twenty-three panels.", "records from all twenty-four panels.")
                     .replace("all twenty-two regional sources", "all twenty-three regional sources")
                     .replace("twenty-two-source regional mapping", "twenty-three-source regional mapping")
                     .replace("## Twenty-three-panel lineage searches", "## Twenty-four-panel lineage searches")
                     .replace("the twenty-two regional sources", "the twenty-three regional sources")
                     .replace("twenty-three-source mapping", "twenty-four-source mapping") for line in index]
        index.extend(["## Continental Americas addition", "",
            "Study 50 (50_oceania_americas_panels/americas/) packages the complete identity-corrected "
            "1,223-profile continental Americas cohort from Study 5 (212 Poseidon 2026_Sirak_Colombia "
            "profiles from the Eastern Colombian Andes plus 1,011 AADR v66.p1 profiles across 25 "
            "countries/territories) into [americas.jsonl](americas.jsonl) (159 regionally-replicated "
            "measured 12 cM links across 99 recorded controls and 60 screen segments after excluding "
            "64 continental-only isolate-drift pairs, 257 reviewed family records including 196 "
            "controls and 1 audited Chincha Valley cross-assay hold on UC12_25_alt.SG × UC8_8173.SG, "
            "and 0 profile overlaps with earlier panels), bringing the twenty-four-panel union to "
            "7,869 distinct historical profiles, 7,569 historical starts, 2,366 linked pairs and "
            "4,969 measured intervals.", "",
            "[Americas families](context/americas/pedigrees.jsonl) · "
            "[Americas lineages](context/americas/lineages.jsonl) · "
            "[Americas clusters](context/americas/clusters.tsv)", ""])
    if "sarmatian_wielbark" in main:
        index = [line.replace("records from all twenty-four panels.", "records from all twenty-five panels.")
                     .replace("all twenty-three regional sources", "all twenty-four regional sources")
                     .replace("twenty-three-source regional mapping", "twenty-four-source regional mapping")
                     .replace("## Twenty-four-panel lineage searches", "## Twenty-five-panel lineage searches")
                     .replace("the twenty-three regional sources", "the twenty-four regional sources")
                     .replace("twenty-four-source mapping", "twenty-five-source mapping") for line in index]
        index.extend(["## Carpathian Basin Sarmatians and Polish Wielbark addition", "",
            "Study 51 (51_poseidon_steppe_danube/sarmatian_wielbark/) packages 192 unowned Poseidon "
            "profiles from 2025_Schuetz_Sarmatians (155 Hungary/Romania burials; excluding MDH-342_MNT, "
            "a cross-archive duplicate of CGG_2_021898.SG owned by iron_age_nw_europe) and "
            "2026_Golubinski_Maslomecz (37 Polish Wielbark burials, including PL085 whose duplicate "
            "PCA0113.SG is unowned in the union) into [sarmatian_wielbark.jsonl](sarmatian_wielbark.jsonl) "
            "(7 reproducible 12 cM links, 70 reviewed family records including 69 published controls and "
            "1 Stage-2 validated cross-cemetery lead AND-145_MNT × MIJ-4_MNT, 0 focal identity holds, and "
            "0 profile overlaps with earlier panels). Stage 3 raw-BAM diploid validation also resolves the "
            "unannotated 4th-degree cross-panel patrilineal seam bridge KDS-138_MNT (sarmatian_wielbark) × "
            "CGG_2_021922.SG (iron_age_nw_europe) at 275.1 cM >=4 cM / 213.8 cM >=12 cM (max 70.8 cM).", "",
            "[Sarmatian/Wielbark families](context/sarmatian_wielbark/pedigrees.jsonl) · "
            "[Sarmatian/Wielbark lineages](context/sarmatian_wielbark/lineages.jsonl) · "
            "[Cross-panel seam bridges](context/sarmatian_wielbark/seam_bridges.tsv) · "
            "[Stage 3 raw-BAM diploid validation](context/sarmatian_wielbark/stage3_pair_summary.tsv) · "
            "[Sarmatian/Wielbark clusters](context/sarmatian_wielbark/clusters.tsv)", ""])
    if "kazakh_elite_nomads" in main:
        index = [line.replace("records from all twenty-five panels.", "records from all twenty-six panels.")
                     .replace("all twenty-four regional sources", "all twenty-five regional sources")
                     .replace("twenty-four-source regional mapping", "twenty-five-source regional mapping")
                     .replace("## Twenty-five-panel lineage searches", "## Twenty-six-panel lineage searches")
                     .replace("the twenty-four regional sources", "the twenty-five regional sources")
                     .replace("twenty-five-source mapping", "twenty-six-source mapping") for line in index]
        index.extend(["## Iron Age Kazakhstan Elite Nomads addition", "",
            "Study 51 (51_poseidon_steppe_danube/kazakh_elite_nomads/) packages 43 unowned Poseidon "
            "profiles from 2026_Ghalichi_IAEliteNomads (excluding BIR003 = I3867.SG and BIR007 = DA17.SG, "
            "both already owned by iron_age_kazakhstan) into [kazakh_elite_nomads.jsonl](kazakh_elite_nomads.jsonl) "
            "(1 reproducible 12 cM link ESZ011 × ESZ012, 5 reviewed family records including 1 control and "
            "4 Stage-2/Stage-3 validated leads BKB002 × BKB003, BIR004 × BIR005, BIR004 × BIR006, and "
            "BRE016 × BRE027 while excluding structure-confounded .janno false-2nd pair BIR002 × SHI002, "
            "0 focal identity holds, and 0 profile overlaps with earlier panels), bringing the twenty-six-panel "
            "union to 8,104 distinct historical profiles, 7,804 historical starts, 2,374 linked pairs and "
            "4,977 measured intervals. Companion tables preserve 15 cross-panel seam bridges (including "
            "Stage-3 diploid Berel Pazyryk BRE027 × I0562.AG [308.0 cM >=4 cM], Berel × Karaganda/Shilikty "
            "distant bridges, and the localized chr1 SHI008 × C4255.AG.SG cross-border haplotype audit).", "",
            "[Kazakh Elite Nomads families](context/kazakh_elite_nomads/pedigrees.jsonl) · "
            "[Kazakh Elite Nomads lineages](context/kazakh_elite_nomads/lineages.jsonl) · "
            "[Cross-panel seam bridges](context/kazakh_elite_nomads/seam_bridges.tsv) · "
            "[Stage 3 raw-BAM diploid validation](context/kazakh_elite_nomads/stage3_pair_summary.tsv) · "
            "[SHI008 × C4255 chr1 audit](context/kazakh_elite_nomads/stage3_shi008_c4255_audit.tsv) · "
            "[Kazakh Elite Nomads clusters](context/kazakh_elite_nomads/clusters.tsv)", ""])
    if "swahili_coast" in main:
        index = [line.replace("records from all twenty-six panels.", "records from all twenty-seven panels.")
                     .replace("all twenty-five regional sources", "all twenty-six regional sources")
                     .replace("twenty-five-source regional mapping", "twenty-six-source regional mapping")
                     .replace("## Twenty-six-panel lineage searches", "## Twenty-seven-panel lineage searches")
                     .replace("the twenty-five regional sources", "the twenty-six regional sources")
                     .replace("twenty-six-source mapping", "twenty-seven-source mapping") for line in index]
        index.extend(["## Swahili Coast and Post-0 CE East Africa addition", "",
            "Study 17 (17_east_africa/swahili_coast/) adds 76 unowned post-0 CE Kenyan (62) and "
            "Tanzanian (14) burials from AADR v66.p1 into [swahili_coast.jsonl](swahili_coast.jsonl) "
            "(5 reproducible 12 cM within-site links, 21 reviewed family records including 20 archive "
            "controls and 1 sparse 21-autosome hold on I19393.AG × I24663.AG, and 0 profile overlaps "
            "with earlier panels), bringing the twenty-seven-panel union to 8,180 distinct historical "
            "profiles, 7,880 historical starts, 2,379 linked pairs and 4,982 measured intervals. Both "
            "the full cohort fit and the Mtwapa-balanced sensitivity fit (capping Mtwapa at 8 unrelated "
            "burials) produce 0 cross-town (>= 10 km) focal triggers, while four unannotated-in-AADR "
            "within-Mtwapa bridges preserved in distant_leads.tsv join three archive families into an "
            "8-person Swahili kindred spanning African, South Asian (M30d1), and Persian/Arabian "
            "(J-P58/J-Y15152/J-Z2331) uniparental lineages.", "",
            "[Swahili Coast families](context/swahili_coast/pedigrees.jsonl) · "
            "[Swahili Coast lineages](context/swahili_coast/lineages.jsonl) · "
            "[Mtwapa sensitivity audit](context/swahili_coast/mtwapa_sensitivity.tsv) · "
            "[Distant kinship review](context/swahili_coast/distant_leads.tsv) · "
            "[Swahili Coast clusters](context/swahili_coast/clusters.tsv)", ""])
    if "slavic_period" in main:
        index = [line.replace("records from all twenty-seven panels.", "records from all twenty-eight panels.")
                     .replace("all twenty-six regional sources", "all twenty-seven regional sources")
                     .replace("twenty-six-source regional mapping", "twenty-seven-source regional mapping")
                     .replace("## Twenty-seven-panel lineage searches", "## Twenty-eight-panel lineage searches")
                     .replace("the twenty-six regional sources", "the twenty-seven regional sources")
                     .replace("twenty-seven-source mapping", "twenty-eight-source mapping") for line in index]
        index.extend(["## Early Medieval Slavic Horizon and Migration Period Central/SE Europe addition", "",
            "Study 54 (54_slavic_period/) packages 492 deduplicated unique historical profiles from "
            "Poseidon community-archive 2025_Gretzinger_SlavicPeriod v1.0.0 (Gretzinger et al. Nature "
            "2025, 221-1553 CE across Germany, Croatia, Poland, Ukraine, and Latvia; 526 >=20k profiles "
            "collapsed across 27 confirmed 22-autosome duplicate clusters after refuting 4 .janno "
            "Relation_To=identical typos pointing to unrelated individuals OBM004, NDW039, and NDW118, "
            "flagging 4 mt-discordant duplicate clusters, and correcting PC2001's inverted date range) "
            "into [slavic_period.jsonl](slavic_period.jsonl) (335 TV-gated reproducible 12 cM links "
            "[295 main + 40 pure tv_only-rescued links inside Niederwünsch's R-Y2608 patrilineage], "
            "339 reviewed family records including 4 Stage-2 validated Niederwünsch-Steuden cross-site "
            "leads across SP_C008 and SP_C010, 0 cross-panel duplicates or biological kin vs. earlier "
            "panels, and 190 audited ISOGG v15.73 -> YFull 14 Y-DNA crosswalk placements), bringing the "
            "twenty-eight-panel union to 8,672 distinct historical profiles, 8,372 historical starts, "
            "2,714 linked pairs and 5,317 measured intervals.", "",
            "[Slavic Period families](context/slavic_period/pedigrees.jsonl) · "
            "[Slavic Period lineages](context/slavic_period/lineages.jsonl) · "
            "[Cross-panel & Stage-2 validation](context/slavic_period/cross_panel_and_stage2.tsv) · "
            "[Joint SP_C008/SP_C010 trios](context/slavic_period/sp_c008_c010_trios.tsv) · "
            "[ISOGG v15.73 Y crosswalk audit](context/slavic_period/y_crosswalk_isogg1573.tsv) · "
            "[Niederwünsch fold diagnostic](context/slavic_period/niederwuensch_fold_diagnostic.tsv) · "
            "[Slavic Period clusters](context/slavic_period/clusters.tsv)", ""])
    if "alternatives/levant_modern.jsonl" in files:
        index.extend(["## Post-0 CE Levant, Arabia, and Nubia modern-entry alternative panel (Study 52)", "",
            "Study 52 (52_levant_palestinian_mesoscale/) adds a standalone alternative panel "
            "[alternatives/levant_modern.jsonl](alternatives/levant_modern.jsonl) carrying 10 diploid "
            "GLIMPSE2-imputed post-0 CE burials owned across medieval_mediterranean (I11094.AG, "
            "I11095.AG, R3361.SG), roman_anatolia (R12229.SG, R3359.SG, R3473.SG, syr013.SG), "
            "middle_east (I20703.AG, I20705.AG), and nubia_kulubnarti (I6326.AG) alongside 159 "
            "deduplicated public HGDP/SGDP modern genomes (after removing two chr22-identical SGDP "
            "BedouinB technical replicates S_BedouinB-1.DG = HGDP00616.DG and S_BedouinB-2.DG = "
            "HGDP00650.DG), 60 audited >= 8 cM ancIBD links, and 25 audited >= 8 cM modern entries "
            "(0 entries on CEU, Sardinian, Mozabite, or Druze; 0 double-overlap entries at >= 12 cM, "
            "so no main-panel promotion is included in this release). Companion context tables preserve "
            "official imputation-free hapROH (including 484.67 cM >= 4 cM in 8th-century Tell Qarassa "
            "Umayyad burial syr013.SG), phased African tracts, GP99 opposing-homozygote and raw "
            "transversion tract audits (including the Soqotra island coalescence pair I20705.AG × "
            "I20703.AG and the chr15:39.8-47.1 Mb four-way transitive haplotype clique across "
            "syr013.SG, R3359.SG, I11095.AG, and HGDP00649.DG), Discovery placements (12/22 seeded "
            "participants extending across 11 intervals), and dual-carrier same-locus concordance "
            "(2 non-duplicate BedouinB chromosome-1 loci across 4 participants, matched-reassignment "
            "null mean 0.099 loci, upper-tail p = 0.0500 across 2,000 draws).", "",
            "[Levant modern pedigrees](context/levant_modern/pedigrees.jsonl) · "
            "[Stage 2 ancIBD pair summary](context/levant_modern/stage2_ancibd_pair_summary.tsv) · "
            "[Stage 2 official hapROH](context/levant_modern/stage2_official_haproh_summary.tsv) · "
            "[Stage 2 tract audit](context/levant_modern/stage2_tract_audit.tsv) · "
            "[Discovery concordance](context/levant_modern/concordance_summary.tsv) · "
            "[Discovery placements](context/levant_modern/placements_summary.tsv)", ""])
    supp_files = supplemental.tables(files)
    if supp_files:
        links = " · ".join(f"[{Path(p).stem}]({p})" for p in supp_files)
        index.extend(["## Supplemental BAM-recovered lineage standard", "",
            "Canonical supplemental lineage tables under `context/supplemental/*.tsv` attach "
            "BAM-derived `method=markers` assignments alongside untouched archive records, with "
            "SHA-256 provenance, marker call locators, and calibrated support tiers (`supported` "
            "for high-QC calls, `reported` for moderate-QC calls, and flagged `uncertain` for "
            "low-QC calls). In the optional tree projection (`context/merged/projection.jsonl`), "
            "multi-origin systems declare explicit `origins` so archive and BAM-recovered calls "
            "compare on a single reference tree without altering source provenance.", "",
            "Supplemental lineage tables in this release: " + links, ""])
    if extensions.Y_CROSSWALK in files:
        cw_rows = table(files[extensions.Y_CROSSWALK])
        n_mapped = sum(r["status"] == "mapped" for r in cw_rows)
        n_unmapped = sum(r["status"] == "unmapped" for r in cw_rows)
        index.extend(["## Audited non-AADR / Poseidon Y-DNA projection crosswalk", "",
            "In `context/merged/projection.jsonl`, exact-name non-AADR/Poseidon archive Y calls "
            "matching `Yleaf YFull 14` verbatim (`2026_Sirak_Colombia`, `Carrión 2026`, Tàrrega "
            "`ROQ2`/`ROQ7`, and `Ghalichi 2026` `SHI004`) project directly via `observations` under "
            "an explicit `(archive, reported, None, None)` origin, while marker-anchored non-identical "
            f"labels (`{n_mapped}` mapped, `{n_unmapped}` conservatively unmapped) project via the "
            "SHA-256-pinned crosswalk table without modifying raw published archive strings. "
            "Calls carrying `*(x...)` negative exclusions remain flagged in the crosswalk so "
            "downstream branch hits can be audited against the preserved raw exclusion list.", "",
            f"[Audited Y-DNA crosswalk]({extensions.Y_CROSSWALK})", ""])
    return "\n".join(index).encode()
