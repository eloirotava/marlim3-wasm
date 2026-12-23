# marlim3-wasm

O [Marlim3](https://github.com/petrobras/marlim3), simulador 1D de escoamento multifásico da
Petrobras (Apache 2.0), compilado para WebAssembly, para rodar no navegador sem instalar nada.

Os 8 exemplos do Marlim3 3.10.3 (transiente limitado a 2 h simuladas) dão o mesmo resultado que o
executável nativo: a maior diferença relativa é da ordem de 1e-8. Nos casos longos o tempo é cerca de
1,2 vez o do nativo, com um núcleo. São 5,4 MB (1,2 MB com gzip). Redes e poço injetor ainda não foram testados.

Este repositório não é do projeto Marlim3 nem é mantido pela Petrobras.

- `upstream.txt`: commit do Marlim3 usado (v3.10.3). O código é baixado na compilação.
- `adaptar.py`: os poucos ajustes de declaração que o flang e o clang exigem; nenhum muda a conta.
- `compilar.sh`: compila o Fortran (flang) e o C++ (Emscripten) para um módulo só, com um núcleo.
- `compat/`: substituto do `omp.h`.
- `interface/`: a interface original do Marlim3 (Streamlit), com o [stlite](https://github.com/whitphx/stlite).
  `montar.py` faz as poucas trocas que o navegador exige; o resto do `app.py` vai como está.
  Há uma correção: nas tabelas, a interface 3.10.3 perde parte das edições seguidas; aqui elas ficam.
  Poço injetor não roda pela interface 3.10.3 (ela não chama o modo `INJETOR`), nem aqui nem na original.
- `testes/roteiros.mjs`: os mesmos cliques na interface do navegador e na original, com o modelo e os
  resultados comparados (poço do zero, transiente, upload, tabelas).
- `testes/`: roda os exemplos do Marlim3 no executável nativo e no wasm e compara os resultados.

Licença: Apache 2.0, a mesma do Marlim3. Copyright do simulador: Petróleo Brasileiro S.A.
