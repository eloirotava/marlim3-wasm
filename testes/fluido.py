"""Escreve um .ctm (formato do PVTsim) com componentes puros e propriedades de tabela de livro.

É um fluido de teste, não um óleo real: o n-decano faz o papel da fração pesada."""
#         Tc [K]  Pc [atm]  w     MW      parachor  Cp ideal [J/mol/K] = a + bT + cT² + dT³
PUROS = {
    "CO2": (304.1, 72.8, .225, 44.01, 78.0, (19.80, 7.344e-2, -5.602e-5, 1.715e-8)),
    "C1": (190.6, 45.4, .011, 16.043, 77.3, (19.25, 5.213e-2, 1.197e-5, -1.132e-8)),
    "C2": (305.4, 48.2, .099, 30.07, 108.9, (5.409, 1.781e-1, -6.938e-5, 8.713e-9)),
    "C3": (369.8, 41.9, .152, 44.097, 151.9, (-4.224, 3.063e-1, -1.586e-4, 3.215e-8)),
    "nC4": (425.2, 37.5, .193, 58.124, 191.7, (9.487, 3.313e-1, -1.108e-4, -2.822e-9)),
    "nC10": (617.6, 20.8, .490, 142.286, 440.7, (-7.913, 9.609e-1, -5.288e-4, 1.131e-7)),
}
OLEO, GAS_CO2 = [4, 38, 8, 7, 5, 38], [95, 4, 1, 0, 0, 0]


def ctm(molar):
    p = list(PUROS.values())
    n = len(p)
    linhas = ["<Short Comp Name>", f"{n:5d}", ",".join(PUROS)]

    def bloco(titulo, valores):
        linhas.extend([titulo, f"{len(valores):5d}", ",".join(f"{v:.6g}" for v in valores)])

    kij = [0.12 if j == 0 else 0.0 for i in range(1, n) for j in range(i)]  # CO2 com hidrocarbonetos
    bloco("<Comp Amount CT> mole percent", molar)
    for titulo, k in (("<Acentric Factor>", 2), ("<Tc> (K)", 0), ("<Pc> (atm)", 1), ("<Mwn> Number average (g/mol)", 3), ("<Parachor>", 4)):
        bloco(titulo, [x[k] for x in p])
    bloco("<Cpen PR> c/R (K/atm)", [0] * n)
    bloco("<Cpen SRK> c/R (K/atm)", [0] * n)
    bloco("<kij PR>", kij)
    bloco("<kij SRK>", kij)
    for g in range(4):
        bloco(f"<Cp{g + 1}>      coefficient in expression for Cp/R", [x[5][g] / 8.314 for x in p])
    bloco("<Fluid FPROPS>", [1.0 if k in (1, 2, 12, 13) else 0.0 for k in range(17)])
    linhas.extend(["<Fluid IPROPS>", "    4", "1,2,0,0"])  # 2 = Peng-Robinson
    return "\n".join(linhas) + "\n"
