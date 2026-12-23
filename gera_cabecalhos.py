"""Gera versao.h e translations_data.h, que o CMake do Marlim3 geraria."""
import pathlib, re, sys

raiz, destino = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
destino.mkdir(parents=True, exist_ok=True)
versao = re.search(r"__version__ = '([^']+)'", (raiz / "_version.py").read_text()).group(1)
troca = {
    "MARLIM3_VERSION": versao,
    "MARLIM3_BUILD_DATE": "wasm",
    "MARLIM3_BUILD_USER": "marlim3-wasm",
    "TRANSLATIONS_JSON_CONTENT": (raiz / "tools/marlim3/translations.json").read_text(encoding="utf-8"),
}
for nome in ("versao.h", "translations_data.h"):
    texto = (raiz / "src/include" / (nome + ".in")).read_text(encoding="utf-8")
    texto = re.sub(r"@(\w+)@", lambda m: troca[m.group(1)], texto)
    (destino / nome).write_text(texto, encoding="utf-8")
