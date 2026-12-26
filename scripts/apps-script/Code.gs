/**
 * API GeoJSON em Tempo Real — Censo de Usuários QGIS Brasil
 * Atualizado para ler a nova aba 'respostas' da planilha respostas_censo_2026.
 */

const ABA_PRINCIPAL = 'respostas';
const ABA_LEGADA = 'arquivo'; // Aba anterior (caso queira somar registros antigos, mude para true abaixo)
const INCLUIR_ABA_LEGADA = false;

function doGet(e) {
  try {
    const coordsMunicipios = obterCoordenadasIBGE();
    const ss = SpreadsheetApp.getActiveSpreadsheet();

    const agrupadoPorCidade = {};
    const contagemUF = {};
    const contagemSO = {};
    const contagemTempo = {};
    const contagemArea = {};
    const contagemVinculo = {};
    let totalRespostasValidas = 0;

    const abasParaProcessar = [ABA_PRINCIPAL];
    if (INCLUIR_ABA_LEGADA && ss.getSheetByName(ABA_LEGADA)) {
      abasParaProcessar.push(ABA_LEGADA);
    }

    abasParaProcessar.forEach(nomeAba => {
      const sheet = ss.getSheetByName(nomeAba);
      if (!sheet) return;

      const dados = sheet.getDataRange().getValues();
      if (dados.length <= 1) return;

      const cabecalho = dados[0].map(h => String(h).trim());

      // Mapeamento dinâmico pelo cabeçalho
      const idxUF = cabecalho.findIndex(h => /^Estado \(UF\) onde reside$/i.test(h));
      const idxTempo = cabecalho.findIndex(h => /^Há quanto tempo usa o QGIS\?$/i.test(h));

      // 27 colunas de Município (AC..TO)
      const indicesMunicipios = [];
      cabecalho.forEach((h, i) => {
        if (/^Município\s*\([A-Z]{2}\)$/i.test(h)) {
          indicesMunicipios.push(i);
        }
      });

      // Área temática (coluna AJ resumo + colunas AK:AT booleanas)
      const idxAreaResumo = cabecalho.findIndex(h => /^Em qual área temática você aplica o QGIS com mais frequência\?$/i.test(h));
      const colsAreaBool = mapearColunasBooleanas(cabecalho, /^Em qual área temática você aplica o QGIS com mais frequência\?\s*\((.+)\)$/i);

      // Vínculo / Setor (coluna AU)
      const idxVinculo = cabecalho.findIndex(h => /^Qual é o seu principal vínculo de trabalho ou estudo atual\?/i.test(h));

      // Sistema Operacional (coluna BF resumo + colunas BG:BJ booleanas)
      const idxSOResumo = cabecalho.findIndex(h => /^Em qual sistema operacional você usa o QGIS\?$/i.test(h));
      const colsSOBool = mapearColunasBooleanas(cabecalho, /^Em qual sistema operacional você usa o QGIS\?\s*\((.+)\)$/i);

      for (let r = 1; r < dados.length; r++) {
        const linha = dados[r];
        const uf = idxUF >= 0 ? String(linha[idxUF] || '').trim().toUpperCase() : '';
        if (!uf) continue;

        let municipio = '';
        for (let i = 0; i < indicesMunicipios.length; i++) {
          const val = String(linha[indicesMunicipios[i]] || '').trim();
          if (val) {
            municipio = val;
            break;
          }
        }
        if (!municipio) continue;

        const chave = normalizarChave(`${uf}-${municipio}`);
        const geo = coordsMunicipios[chave];
        if (!geo) continue;

        totalRespostasValidas++;
        contagemUF[uf] = (contagemUF[uf] || 0) + 1;

        // Tempo de uso
        const tempo = idxTempo >= 0 ? String(linha[idxTempo] || '').trim() : '';
        if (tempo && !ehBooleano(tempo)) {
          contagemTempo[tempo] = (contagemTempo[tempo] || 0) + 1;
        }

        // Áreas temáticas
        const areasLinha = extrairOpcoes(linha, colsAreaBool, idxAreaResumo);
        areasLinha.forEach(a => {
          contagemArea[a] = (contagemArea[a] || 0) + 1;
        });

        // Vínculo / Setor
        const vinculoBruto = idxVinculo >= 0 ? String(linha[idxVinculo] || '').trim() : '';
        const setorLinha = (vinculoBruto && !ehBooleano(vinculoBruto)) ? vinculoBruto : '';
        if (setorLinha) {
          contagemVinculo[setorLinha] = (contagemVinculo[setorLinha] || 0) + 1;
        }

        // Sistema Operacional
        const sosBrutos = extrairOpcoes(linha, colsSOBool, idxSOResumo);
        const sosLinha = [...new Set(sosBrutos.map(simplificarNomeSO))];
        sosLinha.forEach(s => {
          contagemSO[s] = (contagemSO[s] || 0) + 1;
        });

        // Agrupamento espacial por município
        if (!agrupadoPorCidade[chave]) {
          agrupadoPorCidade[chave] = {
            cd_mun: String(geo.id).padStart(7, '0'),
            nm_mun: geo.nome,
            uf: uf,
            lat: geo.lat,
            lon: geo.lon,
            total_usuarios: 0,
            areas: {},
            setores: {},
            sos: {}
          };
        }

        const item = agrupadoPorCidade[chave];
        item.total_usuarios++;

        areasLinha.forEach(a => {
          item.areas[a] = (item.areas[a] || 0) + 1;
        });

        if (setorLinha) {
          item.setores[setorLinha] = (item.setores[setorLinha] || 0) + 1;
        }

        sosLinha.forEach(s => {
          item.sos[s] = (item.sos[s] || 0) + 1;
        });
      }
    });

    const features = Object.values(agrupadoPorCidade).map(c => ({
      type: 'Feature',
      geometry: {
        type: 'Point',
        coordinates: [c.lon, c.lat]
      },
      properties: {
        cd_mun: c.cd_mun,
        nm_mun: c.nm_mun,
        uf: c.uf,
        total_usuarios: c.total_usuarios,
        top_areas: formatarTop(c.areas, 3),
        top_setor: formatarTop(c.setores, 2),
        top_so: formatarTop(c.sos, 3)
      }
    }));

    const metadata = {
      total_respostas: totalRespostasValidas,
      total_municipios: features.length,
      total_ufs: Object.keys(contagemUF).length,
      por_uf: ordenarObjeto(contagemUF),
      sistema_operacional: ordenarObjeto(contagemSO),
      areas_tematicas: ordenarObjeto(contagemArea),
      vinculos: ordenarObjeto(contagemVinculo),
      tempo_uso: ordenarObjeto(contagemTempo),
      atualizado_em: new Date().toISOString()
    };

    return responderJSON(gerarFeatureCollection(features, metadata));

  } catch (err) {
    return responderJSON({ erro: err.message });
  }
}

