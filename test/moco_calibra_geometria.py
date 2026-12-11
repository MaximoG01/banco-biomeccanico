"""Stima cinematica della pedivella e dei punti ischiatici di P06.

Non avvia Moco e non modifica il modello. I punti ischiatici sono candidati
ricavati dalla mesh ossea, non marker misurati; il centro risultante non e'
una misura della sella.
"""
import json
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "dati" / "moco" / "predittivo"
GEOMETRY = ROOT / "dati" / "opensim_geometria"
OUTPUT = ROOT / "dati" / "moco" / "studio" / "P06_geometria_calibrazione.json"
FONDELLO_MM = 10.0


def read_mesh_points(path):
    root = ET.parse(str(path)).getroot()
    array = root.find(".//Points/DataArray")
    if array is None or not array.text:
        raise ValueError("Punti mesh non trovati: " + str(path))
    return np.fromstring(array.text, sep=" ").reshape((-1, 3))


def mesh_scale_factors(model_path):
    root = ET.parse(str(model_path)).getroot()
    body = root.find(".//Body[@name='pelvis']")
    if body is None:
        raise ValueError("Body pelvis non trovato nel modello P06")
    factors = {}
    for mesh in body.findall("./attached_geometry/Mesh"):
        filename = mesh.findtext("mesh_file")
        scale = mesh.findtext("scale_factors")
        if filename and scale:
            factors[Path(filename).name] = np.fromstring(scale, sep=" ")
    return factors


def fit_pedal_circle(path, side, window):
    lines = path.read_text(encoding="utf-8").splitlines()
    labels = lines[6].split("\t")
    data = np.loadtxt(str(path), skiprows=7)
    col = {name: index for index, name in enumerate(labels)}
    selected = (data[:, col["time"]] >= window[0]) & (data[:, col["time"]] <= window[1])
    x = data[selected, col[side + "_force_px"]]
    y = data[selected, col[side + "_force_py"]]
    z = data[selected, col[side + "_force_pz"]]
    if len(x) < 3:
        raise ValueError("Punti pedale insufficienti per " + side)
    matrix = np.column_stack((2 * x, 2 * y, np.ones_like(x)))
    rhs = x * x + y * y
    cx, cy, c = np.linalg.lstsq(matrix, rhs, rcond=None)[0]
    radius = np.sqrt(c + cx * cx + cy * cy)
    residual = np.hypot(x - cx, y - cy) - radius
    return {
        "centro_m": [float(cx), float(cy)],
        "piano_laterale_m": float(np.mean(z)),
        "raggio_mm": float(radius * 1000),
        "residuo_radiale_rms_mm": float(np.sqrt(np.mean(residual * residual)) * 1000),
        "residuo_radiale_p95_mm": float(np.percentile(np.abs(residual), 95) * 1000),
        "punti": int(len(x)),
    }


def pelvis_station_trajectory(osim, model_path, q_path, window, station):
    model = osim.Model(str(model_path))
    state = model.initSystem()
    coordinates = model.getCoordinateSet()
    table = osim.TimeSeriesTable(str(q_path))
    labels = list(table.getColumnLabels())
    times = np.asarray(table.getIndependentColumn())
    selected = np.where((times >= window[0]) & (times <= window[1]))[0]
    if len(selected) == 0:
        raise ValueError("La finestra P06 non contiene campioni cinematici")
    pelvis = model.getBodySet().get("pelvis")
    positions = []
    for row in selected:
        row = int(row)
        for label in labels:
            if not coordinates.contains(label):
                continue
            value = float(table.getDependentColumn(label)[row])
            if label not in ("pelvis_tx", "pelvis_ty", "pelvis_tz"):
                value = np.radians(value)
            coordinates.get(label).setValue(state, value, False)
        model.realizePosition(state)
        point = pelvis.findStationLocationInGround(
            state, osim.Vec3(*[float(value) for value in station])
        )
        positions.append([point.get(axis) for axis in range(3)])
    return times[selected], np.asarray(positions)


