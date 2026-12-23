#!/bin/bash
# Compila o Marlim3 (pasta marlim3/) para WebAssembly. Precisa de emcc, ninja e do flang em $FLANG_WASM.
set -euo pipefail
cd "$(dirname "$0")"
S=marlim3/src; B=build; : "${FLANG_WASM:=ferramentas/bmad-wasm-toolchain}"
mkdir -p $B/obj $B/mod $B/site
python3 gera_cabecalhos.py marlim3 $B/gerado

# Módulos do Fortran na ordem de dependência, a mesma do CMakeLists.txt do Marlim3.
falhou=0
for m in Constants DebugFacilities Newton PvtSimWAXFileImport PvtSimCTMFileImport VLECalculations \
         BlackOilModels PhaseProperties Obsoletes FlashExtras BlackOilFromCompositional \
         MarlimComposicional ViscosityCalculationModule; do
  "$FLANG_WASM/build/bin/flang" -O2 -w -ffp-contract=off -J$B/mod -I$B/mod -c $S/fortran/$m.f90 -o $B/obj/$m.f.o || falhou=1
done
echo "Fortran: $(ls $B/obj/*.f.o | wc -l) módulos"

{
  echo "cxx = em++ -std=c++20 -O2 -ffp-contract=off -fwasm-exceptions -w -Icompat -I$B/gerado -I$S/include -I$S/thirdparty"
  echo 'rule cxx'
  echo '  command = $cxx -MMD -MF $out.d -c $in -o $out'
  echo '  depfile = $out.d'
  echo '  deps = gcc'
  for f in $S/core/*.cpp; do echo "build $B/obj/$(basename $f .cpp).o: cxx $f"; done
} > $B/build.ninja
ninja -f $B/build.ninja -k 0 || falhou=1
[ $falhou = 0 ] || { echo "Há erros de compilação acima"; exit 1; }

em++ -O2 -fwasm-exceptions $B/obj/*.o "$FLANG_WASM/wasm/lib/libflang_rt.runtime.a" -o $B/site/marlim3.mjs \
  -sMODULARIZE -sEXPORT_ES6 -sENVIRONMENT=web,worker,node -sINVOKE_RUN=0 -sEXIT_RUNTIME=1 \
  -sINITIAL_MEMORY=64MB -sALLOW_MEMORY_GROWTH -sMAXIMUM_MEMORY=4GB -sSTACK_SIZE=16MB \
  -sFORCE_FILESYSTEM -sEXPORTED_RUNTIME_METHODS=callMain,FS
ls -la $B/site; gzip -9kc $B/site/marlim3.wasm | wc -c
