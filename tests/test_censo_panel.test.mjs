import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { createPanelContext, ROOT_DIR } from './helpers/dom_sandbox.mjs';

const CENSO_FIXTURE = JSON.parse(
  fs.readFileSync(path.join(ROOT_DIR, 'tests', 'fixtures', 'censo_api_sample.json'), 'utf8')
);

function clone(obj) {
  return JSON.parse(JSON.stringify(obj));
}

test('Contrato GeoJSON e carregarDados(): carrega fixture válida e habilita exportações', async () => {
  const ctx = createPanelContext({
    fetchImpl: async () => ({
      ok: true,
      status: 200,
      json: async () => clone(CENSO_FIXTURE)
    })
  });

  ctx.api.setMapaPronto(true);
  await ctx.api.carregarDados();

  const atual = ctx.api.getDadosGeoJSONAtual();
  assert.equal(atual.type, 'FeatureCollection');
  assert.equal(atual.features.length, 3);
  assert.equal(atual.metadata.total_respostas, 700);
  assert.equal(atual.metadata.total_municipios, 230);
  assert.equal(ctx.document.getElementById('btn-dl-csv').disabled, false);
  assert.equal(ctx.document.getElementById('btn-dl-geojson').disabled, false);
  assert.equal(ctx.document.getElementById('btn-dl-png').disabled, false);
  assert.match(ctx.document.getElementById('last-update').textContent, /^Atualizado às /);

  for (const f of atual.features) {
    assert.match(String(f.properties.cd_mun), /^\d{7}$/);
    assert.equal(f.geometry.type, 'Point');
    assert.equal(f.geometry.coordinates.length, 2);
    const [lon, lat] = f.geometry.coordinates;
    assert.ok(lon >= -75 && lon <= -30, 'longitude no Brasil');
    assert.ok(lat >= -35 && lat <= 6, 'latitude no Brasil');
  }
});

test('Tratamento de falha da API: primeira falha exibe erro; falha posterior preserva dados anteriores', async () => {
  const ctx = createPanelContext({
    fetchImpl: async () => ({
      ok: false,
      status: 503,
      json: async () => ({ erro: 'Serviço temporariamente indisponível' })
    })
  });

  ctx.api.setMapaPronto(true);
  await ctx.api.carregarDados();
  assert.equal(ctx.api.getDadosGeoJSONAtual(), null);
  assert.equal(ctx.document.getElementById('last-update').textContent, 'Falha ao carregar os dados do censo.');

  // Carrega com sucesso
  ctx.setFetch(async () => ({
    ok: true,
    status: 200,
    json: async () => clone(CENSO_FIXTURE)
  }));
  await ctx.api.carregarDados();
  const antes = ctx.api.getDadosGeoJSONAtual();
  assert.equal(antes.metadata.total_respostas, 700);

  // Nova falha (payload inválido) deve manter dadosGeoJSONAtual intacto
  ctx.setFetch(async () => ({
    ok: true,
    status: 200,
    json: async () => ({ type: 'Invalid' })
  }));
  await ctx.api.carregarDados();
  assert.equal(ctx.api.getDadosGeoJSONAtual(), antes);
  assert.match(ctx.document.getElementById('last-update').textContent, /A atualização falhou\.$/);
});

test('Metas do Censo: progressoMeta e resumoMetas respeitam marcos históricos', () => {
  const { api } = createPanelContext();

  assert.deepEqual({ ...api.progressoMeta(670, 335) }, { faltam: 335, percentual: 50 });
  assert.deepEqual({ ...api.progressoMeta(670, 900) }, { faltam: 0, percentual: 100 });

  const r1 = api.resumoMetas(api.METAS_CENSO.respostas, { total_respostas: 700 });
  assert.equal(r1.atual, 700);
  assert.equal(r1.conquistadas, 1);
  assert.equal(r1.ativa[0], 1000);

  const m1 = api.resumoMetas(api.METAS_CENSO.municipios, { total_municipios: 230 });
  assert.equal(m1.conquistadas, 1);
  assert.equal(m1.ativa[0], 500);

  const todas = api.resumoMetas(api.METAS_CENSO.respostas, { total_respostas: 6000 });
  assert.equal(todas.conquistadas, 5);
  assert.equal(todas.ativa, undefined);
});

