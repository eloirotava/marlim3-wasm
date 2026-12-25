"""Faz o papel do subprocess na interface do Marlim3: roda o simulador em wasm, num worker."""
import asyncio
import io
import os
import zipfile

os.environ["MARLIM3_SKIP_EXECUTABLE_RESOLUTION"] = "1"
_vivos = {}


class Popen:
    """Mesma chamada do subprocess.Popen; a saída é lida com `async for`."""

    _pid = 1000

    def __init__(self, cmd, cwd=".", **_):
        import js
        from pyodide.ffi import create_proxy, to_js

        Popen._pid += 1
        self.pid, self.returncode, self._cwd, self._fila = Popen._pid, None, cwd, asyncio.Queue()
        arquivos, pastas = {}, []
        for e in os.scandir(cwd):
            if e.is_dir():
                pastas.append(e.name)
            else:
                with open(e.path, "rb") as f:
                    arquivos[e.name] = f.read()
        obj = lambda x: to_js(x, dict_converter=js.Object.fromEntries)
        with open("/home/pyodide/motor_url.txt") as f:
            self._worker = js.Worker.new(f.read().strip(), obj({"type": "module"}))
        self._ouve = create_proxy(lambda ev: self._fila.put_nowait(ev.data.to_py()))
        self._falha = create_proxy(lambda ev: self._fila.put_nowait({"linha": f"worker: {ev.message}", "fim": True, "codigo": 1}))
        self._worker.onmessage, self._worker.onerror = self._ouve, self._falha
        self._worker.postMessage(obj({"arquivos": arquivos, "pastas": pastas, "args": [str(c) for c in cmd[1:]]}))
        _vivos[self.pid] = self

    def _termina(self, codigo):
        self.returncode = codigo
        self._worker.terminate()
        _vivos.pop(self.pid, None)

    def __aiter__(self):
        return self

    async def __anext__(self):
        if self.returncode is not None:
            raise StopAsyncIteration
        msgs = [await self._fila.get()]
        await asyncio.sleep(0.1)  # junta as linhas que chegarem perto uma da outra
        while not self._fila.empty():
            msgs.append(self._fila.get_nowait())
        for m in msgs:
            if m.get("fim"):
                for nome, dados in (m.get("saida") or {}).items():
                    destino = os.path.join(self._cwd, nome)
                    os.makedirs(os.path.dirname(destino), exist_ok=True)
                    with open(destino, "wb") as f:
                        f.write(dados)
                self._termina(m["codigo"])
        return "".join(m["linha"] + "\n" for m in msgs if m.get("linha") is not None)


def kill(pid, _sinal=None):
    p = _vivos.get(pid)
    if p is None:
        raise ProcessLookupError(pid)
    p._fila.put_nowait({"fim": True, "codigo": -15})
    p._worker.terminate()


_zip = {}


def zip_pasta(pasta):
    """Conteúdo da pasta de trabalho em .zip; só refaz quando algum arquivo muda."""
    nomes = sorted(os.path.join(d, f) for d, _, fs in os.walk(pasta) for f in fs)
    chave = tuple((n, os.stat(n).st_mtime_ns, os.stat(n).st_size) for n in nomes)
    if _zip.get("chave") != chave:
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
            for n in nomes:
                z.write(n, os.path.relpath(n, pasta))
        _zip.update(chave=chave, dados=b.getvalue())
    return _zip["dados"]


_tabelas = {}


def data_editor(df, **kw):
    """st.data_editor sem perder digitação.

    A interface devolve cada edição para a tabela de origem; o Streamlit entende que é outra
    tabela e joga fora a edição seguinte. Aqui a origem só muda se os dados mudarem por fora.
    """
    import streamlit as st

    valores = lambda t: {str(c): t[c].dropna().tolist() for c in t.columns}
    if "column_config" not in kw:  # séries numéricas: coluna vazia continua sendo de números
        df = df.astype({c: float for c in df.columns if df[c].isna().all()})
    chave = kw["key"]
    guardada = _tabelas.get(chave)
    if guardada and chave in st.session_state and valores(df) == guardada[1]:
        df = guardada[0]
    saida = st.data_editor(df, **kw)
    _tabelas[chave] = (df, valores(saida))
    return saida


def recusa(pasta):
    """Motivos de recusa no simulacao.log ("" se deu certo): o simulador sai com código 0 mesmo quando recusa."""
    import json

    try:
        with open(os.path.join(pasta, "simulacao.log"), encoding="utf-8", errors="replace") as f:
            r = json.load(f)
    except (OSError, ValueError):
        return ""
    r = r.get("resultadoSimulacao", r)
    if r.get("status") != "falha":
        return ""
    motivos = []
    for x in r.get("logs", []):
        if x.get("log") not in ("INFO", "AVISO"):
            # falha durante o cálculo: o motivo vem no fim da descrição, e os outros campos ficam vazios
            motivo = f"{x.get('propriedade', '')} {x.get('causa', '')}".strip() or x.get("descricao", "").split(":")[-1].strip()
            motivos.append(motivo)
    return "\n\n".join(m for m in motivos if m) or "simulacao.log"
