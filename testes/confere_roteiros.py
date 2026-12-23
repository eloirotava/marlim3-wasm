"""Compara o que as duas interfaces gravaram e roda no executável nativo o modelo da web.
uso: SAIDA PASTA_DA_ORIGINAL ROTEIRO NATIVO"""
import json, pathlib, re, shutil, subprocess, sys, zipfile
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from arquivos import compara_pastas

saida, original = map(pathlib.Path, sys.argv[1:3])
qual, nativo = sys.argv[3], pathlib.Path(sys.argv[4]).resolve()
ruim = False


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
    modelos = [p.name for p in web.glob("*.json") if (orig / p.name).exists()]
    dm = [x for m in modelos for x in difere(json.loads((web / m).read_text("utf-8")), json.loads((orig / m).read_text("utf-8")))]
    # mesmo modelo no executável nativo
    ref_nat = saida / f"{nome}-nativo"
    shutil.rmtree(ref_nat, ignore_errors=True)
    (ref_nat / "results_gui").mkdir(parents=True)
    for p in web.iterdir():
        if p.is_file():
            shutil.copy(p, ref_nat)
    rn = subprocess.run([str(nativo), "-d", "results_gui", "-i", modelos[0], *(["-s", "INJETOR"] if qual == "injetor" else [])], cwd=ref_nat, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if rn.returncode:
        print("nativo saiu com", rn.returncode, rn.stdout.decode("utf-8", "replace")[-600:])

    def compara(outra):
        difs, so_um = compara_pastas(web / "results_gui", outra / "results_gui")
        return len(difs), {str(f): d for f, d in difs.items() if d[0] is None or d[0] > 1e-7}, [str(x) for x in so_um]

    com_nativo, com_original = compara(ref_nat), compara(orig)
    # num modelo novo a original grava como texto o número digitado numa tabela vazia, e o resultado dela muda
    exige = [com_nativo] if qual in ("novo", "injetor") else [com_nativo, com_original]
    log = web / "results_gui" / "simulacao.log"
    texto = log.read_text("utf-8", "replace") if log.exists() else ""
    erro = re.findall(r'"log": "FALHA".*?"causa": "([^"]*)"', texto, re.S)
    if nome == "injetor":  # a interface 3.10.3 troca INJ por MULTIFASICO ao abrir o modelo
        dm = [x for x in dm if not x.startswith(".system")]
        perfil = com_nativo[0] >= 3  # perfil, resumo e log de eventos: é tudo o que o injetor grava
    else:
        perfil = ta == tb
    ok = not erro and ta == "completou" and perfil and modelos and not dm and not any(m or s for _, m, s in exige)
    ruim |= not ok
    print("ok  " if ok else "DIFERE", nome, "| recusa:", erro, "| web:", ta, "| original:", tb, "| modelo:", modelos, dm[:6], "\n     com o nativo:", com_nativo, "\n     com a interface original:", com_original)
sys.exit(ruim)
