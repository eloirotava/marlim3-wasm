"""Consertos de defeitos do simulador Marlim3 3.10.3.  uso: corrigir.py MARLIM3"""
import pathlib
import sys

core = pathlib.Path(sys.argv[1]) / "src/core"


def conserta(arquivo, funcao, antes, depois, oque):
    """Troca a primeira ocorrência de `antes` depois de `funcao`."""
    arq = core / arquivo
    texto = arq.read_bytes()
    i = texto.find(funcao)
    j = texto.find(antes, i)
    if i < 0 or j < 0 or j - i > 12000:
        sys.exit(f"{arquivo}: trecho não encontrado ({oque})")
    arq.write_bytes(texto[:j] + depois + texto[j + len(antes):])
    print(f"{arquivo}: {oque}")


# lerArq() consulta indFlup logo depois, mas só parse_fluidos_producao() criava a lista
flup = b"flup = new ProFlu [nfluP];"
conserta("Leitura.cpp", b"definir valores default para os atributos do elemento \"fluidosProducao\"", flup,
         flup + b" indFlup = new int [nfluP](); indFlup[0] = indfluPIni;",
         "poço injetor sem fluido de produção acessava memória inválida")

# a curva CV da ICV era copiada com o tamanho da curva de uma válvula qualquer
conserta("Leitura.cpp", b"IPRS[i].cvCurv = new detCV[IPRS[i].ncv];", b"konta<valv[i].ncv", b"konta<IPRS[i].ncv",
         "curva CV da ICV")

# marcha explícita de temperatura: diverge quando a troca térmica do trecho é grande para a vazão
passo = b"temppasso = dxpasso * (-(-celulaG[i - 1].temp) / dxpasso + parcenerg1 + parcenerg2);"
conserta("SisProd.cpp", b"void SProd::RenovaTempGasPerm(int i)", passo, passo + b"""
                double ntu = dTdLMed * dxmed / (celulaG[i - 1].calor.resGlob * coefdxT);
                if (ntu > (npasso > 1 ? npasso : 1)) { // solucao exata do trecho no lugar dos passos
                    temppasso = celulaG[i - 1].temp + (parcenerg1 + parcenerg2) * dxmed * (1. - exp(-ntu)) / ntu;
                    npasso = 0;
                }""", "temperatura na linha de gás sem isolamento")

# injeção com pressão de fundo definida: a pressão de superfície vinha de outra integração da coluna, que não
# coincide com a marcha, e a tolerância nunca era atingida; agora é corrigida pelo erro no fundo
conserta("SisProd.cpp", b"&& konta < 200) {\n        celula[ncel].pres = arq.condpocinj.presfundo;\n        if (arq.flashCompleto < 1) {\n            if (arq.condpocinj.tipoFlui < 2)\n                mchute = -celula[ncel].acsr.ipr.ij",
         b"celula[ncel].pres = arq.condpocinj.presfundo;",
         b"double pSupNova = pGSup + arq.condpocinj.presfundo - celula[ncel].pres;\n        celula[ncel].pres = arq.condpocinj.presfundo;",
         "injeção com pressão de fundo (1/2)")
conserta("SisProd.cpp", b"double pSupNova", b"pGSup = celula[0].pres;", b"pGSup = pSupNova;",
         "injeção com pressão de fundo (2/2)")
