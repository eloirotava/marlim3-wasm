"""Põe em SITE/exemplos os casos de casos/ e a lista que a página lê."""
import json, pathlib, shutil, sys

NOMES = {
    "producaoSimplificado": "Produção simplificada (permanente)",
    "atritoTuboLiso": "Atrito em tubo liso (permanente)",
    "injec-Liq-TempoResidencia": "Injeção de líquido e tempo de residência",
    "MultiBCS": "Poço com várias BCS (transiente)",
    "BCS-longo-eficMotor": "BCS com eficiência do motor (transiente)",
    "2zonas-2VGLs-2-Check-correcPerfTerm": "Duas zonas e gas lift (transiente)",
    "parada-longo-Combinado-BCS-GLC-PIG-completo": "Parada com BCS, gas lift e pig (transiente)",
    "2zonas-2VGLs-2-Check-AP": "Duas zonas e gas lift: análise paramétrica",
}
destino = pathlib.Path(sys.argv[1], "exemplos")
shutil.rmtree(destino, ignore_errors=True)
lista = []
for caso in sorted(pathlib.Path("casos").iterdir(), key=lambda c: (list(NOMES).index(c.name) if c.name in NOMES else 99, c.name)):
    shutil.copytree(caso, destino / caso.name)
    (destino / caso.name / "modo").unlink()
    lista.append({"nome": NOMES.get(caso.name, caso.name), "pasta": caso.name, "modo": (caso / "modo").read_text().strip(),
                  "aux": sorted(p.name for p in caso.iterdir() if p.name not in ("modelo.mr3", "modo"))})
(destino / "lista.json").write_text(json.dumps(lista, ensure_ascii=False), encoding="utf-8")
