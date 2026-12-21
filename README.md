# Portable genetic networks

[Open the current collection](current/README.md) or [use the combined graph](current/merged.jsonl). Each network file in the table is a complete panel for the Genetic Network Discovery program. Copy the contents of `current/` to take a self-contained release elsewhere. The directory name is a relative link to one complete release in `releases/`. Copy the files it points to.

## Choosing a file

| File under `current/` | Use |
|---|---|
| [jewish.jsonl](current/jewish.jsonl) | The primary historical network from Erfurt and Tàrrega, screened modern starts and independent proposals |
| [pacific.jsonl](current/pacific.jsonl) | The Guam and Saipan family panel with measured intervals for recorded pairs |
| [mediterranean.jsonl](current/mediterranean.jsonl) | The four starting burials, the other eight historical profiles and 68 earlier people from the Levant |
| [lake_sevan.jsonl](current/lake_sevan.jsonl) | 52 people in Armenia with five starting roles and seven reported family pairs |
| [middle_east.jsonl](current/middle_east.jsonl) | 137 people from Iran, Iraq, Bahrain and Soqotra, all available as starts |
| [merged.jsonl](current/merged.jsonl) | The union of primary profiles, supported segments and modern entries for historical expansion and placement |
| [alternatives/jewish-exploratory.jsonl](current/alternatives/jewish-exploratory.jsonl) | Shorter Jewish network segments for sensitivity analysis |
| [archive](current/archive/) | The original twelve-person Mediterranean panel, the earlier Jewish release and its separate withheld-link replay |

The [counts](current/counts.tsv) separate profiles, pairs, segments, modern entries and proposals. The [manifest](current/manifest.tsv) records each source tree revision, path, size and SHA-256. The network builder supplies measured Jewish intervals and modern starting observations. The Jewish studies repository supplies the family records and review tables. Changes to a study report leave both sources intact.

## What the merged graph means

The five panels contain 768 historical profiles for **763 distinct people**. The [identity register](identities.tsv) records four overlaps between the Jewish and Mediterranean panels at Dobrić, Osijek, Venosa and Qornet ed-Deir, and one between the Jewish and Middle East panels at Jaher Di Aberho on Soqotra. Each person has a single merged record with an assay ID, archive master ID, source memberships (`networks`) and starting roles (`root_in`). [Membership](current/membership.tsv) also lists which panel supplied active intervals. These labels describe study participation. They carry no ancestry assignment.

The two records of I21116.AG agree on specimen SHP375/SK7/2, male sex, assay, site and calibrated date of 645–759 CE. The archive quality assessment is `Pass` and the review flag is `none`. Only the Middle East study uses him as a starting person. He carries no active interval in either panel. As with the four other shared people, his appearance in two studies creates no genetic connection.

The expansion from 507 to 763 people adds 27 measured pairs. Four are in the Bronze Age Levant, seven around Lake Sevan and 16 in the Middle East. All 27 fall within the added groups. The [regional screen](current/context/middle_east/mediterranean_summary.tsv) scored 2,471 additional pairs between the Eastern Mediterranean and Middle East samples and rechecked 797. None qualified. Those tests use wider study rosters, including comparison people who are absent from the portable panels.

Each segment keeps its original bounds. A source prefix on its reference identifies which panel supplied the evidence. The source studies differ in interval selection, map conventions and quality checks. The 4-centimorgan path rule controls the overlap carried forward by the search. It supplies no common threshold for accepting a new family relationship. The current sources have no shared person with active intervals from multiple panels. A new overlap of that kind stops publication for map and method review. The Pacific study records its chromosome offsets in [map.tsv](current/context/pacific/map.tsv).

The individual source panels retain their own pending nominations. Use the source release and its own register for new work. The merged panel supports read-only navigation without reissuing the same requests. It has its own digest. Local SQLite histories and raw genomes stay in their originating workspaces.

### Evidence and coordinates at the regional boundaries

The [Mediterranean panel](current/mediterranean.jsonl) preserves all 17 original intervals and adds one repeated 12-centimorgan window per qualifying published pair, excluding chromosome 18. The [Middle East windows](current/context/middle_east/main_windows.tsv) use all 22 autosomes. Both studies check the residual signal after removing the window's chromosome. The [Lake Sevan intervals](current/context/lake_sevan/segments.tsv) include the original all-marker stretches of at least eight centimorgans for the seven reported pairs, with [chromosome offsets](current/context/lake_sevan/map.tsv) for nonnegative map positions. The source data distinguish a genetic assay identifier in the Lake Sevan panel from its laboratory method in the roster.

The [Bronze Age families](current/context/mediterranean/families.tsv), [Sevan cases](current/context/lake_sevan/cases.tsv), [Middle East comparisons](current/context/middle_east/comparisons.tsv) and [lower-coverage Hajji Firuz comparison](current/context/middle_east/hajji_firuz.tsv) preserve leads outside the measured graph. Those tables alone cannot support a search through a shared interval.

