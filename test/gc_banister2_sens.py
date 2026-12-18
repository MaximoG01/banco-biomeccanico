import sys, json; sys.path.insert(0, "test")
import gc_banister2 as g, glob, os
fs=[f for f in glob.glob("dati/goldencheetah/*.json") if not os.path.basename(f).startswith("_")]
D=g.prepara(g.costruisci([c for c in (g.ciclista(f) for f in fs) if c]))
nomi=["vel","med","len","usc"]; m=g.adatta(D,nomi,D); ci=m.conf_int(); fe=m.fe_params
eff={n:[round(float(x*D[f"{n}_dentro"].std()),3) for x in (fe[f"{n}_dentro"],ci.loc[f"{n}_dentro",0],ci.loc[f"{n}_dentro",1])] for n in nomi}
e,e0=g.errore(D,nomi); print(json.dumps({"M1b_solo_uscite":eff,"errore":round(e,4),"rif":round(e0,4)}))
