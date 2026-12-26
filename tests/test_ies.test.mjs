import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { createPanelContext, ROOT_DIR } from './helpers/dom_sandbox.mjs';

const IES_FIXTURE = JSON.parse(
  fs.readFileSync(path.join(ROOT_DIR, 'tests', 'fixtures', 'ies_sample.geojson'), 'utf8')
);
const CENSO_FIXTURE = JSON.parse(
  fs.readFileSync(path.join(ROOT_DIR, 'tests', 'fixtures', 'censo_api_sample.json'), 'utf8')
);

function clone(obj) {
  return JSON.parse(JSON.stringify(obj));
}

test('Normalização da base IES: aceita ies_detalhes string JSON/array e rejeita código IBGE inválido', () => {
  const { api } = createPanelContext();
  const [fortalezaRaw, bhRaw, invalidoRaw] = clone(IES_FIXTURE).features;

  const fortaleza = api.normalizarFeatureIES(fortalezaRaw);
  assert.ok(fortaleza);
  assert.equal(fortaleza.cd_mun, '2304400');
  assert.equal(fortaleza.instituicoes.length, 2);
  assert.equal(fortaleza.qtd_federal, 1);
  assert.equal(fortaleza.qtd_estadual, 1);
  assert.equal(fortaleza.instituicoes[0].site, 'https://ufex.edu.br/');

  const bh = api.normalizarFeatureIES(bhRaw);
  assert.ok(bh);
  assert.equal(bh.cd_mun, '3106200');
  assert.equal(bh.qtd_particular, 1);

  assert.equal(api.normalizarFeatureIES(invalidoRaw), null, 'código com 6 dígitos deve ser rejeitado');
  assert.equal(api.siteInstitucionalIES('javascript:alert(1)'), null);
  assert.equal(api.siteInstitucionalIES('https://user:pass@exemplo.edu.br'), null);
});

test('Campos nulos de matrículas: null preservado distinto de 0 e sinalização parcial', () => {
  const { api } = createPanelContext();

  assert.equal(api.numeroIES(null), null);
  assert.equal(api.numeroIES(undefined), null);
  assert.equal(api.numeroIES('   '), null);
  assert.equal(api.numeroIES(-5), null);
  assert.equal(api.numeroIES(0), 0);
  assert.equal(api.numeroIES('42'), 42);

  assert.equal(api.somarMatriculasIES([{ matriculas: null }, { matriculas: null }]), null);
  assert.equal(api.somarMatriculasIES([{ matriculas: 0 }, { matriculas: null }]), 0);
  assert.equal(api.somarMatriculasIES([{ matriculas: 120 }, { matriculas: 30 }]), 150);

  assert.equal(api.matriculasIES(null, false), 'Indisponíveis');
  assert.equal(api.matriculasIES(0, true), '0');
  assert.equal(api.matriculasIES(150, false), '150 (parcial)');
});

test('Filtros de situação (Em atividade vs Em extinção) e modalidade recalculam totais corretamente', () => {
  const { api } = createPanelContext();
  const fortaleza = api.normalizarFeatureIES(clone(IES_FIXTURE).features[0]);

  // Situação = 1 (Em atividade): mantém UFEX (Geografia 120) e UEEX (Geoprocessamento null)
  const ativas = api.filtrarCursosIES(fortaleza, { situacao: '1', modalidade: '', evidencia: '' });
  assert.equal(ativas.total_ies, 2);
  assert.equal(ativas.cursos.length, 2);
  assert.equal(ativas.total_matriculas, 120);
  assert.equal(ativas.matriculas_completas, false, 'UEEX tem matrícula null');

  // Situação = 3 (Em extinção): apenas UFEX (Engenharia Cartográfica 30, completa)
  const extincao = api.filtrarCursosIES(fortaleza, { situacao: '3', modalidade: '', evidencia: '' });
  assert.equal(extincao.total_ies, 1);
  assert.equal(extincao.total_matriculas, 30);
  assert.equal(extincao.matriculas_completas, true);

  // Modalidade = Semipresencial: apenas UEEX (matrículas null)
  const semi = api.filtrarCursosIES(fortaleza, { situacao: '', modalidade: 'Semipresencial', evidencia: '' });
  assert.equal(semi.total_ies, 1);
  assert.equal(semi.total_matriculas, null, 'não deve converter null em 0');
  assert.equal(semi.matriculas_completas, false);

  // Modalidade = Presencial: apenas UFEX (120, completa)
  const pres = api.filtrarCursosIES(fortaleza, { situacao: '', modalidade: 'Presencial', evidencia: '' });
  assert.equal(pres.total_ies, 1);
  assert.equal(pres.total_matriculas, 120);
  assert.equal(pres.matriculas_completas, true);
});

