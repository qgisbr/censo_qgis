import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { ROOT_DIR } from './helpers/dom_sandbox.mjs';

function loadAppsScript({ rows, ibgeMunicipios, coordsList, throwOnFetch = false } = {}) {
  const code = fs.readFileSync(path.join(ROOT_DIR, 'scripts', 'apps-script', 'Code.gs'), 'utf8');
  const cacheStore = new Map();

  const sandbox = {
    SpreadsheetApp: {
      getActiveSpreadsheet: () => ({
        getSheetByName: nome => (nome === 'respostas' ? {
          getDataRange: () => ({ getValues: () => rows })
        } : null)
      })
    },
    CacheService: {
      getScriptCache: () => ({
        get: k => cacheStore.get(k) ?? null,
        put: (k, v) => { cacheStore.set(k, v); }
      })
    },
    UrlFetchApp: {
      fetch: url => {
        if (throwOnFetch) throw new Error('IBGE indisponível');
        if (url.includes('servicodados.ibge.gov.br')) {
          return { getContentText: () => JSON.stringify(ibgeMunicipios) };
        }
        return { getContentText: () => JSON.stringify(coordsList) };
      }
    },
    ContentService: {
      MimeType: { JSON: 'application/json' },
      createTextOutput: text => ({
        _text: text,
        _mime: null,
        setMimeType(m) { this._mime = m; return this; },
        getContent() { return this._text; }
      })
    }
  };

  const context = vm.createContext(sandbox);
  vm.runInContext(code, context, { filename: 'Code.gs' });
  return context;
}

test('Apps Script doGet(): gera contrato GeoJSON compatível com o frontend', () => {
  const headers = [
    'Estado (UF) onde reside',
    'Município (CE)',
    'Município (SP)',
    'Há quanto tempo usa o QGIS?',
    'Em qual área temática você aplica o QGIS com mais frequência?',
    'Em qual área temática você aplica o QGIS com mais frequência? (Acadêmico)',
    'Em qual área temática você aplica o QGIS com mais frequência? (Meio Ambiente)',
    'Em qual área temática você aplica o QGIS com mais frequência? (Outro)',
    'Qual é o seu principal vínculo de trabalho ou estudo atual? (Escolha única)',
    'Em qual sistema operacional você usa o QGIS?',
    'Em qual sistema operacional você usa o QGIS? (Windows)',
    'Em qual sistema operacional você usa o QGIS? (Linux (Ubuntu, Fedora, Mint, etc.))'
  ];

  const rows = [
    headers,
    ['CE', 'Fortaleza', '', 'De 3 a 5 anos', '', true, true, true, 'Universidade (Estudante ou Docente)', '', true, true],
    ['CE', 'Fortaleza', '', 'Mais de 10 anos', '', true, false, false, 'Órgão Público (Governo)', '', true, false],
    ['SP', '', 'São Paulo', 'De 1 a 2 anos', 'Cartografia', false, false, false, 'Empresa (Privada/Consultoria)', 'Linux (Debian), macOS', false, false],
    ['', 'Sem UF', '', '', '', false, false, false, '', '', false, false]
  ];

  const ibgeMunicipios = [
    { id: 2304400, nome: 'Fortaleza', 'regiao-imediata': { 'regiao-intermediaria': { UF: { sigla: 'CE' } } } },
    { id: 3550308, nome: 'São Paulo', 'regiao-imediata': { 'regiao-intermediaria': { UF: { sigla: 'SP' } } } }
  ];
  const coordsList = [
    { codigo_ibge: 2304400, latitude: -3.7319, longitude: -38.5267 },
    { codigo_ibge: 3550308, latitude: -23.5505, longitude: -46.6333 }
  ];

  const ctx = loadAppsScript({ rows, ibgeMunicipios, coordsList });
  const output = ctx.doGet({});
  const payload = JSON.parse(output.getContent());

  assert.equal(payload.type, 'FeatureCollection');
  assert.equal(payload.metadata.total_respostas, 3);
  assert.equal(payload.metadata.total_municipios, 2);
  assert.equal(payload.metadata.total_ufs, 2);
  assert.equal(payload.metadata.por_uf.CE, 2);
  assert.equal(payload.metadata.por_uf.SP, 1);
  assert.equal(payload.metadata.sistema_operacional.Windows, 2);
  assert.equal(payload.metadata.sistema_operacional.Linux, 2);
  assert.equal(payload.metadata.sistema_operacional.macOS, 1);
  assert.equal(payload.metadata.areas_tematicas['Outro'], undefined, 'Outro deve ser ignorado');

  const fort = payload.features.find(f => f.properties.cd_mun === '2304400');
  assert.ok(fort);
  assert.deepEqual(fort.geometry.coordinates, [-38.5267, -3.7319]);
  assert.equal(fort.properties.total_usuarios, 2);
  assert.match(fort.properties.top_areas, /^Acadêmico \(2\); Meio Ambiente \(1\)$/);
  assert.match(fort.properties.top_so, /^Windows \(2\); Linux \(1\)$/);
});

test('Apps Script doGet(): retorna JSON { erro } em falha de dependência externa', () => {
  const ctx = loadAppsScript({ rows: [], ibgeMunicipios: [], coordsList: [], throwOnFetch: true });
  const payload = JSON.parse(ctx.doGet({}).getContent());
  assert.equal(payload.erro, 'IBGE indisponível');
});
