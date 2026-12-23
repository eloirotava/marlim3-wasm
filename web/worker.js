// Uma simulação por worker: o Marlim3 termina com exit(), então cada caso usa um módulo novo.
import criar from './marlim3.mjs';

onmessage = async ({ data: { arquivos, modo } }) => {
  const tela = [];
  const dizer = (t) => {
    tela.push(t);
    const m = /([\d.]+) % da simulacao/.exec(t);
    postMessage(m ? { progresso: +m[1] } : { linha: t });
  };
  try {
    const m = await criar({ print: dizer, printErr: dizer });
    m.FS.mkdir('/caso');
    m.FS.mkdir('/saida');
    for (const [nome, dados] of Object.entries(arquivos)) m.FS.writeFile('/caso/' + nome, dados);
    m.FS.chdir('/caso');
    const t = performance.now();
    let codigo = 0;
    try {
      codigo = m.callMain(['-s', modo, '-i', 'modelo.mr3', '-p', '/caso/', '-d', '/saida', '-o', '/saida/simulacao.log']);
    } catch (e) {
      if (e?.name !== 'ExitStatus') throw e;
      codigo = e.status;
    }
    const saida = {};
    for (const f of m.FS.readdir('/saida')) if (!f.startsWith('.')) saida[f] = m.FS.readFile('/saida/' + f, { encoding: 'utf8' });
    postMessage({ fim: true, codigo, segundos: (performance.now() - t) / 1000, saida, tela });
  } catch (e) {
    postMessage({ fim: true, codigo: 'erro', erro: String(e), saida: {}, tela });
  }
};
