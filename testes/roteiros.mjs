// Os mesmos cliques na interface do navegador e na original.
// uso: node roteiros.mjs SITE SAIDA ROTEIRO [URL_DA_ORIGINAL]
import { chromium } from 'playwright-core';
import { mkdirSync, writeFileSync, existsSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { senha, servir } from './servidor.mjs';
const [site, saida, qual, original] = process.argv.slice(2);
mkdirSync(saida, { recursive: true });
const web = 'http://localhost:8126/', servidor = servir(site, 8126);
const nav = await chromium.launch({ channel: 'chrome' });
let ruins = 0;

const calma = async (p) => {
  await p.waitForTimeout(500);
  await p.locator('[data-testid="stApp"][data-test-script-state="notRunning"]').waitFor({ timeout: 60000 });
  await p.waitForTimeout(300);
};
const vis = (l) => l.filter({ visible: true });
const botao = async (p, nome, i = 0) => { await vis(p.getByRole('button', { name: nome })).nth(i).click(); await calma(p); };
const aba = async (p, nome) => { await vis(p.getByRole('tab', { name: nome })).first().click(); await calma(p); };
const campo = async (p, rotulo, valor) => {
  const c = vis(p.getByLabel(rotulo, { exact: true })).first();
  await c.fill(String(valor)); await c.press('Tab'); await calma(p);
};
const escolhe = async (p, rotulo, opcao) => {
  await vis(p.getByRole('combobox', { name: rotulo })).first().click();
  await p.keyboard.type(opcao);
  await p.getByRole('option', { name: opcao }).first().waitFor({ timeout: 10000 });
  await p.keyboard.press('Enter');
  await calma(p);
};
const abre = async (p, nome) => { await vis(p.locator('summary')).filter({ hasText: nome }).first().click(); await calma(p); };
const celula = async (p, x, linha, valor) => {
  const t = vis(p.getByTestId('stDataFrame')).first();
  await t.scrollIntoViewIfNeeded();
  await p.waitForTimeout(1000);
  const c = await t.locator('canvas').first().boundingBox();
  await p.mouse.dblclick(c.x + c.width * x, c.y + 52 + 35 * linha, { delay: 50 });
  await p.waitForTimeout(600);
  await p.keyboard.press('Control+A');
  await p.keyboard.type(String(valor), { delay: 60 });
  await p.keyboard.press('Enter');
  await calma(p);
};
const tabela = (p) => vis(p.getByTestId('stDataFrame')).first().locator('canvas table').first().evaluate((t) =>
  [...t.querySelectorAll('tbody tr')].map((l) => [...l.querySelectorAll('td')].map((c) => c.textContent).join('|')).join(' / ')).catch(() => '?');
const carrega = async (p, demo) => {
  await escolhe(p, /Load a demo/, demo);
  // com um modelo recém-gravado na pasta, a interface o abre e descarta a escolha: escolhe de novo
  if (!await vis(p.getByRole('button', { name: 'Load Demo' })).count()) await escolhe(p, /Load a demo/, demo);
  await botao(p, 'Load Demo');
};
const roda = async (p, prazo = 120000) => {
  await vis(p.getByRole('button', { name: '▶ Run' })).click();
  await p.getByText(/Simulation completed!|Simulation failed|Executable not found/).first().waitFor({ timeout: prazo });
  const ok = await p.getByText('Simulation completed!').count();
  await calma(p);
  return ok ? 'completou' : 'falhou: ' + (await p.getByTestId('stSidebar').innerText()).match(/Simulation failed[^\n]*/)?.[0];
};

const roteiros = {
  async novo(p, foto) {
    await botao(p, /Add Fluid/); await botao(p, '✏️'); await campo(p, 'API', 25); await foto('fluido'); await botao(p, 'Done');
    await aba(p, /Materials/); await botao(p, /Add Material/);
    await aba(p, /Cross Sections/); await botao(p, /Add Cross Section/);
    await botao(p, '✏️'); await campo(p, 'D internal [m]', 0.15); await foto('secao'); await botao(p, 'Done');
    await aba(p, /Pipes/);
    for (const [i, [nome, ang, temp]] of [['Poco', 1.5708, '90, 4'], ['Linha', 0, '4, 4'], ['Riser', 1.5708, '4, 20']].entries()) {
      await botao(p, /Add Pipe/); await botao(p, '✏️', i);
      await campo(p, 'Label', nome); await campo(p, 'Angle [rad]', ang);
      await escolhe(p, /External environment/, '1 - Seawater');
      await campo(p, 'measuredPosition', '0, 1');
      await campo(p, 'External T [°C]', temp); await campo(p, 'External vel [m/s]', '0.5, 0.5');
      await foto('duto-' + i); await botao(p, 'Done');
    }
    await foto('dutos');
    await aba(p, /Accessories/); await botao(p, /Add IPR/); await botao(p, '✏️');
    await escolhe(p, /IPR type/, '0 - Linear'); await campo(p, 'Position [m]', 0.1); await foto('ipr'); await botao(p, 'Done');
    await aba(p, /Boundary Conditions/); await celula(p, 0.25, 0, 0);
    for (let i = 1; i <= 3; i++) {
      await celula(p, 0.75, 0, 10);
      const t = await tabela(p);
      console.log(`  pressão do separador, tentativa ${i}: ${t}`);
      if (/10/.test(t)) break;
    }
    await foto('separador');
    await aba(p, /General/); await abre(p, /Output Profiles/); await campo(p, 'Profile times [s] (comma-sep, transient only)', '0');
    for (const v of ['pressure', 'temperature', 'holdup']) {
      await vis(p.getByRole('combobox', { name: /Profile variables/ })).first().click(); await p.keyboard.type(v);
      await p.getByRole('option', { name: v, exact: true }).first().click(); await calma(p);
    }
    await foto('perfis');
    const r = await roda(p); await aba(p, /Results/); return r;
  },
  // edições seguidas na mesma tabela, que começa vazia: nenhuma pode se perder
  async tabela(p, foto) {
    await aba(p, /Boundary Conditions/);
    let certas = 0;
    const passos = [[0.25, 0, 0, '0|'], [0.75, 0, 10, '0|10'], [0.75, 0, 12, '0|12'], [0.75, 0, 14, '0|14'],
      [0.25, 1, 100, '0|14 / 100|'], [0.75, 1, 20, '0|14 / 100|20'], [0.25, 0, 5, '5|14 / 100|20']];
    const visto = [];
    for (const [x, linha, valor, quer] of passos) {
      await celula(p, x, linha, valor);
      const t = (await tabela(p)).replaceAll('None', '').replace(/( \/ \|?)+$/, '');
      if (t === quer) certas++;
      visto.push(`${valor}: ${t}`);
    }
    await foto('tabela');
    return `${certas} de ${passos.length} edições -> ${visto.join(' ; ')}`;
  },
  async transiente(p, foto) {
    await carrega(p, 'MultiESP/MultiESP.mr3');
    await aba(p, /Time/); await campo(p, 'Final time [s]', 1200); await foto('tempo');
    const r = await roda(p, 300000);
    await aba(p, /Results/); await foto('perfil');
    await escolhe(p, /Select result set/, 'productionTrend');
    await p.getByText('Trends (Time Series)').waitFor({ timeout: 20000 });
    return r;
  },
  async injetor(p, foto) {
    await p.locator('input[type=file]').first().setInputFiles('testes/injetor.json');
    await p.getByText(/file\(s\):/).waitFor({ timeout: 30000 }); await calma(p);
    await aba(p, /Boundary Conditions/); await aba(p, 'Injection Well');
    await campo(p, 'Flow rate [sm³/d]', 1500); await foto('contorno');
    await aba(p, /General/); await foto('tipo');
    const r = await roda(p); await aba(p, /Results/); return r;
  },
  // escolher INJETOR na tela, num modelo que não é de injeção, e um modelo vazio: a recusa tem de aparecer
  async recusa(p, foto) {
    const vazio = await roda(p); await foto('vazio');
    await carrega(p, 'simplifiedProduction/simplifiedProduction.mr3');
    const bom = await roda(p);
    await aba(p, /Boundary Conditions/); await celula(p, 0.25, 1, 100);
    const ruim = await roda(p); await foto('ruim');
    await aba(p, /Results/);
    const semVelho = await p.getByText('No simulation results yet').count();
    return `vazio: ${vazio} | bom: ${bom} | separador incompleto: ${ruim} | ${semVelho ? 'sem' : 'COM'} resultado velho`;
  },
  async upload(p, foto) {
    await p.locator('input[type=file]').first().setInputFiles(['marlim3/demos/MultiESP/MultiESP.mr3', 'marlim3/demos/MultiESP/PVTSIM-MARLIM.tab'].filter(existsSync));
    await p.getByText(/file\(s\):/).waitFor({ timeout: 30000 }); await calma(p);
    await aba(p, /Time/);
    await vis(p.getByText('Transient simulation', { exact: true })).first().click(); await calma(p);
    await foto('enviado');
    return roda(p, 200000);
  },
};
async function executa(nome, lado, url, f, tela = { viewport: { width: 1440, height: 1100 } }) {
  const p = await (await nav.newContext({ ...tela, acceptDownloads: true, httpCredentials: { ...senha, origin: 'http://localhost:8126' } })).newPage();
  const id = `${nome}-${lado}`, foto = (n) => p.screenshot({ path: `${saida}/${id}-${n}.png` });
  p.on('pageerror', (e) => console.log(`  [${id}] erro:`, e.message.slice(0, 300)));
  try {
    await p.goto(url);
    await p.getByRole('button', { name: '▶ Run' }).waitFor({ timeout: 150000, state: 'attached' });
    await calma(p);
    const t = Date.now(), r = await f(p, foto);
    await foto('fim');
    const exc = await p.getByTestId('stException').allInnerTexts();
    console.log(id, '->', r, `(${((Date.now() - t) / 1000).toFixed(0)} s)`, exc.length ? 'EXCEÇÃO: ' + exc[0].slice(0, 900) : '');
    if (exc.length) ruins++;
    writeFileSync(`${saida}/${id}.txt`, r);
    if (lado === 'web') {
      const [d] = await Promise.all([p.waitForEvent('download', { timeout: 30000 }), vis(p.getByRole('button', { name: /Download folder/ })).click()]);
      await d.saveAs(`${saida}/${id}.zip`);
    }
  } catch (e) { ruins++; console.log(id, 'FALHOU:', String(e).slice(0, 900)); await foto('falha').catch(() => {}); }
  await p.context().close();
}
const fila = Object.entries(roteiros).flatMap(([n, f]) => [[n, 'web', web, f], [n, 'original', original, f]]);
fila.push(['celular', 'web', web, async (p, foto) => {
  await foto('abertura');
  const lateral = p.getByTestId('stExpandSidebarButton');
  if (await lateral.isVisible().catch(() => false)) { await lateral.click(); await calma(p); }
  await foto('lateral');
  await carrega(p, 'simplifiedProduction/simplifiedProduction.mr3');
  return roda(p);
}, { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 }]);
await Promise.all(fila.filter(([n]) => n === qual).map((x) => executa(...x)));

// retomar: o .json do zip, enviado numa sessão nova, tem de dar o mesmo resultado
if (qual === 'novo' && existsSync(`${saida}/novo-web.zip`)) {
  mkdirSync(`${saida}/retoma`, { recursive: true });
  execFileSync('unzip', ['-qo', `${saida}/novo-web.zip`, '-d', `${saida}/retoma`]);
  await executa('retomar', 'web', web, async (p) => {
    await p.locator('input[type=file]').first().setInputFiles(`${saida}/retoma/sim_gui.json`);
    await p.getByText(/file\(s\):/).waitFor({ timeout: 30000 }); await calma(p);
    return roda(p);
  });
}
await nav.close(); servidor.close();
process.exit(ruins ? 1 : 0);
