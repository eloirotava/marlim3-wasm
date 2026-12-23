// Roda um caso no wasm: node roda.mjs site/marlim3.mjs casos/X saida/X
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
const [, , modulo, caso, saida] = process.argv;
const { default: criar } = await import(pathToFileURL(path.resolve(modulo)));
const log = [];
const m = await criar({ print: (t) => log.push(t), printErr: (t) => log.push(t) });
for (const d of ['/caso', '/saida']) m.FS.mkdir(d);
for (const f of fs.readdirSync(caso)) m.FS.writeFile('/caso/' + f, fs.readFileSync(path.join(caso, f)));
const modo = fs.readFileSync(path.join(caso, 'modo'), 'utf8').trim();
m.FS.chdir('/caso');
let codigo;
try {
  codigo = m.callMain(['-s', modo, '-i', 'modelo.mr3', '-p', '/caso/', '-d', '/saida', '-o', '/saida/simulacao.log']);
} catch (e) {
  codigo = e?.name === 'ExitStatus' ? e.status : 'erro';
  if (codigo === 'erro') log.push(String(e?.stack ?? e));
}
const copia = (de, para) => {
  fs.mkdirSync(para, { recursive: true });
  for (const f of m.FS.readdir(de)) {
    if (f === '.' || f === '..') continue;
    const a = de + '/' + f, b = path.join(para, f);
    if (m.FS.isDir(m.FS.stat(a).mode)) copia(a, b); else fs.writeFileSync(b, m.FS.readFile(a));
  }
};
copia('/saida', saida);
fs.writeFileSync(path.join(saida, 'tela.txt'), log.join('\n') + '\n');
process.exit(codigo === 0 || codigo === undefined ? 0 : 1);
