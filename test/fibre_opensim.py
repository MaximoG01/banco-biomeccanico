"""Quota di fibre lente per muscolo copiata dai modelli di Clancy 2023 (SimulationData.zip: sonde metaboliche di Umberger 2010 usate da Moco,
parametro ratio_slow_twitch_fibers) e massa del muscolo se indicata. Serve al modello a 40 muscoli (sprint con fibre lente e veloci).
Uso: python -I test/fibre_opensim.py <SimulationData.zip> <uscita.json>"""
import zipfile, sys, re, json
z = zipfile.ZipFile(sys.argv[1]); out = {}
fs = [x for x in z.namelist() if x.endswith(".osim")]
for f in fs:
    s = z.read(f).decode("utf-8", "ignore")
    blocks = re.findall(r'MetabolicMuscleParameter name="([A-Za-z0-9_]+)">(.*?)</Umberger2010MuscleMetabolicsProbe_MetabolicMuscleParameter>', s, re.S)
    if not blocks: continue
    for name, b in blocks:
        r = re.search(r"<ratio_slow_twitch_fibers>([\d.]+)<", b)
        if r and name.endswith("_r"): out.setdefault(name[:-2], set()).add(float(r.group(1)))
    st = re.findall(r"<specific_tension>([\d.]+)<", s)
    print(f, len(blocks), "muscoli; tensione specifica:", sorted(set(st))[:3])
res = {k: sorted(v) for k, v in sorted(out.items())}
print(json.dumps(res))
json.dump({"fonte": "Clancy et al. 2023, SimulationData (sonde Umberger 2010 di Moco), ratio_slow_twitch_fibers", "lente": {k: v[0] for k, v in res.items()},
           "diverse_tra_modelli": [k for k, v in res.items() if len(v) > 1]}, open(sys.argv[2], "w", encoding="utf-8"), indent=1)
