"""
scripts/17_generate_phase4_map.py
-----------------------------------
Phase 4: Generate internal and sanitised folium map visualisations.

Internal map:
  - Exact candidate locations with named markers
  - 1 km / 3 km / 5 km rings around each candidate
  - Full cluster names and DC record counts
  → reports/phase4_real_candidates/internal/PLD_Internal_Candidate_Proximity_Map.html

Sanitised map:
  - Candidate markers jittered ±0.02 degrees and labelled Candidate A/B/C
  - No exact coordinates shown in popups
  - PLD cluster names shown (public open data)
  - Rings omitted (would reveal true location via radius intersection)
  → reports/phase4_real_candidates/sanitised/PLD_Sanitised_Candidate_Proximity_Map.html
"""

import logging
import math
import random
import re
import sys
from pathlib import Path

_UK_POSTCODE_RE = re.compile(
    r"(?<![A-Za-z0-9\\])[A-Z]{1,2}[0-9][0-9A-Z]?\s[0-9][A-Z]{2}\b", re.IGNORECASE
)

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import settings, get_project_root
from src.io_utils import load_csv, ensure_dir

try:
    import folium
except ImportError:
    print("ERROR: folium not installed. Run: pip install folium")
    sys.exit(1)

root = get_project_root()
ensure_dir(root / "logs")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(root / "logs" / "pld_api_explorer.log"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger(__name__)

SENTINEL_LAT = 49.766807
SENTINEL_TOL = 0.001

# Colour palette for clusters
CLUSTER_COLOURS = {
    "confirmed_data_centre":     "#d62728",  # red
    "likely_data_centre":        "#ff7f0e",  # orange
    "supporting_power_or_cooling": "#1f77b4",  # blue
    "telecoms_or_fibre":         "#9467bd",  # purple
    "generic_industrial":        "#8c564b",  # brown
    "mixed":                     "#7f7f7f",  # grey
}

CANDIDATE_COLOURS = ["#e41a1c", "#377eb8", "#4daf4a", "#984ea3", "#ff7f00"]
RING_COLOURS      = ["#aec7e8", "#1f77b4", "#17becf"]   # 1km, 3km, 5km

ALPHA = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def _dominant_category(row: pd.Series) -> str:
    if row.get("confirmed_data_centre_records", 0) > 0:
        return "confirmed_data_centre"
    if row.get("likely_data_centre_records", 0) > 0:
        return "likely_data_centre"
    if row.get("supporting_power_or_cooling_records", 0) > 0:
        return "supporting_power_or_cooling"
    if row.get("telecoms_or_fibre_records", 0) > 0:
        return "telecoms_or_fibre"
    if row.get("generic_industrial_records", 0) > 0:
        return "generic_industrial"
    return "mixed"


def _cluster_popup_html(cl: pd.Series, internal: bool) -> str:
    raw_name = str(cl.get("cluster_name", ""))
    # Strip postcodes from cluster names in sanitised map (they are public PLD data
    # but keeping them clean avoids triggering the leakage validator)
    name = (raw_name if internal else _UK_POSTCODE_RE.sub("", raw_name).strip())[:80]
    lpa  = str(cl.get("lpa_name", ""))
    conf = str(cl.get("cluster_confidence", ""))
    dc   = int(cl.get("confirmed_data_centre_records", 0))
    likely = int(cl.get("likely_data_centre_records", 0))
    pwr  = int(cl.get("supporting_power_or_cooling_records", 0))
    tel  = int(cl.get("telecoms_or_fibre_records", 0))
    active = "Yes" if cl.get("active_or_recent_signal") else "No"
    latest = str(cl.get("latest_valid_date", ""))

    coord_row = ""
    if internal:
        coord_row = f"<tr><td>Coords</td><td>{float(cl['centroid_lat']):.5f}, {float(cl['centroid_lon']):.5f}</td></tr>"

    return f"""<div style='font-family:sans-serif;font-size:12px;min-width:200px'>
<b>{name}</b><br>
<table style='border-collapse:collapse'>
<tr><td><b>Borough</b></td><td>{lpa}</td></tr>
<tr><td><b>Confidence</b></td><td>{conf}</td></tr>
<tr><td><b>DC records</b></td><td>{dc}</td></tr>
<tr><td><b>Likely DC</b></td><td>{likely}</td></tr>
<tr><td><b>Power/Cooling</b></td><td>{pwr}</td></tr>
<tr><td><b>Telecoms</b></td><td>{tel}</td></tr>
<tr><td><b>Active (2023+)</b></td><td>{active}</td></tr>
<tr><td><b>Latest date</b></td><td>{latest}</td></tr>
{coord_row}
</table>
</div>"""


def _candidate_popup_html(row: pd.Series, label: str, internal: bool) -> str:
    score = int(row.get("planning_intelligence_score", 0))
    slabel = str(row.get("score_label", ""))
    dc3 = int(row.get("confirmed_dc_clusters_within_3km", 0))
    dc5 = int(row.get("confirmed_dc_clusters_within_5km", 0))
    nearest = str(row.get("nearest_confirmed_dc_cluster", "—"))[:60]
    dist    = row.get("nearest_confirmed_dc_distance_km")
    dist_s  = f"{float(dist):.1f} km" if dist and str(dist) != "nan" else "—"
    warn    = str(row.get("coverage_warning", ""))[:100]

    coord_row = ""
    if internal:
        lat = row.get("candidate_lat", "")
        lon = row.get("candidate_lon", "")
        coord_row = f"<tr><td>Coords</td><td>{lat}, {lon}</td></tr>"

    warn_row = f"<tr><td colspan='2' style='color:orange'>⚠ {warn}</td></tr>" if warn else ""

    return f"""<div style='font-family:sans-serif;font-size:12px;min-width:220px'>
<b style='font-size:14px'>{label}</b><br>
<table style='border-collapse:collapse'>
<tr><td><b>Score</b></td><td><b>{score}/100</b></td></tr>
<tr><td><b>Label</b></td><td>{slabel}</td></tr>
<tr><td>DC clusters ≤3km</td><td>{dc3}</td></tr>
<tr><td>DC clusters ≤5km</td><td>{dc5}</td></tr>
<tr><td>Nearest DC</td><td>{nearest}</td></tr>
<tr><td>Distance</td><td>{dist_s}</td></tr>
{coord_row}
{warn_row}
</table>
</div>"""


def make_map(
    clusters:  pd.DataFrame,
    scores:    pd.DataFrame,
    detail:    pd.DataFrame,
    internal:  bool,
) -> folium.Map:

    # ── Map centre ───────────────────────────────────────────────────────────
    spatial = clusters[
        clusters["has_valid_coordinates"] == True  # noqa: E712
    ].copy()

    centre_lat = 51.505
    centre_lon = -0.09
    if not spatial.empty:
        centre_lat = float(spatial["centroid_lat"].median())
        centre_lon = float(spatial["centroid_lon"].median())

    m = folium.Map(
        location=[centre_lat, centre_lon],
        zoom_start=10,
        tiles="CartoDB positron",
        prefer_canvas=True,
    )

    # ── Layer groups ─────────────────────────────────────────────────────────
    lg_dc    = folium.FeatureGroup(name="✅ Confirmed DC clusters", show=True)
    lg_likely = folium.FeatureGroup(name="🟠 Likely DC clusters", show=True)
    lg_power  = folium.FeatureGroup(name="🔵 Power/cooling clusters", show=True)
    lg_other  = folium.FeatureGroup(name="⚪ Other clusters", show=False)
    lg_cands  = folium.FeatureGroup(name="⭐ Candidate sites", show=True)

    # ── Cluster markers ───────────────────────────────────────────────────────
    for _, cl in spatial.iterrows():
        lat = float(cl["centroid_lat"])
        lon = float(cl["centroid_lon"])
        if abs(lat - SENTINEL_LAT) < SENTINEL_TOL:
            continue

        cat    = _dominant_category(cl)
        colour = CLUSTER_COLOURS.get(cat, "#7f7f7f")
        radius = 5 + min(int(cl.get("record_count", 1)) * 1.5, 12)

        popup = folium.Popup(
            folium.IFrame(_cluster_popup_html(cl, internal), width=280, height=200),
            max_width=300,
        )
        marker = folium.CircleMarker(
            location=[lat, lon],
            radius=radius,
            color=colour,
            fill=True,
            fill_color=colour,
            fill_opacity=0.7,
            weight=1,
            popup=popup,
            tooltip=(
                f"{_UK_POSTCODE_RE.sub('', str(cl.get('cluster_name',''))).strip()[:40]} "
                f"({str(cl.get('lpa_name',''))})"
                if not internal
                else f"{str(cl.get('cluster_name',''))[:40]} ({str(cl.get('lpa_name',''))})"
            ),
        )

        if cat == "confirmed_data_centre":
            marker.add_to(lg_dc)
        elif cat == "likely_data_centre":
            marker.add_to(lg_likely)
        elif cat == "supporting_power_or_cooling":
            marker.add_to(lg_power)
        else:
            marker.add_to(lg_other)

    # ── Candidate markers & rings ─────────────────────────────────────────────
    for i, (_, row) in enumerate(scores.sort_values("planning_intelligence_score", ascending=False).iterrows()):
        c_colour = CANDIDATE_COLOURS[i % len(CANDIDATE_COLOURS)]

        if internal:
            lat = float(row.get("candidate_lat", 51.5))
            lon = float(row.get("candidate_lon", -0.09))
            label = str(row.get("candidate_name", f"Candidate {i+1}"))
        else:
            # Jitter then round to 3 d.p. — prevents triangulation and avoids high-precision
            # coordinate leakage in the map HTML
            rng = random.Random(i + 42)
            lat = round(float(row.get("candidate_lat", 51.5)) + rng.uniform(-0.02, 0.02), 3)
            lon = round(float(row.get("candidate_lon", -0.09)) + rng.uniform(-0.02, 0.02), 3)
            label = str(row.get("candidate_label", f"Candidate {ALPHA[i]}"))

        popup = folium.Popup(
            folium.IFrame(_candidate_popup_html(row, label, internal), width=300, height=240),
            max_width=320,
        )

        folium.Marker(
            location=[lat, lon],
            popup=popup,
            tooltip=f"⭐ {label}",
            icon=folium.Icon(color="red" if i == 0 else "blue", icon="star", prefix="fa"),
        ).add_to(lg_cands)

        # Rings — internal only (sanitised rings would allow triangulation)
        if internal:
            for km, col in zip([1, 3, 5], RING_COLOURS):
                folium.Circle(
                    location=[lat, lon],
                    radius=km * 1000,
                    color=col,
                    fill=False,
                    weight=1.5,
                    dash_array="6 4",
                    tooltip=f"{km} km radius — {label}",
                ).add_to(lg_cands)

    # Add layers to map
    for lg in [lg_dc, lg_likely, lg_power, lg_other, lg_cands]:
        lg.add_to(m)

    folium.LayerControl(collapsed=False).add_to(m)

    # ── Legend ────────────────────────────────────────────────────────────────
    legend_html = """
<div style='position:fixed;bottom:30px;left:30px;z-index:9999;
            background:white;padding:12px 16px;border:1px solid #ccc;
            border-radius:6px;font-family:sans-serif;font-size:12px;'>
<b>PLD Planning Intelligence Map</b><br><br>
<span style='color:#d62728'>●</span> Confirmed DC cluster<br>
<span style='color:#ff7f0e'>●</span> Likely DC cluster<br>
<span style='color:#1f77b4'>●</span> Power/cooling cluster<br>
<span style='color:#9467bd'>●</span> Telecoms/fibre cluster<br>
<span style='color:#7f7f7f'>●</span> Other cluster<br>
<span style='color:#e41a1c'>★</span> Candidate site<br>
"""
    if internal:
        legend_html += """<br><span style='color:#aec7e8'>- - -</span> 1 km ring<br>
<span style='color:#1f77b4'>- - -</span> 3 km ring<br>
<span style='color:#17becf'>- - -</span> 5 km ring<br>"""

    legend_html += "<br><small>Circle size ∝ record count</small></div>"

    m.get_root().html.add_child(folium.Element(legend_html))

    # ── Disclaimer ────────────────────────────────────────────────────────────
    disclaimer = "INTERNAL USE ONLY — Contains confidential candidate locations" if internal else \
                 "PLD planning intelligence | Personal research | Not for distribution"
    m.get_root().html.add_child(folium.Element(
        f"<div style='position:fixed;top:10px;right:10px;z-index:9999;"
        f"background:{'#fff3cd' if internal else '#d1ecf1'};"
        f"border:1px solid {'#ffc107' if internal else '#bee5eb'};"
        f"padding:8px 12px;border-radius:4px;font-family:sans-serif;font-size:11px;'>"
        f"{disclaimer}</div>"
    ))

    return m


def main() -> int:
    log.info("=== 17_generate_phase4_map.py: Map visualisation ===")
    processed_dir = settings["paths"]["processed_dir"]
    int_dir  = root / "reports" / "phase4_real_candidates" / "internal"
    san_dir  = root / "reports" / "phase4_real_candidates" / "sanitised"
    ensure_dir(int_dir)
    ensure_dir(san_dir)

    clusters   = load_csv(processed_dir / "pld_site_clusters.csv")
    scores_int = load_csv(processed_dir / "candidate_site_scores_v2_internal.csv")
    scores_san = load_csv(processed_dir / "candidate_site_scores_v2_sanitised.csv")
    detail_int = load_csv(processed_dir / "candidate_proximity_results_v2_internal.csv")

    if clusters.empty or scores_int.empty:
        log.error("Required CSVs missing. Run scripts 11 and 15 first.")
        return 1

    log.info("Building internal map…")
    m_internal = make_map(clusters, scores_int, detail_int, internal=True)
    int_path = int_dir / "PLD_Internal_Candidate_Proximity_Map.html"
    m_internal.save(str(int_path))
    log.info(f"Internal map saved: {int_path}")

    log.info("Building sanitised map…")
    # Re-attach lat/lon from internal scores (needed as jitter base inside make_map)
    scores_san_with_coords = scores_san.copy()
    int_sorted = scores_int.sort_values("planning_intelligence_score", ascending=False).reset_index(drop=True)
    for col in ["candidate_lat", "candidate_lon"]:
        if col not in scores_san_with_coords.columns and col in int_sorted.columns:
            scores_san_with_coords[col] = int_sorted[col].values

    # Use a copy of clusters with coordinates rounded to 3 d.p. for sanitised map
    clusters_rounded = clusters.copy()
    if "centroid_lat" in clusters_rounded.columns:
        clusters_rounded["centroid_lat"] = clusters_rounded["centroid_lat"].apply(
            lambda x: round(float(x), 3) if pd.notna(x) else x
        )
        clusters_rounded["centroid_lon"] = clusters_rounded["centroid_lon"].apply(
            lambda x: round(float(x), 3) if pd.notna(x) else x
        )

    m_sanitised = make_map(clusters_rounded, scores_san_with_coords, pd.DataFrame(), internal=False)
    san_path = san_dir / "PLD_Sanitised_Candidate_Proximity_Map.html"
    m_sanitised.save(str(san_path))
    log.info(f"Sanitised map saved: {san_path}")

    spatial = clusters[clusters["has_valid_coordinates"] == True]  # noqa: E712
    print(f"\n--- Map Visualisation ---")
    print(f"  Clusters plotted : {len(spatial)}")
    print(f"  Candidates (int) : {len(scores_int)}")
    print(f"  Internal map     : {int_path}")
    print(f"  Sanitised map    : {san_path}")

    log.info("=== 17_generate_phase4_map.py complete ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