def main():
    if not DATA.is_dir():
        raise FileNotFoundError("Dati Moco P06 non trovati: " + str(DATA))
    library = Path(sys.executable).parent / "Library" / "bin"
    if library.is_dir():
        os.environ["PATH"] = str(library) + os.pathsep + os.environ.get("PATH", "")
        os.add_dll_directory(str(library))
    import opensim as osim

    model_path = DATA / "P06_modello.osim"
    geometry = json.loads((DATA / "P06_predittivo_geometria.json").read_text(encoding="utf-8"))
    window = geometry["finestra"]
    scales = mesh_scale_factors(model_path)
    circles = {
        side: fit_pedal_circle(DATA / "P06_pedali.mot", side, window)
        for side in ("right", "left")
    }
    crank_radius = float(np.mean([circles[s]["raggio_mm"] for s in circles]))
    crank_center_xy = np.mean([circles[s]["centro_m"] for s in circles], axis=0)
    crank_center_z = float(np.mean([circles[s]["piano_laterale_m"] for s in circles]))

    candidates = {}
    trajectories = {}
    for side, filename in (("r", "r_pelvis.vtp"), ("l", "l_pelvis.vtp")):
        scale = scales.get(filename)
        if scale is None or len(scale) != 3:
            raise ValueError("Scale factors mancanti per " + filename)
        points = read_mesh_points(GEOMETRY / filename) * scale
        vertex = int(np.argmin(points[:, 1]))
        local = points[vertex]
        _, trajectory = pelvis_station_trajectory(
            osim, model_path, DATA / "P06_q.sto", window, local
        )
        candidates[side] = {
            "mesh": filename,
            "vertice_inferiore": vertex,
            "punto_locale_m": [float(value) for value in local],
            "posizione_media_m": [float(value) for value in trajectory.mean(axis=0)],
            "escursione_picco_picco_mm": [
                float(value) for value in np.ptp(trajectory, axis=0) * 1000
            ],
            "deviazione_standard_mm": [
                float(value) for value in trajectory.std(axis=0) * 1000
            ],
        }
        trajectories[side] = trajectory

    paired = np.concatenate((trajectories["r"], trajectories["l"]), axis=0)
    support_center = paired.mean(axis=0)
    bb_center = np.array([crank_center_xy[0], crank_center_xy[1], crank_center_z])
    saddle_surface = support_center - np.array([0.0, FONDELLO_MM / 1000, 0.0])
    result = {
        "ciclista": "P06",
        "finestra_s": [float(value) for value in window],
        "pedivella": {
            "stima_media_dai_pedali_mm": crank_radius,
            "differenza_da_nominale_175_mm": crank_radius - 175.0,
            "cerchi_per_lato": circles,
            "centro_movimento_centrale_m": [float(value) for value in bb_center],
        },
        "tuberosita_candidate": candidates,
        "centro_medio_candidate_supporto_sella_m": [
            float(value) for value in support_center
        ],
        "centro_supporto_relativo_al_movimento_centrale_m": [
            float(value) for value in support_center - bb_center
        ],
        "sella_riferimento": {
            "fondello_mm": FONDELLO_MM,
            "punto_superficie_m": [float(value) for value in saddle_surface],
            "punto_superficie_relativo_al_movimento_centrale_m": [
                float(value) for value in saddle_surface - bb_center
            ],
            "interpretazione": "Superficie di appoggio 10 mm sotto il proxy delle tuberosita', lungo l'asse verticale; riferimento geometrico, non contatto del modello Moco.",
        },
        "limiti": [
            "Il raggio e' un fit cinematico ai centri dei pedali; non identifica da solo la lunghezza nominale incisa sulla pedivella.",
            "Il punto ischiatico e' il vertice piu' inferiore della mesh pelvica scalata, non un landmark misurato.",
            "Il centro medio dei due punti non e' una misura della sella; non sono modellati superficie, imbottitura o pressione.",
            "Questo calcolo non adatta gli angoli, non modifica Moco e non lancia simulazioni.",
        ],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print("Risultato locale: " + str(OUTPUT))


if __name__ == "__main__":
    main()
