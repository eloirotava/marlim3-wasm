"""Compara o que as duas interfaces gravaram e roda no executável nativo o modelo da web.
uso: SAIDA PASTA_DA_ORIGINAL ROTEIRO NATIVO"""
import json, pathlib, re, shutil, subprocess, sys, zipfile
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from arquivos import compara_pastas

saida, original = map(pathlib.Path, sys.argv[1:3])
qual, nativo = sys.argv[3], pathlib.Path(sys.argv[4]).resolve()
ruim = False
# roteiros só no navegador: o que os cliques têm de ter gravado no modelo
duto = lambda nome, ang, temp: {"label": nome, "angle": ang, "crossSectionId": 1, "environment": 1, "initialConditions": {"ambientTemp": temp}}
ESPERA = {
    "gaslift": {"initialConfig": {"gasLine": True}, "gasInj": {"bcType": 1, "time": [0], "temperature": [40], "gasFlowRate": [100000]},
                "servicePipe": [duto("Riser de gas", -1.5708, [20, 4]), duto("Linha de gas", 0, [4, 4]), duto("Gas no poco", -1.5708, [4, 80])],
                "gasLiftSource": [{"annulusColumnFlag": False, "prodMeasuredLength": 225, "serviceMeasuredLength": 2775, "orificeDiameter": 0.012}]},
    "bcs": {"esp": [{"measuredLength": 225, "stage": 60, "flowRate": [0, 9000, 20000, 30000], "pumpHead": [53, 47, 39, 26],
                     "power": [1.2, 1.3, 1.5, 1.5], "efficiency": [0, 40, 64, 64]}]},
    "valvula": {"initialConfig": {"transient": True}, "valve": [{"measuredLength": 975, "time": [0, 200, 260], "opening": [1, 1, 0.05]}]},
    "pig": {"initialConfig": {"transient": True}, "pig": [{"launcher": 1025, "receiver": 1975, "time": 60}]},
    "icv": {"ipr": [{"ICV": True, "opening": [0.02], "tempoICV": [0]}, {"ICV": True, "opening": [0.01], "tempoICV": [0], "label": "Zona 2"}]},
    "injfundo": {"injectionWellBC": {"boundaryCondition": 2, "bottomholePressure": 275}},
    "injco2": {"injectionWellBC": {"boundaryCondition": 1, "fluidType": 3, "pvtsimFile": "co2.ctm", "injectionPressure": 150}},
    "composicional": {"initialConfig": {"compositionalFluidModel": True, "pvtFile": "oleo.ctm"}},
}


def falta(quer, tem, onde=""):
    if isinstance(quer, dict):
        return [x for k, v in quer.items() for x in falta(v, tem.get(k) if isinstance(tem, dict) else None, f"{onde}.{k}")]
    if isinstance(quer, list) and isinstance(tem, list) and len(quer) == len(tem):
        return [x for i, (a, b) in enumerate(zip(quer, tem)) for x in falta(a, b, f"{onde}[{i}]")]
    return [] if quer == tem and not isinstance(tem, str) ^ isinstance(quer, str) else [f"{onde}: quero {quer!r}, veio {tem!r}"]


def difere(a, b, onde=""):
    if isinstance(a, dict) and isinstance(b, dict):
        return [x for k in sorted({*a, *b}) for x in difere(a.get(k), b.get(k), f"{onde}.{k}")]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [x for i, (p, q) in enumerate(zip(a, b)) for x in difere(p, q, f"{onde}[{i}]")]
    if isinstance(a, float) and isinstance(b, str):  # a original grava texto numa tabela que nasceu vazia
        try:
            b = float(b)
        except ValueError:
            pass
    return [] if a == b else [f"{onde}: {a!r} x {b!r}"]


for nome, ref in [(qual, None)] + ([("retomar", "novo")] if qual == "novo" else []):
    z = saida / f"{nome}-web.zip"
    if not z.exists():
        print(nome, "sem zip"); ruim = True; continue
    web = saida / f"{nome}-web"
    shutil.rmtree(web, ignore_errors=True)
    zipfile.ZipFile(z).extractall(web)
    orig = original / "marlim3_gui_workdir"
    ta, tb = ((saida / f"{n}.txt").read_text() if (saida / f"{n}.txt").exists() else "?" for n in (f"{nome}-web", f"{ref or nome}-original"))
    modelos = [p.name for p in web.glob("*.json") if (orig / p.name).exists()] if qual not in ESPERA else [p.name for p in web.glob("*.json")]
    dm = falta(ESPERA[qual], json.loads((web / modelos[0]).read_text("utf-8"))) if qual in ESPERA else [x for m in modelos for x in difere(json.loads((web / m).read_text("utf-8")), json.loads((orig / m).read_text("utf-8")))]
    # mesmo modelo no executável nativo
    ref_nat = saida / f"{nome}-nativo"
    shutil.rmtree(ref_nat, ignore_errors=True)
    (ref_nat / "results_gui").mkdir(parents=True)
    for p in web.iterdir():
        if p.is_file():
            shutil.copy(p, ref_nat)
    rn = subprocess.run([str(nativo), "-d", "results_gui", "-i", modelos[0], *(["-s", "INJETOR"] if qual.startswith("inj") else [])], cwd=ref_nat, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if rn.returncode:
        print("nativo saiu com", rn.returncode, rn.stdout.decode("utf-8", "replace")[-600:])

    def compara(outra):
        difs, so_um = compara_pastas(web / "results_gui", outra / "results_gui")
        return len(difs), {str(f): d for f, d in difs.items() if d[0] is None or d[0] > 1e-7}, [str(x) for x in so_um]

    com_nativo, com_original = compara(ref_nat), None if qual in ESPERA else compara(orig)
    # num modelo novo a original grava como texto o número digitado numa tabela vazia, e o resultado dela muda
    exige = [com_nativo] if qual in ("novo", "injetor", *ESPERA) else [com_nativo, com_original]
    log = web / "results_gui" / "simulacao.log"
    texto = log.read_text("utf-8", "replace") if log.exists() else ""
    erro = re.findall(r'"log": "FALHA".*?"causa": "([^"]*)"', texto, re.S)
    if nome == "injetor":  # a interface 3.10.3 troca INJ por MULTIFASICO ao abrir o modelo
        dm = [x for x in dm if not x.startswith(".system")]
        perfil = com_nativo[0] >= 3  # perfil, resumo e log de eventos: é tudo o que o injetor grava
    elif qual in ESPERA:
        perfil = com_nativo[0] >= 3
    else:
        perfil = ta == tb
    ok = not erro and ta == "completou" and perfil and modelos and not dm and not any(m or s for _, m, s in exige)
    ruim |= not ok
    print("ok  " if ok else "DIFERE", nome, "| recusa:", erro, "| web:", ta, "| original:", tb, "| modelo:", modelos, dm[:6], "\n     com o nativo:", com_nativo, "\n     com a interface original:", com_original)
sys.exit(ruim)
