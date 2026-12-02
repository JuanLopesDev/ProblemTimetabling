const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

(async () => {
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, acceptDownloads: true });
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  const out = path.resolve('artifacts');
  const results = [];
  const record = text => { results.push(text); console.log('PASS', text); };
  async function shot(name) { await page.screenshot({ path: path.join(out, name + '.png'), fullPage: true, animations: 'disabled' }); }
  async function nav(name) { await page.locator('nav').getByRole('button', { name, exact: true }).click(); }
  async function save() { const response = page.waitForResponse(r => r.url().includes('/api/ui/') && ['POST', 'PUT'].includes(r.request().method())); await page.getByRole('dialog').getByRole('button', { name: 'Salvar', exact: true }).click(); const r = await response; assert.equal(r.status(), 200, await r.text()); await page.getByRole('dialog').waitFor({ state: 'hidden' }); }
  async function logout() { await page.locator('header').getByTitle('Sair', { exact: true }).click(); await page.getByRole('button', { name: 'Entrar', exact: true }).waitFor(); }
  async function login(email, role) { await page.locator('.login-role-picker').getByRole('button', { name: role, exact: true }).click(); await page.getByLabel('E-mail', { exact: true }).fill(email); await page.getByLabel('Senha', { exact: true }).fill('Teste123!'); await page.getByRole('button', { name: 'Entrar', exact: true }).click(); await page.locator('.sidebar').waitFor(); }
  async function academic(type, name) {
    await page.getByRole('button', { name: 'Novo cadastro', exact: true }).click();
    await page.getByLabel('Tipo de cadastro').selectOption({ label: type });
    await page.getByLabel('Nome', { exact: true }).fill(name);
    if (type === 'Curso') await page.getByLabel('Nível de ensino').selectOption({ label: 'Ensino Médio' });
    if (type === 'Turma') { await page.getByLabel('Curso', { exact: true }).selectOption({ label: 'Ensino Médio Orbe' }); await page.getByLabel('Turno da turma').selectOption('Manhã'); await page.getByLabel('Quantidade de alunos').fill('28'); }
    await save();
  }
  try {
    await page.goto(process.env.ORBE_URL || 'http://127.0.0.1:5173');
    await page.getByLabel('Seu nome', { exact: true }).fill('Juan Lopes Silvério');
    await shot('01-primeiro-acesso');
    await page.getByLabel('E-mail', { exact: true }).fill('admin@orbe.test');
    await page.getByLabel('Senha', { exact: true }).fill('Teste123!');
    await page.getByLabel('Repita a senha').fill('Teste123!');
    await page.getByRole('button', { name: 'Criar acesso de administrador' }).click();
    await page.locator('.sidebar').waitFor();
    record('Primeiro administrador criado pela interface');
    await nav('Usuários');
    for (const [role, name, email] of [['professor','Ana Silva','ana@orbe.test'], ['coordenador','Carlos Lima','coord@orbe.test']]) {
      await page.getByRole('button', { name: 'Cadastrar ' + role, exact: true }).click();
      await page.getByLabel('Nome', { exact: true }).fill(name);
      await page.getByLabel('E-mail', { exact: true }).fill(email);
      await page.getByLabel('Senha provisória').fill('Teste123!');
      await save();
    }
    await page.getByRole('row').filter({ hasText: 'Ana Silva' }).getByTitle('Editar acesso').click();
    await page.getByLabel('Nome', { exact: true }).fill('Ana Maria Silva');
    await save();
    assert.equal(await page.getByRole('cell', { name: 'Ana Maria Silva', exact: true }).count(), 1);
    record('Cadastro e edição de professores e coordenadores');
    await shot('02-usuarios');
    await nav('Slots de horário');
    for (const day of ['Segunda-feira','Sábado']) {
      await page.getByRole('button', { name: 'Novo slot', exact: true }).click();
      await page.getByLabel('Dia da semana').selectOption(day);
      await page.getByLabel('Turno', { exact: true }).selectOption('Manhã');
      await page.getByLabel('Horário de início').fill('08:00');
      await page.getByLabel('Duração (minutos)').fill('50');
      await save();
    }
    await nav('Estrutura acadêmica');
    await academic('Curso','Ensino Médio Orbe');
    await academic('Turma','1º Ano A');
    await academic('Matéria','Matemática');
    await academic('Matéria','Temporária');
    const deleteResponse = page.waitForResponse(r => r.request().method() === 'DELETE');
    await page.getByRole('row').filter({ hasText: 'Temporária' }).getByTitle('Remover', { exact: true }).click();
    assert.equal((await deleteResponse).status(),200);
    await shot('03-cadastros');
    record('Cursos, turmas, disciplinas, slots e exclusão persistidos');
    await logout();
    await login('ana@orbe.test','Professor');
    await nav('Disponibilidade');
    assert.equal(await page.locator('.day').filter({ hasText: 'SÁBADO' }).count(),1);
    await page.getByRole('button', { name: 'Marcar turno', exact: true }).click();
    await page.getByText('2 de 2 horários disponíveis').waitFor();
    await page.reload();
    await nav('Disponibilidade');
    await page.getByText('2 de 2 horários disponíveis').waitFor();
    await shot('04-disponibilidade');
    record('Disponibilidade de segunda e sábado persiste após recarregar');
    await logout();
    await login('coord@orbe.test','Coordenador');
    await nav('Alocações');
    await page.getByRole('button', { name: 'Nova alocação' }).click();
    await page.getByLabel('Matéria', { exact: true }).selectOption({ label: 'Matemática' });
    await page.getByLabel('Professor', { exact: true }).selectOption({ label: 'Ana Maria Silva' });
    await page.getByLabel('Turma', { exact: true }).selectOption({ label: '1º Ano A' });
    await page.getByLabel('Aulas por semana').fill('2');
    await shot('05-formulario');
    await save();
    const generation = page.waitForResponse(r => r.url().endsWith('/api/execucoes/gerar/'));
    await page.locator('header').getByRole('button', { name: 'Gerar grade de horários' }).click();
    const response = await generation;
    assert.equal(response.status(),201,await response.text());
    const body = await response.json();
    assert.equal(body.metricas.violacoes_fortes,0);
    assert.equal(body.grade.length,2);
    await page.getByText('Resultado da geração:').waitFor();
    await shot('06-grade-desktop');
    const download = page.waitForEvent('download');
    await page.locator('.heading').getByRole('button',{name:'Baixar horários'}).click();
    const file = await download; await file.saveAs(path.join(out,'exportacao-validada.csv'));
    const csv = fs.readFileSync(path.join(out,'exportacao-validada.csv'),'utf8');
    assert.ok(csv.includes('Sábado')); assert.ok(csv.includes('Matemática')); assert.ok(csv.includes('Ana Maria Silva'));
    record('Geração real: 2 aulas, zero conflitos; CSV baixado e conteúdo validado');
    await nav('Visão geral'); await shot('07-dashboard');
    await page.setViewportSize({ width: 390, height: 844 });
    await shot('08-dashboard-mobile');
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
    await page.getByLabel('Abrir menu').click(); await nav('Horários'); await shot('09-grade-mobile');
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
    record('Layout 1440px/390px; menu móvel e grade rolável sem transbordamento da página');
    await page.setViewportSize({ width: 1440, height: 1000 });
    await logout(); await shot('10-login');
    await login('ana@orbe.test','Professor');
    assert.equal(await page.locator('.lesson').count(),2);
    assert.equal(await page.getByRole('button',{name:'Gerar grade de horários'}).count(),0);
    record('Professor consulta a própria grade e não recebe ações de coordenação');
    assert.deepEqual(errors,[]);
    record('Nenhuma exceção JavaScript no navegador');
    fs.writeFileSync(path.join(out,'browser-results.json'),JSON.stringify({results,errors},null,2));
  } catch (error) { await shot('falha-browser'); throw error; }
  finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
