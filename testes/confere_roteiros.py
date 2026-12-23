"""Compara o que as duas interfaces gravaram: modelo e resultados.  uso: SAIDA PASTA_DAS_ORIGINAIS"""
import json, pathlib, shutil, sys, zipfile
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from arquivos import compara_pastas

saida, originais = map(pathlib.Path, sys.argv[1:3])
ruim = False


def difere(a, b, onde=""):
    if isinstance(a, dict) and isinstance(b, dict):
        return [x for k in sorted({*a, *b}) for x in difere(a.get(k), b.get(k), f"{onde}.{k}")]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [x for i, (p, q) in enumerate(zip(a, b)) for x in difere(p, q, f"{onde}[{i}]")]
    return [] if a == b else [f"{onde}: {a!r} x {b!r}"]


for nome, ref in [("novo", None), ("transiente", None), ("injetor", None), ("upload", None), ("retomar", "novo")]:
    z = saida / f"{nome}-web.zip"
    if not z.exists():
        print(nome, "sem zip"); ruim = True; continue
    web = saida / f"{nome}-web"
    shutil.rmtree(web, ignore_errors=True)
    zipfile.ZipFile(z).extractall(web)
    orig = originais / (ref or nome) / "marlim3_gui_workdir"
    ta, tb = ((saida / f"{n}.txt").read_text() if (saida / f"{n}.txt").exists() else "?" for n in (f"{nome}-web", f"{ref or nome}-original"))
    modelos = [p.name for p in web.glob("*.json") if (orig / p.name).exists()]
    dm = [x for m in modelos for x in difere(json.loads((web / m).read_text("utf-8")), json.loads((orig / m).read_text("utf-8")))]
    difs, so_um = compara_pastas(web / "results_gui", orig / "results_gui")
    maus = {str(f): d for f, d in difs.items() if d[0] is None or d[0] > 1e-7}
    ok = ta == tb and modelos and not dm and not maus and not so_um
    ruim |= not ok
    print("ok  " if ok else "DIFERE", nome, "| web:", ta, "| original:", tb, "| modelo:", modelos, dm[:6], "|", len(difs), "arquivos", maus, [str(x) for x in so_um])
sys.exit(ruim)
