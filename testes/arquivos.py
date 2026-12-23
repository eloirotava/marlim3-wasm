"""Compara os arquivos de resultado de duas pastas pelos valores.

Fica de fora o que muda a cada execução: data, caminho e a frase sorteada no fim do log.
Eventos do mesmo instante podem sair em outra ordem, então os arquivos de evento são
comparados como conjunto de linhas.
"""
import pathlib
import re
import sys

NUMERO = re.compile(r"[-+]?(?:(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?|nan|inf(?:inity)?)$", re.I)
VARIAVEL = [re.compile(r"\d\d/\d\d/\d{4} \d+:\d+:\d+"), re.compile(r"(?<!\S)/\S*/")]
FORA = {"tela.txt", "simulacao.log"}


def campos(linha):
    for r in VARIAVEL:
        linha = r.sub("", linha)
    return [float(c) if NUMERO.match(c) else c for c in re.split(r"[;,\s]+", linha.strip()) if c]


def carrega(p):
    linhas = p.read_text("utf-8", "replace").splitlines()
    if p.name in ("LogEvento.dat", "EventosExternos.dat"):
        linhas = [x for x in linhas if ";" in x]
        return sorted((campos(x) for x in linhas), key=lambda c: [f"{v:.6g}" if isinstance(v, float) else v for v in c])
    if linhas and not linhas[0].strip() and len(linhas) > 5 and linhas[1].startswith("*****"):
        fim = next((i for i, x in enumerate(linhas[2:], 2) if x.startswith("*****")), 1)
        linhas = linhas[fim + 1:]
    elif linhas and linhas[0].startswith("*****"):
        fim = next((i for i, x in enumerate(linhas[1:], 1) if x.startswith("*****")), 0)
        linhas = linhas[fim + 1:]
    return [campos(x) for x in linhas]


def compara_arquivo(a, b):
    """Devolve (maior diferença relativa ao maior valor da coluna, detalhe) ou (None, motivo)."""
    la, lb = carrega(a), carrega(b)
    if len(la) != len(lb):
        return None, f"{len(la)} x {len(lb)} linhas"
    escala = {}
    for x in la:
        for j, v in enumerate(x):
            if isinstance(v, float) and abs(v) < float("inf"):
                escala[len(x), j] = max(escala.get((len(x), j), 0.0), abs(v))
    pior, onde = 0.0, ""
    for i, (x, y) in enumerate(zip(la, lb), 1):
        if len(x) != len(y):
            return None, f"linha {i}: {len(x)} x {len(y)} campos"
        for j, (p, q) in enumerate(zip(x, y)):
            if p == q or (p != p and q != q):
                continue
            if isinstance(p, str) or isinstance(q, str):
                return None, f"linha {i}: {p} x {q}"
            d = abs(p - q) / (escala.get((len(x), j)) or 1.0)
            if not d <= pior:
                pior, onde = d, f"linha {i} coluna {j + 1}: {p!r} x {q!r}"
    return pior, onde


def compara_pastas(a, b):
    la, lb = ({p.relative_to(r) for p in r.rglob("*") if p.is_file() and p.name not in FORA} for r in (a, b))
    return {f: compara_arquivo(a / f, b / f) for f in sorted(la & lb)}, sorted(la ^ lb)


if __name__ == "__main__":
    na, nb = map(pathlib.Path, sys.argv[1:3])
    for caso in sorted(p for p in na.iterdir() if p.is_dir()):
        r, so_um = compara_pastas(caso, nb / caso.name)
        iguais = sum(d == 0 for d, _ in r.values())
        print(f"{caso.name}: {len(r)} arquivos, {iguais} idênticos, {len(so_um)} só de um lado")
        for f, (d, onde) in sorted(r.items(), key=lambda x: (x[1][0] is not None, -(x[1][0] or 0)))[:3]:
            if d != 0:
                print(f"   {f}: {d if d is None else format(d, '.1e')} {onde}")
