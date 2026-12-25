"""Casos que os exemplos do Marlim3 não cobrem.  uso: extras.py [PASTA]   (cria PASTA/<caso>/)
Também grava testes/tela/: os modelos de partida dos roteiros de tela."""
import copy, json, pathlib, shutil, sys
from fluido import GAS_CO2, OLEO, ctm

aqui = pathlib.Path(__file__).parent
TAB = pathlib.Path("marlim3/demos/MultiESP/PVTSIM-MARLIM.tab")


def secao(i, d, **k):
    return {"active": True, "id": i, "annular": False, "innerDiameter": d, "roughness": 5e-5,
            "layers": [{"layerMeasurementType": "THICKNESS", "thickness": 0.01, "discretization": 1, "materialId": 0}], **k}


def duto(i, nome, ang, s, temp):
    return {"active": True, "id": i, "label": nome, "angle": ang, "crossSectionId": s, "environment": 1, "grouping": True,
            "discretization": [{"numCells": 20, "length": 50.0}],
            "initialConditions": {"measuredPosition": [0, 1], "ambientTemp": temp, "ambientVel": [0.5, 0.5]}}


POCO = {  # poço, linha e riser de 1.000 m cada
    "language": "en", "system": "PROD",
    "initialConfig": {"transient": False, "formation": {"properties": [{"id": 0, "conductivity": 2.5, "specificHeat": 1000.0, "density": 2500.0}], "productionTime": 365}},
    "material": [{"active": True, "id": 0, "type": 0, "conductivity": 50.0, "specificHeat": 500.0, "rho": 7800.0}],
    "crossSection": [secao(0, 0.15)],
    "productionFluid": [{"active": True, "id": 0, "api": 25.0, "gor": 100.0, "gasDensity": 0.7, "bsw": 0.3, "waterDensity": 1.0,
                         "temp1": 20.0, "visc1": 60.0, "temp2": 50.0, "visc2": 15.0}],
    "productionPipe": [duto(0, "Poco", 1.5708, 0, [80, 4]), duto(1, "Linha", 0.0, 0, [4, 4]), duto(2, "Riser", 1.5708, 0, [4, 20])],
    "ipr": [{"active": True, "id": 0, "prodFluidId": 0, "measuredLength": 0.1, "iprType": 0, "staticPressureTime": [0], "staticPressure": [230.0],
             "temperaturesTime": [0], "temperatures": [80.0], "ipTime": [0], "ip": [20.0], "iiTime": [0], "ii": [20.0]}],
    "separator": {"active": True, "time": [0], "pressure": [10.0]},
    "productionProfile": {"time": [0.0], "pressure": True, "temperature": True, "holdup": True, "stdLiqFlowRate": True},
}
INJETOR = json.loads((aqui / "injetor.json").read_text("utf-8"))
casos = {}


def caso(nome, modelo=POCO, **arquivos):
    d = copy.deepcopy(modelo)
    casos[nome] = d, arquivos
    return d


def transiente(d, fim):
    d["initialConfig"]["transient"] = True
    d["time"] = {"finalTime": fim, "times": [0], "maxDT": [2]}
    d["productionProfile"]["time"] = [0.0, fim / 2, fim]
    d["productionTrend"] = [{"active": True, "id": 0, "measuredLength": 50.0, "dt": 10.0, "pressure": True, "temperature": True, "stdLiqFlowRate": True},
                            {"active": True, "id": 1, "measuredLength": 2950.0, "dt": 10.0, "pressure": True, "temperature": True, "stdLiqFlowRate": True}]


def gas_lift(d):
    d["initialConfig"]["gasLine"] = True
    d["gasFluid"] = {"active": True, "gasDensity": 0.7}
    d["crossSection"].append(secao(1, 0.06))
    d["servicePipe"] = [duto(0, "Riser de gas", -1.5708, 1, [20, 4]), duto(1, "Linha de gas", 0.0, 1, [4, 4]), duto(2, "Gas no poco", -1.5708, 1, [4, 80])]
    d["gasInj"] = {"active": True, "bcType": 1, "time": [0], "temperature": [40.0], "gasFlowRate": [100000.0]}
    d["gasLiftSource"] = [{"active": True, "id": 0, "annulusColumnFlag": False, "valveType": 0, "prodMeasuredLength": 225.0,
                           "serviceMeasuredLength": 2775.0, "orificeDiameter": 0.012, "vglDischCoef": 0.84, "liquidDischCoef": 0.9}]


