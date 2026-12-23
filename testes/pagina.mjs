// Abre a página no Chrome, simula e tira fotos.  uso: node pagina.mjs SITE FOTOS
import { chromium } from 'playwright-core';
import { mkdirSync } from 'node:fs';
import { servir } from './servidor.mjs';
const [site, fotos] = process.argv.slice(2);
mkdirSync(fotos, { recursive: true });
const servidor = servir(site, 8125), nav = await chromium.launch({ channel: 'chrome' });
let ruins = 0;
async function abre(largura) {
  const p = await nav.newPage({ viewport: { width: largura, height: 900 }, locale: 'pt-BR' });
  p.on('pageerror', (e) => { ruins++; console.log('erro na página:', e.message); });
  await p.goto('http://localhost:8125/');
  await p.waitForFunction(() => window.pronto, null, { timeout: 30000 });
  return p;
}
async function simula(p, nome) {
  await p.evaluate(() => { window.terminou = null; });
  await p.click('#simular');
  await p.waitForFunction(() => window.terminou, null, { timeout: 200000 });
  const r = await p.evaluate(() => ({ ...window.terminou, graficos: document.querySelectorAll('figure').length, tracejadas: [...document.querySelectorAll('.b')].filter((b) => b.getAttribute('d')).length, estado: document.getElementById('estado').textContent }));
  console.log(nome, JSON.stringify(r));
  if (r.codigo !== 0 || !r.graficos) ruins++;
  await p.screenshot({ path: `${fotos}/${nome}.png`, fullPage: true });
  return r;
}
const exemplos = await (await fetch('http://localhost:8125/exemplos/lista.json')).json();
await Promise.all([
  (async () => {
    const p = await abre(1280);
    await simula(p, 'permanente');
    // muda a pressão do separador e simula de novo: a anterior tem de aparecer tracejada
    await p.evaluate(() => { const t = document.getElementById('modelo'), d = JSON.parse(t.value); const k = Object.keys(d.separador).find((k) => /press/i.test(k)); d.separador[k] = [].concat(d.separador[k]).map((v) => v * 1.5); t.value = JSON.stringify(d); });
    const r = await simula(p, 'comparacao');
    if (!r.tracejadas) { ruins++; console.log('sem a simulação anterior'); }
  })(),
  (async () => {
    const p = await abre(390);
    await p.selectOption('#exemplo', String(exemplos.findIndex((e) => e.pasta === 'MultiBCS')));
    await p.waitForFunction(() => !document.getElementById('simular').disabled && document.getElementById('tempo').value);
    await simula(p, 'celular-transiente');
    await p.selectOption('#arquivo', { index: 0 });
    await p.screenshot({ path: `${fotos}/celular-tendencia.png`, fullPage: true });
  })(),
]);
await nav.close(); servidor.close();
process.exit(ruins ? 1 : 0);
