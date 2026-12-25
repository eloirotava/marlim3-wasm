"""Roda cada caso no executável nativo e no wasm e compara todos os arquivos de resultado."""
import os, pathlib, re, subprocess, sys, time

from arquivos import compara_pastas

nativo, wasm = map(lambda p: str(pathlib.Path(p).resolve()), sys.argv[1:3])
TOL = 1e-7
PRAZO = float(os.environ.get("PRAZO", 240))


def roda(cmd, cwd=None, tela=None):
    t = time.monotonic()
    try:
        r = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=PRAZO)
        cod, txt = r.returncode, r.stdout
    except subprocess.TimeoutExpired as e:
        cod, txt = "prazo", e.stdout or b""
    if tela:
        tela.write_bytes(txt)
    return cod, time.monotonic() - t, txt.decode("utf-8", "replace")


falhas = 0
print("| Caso | nativo (s) | wasm (s) | vezes | arquivos | maior diferença |\n|---|---|---|---|---|---|")
for caso in sorted(p for p in pathlib.Path("casos").iterdir() if p.is_dir()):
    sn, sw = (pathlib.Path("saida", k, caso.name).resolve() for k in ("nativo", "wasm"))
    for s in (sn, sw):
        s.mkdir(parents=True, exist_ok=True)
    modo = (caso / "modo").read_text().strip()
    cn, tn, _ = roda([nativo, "-s", modo, "-i", "modelo.mr3", "-p", str(caso.resolve()) + "/", "-d", str(sn),
                      "-o", str(sn / "simulacao.log")], cwd=caso, tela=sn / "tela.txt")
    cw, tw, txt = roda(["node", "testes/roda.mjs", wasm, str(caso), str(sw)])
    difs, so_um = compara_pastas(sn, sw)
    texto = [f"{f}: {onde}" for f, (d, onde) in difs.items() if d is None]
    pior = max((d for d, _ in difs.values() if d is not None), default=None)
    log = sw / "simulacao.log"
    recusa = re.findall(r'"status": "falha"', log.read_text("utf-8", "replace")) if log.exists() else ["sem log"]
    ruim = recusa or cn != 0 or cw != 0 or so_um or not difs or texto or pior > TOL
    falhas += bool(ruim)
    nota = "; ".join(texto[:2]) or (f"{pior:.1e}" if pior is not None else "sem saída")
    if recusa:
        nota += " RECUSADO pelo simulador"
    if cn != 0 or cw != 0:
        nota += f" (códigos {cn}/{cw})"
    print(f"| {caso.name} | {tn:.1f} | {tw:.1f} | {tw / tn:.1f} | {len(difs)}/{len(difs) + len(so_um)} | {nota} |", flush=True)
    if ruim:
        for s in (sn, sw):
            t = s / "tela.txt"
            fim = t.read_text("utf-8", "replace")[-700:] if t.exists() else txt[-700:]
            print(f"--- {s.parent.name}/{caso.name}\n{fim}", file=sys.stderr, flush=True)
sys.exit(1 if falhas else 0)
