"""Roda no executável nativo o modelo que a interface gravou e compara com o que ela obteve."""
import pathlib, shutil, subprocess, sys, zipfile

nativo, pacote = pathlib.Path(sys.argv[1]).resolve(), sys.argv[2]
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from arquivos import compara_pastas

web, ref = pathlib.Path("saida/web"), pathlib.Path("saida/ref")
for p in (web, ref):
    shutil.rmtree(p, ignore_errors=True)
    p.mkdir(parents=True)
zipfile.ZipFile(pacote).extractall(web)
modelo = next(p for p in web.glob("*.json"))
import json
import tempfile
le = lambda p: json.loads(p.read_text(encoding="utf-8"))["separator"]["pressure"]
original = pathlib.Path(tempfile.gettempdir()) / "marlim3_gui_workdir" / modelo.name
print("pressão depois de digitar 15: no navegador", le(modelo), "| na interface original", le(original))
if le(modelo) != [15]:
    sys.exit("a pressão mudada na tela não chegou ao modelo")
for p in web.iterdir():
    if p.is_file():
        shutil.copy(p, ref)
(ref / "results_gui").mkdir()
subprocess.run([str(nativo), "-d", "results_gui", "-i", modelo.name], cwd=ref, check=True, stdout=subprocess.DEVNULL)
difs, so_um = compara_pastas(web / "results_gui", ref / "results_gui")
ruins = {str(f): d for f, d in difs.items() if d[0] is None or d[0] > 1e-7}
print(f"{modelo.name}: {len(difs)} arquivos comparados, só de um lado: {[str(x) for x in so_um]}, diferentes: {ruins}")
sys.exit(1 if ruins or not any("PERFISP" in str(f) for f in difs) else 0)