caso("poco")
gas_lift(caso("gaslift"))  # linha de gás sem isolamento
d = caso("gaslift-pressao"); gas_lift(d); d["gasInj"].update(bcType=0, injectionPressures=[150.0])
d = caso("gaslift-transiente"); gas_lift(d); transiente(d, 600.0)
caso("bcs")["esp"] = [{"active": True, "id": 0, "measuredLength": 225.0, "referenceFreq": 60.0, "stage": 60, "manufacturerStage": 1, "motorEfficiency": 1.0,
                       "minFrequency": 30.0, "time": [0], "frequency": [60.0], "flowRate": [0.0, 9000.0, 20000.0, 30000.0],
                       "pumpHead": [53.0, 47.0, 39.0, 26.0], "power": [1.2, 1.3, 1.5, 1.5], "efficiency": [0.0, 40.0, 64.0, 64.0]}]
d = caso("valvula-transiente"); transiente(d, 600.0)
d["valve"] = [{"active": True, "id": 0, "measuredLength": 975.0, "cd": 0.84, "cvCurve": 0, "time": [0, 200, 260], "opening": [1.0, 1.0, 0.05]}]
d = caso("pig"); transiente(d, 1500.0); d["pig"] = [{"active": True, "id": 0, "launcher": 1025.0, "receiver": 1975.0, "time": 60.0}]
caso("choke")["surfaceChoke"] = {"time": [0], "opening": [0.05]}
caso("icv")["ipr"][0].update(ICV=True, cd=0.84, opening=[0.01], tempoICV=[0])
caso("icv-curva")["ipr"][0].update(ICV=True, cd=0.84, opening=[30.0], tempoICV=[0], cvCurve=1, x1=[0.0, 25.0, 50.0, 100.0], cv1=[0.0, 5.0, 20.0, 80.0])
d = caso("duas-zonas-icv")
d["ipr"].append({**copy.deepcopy(d["ipr"][0]), "id": 1, "measuredLength": 175.0})
for z, a in zip(d["ipr"], (0.02, 0.01)):
    z.update(ICV=True, cd=0.84, opening=[a], tempoICV=[0])
for cc in range(6):
    caso(f"injetor-contorno{cc}", INJETOR)["injectionWellBC"].update(boundaryCondition=cc, stdLiquidFlowRate=1500.0, injectionPressure=100.0, bottomholePressure=275.0)
d = caso("injetor-co2-tabela", INJETOR, **{TAB.name: TAB}); d["productionFluid"] = POCO["productionFluid"]
d["injectionWellBC"].update(fluidType=2, pvtsimFile=TAB.name, boundaryCondition=1, injectionPressure=250.0)
d = caso("injetor-co2-composicional", INJETOR, **{"co2.ctm": ctm(GAS_CO2)}); d["productionFluid"] = POCO["productionFluid"]
d["injectionWellBC"].update(fluidType=3, pvtsimFile="co2.ctm", boundaryCondition=1, injectionPressure=150.0)
for nome in ("composicional", "composicional-transiente"):
    d = caso(nome, **{"oleo.ctm": ctm(OLEO)})
    d["initialConfig"].update(compositionalFluidModel=True, flashTableFluidModel=False, pvtFile="oleo.ctm")
transiente(d, 300.0)
caso("tabela-flash", **{TAB.name: TAB})["initialConfig"].update(flashTableFluidModel=True, pvtFile=TAB.name)

pasta = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "casos")
shutil.rmtree(pasta, ignore_errors=True)
for nome, (d, arquivos) in casos.items():
    (pasta / nome).mkdir(parents=True)
    (pasta / nome / "modelo.mr3").write_text(json.dumps(d, indent=1), "utf-8")
    (pasta / nome / "modo").write_text("INJETOR" if d["system"] == "INJ" else "TRANSIENTE")
    for n, conteudo in arquivos.items():
        if isinstance(conteudo, str):
            (pasta / nome / n).write_text(conteudo)
        else:
            shutil.copy(conteudo, pasta / nome)

tela = aqui / "tela"
tela.mkdir(exist_ok=True)
(tela / "poco.json").write_text(json.dumps(POCO), "utf-8")
(tela / "icv.json").write_text(json.dumps(casos["duas-zonas-icv"][0]), "utf-8")
(tela / "injco2.json").write_text(json.dumps({**INJETOR, "productionFluid": POCO["productionFluid"]}), "utf-8")
(tela / "oleo.ctm").write_text(ctm(OLEO))
(tela / "co2.ctm").write_text(ctm(GAS_CO2))
print(len(casos), "casos em", pasta)
