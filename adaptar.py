"""Ajustes no código do Marlim3 para compilar com o flang e o clang. Nenhum muda a conta."""
import pathlib
import re
import sys

raiz = pathlib.Path(sys.argv[1])

# O flang exige que a rotina passada como argumento declare os vetores exatamente como a
# interface. Nas rotinas do Newton o vetor oProblemParams vem como (2*iNComp+5) ou (iNComp+6),
# e na interface como (iNParam), que é o mesmo tamanho: iNParam = size(oProblemParams).
arq = raiz / "src/fortran/Newton.f90"
saida, tem_param, n = [], False, 0
for linha in arq.read_text(encoding="utf-8").splitlines(keepends=True):
    if re.match(r"\s*subroutine\s", linha, re.I):
        tem_param = "iNParam" in linha
    if tem_param and re.search(r"::\s*oProblemParams\b", linha):
        linha, k = re.subn(r"dimension\((2\*iNComp\+5|iNComp\+6)\)", "dimension(iNParam)", linha)
        n += k
    saida.append(linha)
if n == 0:
    sys.exit("Newton.f90: nada a ajustar (já ajustado, ou o código mudou)")
arq.write_text("".join(saida), encoding="utf-8")
print(f"Newton.f90: {n} declarações ajustadas")

# Vetor de tamanho variável com valor inicial é extensão do GCC.
arq = raiz / "src/core/LerAP.cpp"
texto = arq.read_text(encoding="utf-8")
if texto.count("int iVaria[dim] = {};") != 1:
    sys.exit("LerAP.cpp: trecho não encontrado")
arq.write_text(texto.replace("int iVaria[dim] = {};", "std::vector<int> iVaria(dim, 0);"), encoding="utf-8")
print("LerAP.cpp: 1 declaração ajustada")
