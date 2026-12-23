"""Copia os exemplos do Marlim3 para casos/, com um núcleo e tempo simulado limitado."""
import json, pathlib, shutil, sys

LIMITE = float(sys.argv[1]) if len(sys.argv) > 1 else 7200
demos = pathlib.Path("marlim3/demos")
casos = pathlib.Path("casos")


def ajusta(no):
    if isinstance(no, dict):
        for k, v in no.items():
            if k in ("nthrd", "nthrdMatriz", "nthread", "threads", "matrixThreads"):
                no[k] = 1
            elif k in ("tempoFinal", "finalTime") and v > LIMITE:
                no[k] = LIMITE
            else:
                ajusta(v)
    elif isinstance(no, list):
        for v in no:
            ajusta(v)


for item in json.loads((demos / "manifest.json").read_text(encoding="utf-8")):
    modelo = demos / item["model"]
    pasta = casos / modelo.stem
    shutil.rmtree(pasta, ignore_errors=True)
    pasta.mkdir(parents=True)
    dados = json.loads(modelo.read_text(encoding="utf-8"))
    ajusta(dados)
    (pasta / "modelo.mr3").write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
    for aux in item.get("aux", []):
        if aux.endswith(".json"):
            a = json.loads((modelo.parent / aux).read_text(encoding="utf-8"))
            ajusta(a)
            (pasta / aux).write_text(json.dumps(a, ensure_ascii=False), encoding="utf-8")
        else:
            shutil.copy(modelo.parent / aux, pasta)
    (pasta / "modo").write_text({"PRODUCAO": "TRANSIENTE"}.get(item.get("mode", "PRODUCAO"), item.get("mode", "")))
print(*sorted(p.name for p in casos.iterdir()), sep="\n")
