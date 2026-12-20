# Portable genetic networks

[Open the current collection](current/README.md) or [use the combined graph](current/merged.jsonl). Each network file in the table is a complete panel for the Genetic Network Discovery program. Copy the contents of `current/` to take a self-contained release elsewhere. The directory name is a relative link to one complete release in `releases/`. Copy the files it points to.

## Choosing a file

| File under `current/` | Use |
|---|---|
| [jewish.jsonl](current/jewish.jsonl) | The primary historical network from Erfurt and Tàrrega, screened modern starts and independent proposals |
| [pacific.jsonl](current/pacific.jsonl) | The Guam and Saipan family panel with measured intervals for recorded pairs |
| [mediterranean.jsonl](current/mediterranean.jsonl) | The four starting burials, earlier comparisons and the recorded family at Qornet ed-Deir |
| [merged.jsonl](current/merged.jsonl) | The union of primary profiles, supported segments and modern entries for historical expansion and placement |
| [alternatives/jewish-exploratory.jsonl](current/alternatives/jewish-exploratory.jsonl) | Shorter Jewish network segments for sensitivity analysis |
| [archive](current/archive/) | The earlier Jewish release and its separate withheld-link replay |

The [counts](current/counts.tsv) separate profiles, pairs, segments, modern entries and proposals. The [manifest](current/manifest.tsv) records each source tree revision, path, size and SHA-256. The network builder supplies measured Jewish intervals and modern starting observations. The Jewish studies repository supplies the family records and review tables. Changes to a study report leave both sources intact.

## What the merged graph means

The union keeps one person for each reviewed shared identifier. The [identity register](identities.tsv) records the four original agreements across the Jewish and Mediterranean panels. These are Dobrić, Osijek, Venosa and QED-7. Each merged profile retains its source memberships and the panels in which it is a starting person. Use [membership.tsv](current/membership.tsv) to see the distinction. No match is inferred from a name, ancestry, first-place ranking or appearance in two panels.

Each segment keeps its original bounds. A source prefix on its reference identifies which panel supplied the evidence. The source studies differ in interval selection, map conventions and quality checks. The 4-centimorgan path rule controls the overlap carried forward by the search. It supplies no common threshold for accepting a new family relationship. The current sources have no shared person with active intervals from multiple panels. A new overlap of that kind stops publication for map and method review. The Pacific study records its chromosome offsets in [map.tsv](current/context/pacific/map.tsv).

The individual source panels retain their own pending nominations. Use the source release and its own register for new work. The merged panel supports read-only navigation without reissuing the same requests. Its own digest differs from all three source releases. Local SQLite histories, raw genomes and results outside committed panels stay in their originating workspaces.

## Look for intermediaries

Use the companion file for the exact panel supplied to Genetic Network Discovery.

| Panel | Family evidence |
|---|---|
| Jewish | [Family records, screened comparisons and medieval birth ranges](current/context/jewish/pedigrees.jsonl) |
| Jewish exploratory | [The same records bound to the shorter-segment panel](current/context/jewish/exploratory.jsonl) |
| Pacific | [Family records, screened comparisons and birth ranges](current/context/pacific/pedigrees.jsonl) |
| Merged | [The Jewish and Pacific records together](current/context/merged/pedigrees.jsonl) |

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
