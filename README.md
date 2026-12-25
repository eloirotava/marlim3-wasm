# marlim3-wasm

O [Marlim3](https://github.com/petrobras/marlim3), simulador 1D de escoamento multifásico da
Petrobras (Apache 2.0), compilado para WebAssembly, para rodar no navegador sem instalar nada.

Os 8 exemplos do Marlim3 3.10.3 (transiente limitado a 2 h simuladas) dão o mesmo resultado que o
executável nativo: a maior diferença relativa é da ordem de 1e-8. Nos casos longos o tempo é cerca de
1,2 vez o do nativo, com um núcleo. São 5,4 MB (1,2 MB com gzip). Redes ainda não foram testadas.

Este repositório não é do projeto Marlim3 nem é mantido pela Petrobras.

- `upstream.txt`: commit do Marlim3 usado (v3.10.3). O código é baixado na compilação.
- `corrigir.py`: conserta a queda do simulador 3.10.3 em poço injetor sem fluido de produção (acesso a memória inválida).
- `adaptar.py`: os poucos ajustes de declaração que o flang e o clang exigem; nenhum muda a conta.
- `compilar.sh`: compila o Fortran (flang) e o C++ (Emscripten) para um módulo só, com um núcleo.
- `compat/`: substituto do `omp.h`.
- `interface/`: a interface original do Marlim3 (Streamlit), com o [stlite](https://github.com/whitphx/stlite).
  `montar.py` faz as poucas trocas que o navegador exige; o resto do `app.py` vai como está.
  Defeitos da interface 3.10.3 corrigidos aqui: as tabelas perdiam parte das edições seguidas; o Run não chamava o
  modo `INJETOR`; "Load Demo" era desfeito quando já havia um modelo na pasta; e uma recusa do simulador aparecia
  como "Simulation completed!".
- `corrigir.py`: defeitos do simulador 3.10.3 corrigidos aqui. O poço injetor de água caía; a linha de gás sem
  isolamento terminava em "temperatura NaN"; a injeção com pressão de fundo definida não convergia; e a curva CV da
  ICV era lida com o tamanho da curva de outra válvula.
- `testes/extras.py`: casos que os exemplos não cobrem (gas lift, BCS, válvula, pig, ICV, duas zonas, os seis
  contornos de injeção, CO2 e composicional), comparados com o nativo corrigido.
- Limites da interface: não há campos para ICV (entra pelo arquivo do modelo) nem para redes. No simulador, a válvula
  genérica só atua no transiente; no permanente, use o choke de superfície.
- `testes/roteiros.mjs`: os mesmos cliques na interface do navegador e na original, com o modelo e os
  resultados comparados (poço do zero, transiente, upload, tabelas).
- `testes/`: roda os exemplos do Marlim3 no executável nativo e no wasm e compara os resultados.

Licença: Apache 2.0, a mesma do Marlim3. Copyright do simulador: Petróleo Brasileiro S.A.
