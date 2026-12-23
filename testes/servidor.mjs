import { createServer } from 'node:http';
import { existsSync, readFileSync, statSync } from 'node:fs';
import { extname, join } from 'node:path';
const tipos = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.wasm': 'application/wasm', '.json': 'application/json' };
// Com senha, como um site protegido: a página e os workers precisam passar por ela.
export const senha = { username: 'teste', password: 'teste' };
const certa = 'Basic ' + Buffer.from('teste:teste').toString('base64');
export const servir = (pasta, porta) => createServer((q, r) => {
  if (q.headers.authorization !== certa) { r.writeHead(401, { 'www-authenticate': 'Basic realm="restricted"' }); return r.end(); }
  const c = join(pasta, decodeURIComponent(new URL(q.url, 'http://x').pathname));
  const alvo = c.endsWith('/') ? c + 'index.html' : c;
  if (!existsSync(alvo) || statSync(alvo).isDirectory()) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': tipos[extname(alvo)] ?? 'application/octet-stream' });
  r.end(readFileSync(alvo));
}).listen(porta);