test('Filtro de evidência curricular (documentada vs triagem_nome) e filtro de redes', () => {
  const { api } = createPanelContext();
  const fortaleza = api.normalizarFeatureIES(clone(IES_FIXTURE).features[0]);

  const doc = api.filtrarCursosIES(fortaleza, { situacao: '', modalidade: '', evidencia: 'documentada' });
  assert.equal(doc.total_ies, 1);
  assert.equal(doc.cursos.length, 1);
  assert.equal(doc.cursos[0].nome, 'Geografia');

  const triagem = api.filtrarCursosIES(fortaleza, { situacao: '', modalidade: '', evidencia: 'triagem' });
  assert.equal(triagem.total_ies, 2);
  assert.equal(triagem.cursos.length, 2);

  const soFederal = api.filtrarRedesIES(fortaleza, ['federal']);
  assert.equal(soFederal.total_ies, 1);
  assert.equal(soFederal.qtd_federal, 1);
  assert.equal(soFederal.qtd_estadual, 0);
});

test('Cruzamento IES × Censo e exportação CSV com proteção contra fórmulas', () => {
  const ctx = createPanelContext();
  const { api } = ctx;

  const cidades = clone(IES_FIXTURE).features
    .map(api.normalizarFeatureIES)
    .filter(Boolean);
  api.setMunicipiosIES(new Map(cidades.map(c => [c.cd_mun, c])));
  api.setDadosGeoJSONAtual(clone(CENSO_FIXTURE));
  api.cruzarDadosIES();

  const fortaleza = api.getMunicipiosIES().get('2304400');
  const bh = api.getMunicipiosIES().get('3106200');

  // Fortaleza tem resposta no Censo → adota coordenada do Censo
  assert.equal(fortaleza.tem_resposta_censo, true);
  assert.equal(fortaleza.respostas_censo, 70);
  assert.deepEqual(fortaleza.geometry.coordinates, [-38.5267, -3.7319]);

  // Belo Horizonte não está no Censo fixture → mantém geometriaBase
  assert.equal(bh.tem_resposta_censo, false);
  assert.equal(bh.respostas_censo, 0);
  assert.deepEqual(bh.geometry.coordinates, [-43.9378, -19.9208]);

  // Exportar relatório CSV (com situação = 1 padrão)
  ctx.document.getElementById('ies-situacao').value = '1';
  ctx.document.getElementById('ies-modalidade').value = '';
  ctx.document.getElementById('ies-evidencia').value = '';
  ctx.document.getElementById('ies-rel-uf').value = '';
  ctx.document.getElementById('ies-rel-categoria').value = '';
  ctx.document.getElementById('ies-rel-status').value = '';

  api.exportarRelatorioIES();
  assert.equal(ctx.downloads.length, 1);
  const dl = ctx.downloads[0];
  assert.equal(dl.filename, 'relatorio_ies_censo.csv');
  assert.ok(dl.content.startsWith('\uFEFF'), 'UTF-8 BOM');

  const linhas = dl.content.slice(1).split('\r\n');
  assert.equal(linhas.length, 3, 'cabeçalho + 2 municípios');
  assert.ok(linhas[0].startsWith('"cd_mun";"nm_mun";"uf";"redes";"total_ies"'));
  // Sigla '+FPT' no campo contatos_institucionais deve receber apóstrofo anti-fórmula
  const linhaBH = linhas.find(l => l.includes('"3106200"'));
  assert.ok(linhaBH.includes('"\'+FPT · https://fpt.edu.br/ · contato@fpt.edu.br"'),
    `esperava proteção anti-fórmula na linha: ${linhaBH}`);
});

test('Carregamento sob demanda da camada IES (7.10): 0 fetch no início, 1 fetch ao ativar e retry após erro', async () => {
  let fetchCount = 0;
  let falhar = true;
  const ctx = createPanelContext({
    fetchImpl: async url => {
      if (String(url).includes('ies_qgis_por_cidade_todas_redes_2025.geojson')) {
        fetchCount++;
        if (falhar) return { ok: false, status: 500, json: async () => ({}) };
        return { ok: true, status: 200, json: async () => clone(IES_FIXTURE) };
      }
      return { ok: false, status: 404, json: async () => ({}) };
    }
  });

  const { api } = ctx;
  api.setMapaPronto(true);
  api.iniciarIES();

  // Inicialização não deve baixar os 46 MB
  assert.equal(fetchCount, 0, 'iniciarIES() não deve disparar fetch da base IES');
  assert.equal(api.getEstadoIES(), 'ocioso');
  assert.equal(ctx.document.getElementById('chk-ies').disabled, false);

  // Primeira tentativa falha → estado erro, permite nova tentativa
  const ok1 = await api.carregarBaseIES();
  assert.equal(ok1, false);
  assert.equal(fetchCount, 1);
  assert.equal(api.getEstadoIES(), 'erro');

  // Segunda tentativa (com chamadas concorrentes) → apenas 1 fetch adicional e sucesso
  falhar = false;
  const [ok2, ok3] = await Promise.all([api.carregarBaseIES(), api.carregarBaseIES()]);
  assert.equal(ok2, true);
  assert.equal(ok3, true);
  assert.equal(fetchCount, 2, 'chamadas concorrentes devem compartilhar a mesma promessa');
  assert.equal(api.getEstadoIES(), 'pronto');
  assert.equal(api.getMunicipiosIES().size, 2);
  assert.equal(ctx.document.getElementById('ies-carregamento').hidden, true);

  // Ativar novamente não deve refazer fetch
  api.alternarTema('ies', true);
  await api.carregarBaseIES();
  assert.equal(fetchCount, 2, 'base já carregada não deve disparar novo fetch');
});

