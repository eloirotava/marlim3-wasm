// Usa a interface no Chrome como uma pessoa usaria.  uso: node interface.mjs SITE FOTOS
import { chromium } from 'playwright-core';
import { mkdirSync } from 'node:fs';
import { senha, servir } from './servidor.mjs';
const [site, fotos] = process.argv.slice(2);
mkdirSync(fotos, { recursive: true });
const servidor = servir(site, 8126), nav = await chromium.launch({ channel: 'chrome' });
let ruins = 0;
const seg = (t) => ((Date.now() - t) / 1000).toFixed(1) + ' s';
async function tarefa(nome, f, url = 'http://localhost:8126/') {
  const p = await (await nav.newContext({ viewport: { width: 1440, height: 1000 }, acceptDownloads: true, httpCredentials: { ...senha, origin: 'http://localhost:8126' } })).newPage();
  const vistos = new Map();
  const diz = (t) => { const n = (vistos.get(t) ?? 0) + 1; vistos.set(t, n); if (n < 3 && !t.includes('use_container_width')) console.log(`  [${nome}]`, t.slice(0, 1500)); };
  p.on('console', (m) => { if (['error', 'warning'].includes(m.type()) || /Error|Traceback/.test(m.text())) diz(`${m.type()}: ${m.text()}`); });
  p.on('pageerror', (e) => diz('erro: ' + e.message));
  const foto = (n) => p.screenshot({ path: `${fotos}/${nome}-${n}.png` });
  try {
    let t = Date.now();
    await p.goto(url);
    await p.getByRole('button', { name: '▶ Run' }).waitFor({ timeout: 150000 });
    console.log(nome, 'interface aberta em', seg(t));
    await f(p, foto);
    const erros = await p.locator('[data-testid="stException"]').allInnerTexts();
    if (erros.length) throw new Error('exceção na tela: ' + erros[0].slice(0, 1500));
    console.log(nome, 'ok');
  } catch (e) { ruins++; console.log(nome, 'FALHOU:', String(e).slice(0, 2500)); }
  await foto('fim').catch(() => {});
}
async function carrega(p, demo) {
  await p.getByLabel(/Load a demo/).click();
  await p.keyboard.type(demo); // a lista só cria os itens visíveis
  await p.getByRole('option', { name: demo }).first().click();
  await p.getByRole('button', { name: 'Load Demo' }).click();
  await p.getByText(/file\(s\):/).waitFor({ timeout: 30000 });
}
async function roda(p, nome, prazo) {
  const t = Date.now();
  await p.getByRole('button', { name: '▶ Run' }).click();
  await p.getByText(/Simulation completed!|Simulation failed|not found/).first().waitFor({ timeout: prazo });
  if (!await p.getByText('Simulation completed!').count()) throw new Error('não simulou: ' + (await p.locator('[data-testid="stSidebar"]').innerText()).slice(-900));
  console.log(nome, 'simulou em', seg(t));
}
// muda a pressão do separador de 10 para 15 na tabela da tela
async function mudaPressao(p, foto) {
  await p.getByRole('tab', { name: /Boundary Conditions/ }).click();
  const tabela = p.getByTestId('stDataFrame').filter({ visible: true }).first();
  await tabela.scrollIntoViewIfNeeded();
  await p.waitForTimeout(2000);
  const c = await tabela.locator('canvas').first().boundingBox();
  await p.mouse.dblclick(c.x + c.width * 0.75, c.y + 52, { delay: 50 });
  await p.waitForTimeout(500);
  await p.keyboard.press('Control+A');
  await p.keyboard.type('15', { delay: 100 });
  await foto('digitando');
  await p.keyboard.press('Enter');
  await p.waitForTimeout(3000);
  await foto('separador');
}
const baixa = async (p, nome) => {
  const [d] = await Promise.all([p.waitForEvent('download', { timeout: 30000 }), p.getByRole('button', { name: /Download folder/ }).click()]);
  await d.saveAs(`${fotos}/${nome}.zip`);
};
await Promise.all([
  // a interface original, em Streamlit comum e com o executável nativo, para comparar
  ...(process.argv[4] ? [tarefa('original', async (p, foto) => {
    await carrega(p, 'simplifiedProduction/simplifiedProduction.mr3');
    await mudaPressao(p, foto);
    await roda(p, 'original', 60000);
  }, process.argv[4])] : []),
  tarefa('permanente', async (p, foto) => {
    await foto('inicio');
    await carrega(p, 'simplifiedProduction/simplifiedProduction.mr3');
    await foto('modelo');
    await mudaPressao(p, foto);
    await roda(p, 'permanente', 60000);
    await p.waitForTimeout(3000);
    await baixa(p, 'permanente');
    // passa por todas as abas principais: nenhuma pode dar erro
    const abas = p.locator('[data-testid="stMain"] [role="tablist"]').first().getByRole('tab');
    for (let i = 0; i < await abas.count(); i++) {
      const a = abas.nth(i), n = (await a.innerText()).trim();
      await a.click(); await p.waitForTimeout(1500);
      const e = await p.locator('[data-testid="stException"]').count();
      console.log('  aba', n, e ? 'COM ERRO' : 'ok');
      await foto('aba-' + String(i).padStart(2, '0'));
    }
  }),
  tarefa('transiente', async (p, foto) => {
    await carrega(p, 'MultiESP/MultiESP.mr3');
    await p.getByRole('button', { name: '▶ Run' }).click();
    await p.getByText(/Running simulation/).waitFor({ timeout: 30000 });
    await p.waitForFunction(() => /\n\d+\s+\d[\d.]* [\d.]+ /.test(document.querySelector('[data-testid="stSidebar"]').innerText), null, { timeout: 60000 });
    await foto('andando');
    await p.getByRole('button', { name: '⏹ Stop' }).click();
    await p.getByText('Simulation stopped.').waitFor({ timeout: 20000 });
    console.log('transiente: progresso ao vivo e Stop ok');
  }),
]);
await nav.close(); servidor.close();
process.exit(ruins ? 1 : 0);