test('Normalização de busca: remove acentos, parênteses e espaços extras', () => {
  const { api } = createPanelContext();
  assert.equal(api.normalizarBusca('  São Paulo (SP)  '), 'sao paulo sp');
  assert.equal(api.normalizarBusca('Belém — PA'), 'belem — pa');
  assert.equal(api.normalizarBusca('FORTALEZA'), 'fortaleza');
});

test('Exportação CSV e GeoJSON: UTF-8 BOM, separador ";", colunas oficiais e base nacional', () => {
  const ctx = createPanelContext();
  const dados = clone(CENSO_FIXTURE);
  dados.features[0].properties.top_areas = 'Acadêmico "QGIS" (30)';
  ctx.api.setDadosGeoJSONAtual(dados);

  ctx.api.baixarCSV();
  assert.equal(ctx.downloads.length, 1);
  const dlCsv = ctx.downloads[0];
  assert.match(dlCsv.filename, /^censo_qgis_brasil_\d{4}-\d{2}-\d{2}\.csv$/);
  assert.ok(dlCsv.content.startsWith('\uFEFF'), 'CSV deve iniciar com UTF-8 BOM');

  const linhas = dlCsv.content.slice(1).split('\n');
  assert.equal(
    linhas[0],
    'cd_mun;nm_mun;uf;longitude;latitude;total_usuarios;top_areas;top_setor;top_so'
  );
  assert.equal(linhas.length, 4, 'cabeçalho + 3 municípios nacionais');
  assert.ok(linhas[1].includes('"Acadêmico ""QGIS"" (30)"'), 'aspas internas escapadas');

  ctx.api.baixarGeoJSON();
  assert.equal(ctx.downloads.length, 2);
  const dlGeo = ctx.downloads[1];
  assert.match(dlGeo.filename, /^censo_qgis_brasil_\d{4}-\d{2}-\d{2}\.geojson$/);
  const parsed = JSON.parse(dlGeo.content);
  assert.equal(parsed.type, 'FeatureCollection');
  assert.equal(parsed.features.length, 3);
});

test('Compartilhamento territorial por URL (?uf= e ?mun=) e textos gerados', async () => {
  // 1) ?uf=CE
  const ctxUf = createPanelContext({ search: '?uf=ce' });
  ctxUf.api.setMapaPronto(true);
  ctxUf.api.setDadosGeoJSONAtual(clone(CENSO_FIXTURE));
  ctxUf.api.indexarRankings(clone(CENSO_FIXTURE));
  ctxUf.api.setMalhasIniciaisCarregadas(true);
  await ctxUf.api.abrirLinkInicial();
  assert.deepEqual({ ...ctxUf.api.getFiltroAtivo() }, { tipo: 'uf', valor: 'CE' });

  // 2) ?mun=2304400 (município com respostas)
  const ctxMun = createPanelContext({ search: '?mun=2304400' });
  ctxMun.api.setMapaPronto(true);
  ctxMun.api.setDadosGeoJSONAtual(clone(CENSO_FIXTURE));
  ctxMun.api.indexarRankings(clone(CENSO_FIXTURE));
  ctxMun.api.setMalhasIniciaisCarregadas(true);
  await ctxMun.api.abrirLinkInicial();
  assert.deepEqual({ ...ctxMun.api.getFiltroAtivo() }, { tipo: 'cidade', valor: 'Fortaleza (CE)' });

  // 3) Geração de textos e links canônicos
  const txtZero = ctxMun.api.gerarTextoCompartilhamento({
    tipo: 'cidade', sigla: 'CE', nome: 'Quixadá', respostas: 0, cdMun: '2311306'
  });
  assert.ok(txtZero.includes('?mun=2311306'));
  assert.ok(txtZero.includes('ainda não apareceu'));

  const txtUm = ctxMun.api.gerarTextoCompartilhamento({
    tipo: 'cidade', sigla: 'CE', nome: 'Crato', respostas: 1, cdMun: '2304202'
  });
  assert.ok(txtUm.includes('?mun=2304202'));
  assert.ok(txtUm.includes('1 usuário de QGIS'));

  const txtUf = ctxMun.api.gerarTextoCompartilhamento({
    tipo: 'uf', sigla: 'CE', nome: 'Ceará', respostas: 120, municipiosUF: 25
  });
  assert.ok(txtUf.includes('?uf=CE'));
  assert.ok(txtUf.includes('Ceará (CE)'));
});
