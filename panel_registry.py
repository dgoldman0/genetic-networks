"""Ordered regional panels, their admission groups and their replay rules."""
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

import lineage_sources as sources
import roster_reviews as reviews
from schema_v1 import require


class Screen(Enum):
    """Protocols with distinct rules for recovering family arms and measured links."""
    MEDITERRANEAN = "mediterranean"
    SEVAN = "sevan"
    MIDDLE_EAST = "middle_east"
    DULAN = "dulan"
    XINJIANG = "xinjiang"
    FOCAL = "focal"
    STAGE3 = "stage3"
    REGIONAL = "regional"
    SLAVIC = "slavic"
    VIKING = "viking"
    PREHISTORIC = "prehistoric"
    SURFACE = "surface"
    CAPTURE = "capture"


class AdditionalLeads(Enum):
    ISLAND = "island"
    STEPPE = "steppe"


def focal(row):
    return row["group"] == "focal"


@dataclass(frozen=True, kw_only=True)
class Roster:
    """Select primary people and reproduce the study's identity and quality annotations."""
    select: Callable[[dict[str, str]], bool] = focal
    reviews: dict[str, str] = field(default_factory=dict)
    notes: dict[str, str] = field(default_factory=dict)
    quality_notes: tuple[tuple[str, str], ...] = ()
    shared_lots: frozenset[tuple[str, str]] = frozenset()
    missing_codes: tuple[str, ...] = ()
    missing_code_publication: str | None = None
    accepted: tuple[str, ...] = ("Pass",)
    verbatim_external_warnings: bool = False
    duplicate_clusters: bool = False
    include_bridges: bool = False


@dataclass(frozen=True)
class PanelSpec:
    name: str
    screen: Screen
    roster: Roster = field(default_factory=Roster)
    external: tuple[sources.ExternalSource, ...] = ()
    deferred_pairs: tuple[tuple[str, str], ...] = ()
    focal_groups: bool = False
    require_stable: bool = False
    additional_leads: AdditionalLeads | None = None
    supplies_assessment: bool = True
    peer_pools: tuple[str, ...] = ()
    rescue_site: str | None = None
    trigger_only: bool = False
    deep_time: bool = False

    @property
    def pedigree(self):
        return f"context/{self.name}/pedigrees.jsonl"

    @property
    def uses_identity_table(self):
        return self.screen in (Screen.FOCAL, Screen.STAGE3, Screen.REGIONAL)


