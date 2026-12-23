"""Monta o site com a interface original do Marlim3.  uso: montar.py MARLIM3 SITE

A interface (tools/gui/app.py) vai como está, com as trocas que o navegador exige: não há
processos nem pastas do sistema. Se algum trecho mudar no original, a montagem para com erro.
"""
import pathlib
import shutil
import sys
import zipfile

raiz, site = map(pathlib.Path, sys.argv[1:3])
aqui = pathlib.Path(__file__).parent
app = (raiz / "tools/gui/app.py").read_text(encoding="utf-8")


def troca(antes, depois, vezes=1):
    global app
    if app.count(antes) != vezes:
        sys.exit(f"app.py: esperava {vezes}, achei {app.count(antes)}: {antes[:70]!r}")
    app = app.replace(antes, depois)


troca("import streamlit as st\nimport json\n",
      "import sys\nsys.path.insert(0, '/home/pyodide')\nimport motor_wasm\nimport streamlit as st\nimport json\n")
troca("process = subprocess.Popen(", "process = motor_wasm.Popen(")
troca('for line in iter(process.stdout.readline, ""):', "async for line in process:")
troca("                process.wait()\n", "")
troca("os.kill(", "motor_wasm.kill(", 2)
troca("st.data_editor(", "motor_wasm.data_editor(", 18)
# poço injetor: a tela grava INJETOR, o Run só reconhecia INJ, e um modelo com INJ virava MULTIFASICO
troca('if _sistema == "INJ":', 'if _sistema in ("INJ", "INJETOR"):')
troca('        widget_select("System Type"', '''        if get_val(["system"]) == "INJ":
            set_val(["system"], "INJETOR")
        widget_select("System Type"''')
# o seletor "Active model" guardava a escolha antiga e desfazia o "Load Demo": um seletor por modelo aberto
troca('key="active_model_select"', 'key=f"active_model_{_current}"')
# recusa do simulador aparecia como "Simulation completed!", com os resultados anteriores na tela
troca("                if process.returncode == 0:\n", '''                _recusa = motor_wasm.recusa(_out_dir)
                if process.returncode != 0 or _recusa:
                    st.session_state["simulation_results"] = None
                if _recusa:
                    _status_container.error(f"Simulation failed: {_recusa}")
                elif process.returncode == 0:
''')
i = app.index('        if st.button("📂 Open folder", use_container_width=True):')
fim = '_sp.Popen(["xdg-open", work_dir])\n'
j = app.index(fim, i) + len(fim)
app = app[:i] + "        _pasta = st.empty()\n" + app[j:]
# o botão só é preenchido depois da simulação, para levar os resultados dela
linha = "# " + "─" * 77 + "\n"
troca(linha + "# HELPER FUNCTIONS\n", '''_pasta.download_button("📂 Download folder", motor_wasm.zip_pasta(work_dir),
                       file_name="marlim3.zip", mime="application/zip",
                       use_container_width=True)

''' + linha + "# HELPER FUNCTIONS\n")
compile(app, "app.py", "exec", flags=0x2000)  # PyCF_ALLOW_TOP_LEVEL_AWAIT

site.mkdir(parents=True, exist_ok=True)
(site / "app.py").write_text(app, encoding="utf-8")
for f in ("index.html", "worker.js"):
    shutil.copy(aqui / f, site)
shutil.copy(raiz / "LICENSE.md", site / "LICENSE")
with zipfile.ZipFile(site / "marlim3-interface.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    z.write(aqui / "motor_wasm.py", "motor_wasm.py")
    z.write(raiz / "_version.py", "_version.py")
    z.writestr("build/Marlim3", "O simulador roda em wasm; este arquivo só marca o lugar do executável.\n")
    for pasta in ("tools/marlim3", "tools/assets", "demos"):
        for p in sorted((raiz / pasta).rglob("*")):
            rel = p.relative_to(raiz)
            if p.is_file() and not {"reference", "__pycache__", "_conversor_flowedit"} & set(rel.parts):
                z.write(p, rel.as_posix())
print({p.name: p.stat().st_size for p in site.iterdir() if p.is_file()})