function mapearColunasBooleanas(cabecalho, regex) {
  const lista = [];
  cabecalho.forEach((h, i) => {
    const match = h.match(regex);
    if (match && match[1]) {
      const label = match[1].trim();
      if (!/^outr[oa]$/i.test(label)) {
        lista.push({ idx: i, label: label });
      }
    }
  });
  return lista;
}

function extrairOpcoes(linha, colsBool, idxResumo) {
  const selecionados = [];

  colsBool.forEach(col => {
    const val = linha[col.idx];
    if (val === true || String(val).trim().toUpperCase() === 'TRUE') {
      selecionados.push(col.label);
    }
  });

  if (selecionados.length > 0) {
    return selecionados;
  }

  if (idxResumo >= 0) {
    const bruto = String(linha[idxResumo] || '').trim();
    if (bruto && !ehBooleano(bruto)) {
      return bruto
        .split(/,(?![^()]*\))/)
        .map(s => s.trim())
        .filter(s => s && !ehBooleano(s));
    }
  }

  return [];
}

function ehBooleano(valor) {
  if (typeof valor === 'boolean') return true;
  const s = String(valor).trim().toUpperCase();
  return s === 'TRUE' || s === 'FALSE';
}

function simplificarNomeSO(so) {
  if (/^Linux/i.test(so)) return 'Linux';
  if (/^Windows/i.test(so)) return 'Windows';
  if (/^macOS/i.test(so)) return 'macOS';
  return so;
}

function obterCoordenadasIBGE() {
  const cache = CacheService.getScriptCache();
  const cached = cache.get('ibge_sedes_v4');
  if (cached) {
    return JSON.parse(cached);
  }

  const url = 'https://servicodados.ibge.gov.br/api/v1/localidades/municipios';
  const resp = UrlFetchApp.fetch(url, { muteHttpExceptions: true });
  const municipios = JSON.parse(resp.getContentText());

  const mapa = {};
  municipios.forEach(m => {
    let uf = '';
    if (m['regiao-imediata'] && m['regiao-imediata']['regiao-intermediaria']) {
      uf = m['regiao-imediata']['regiao-intermediaria']['UF']['sigla'];
    } else if (m['microrregiao'] && m['microrregiao']['mesorregiao']) {
      uf = m['microrregiao']['mesorregiao']['UF']['sigla'];
    }
    if (uf && m.nome) {
      const chave = normalizarChave(`${uf}-${m.nome}`);
      mapa[chave] = {
        id: String(m.id).padStart(7, '0'),
        nome: m.nome,
        uf: uf
      };
    }
  });

  const urlCoords = 'https://raw.githubusercontent.com/kelvins/municipios-brasileiros/main/json/municipios.json';
  const respCoords = UrlFetchApp.fetch(urlCoords, { muteHttpExceptions: true });
  const listaCoords = JSON.parse(respCoords.getContentText());

  const porCodigoIBGE = {};
  listaCoords.forEach(item => {
    porCodigoIBGE[String(item.codigo_ibge).padStart(7, '0')] = {
      lat: Number(item.latitude),
      lon: Number(item.longitude)
    };
  });

  const resultadoFinal = {};
  Object.keys(mapa).forEach(chave => {
    const info = mapa[chave];
    const coord = porCodigoIBGE[info.id];
    if (coord) {
      resultadoFinal[chave] = {
        id: info.id,
        nome: info.nome,
        uf: info.uf,
        lat: coord.lat,
        lon: coord.lon
      };
    }
  });

  const jsonStr = JSON.stringify(resultadoFinal);
  if (jsonStr.length < 95000) {
    cache.put('ibge_sedes_v4', jsonStr, 21600);
  }
  return resultadoFinal;
}

function normalizarChave(str) {
  return str
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toUpperCase()
    .trim();
}

function formatarTop(obj, limite) {
  const entries = Object.entries(obj).sort((a, b) => b[1] - a[1]).slice(0, limite);
  if (!entries.length) return 'Não informado';
  return entries.map(([k, v]) => `${k} (${v})`).join('; ');
}

function ordenarObjeto(obj) {
  return Object.fromEntries(Object.entries(obj).sort((a, b) => b[1] - a[1]));
}

function gerarFeatureCollection(features, metadata) {
  return {
    type: 'FeatureCollection',
    metadata: metadata,
    features: features
  };
}

function responderJSON(objeto) {
  return ContentService
    .createTextOutput(JSON.stringify(objeto))
    .setMimeType(ContentService.MimeType.JSON);
}
