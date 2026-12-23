"""Conserto de defeito do Marlim3 3.10.3: poço injetor sem fluido de produção acessava memória inválida."""
import pathlib
import sys

arq = pathlib.Path(sys.argv[1]) / "src/core/Leitura.cpp"
texto = arq.read_bytes()
# lerArq() consulta indFlup logo depois, mas só parse_fluidos_producao() criava a lista
antes = b"flup = new ProFlu [nfluP];"
i = texto.index(b"definir valores default para os atributos do elemento \"fluidosProducao\"")
j = texto.index(antes, i)
if j - i > 200:
    sys.exit("Leitura.cpp: trecho não encontrado")
j += len(antes)
arq.write_bytes(texto[:j] + b" indFlup = new int [nfluP](); indFlup[0] = indfluPIni;" + texto[j:])
print("Leitura.cpp: lista de fluidos criada no poço injetor")
