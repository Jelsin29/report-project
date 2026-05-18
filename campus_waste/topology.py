from __future__ import annotations

from .models import Bin, CampusModel, Edge, Graph, Node


STREAMS = ("mixed", "plastic", "paper", "organic", "recyclable")


def build_north_campus_model() -> CampusModel:
    """Build a plausible internal topology, not a straight-line map.

    Coordinates are only for visualization. Routing uses corridor/path edges with
    explicit walking/service distances.
    """

    nodes = {
        "service_yard": Node("service_yard", "Service yard", 90, 560),
        "south_walk": Node("south_walk", "South internal walk", 260, 520),
        "library_south": Node("library_south", "Library south side", 420, 455),
        "consolidation": Node("consolidation", "Main consolidation container", 420, 520),
        "library_east": Node("library_east", "Library east entrance", 520, 420),
        "main_south": Node("main_south", "Main building south entrance", 230, 390),
        "main_core": Node("main_core", "Main building vertical core", 230, 310),
        "library_core": Node("library_core", "Library vertical core", 455, 340),
        "biltam_south": Node("biltam_south", "BİLTAM güney girişi", 665, 380),
        "biltam_core": Node("biltam_core", "BİLTAM düşey çekirdeği", 665, 300),
        "yemekhane_point": Node("yemekhane_point", "Yemekhane centralized accumulation", 360, 220),
        "north_spine": Node("north_spine", "North pedestrian spine", 455, 260),
    }
    edges = [
        Edge("service_yard", "south_walk", 190),
        Edge("south_walk", "main_south", 165),
        Edge("south_walk", "library_south", 180),
        Edge("library_south", "consolidation", 70),
        Edge("library_south", "library_east", 125),
        Edge("library_east", "library_core", 95),
        Edge("main_south", "main_core", 95),
        Edge("main_core", "north_spine", 250),
        Edge("library_core", "north_spine", 95),
        Edge("north_spine", "biltam_core", 235),
        Edge("biltam_south", "biltam_core", 95),
        Edge("library_east", "biltam_south", 175),
        Edge("north_spine", "yemekhane_point", 155),
        Edge("main_core", "yemekhane_point", 170),
    ]
    bins: list[Bin] = []
    bins.extend(_floor_bins("main", "main_core", 5, 72, 1.45))
    bins.extend(_floor_bins("library", "library_core", 5, 68, 1.35))
    bins.extend(_floor_bins("biltam", "biltam_core", 5, 60, 0.24))
    bins.append(Bin("yemekhane-central-organic", "yemekhane_point", "yemekhane", 0, "organic", 900, 18.0, 2.2))
    return CampusModel(
        graph=Graph(nodes, edges),
        bins=bins,
        start_node="service_yard",
        consolidation_node="consolidation",
        assumptions={
            "scope": "Istanbul Medeniyet University North Campus only",
            "population": "15,000-16,000 students",
            "consolidation": "Main container south/below the library; all day-end waste is transferred there",
            "routing": "Internal campus graph distances; no off-campus landfill leg",
        },
    )


def _floor_bins(building: str, node_id: str, floors: int, capacity_l: float, rate: float) -> list[Bin]:
    bins: list[Bin] = []
    for floor in range(1, floors + 1):
        for index, stream in enumerate(STREAMS, start=1):
            bins.append(
                Bin(
                    id=f"{building}-f{floor}-{stream}",
                    node_id=node_id,
                    building=building,
                    floor=floor,
                    stream=stream,
                    capacity_l=capacity_l,
                    base_rate_lph=rate * (1.0 + floor * 0.035) * (1.08 if index == 1 else 1.0),
                    priority=1.15 if stream in {"organic", "mixed"} else 1.0,
                )
            )
    return bins
