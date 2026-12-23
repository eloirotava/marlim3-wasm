"""Roda cada caso no executável nativo e no wasm e compara todos os arquivos de resultado."""
import pathlib, re, subprocess, sys, time

nativo, wasm = map(lambda p: str(pathlib.Path(p).resolve()), sys.argv[1:3])
NUM = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?|[-+]?nan|[-+]?inf", re.I)
TOL = 1e-6
PRAZO = 240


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


def diferenca(a, b):
    """Maior diferença, relativa ao maior valor da mesma coluna."""
    la, lb = a.read_text("utf-8", "replace").splitlines(), b.read_text("utf-8", "replace").splitlines()
    if len(la) != len(lb):
        return f"{len(la)} x {len(lb)} linhas"
    va, vb = [NUM.findall(x) for x in la], [NUM.findall(x) for x in lb]
    escala, pior = {}, 0.0
    for x in va:
        for j, v in enumerate(x):
            escala[len(x), j] = max(escala.get((len(x), j), 0), abs(float(v)))
    for i, (x, y) in enumerate(zip(va, vb)):
        if len(x) != len(y):
            return f"linha {i + 1} diferente"
        for j, (p, q) in enumerate(zip(x, y)):
            p, q = float(p), float(q)
            if p != p and q != q or p == q:
                continue
            d = abs(p - q) / (escala[len(x), j] or 1)
            pior = max(pior, d if d == d else float("inf"))
    return pior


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
    ignora = {"tela.txt", "simulacao.log"}
    an = {p.relative_to(sn) for p in sn.rglob("*") if p.is_file() and p.name not in ignora}
    aw = {p.relative_to(sw) for p in sw.rglob("*") if p.is_file() and p.name not in ignora}
    difs = {f: diferenca(sn / f, sw / f) for f in an & aw}
    texto = [f"{f}: {d}" for f, d in difs.items() if isinstance(d, str)]
    pior = max((d for d in difs.values() if not isinstance(d, str)), default=None)
    ruim = cn != 0 or cw != 0 or an != aw or not an or texto or pior is None or pior > TOL
    falhas += bool(ruim)
    nota = "; ".join(texto[:2]) or (f"{pior:.1e}" if pior is not None else "sem saída")
    if cn != 0 or cw != 0:
        nota += f" (códigos {cn}/{cw})"
    print(f"| {caso.name} | {tn:.1f} | {tw:.1f} | {tw / tn:.1f} | {len(an & aw)}/{len(an | aw)} | {nota} |", flush=True)
    if ruim:
        for s in (sn, sw):
            t = s / "tela.txt"
            fim = t.read_text("utf-8", "replace")[-700:] if t.exists() else txt[-700:]
            print(f"--- {s.parent.name}/{caso.name}\n{fim}", file=sys.stderr, flush=True)
sys.exit(1 if falhas else 0)
