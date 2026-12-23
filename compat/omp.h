// Compilação com um núcleo só: as diretivas "#pragma omp" são ignoradas e
// estas são as poucas funções do OpenMP de que o código precisa.
#pragma once
static inline int omp_in_parallel(void) { return 0; }
static inline int omp_get_thread_num(void) { return 0; }
static inline int omp_get_num_threads(void) { return 1; }
static inline int omp_get_max_threads(void) { return 1; }
