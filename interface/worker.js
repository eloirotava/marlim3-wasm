// Roda o Marlim3 uma vez e devolve os arquivos que ele criou.
import criar from './marlim3.mjs';

onmessage = async ({ data: { arquivos, pastas, args } }) => {
  const diz = (linha) => postMessage({ linha });
  let codigo = 0;
  const saida = {};
  try {
    const m = await criar({ print: diz, printErr: diz });
    m.FS.mkdir('/caso');
    m.FS.chdir('/caso');
    for (const p of pastas) m.FS.mkdir(p);
    for (const [nome, dados] of Object.entries(arquivos)) m.FS.writeFile(nome, dados);
    try {
      codigo = m.callMain(args) ?? 0;
    } catch (e) {
      if (e?.name !== 'ExitStatus') throw e;
      codigo = e.status;
    }
    const junta = (pasta) => {
      for (const f of m.FS.readdir('/caso/' + pasta)) {
        const nome = pasta + f;
        if (f === '.' || f === '..' || nome in arquivos) continue;
        if (m.FS.isDir(m.FS.stat('/caso/' + nome).mode)) junta(nome + '/');
        else saida[nome] = m.FS.readFile('/caso/' + nome);
      }
    };
    junta('');
  } catch (e) {
    diz(String(e?.stack ?? e));
    codigo = 1;
  }
  postMessage({ fim: true, codigo, saida });
};