## Look for intermediaries

Use the companion file for the exact panel supplied to Genetic Network Discovery.

| Panel | Family evidence |
|---|---|
| Jewish | [Family records, screened comparisons and medieval birth ranges](current/context/jewish/pedigrees.jsonl) |
| Jewish exploratory | [The same records bound to the shorter-segment panel](current/context/jewish/exploratory.jsonl) |
| Pacific | [Family records, screened comparisons and birth ranges](current/context/pacific/pedigrees.jsonl) |
| Mediterranean | [Burial ranges and nine reported pairs](current/context/mediterranean/pedigrees.jsonl) |
| Lake Sevan | [Birth bounds, reported families and two maternal directions](current/context/lake_sevan/pedigrees.jsonl) |
| Middle East | [Birth bounds, 44 reported pairs and the twin hold](current/context/middle_east/pedigrees.jsonl) |
| Merged | [Records from all five primary panels](current/context/merged/pedigrees.jsonl) |

The [Jewish comparison table](current/context/jewish/relationships.tsv) separates records, genome-wide leads, read checks and segment counts. The [eastern review](current/context/jewish/reviews.tsv) reports the status of earlier nominations. Two proposals share [one chromosome 3 test](current/context/jewish/intersection.tsv) for Qornet ed-Deir and Erfurt. That test remains open. A proposal alone creates no contact. Only measured intervals can carry a modern starting observation.

Run the following from the Genetic Network Discovery checkout with `COLLECTION` set to the portable `current` directory. The first example hides a documented Erfurt sibling comparison and finds the mother through her two recorded relationships. The second hides the Pacific comparison between a grandmother and grandson. Each command needs a fresh output directory.

```sh
python3 -B -m genetic_network.pedigrees "$COLLECTION/jewish.jsonl" \
  --evidence "$COLLECTION/context/jewish/pedigrees.jsonl" \
  --between I14853.AG I14898.AG --hide I14853.AG I14898.AG --out work/erfurt

python3 -B -m genetic_network.pedigrees "$COLLECTION/merged.jsonl" \
  --evidence "$COLLECTION/context/merged/pedigrees.jsonl" \
  --between I24576.AG I24596.AG --hide I24576.AG I24596.AG --out work/indirect
```

The refresh checks the source digest, reviewed identities, assay and panel membership before attaching records to the merged digest. A new panel requires matching family evidence. Older releases remain verifiable. The historical studies retain the model scores, simulations and underlying observations.

## Refresh and replay

From this directory, run `python3 -B catalog.py` to refresh immediately. The user timer checks the local `main` branches about every five minutes during a login session. It reads only committed files. It makes no network requests, submits no jobs, changes no source repositories and makes no Git commits. The timer needs the three sibling workspaces named in the collection code. The portable panels can be read independently.

The [source list](sources.tsv) distinguishes main panels from alternatives, replays and context. Newly committed files ending in `/outputs/panel.jsonl` in the three public repositories are copied under `additional/` pending review, excluding baseline and work directories. Register new variants at other paths explicitly. Before adding a panel to the union, review its identifiers, coordinate conventions, family definitions, roots and evidence. Add confirmed cross-panel identities to the register and update the checks if a new evidence source or map transformation is required.

A complete release is built in a temporary directory and verified before the current pointer moves. Identical refreshes keep the pointer fixed. Older versions remain available. A malformed panel, incompatible build, unreviewed duplicate or new cross-map connection leaves the last successful collection in place. Inspect `systemctl --user status genetic-networks-refresh.service` and `journalctl --user -u genetic-networks-refresh.service` for errors.

| Command | Check |
|---|---|
| `python3 -B catalog.py --check` | Compare the current files byte for byte with committed sources and the rebuilt union |
| `python3 -B catalog.py --verify current` | Check the release offline from the saved panel inputs |
| `python3 -B verify.py` | Use the original network builder to compare all historical starts and modern placement routes |
| `python3 -B -m unittest -v` | Check source isolation, overlap safeguards, candidate exclusion, recovery after failed updates and new panel detection |

The source of [schema_v1.py](schema_v1.py) is `genetic_network/model.py` at `19d26cbef83d5f78c41d077c21509c993d71fb00` of `dgoldman0/genetic-network-discovery`. The collection checks its digest. The automatic refresh reads source data without executing code from those repositories. Run `python3 -B refresh_timer.py` once on the original Linux host to install the local user timer. To stop refreshing, run `systemctl --user disable --now genetic-networks-refresh.timer`. No background service is needed on a machine using a copied release.

## License

Code in this repository is licensed under the [MIT License](LICENSE). Derived portable panels, tables, manifests, and documentation are licensed under [CC BY 4.0](LICENSE-DATA). Upstream public genomic archives cited in each source manifest remain governed by their original terms and citation requirements.