# Each group entered the registry together. Its full prefix is required, in this
# order, for the original pedigree and lineage digests to remain reproducible.
GROUPS = (
    (PanelSpec("mediterranean", Screen.MEDITERRANEAN,
               Roster(select=lambda r: r["region"] == "Bronze" or r["panel"] == "1"), supplies_assessment=False),
     PanelSpec("lake_sevan", Screen.SEVAN, Roster(select=lambda r: r.get("group", "sevan") in ("sevan", "outside")),
               supplies_assessment=False),
     PanelSpec("middle_east", Screen.MIDDLE_EAST,
               Roster(select=lambda r: r["group"] == "core", notes=reviews.MIDDLE_EAST_NOTES))),
    (PanelSpec("dulan", Screen.DULAN, supplies_assessment=False),
     PanelSpec("xinjiang", Screen.XINJIANG, Roster(select=lambda r: True), supplies_assessment=False)),
    (PanelSpec("xiongnu_mongolia", Screen.FOCAL, supplies_assessment=False),
     PanelSpec("iron_age_kazakhstan", Screen.FOCAL, Roster(notes=reviews.STEPPE_NOTES))),
    (PanelSpec("roman_iberia", Screen.FOCAL,
               Roster(reviews=reviews.IBERIA_JEWISH_REVIEW, verbatim_external_warnings=True,
                      missing_code_publication="Rodríguez-VarelaGötherströmSciAdv2024"),
               external=(sources.CARRION_SOURCE,), deferred_pairs=(("R10499.SG", "R10501.SG"),)),),
    (PanelSpec("roman_italy", Screen.FOCAL, Roster(reviews=reviews.ITALY_JEWISH_REVIEW)),),
    (PanelSpec("roman_balkans", Screen.FOCAL, Roster(reviews=reviews.BALKANS_JEWISH_REVIEW),
               deferred_pairs=(("I33810.TW", "I33886.TW"), ("I33886.TW", "I33888.TW"))),),
    (PanelSpec("roman_anatolia", Screen.FOCAL, Roster(reviews=reviews.ANATOLIA_JEWISH_REVIEW)),),
    (PanelSpec("punic_greek_med", Screen.FOCAL, Roster(reviews=reviews.PUNIC_GREEK_JEWISH_REVIEW)),),
    (PanelSpec("carpathian_migration", Screen.STAGE3,
               Roster(select=reviews.carpathian_member, reviews=reviews.CARPATHIAN_JEWISH_REVIEW,
                      include_bridges=True)),),
    (PanelSpec("aegean_anatolia_ba", Screen.FOCAL),),
    (PanelSpec("iron_age_nw_europe", Screen.STAGE3,
               Roster(reviews=reviews.IRON_AGE_NW_JEWISH_REVIEW, shared_lots=reviews.IRON_AGE_NW_SHARED_LOTS,
                      missing_codes=("CGG_2_106734",)), focal_groups=True),),
    (PanelSpec("medieval_mediterranean", Screen.REGIONAL, Roster(reviews=reviews.MEDIEVAL_MED_JEWISH_REVIEW)),),
    (PanelSpec("medieval_nw_europe", Screen.REGIONAL,
               Roster(reviews=reviews.MEDIEVAL_NW_JEWISH_REVIEW, shared_lots=reviews.MEDIEVAL_NW_SHARED_LOTS,
                      missing_codes=("KOS032", "KOS034", "KOS035A")), focal_groups=True),),
    (PanelSpec("maghreb_canaries", Screen.REGIONAL, Roster(reviews=reviews.MAGHREB_CANARIES_JEWISH_REVIEW),
               additional_leads=AdditionalLeads.ISLAND, focal_groups=True),),
    (PanelSpec("nubia_kulubnarti", Screen.REGIONAL, additional_leads=AdditionalLeads.ISLAND, focal_groups=True),),
    (PanelSpec("steppe_altai", Screen.REGIONAL, Roster(reviews=reviews.STEPPE_ALTAI_JEWISH_REVIEW),
               focal_groups=True),),
    (PanelSpec("oceania_isea", Screen.REGIONAL, Roster(accepted=("Pass", "S1A included")),
               external=(sources.FELDMAN_SOURCE,), focal_groups=True),),
    (PanelSpec("americas", Screen.REGIONAL, Roster(accepted=("Pass", "S1 yes")),
               external=(sources.SIRAK_SOURCE,), require_stable=True, focal_groups=True),),
    (PanelSpec("sarmatian_wielbark", Screen.REGIONAL, Roster(shared_lots=reviews.SARMATIAN_WIELBARK_SHARED_LOTS),
               external=(sources.SCHUETZ_SOURCE, sources.GOLUBINSKI_SOURCE),
               additional_leads=AdditionalLeads.STEPPE, focal_groups=True),),
    (PanelSpec("kazakh_elite_nomads", Screen.REGIONAL, external=(sources.GHALICHI_SOURCE,),
               additional_leads=AdditionalLeads.STEPPE, focal_groups=True),),
    (PanelSpec("swahili_coast", Screen.REGIONAL, focal_groups=True),),
    (PanelSpec("slavic_period", Screen.SLAVIC, external=(sources.GRETZINGER_SOURCE,)),),
    (PanelSpec("viking_scandinavia", Screen.VIKING, Roster(shared_lots=reviews.VIKING_SCANDINAVIA_SHARED_LOTS)),),
    (PanelSpec("central_europe_steppe_ba", Screen.PREHISTORIC, Roster(quality_notes=reviews.STEPPE_QC),
               rescue_site="Leubingen-1", trigger_only=True,
               peer_pools=("pure_neolithic_gac", "local_ce_steppe_ba", "global_non_minus")),
     PanelSpec("central_europe_neolithic_ca", Screen.PREHISTORIC, Roster(quality_notes=reviews.NEOLITHIC_QC),
               peer_pools=("local_ce_neo", "global_non_minus")),
     PanelSpec("pontic_volga_steppe_ba", Screen.PREHISTORIC, Roster(duplicate_clusters=True),
               peer_pools=("local_pv", "global_non_minus"))),
    (PanelSpec("mainland_se_asia", Screen.SURFACE),
     PanelSpec("oceania_australia_ext", Screen.SURFACE),
     PanelSpec("sub_saharan_africa", Screen.SURFACE),
     PanelSpec("south_caucasus", Screen.SURFACE,
               Roster(shared_lots=reviews.SOUTH_CAUCASUS_SHARED_LOTS, missing_codes=("Zana", "TSV018_unresolved_origin")),
               external=(sources.SKOURTANIOTI_JIA_SOURCE,)),
     PanelSpec("east_asia_tibet_sw", Screen.SURFACE),
     PanelSpec("east_asia_plains_ne_jp_kr", Screen.SURFACE, Roster(shared_lots=reviews.WADIAN_SHARED_LOTS)),
     PanelSpec("south_asia_himalayas", Screen.SURFACE),
     PanelSpec("siberia_far_east", Screen.SURFACE),
     PanelSpec("central_asia_bmac_steppe", Screen.SURFACE)),
    (PanelSpec("late_medieval_early_modern_europe", Screen.SURFACE,
               external=(sources.PRJEB92396_SOURCE, sources.PRJEB43107_SOURCE)),
     PanelSpec("balkans_adriatic_ia", Screen.SURFACE)),
    (PanelSpec("anatolia_levant_early_neolithic", Screen.SURFACE,
               Roster(shared_lots=reviews.STUDY71_SHARED_LOTS), deep_time=True),
     PanelSpec("europe_paleo_meso", Screen.SURFACE, deep_time=True)),
    (PanelSpec("akbari", Screen.CAPTURE,
               Roster(missing_code_publication="Akbari et al. 2026", accepted=("Capture",),
                      verbatim_external_warnings=True), external=(sources.AKBARI_SOURCE,)),),
)

PANELS = {spec.name: spec for group in GROUPS for spec in group}
require(len(PANELS) == sum(map(len, GROUPS)), "Duplicate regional panel definition")
ALL_REGIONAL_ROLES = {name: spec.pedigree for name, spec in PANELS.items()}
REGIONAL_ROLES = {spec.name: spec.pedigree for spec in GROUPS[0]}
PANEL_EXTERNAL_SOURCES = {name: spec.external for name, spec in PANELS.items() if spec.external}


def active_regions(container):
    """Find the same ordered inventory in panel objects, release files or a copied folder."""
    keys = {p.name for p in container.glob("*.jsonl")} if isinstance(container, Path) else container
    present = {name for name, spec in PANELS.items()
               if name in keys or name + ".jsonl" in keys or spec.pedigree in keys
               or f"context/{name}/lineages.jsonl" in keys}
    names = []
    for group in GROUPS:
        if not present:
            break
        batch = [spec.name for spec in group]
        missing = set(batch) - present
        require(not missing, f"Incomplete regional panel set, missing {sorted(missing)}")
        names.extend(batch)
        present.difference_update(batch)
    return tuple(names)


def active_networks(container):
    """The Pacific panel also contributes regional lineage observations."""
    return ("pacific", *active_regions(container))
