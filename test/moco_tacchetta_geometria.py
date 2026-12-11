"""Prepare P06's foot-to-pedal point from metatarsal-floor markers and pedal stack."""
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "dati" / "moco" / "predittivo"
OUTPUT = ROOT / "dati" / "moco" / "studio" / "P06_diag_tacchetta"
SETBACK_M = 0.010
STACK_M = 0.020


def marker_location(model_root, name, side):
    marker = model_root.find(f".//Marker[@name='{name}']")
    if marker is None:
        raise ValueError(f"Marker {name} non trovato nel modello P06")
    frame = marker.findtext("socket_parent_frame")
    if frame != f"/bodyset/calcn_{side}":
        raise ValueError(f"Marker {name} collegato a {frame}, non a calcn_{side}")
    values = [float(value) for value in marker.findtext("location", "").split()]
    if len(values) != 3:
        raise ValueError(f"Posizione non valida per il marker {name}")
    return values


def main():
    model_path = SOURCE / "P06_modello.osim"
    geometry_path = SOURCE / "P06_predittivo_geometria.json"
    model_root = ET.parse(model_path).getroot()
    geometry = json.loads(geometry_path.read_text(encoding="utf-8"))
    old_points = geometry["aggancio_calcagno_m"]
    new_points = {}
    marker_points = {}

    for side, marker_name in (("r", "right_mid_met_floor"), ("l", "left_mid_met_floor")):
        marker_side = "right" if side == "r" else "left"
        marker = marker_location(model_root, marker_name, marker_side[0])
        old = old_points[side]
        point = [marker[0] - SETBACK_M, marker[1] - STACK_M, old[2]]
        if not point[0] < marker[0] or not point[1] < marker[1]:
            raise ValueError(f"Offset non coerenti per il piede {side}")
        new_points[side] = point
        marker_points[side] = marker

    geometry["aggancio_calcagno_m"] = new_points
    geometry["aggancio_tacchetta"] = {
        "riferimento": "marker mid_met_floor nel modello P06, nel sistema locale di calcn",
        "arretramento_mm": SETBACK_M * 1000,
        "stack_pedale_tacchetta_mm": STACK_M * 1000,
        "lateralita_m": {side: old_points[side][2] for side in ("r", "l")},
        "centro_metatarsale_m": marker_points,
        "punto_perno_m": new_points,
        "vincolo": "PointConstraint rigido al perno; orientamento della scarpa non vincolato",
    }

    OUTPUT.mkdir(parents=True, exist_ok=True)
    target = OUTPUT / "P06_predittivo_geometria.json"
    target.write_text(json.dumps(geometry, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for side in ("r", "l"):
        print(
            f"{side}: marker {marker_points[side]} m; perno {new_points[side]} m "
            f"(arretramento {SETBACK_M * 1000:.0f} mm, stack {STACK_M * 1000:.0f} mm, "
            f"lateralità invariata {new_points[side][2] * 1000:.2f} mm)"
        )
    print(f"Geometria preparata: {target}")


if __name__ == "__main__":
    main()
