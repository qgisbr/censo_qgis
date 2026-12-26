const REDES_IES = {
  federal: { nome: 'Federal', cor: '#1D4ED8' },
  estadual: { nome: 'Estadual', cor: '#D97706' },
  particular: { nome: 'Particular', cor: '#7C3AED' },
  outras: { nome: 'Outras redes', cor: '#64748B' }
};
const CORES_COBERTURA_IES = { com: '#2E6B18', sem: '#E11D48', indisponivel: '#64748B' };
const COR_MULTIPLAS_IES = '#0F766E';
const ESCALAS_IES = {
  ies: { campo: 'total_ies', faixas: [[1, 2.5, 6, '1 IES'], [2, 3.5, 9, '2–3 IES'], [4, 5, 13, '4–6 IES'], [7, 6.5, 16, '7+ IES']] },
  matriculas: { campo: 'total_matriculas', faixas: [[0, 2.5, 6, 'Menos de 100'], [100, 3.5, 9, '100–499'], [500, 5, 13, '500–1.499'], [1500, 6.5, 16, '1.500+']] }
};
const FONTE_IES_PADRAO = 'Censo da Educação Superior / INEP 2025';
let fonteIES = FONTE_IES_PADRAO;
let estadoIES = 'ocioso';
let promessaIES = null;
let municipiosIES = new Map();
let iesVisiveis = new Map();
let respostasPorMunicipio = new Map();

function numeroIES(valor) {
  if (valor == null || (typeof valor === 'string' && !valor.trim())) return null;
  const numero = Number(valor);
  return Number.isFinite(numero) && numero >= 0 ? numero : null;
}

function listaIES(valor) {
  if (Array.isArray(valor)) return valor;
  if (typeof valor !== 'string' || !valor.trim()) return [];
  try {
    const dados = JSON.parse(valor);
    return Array.isArray(dados) ? dados : [];
  } catch {
    return [valor];
  }
}

function codigoMunicipalIES(valor) {
  return String(valor ?? '').trim();
}

function categoriaIES(valor) {
  const texto = String(valor ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  if (texto.includes('federal')) return 'federal';
  if (texto.includes('estadual')) return 'estadual';
  if (/particular|privad/.test(texto)) return 'particular';
  return 'outras';
}

function normalizarCursosIES(valor) {
  return listaIES(valor).map(curso => ({
    nome: typeof curso === 'string' ? curso : curso?.nome || curso?.nome_curso,
    modalidade: curso?.modalidade,
    situacao: numeroIES(curso?.codigo_situacao_inep),
    evidencia: curso?.disciplina_verificada ?? null,
    criterio: curso?.criterio_inclusao,
    matriculas: numeroIES(curso?.matriculas),
    completas: curso?.matriculas_completas !== false
  })).filter(curso => curso.nome);
}

function somarMatriculasIES(itens) {
  const valores = itens.map(item => item.matriculas).filter(valor => valor != null);
  return valores.length ? valores.reduce((a, b) => a + b, 0) : null;
}

function siteInstitucionalIES(valor) {
  if (typeof valor !== 'string' || !valor.trim()) return null;
  try {
    const site = valor.trim();
    const url = new URL(/^[a-z][a-z0-9+.-]*:/i.test(site) ? site : 'https://' + site);
    return ['https:', 'http:'].includes(url.protocol) && url.hostname.includes('.') &&
      !url.username && !url.password ? url.href : null;
  } catch {
    return null;
  }
}

function normalizarFeatureIES(feature) {
  const p = feature?.properties || {};
  const cd_mun = codigoMunicipalIES(p.cd_mun ?? p.codigo_ibge);
  const nm_mun = p.nm_mun || p.nome_municipio;
  const uf = String(p.uf ?? p.sigla_uf ?? '').toUpperCase();
  const geometry = feature?.geometry;
  if (!/^\d{7}$/.test(cd_mun) || !nm_mun || !uf || geometry?.type !== 'Point' ||
      (!Array.isArray(geometry.coordinates) || geometry.coordinates.length < 2 || !geometry.coordinates.every(Number.isFinite))) return null;

  const instituicoes = listaIES(p.instituicoes ?? p.ies_detalhes)
    .filter(ies => ies?.nome || ies?.nome_ies)
    .map(ies => {
      const cursos = normalizarCursosIES(ies.cursos);
      return {
        id: ies.codigo_ies ?? ies.id,
        nome: ies.nome || ies.nome_ies,
        sigla: ies.sigla,
        site: siteInstitucionalIES(ies.site || ies.url_institucional),
        email: /^[^\s@?&#]+@[^\s@?&#]+\.[^\s@?&#]+$/.test(ies.email || '') ? ies.email : null,
        categoria: categoriaIES(ies.rede_ensino || ies.categoria || ies.categoria_administrativa),
        cursos,
        matriculas: numeroIES(ies.matriculas) ?? somarMatriculasIES(cursos),
        completas: ies.matriculas_completas ?? (ies.matriculas != null || cursos.every(curso => curso.completas && curso.matriculas != null))
      };
    });
  const redes = Object.fromEntries(Object.keys(REDES_IES).map(categoria => {
    const detalhes = instituicoes.filter(ies => ies.categoria === categoria);
    const quantidade = numeroIES(p['qtd_' + categoria]) ?? detalhes.length;
    const agregado = numeroIES(p['matriculas_' + categoria] ?? p['total_matriculas_' + categoria] ?? p.matriculas_por_rede?.[categoria]);
    return [categoria, {
      quantidade,
      matriculas: agregado ?? somarMatriculasIES(detalhes),
      completas: p.matriculas_completas_por_rede?.[categoria] ??
        (agregado != null ? p.matriculas_completas !== false :
          detalhes.length === quantidade && detalhes.every(ies => ies.completas && ies.matriculas != null))
    }];
  }));
  const totalRedes = Object.values(redes).reduce((total, rede) => total + rede.quantidade, 0);
  const total_ies = Math.max(numeroIES(p.total_ies) ?? 0, totalRedes);
  redes.outras.quantidade += Math.max(0, total_ies - totalRedes);
  const total_matriculas = numeroIES(p.total_matriculas ?? p.total_matriculas_relacionadas) ?? somarMatriculasIES(Object.values(redes));
  const cursos = normalizarCursosIES(p.cursos);
  const matriculas_completas = p.matriculas_completas ?? (total_matriculas != null &&
    (p.total_matriculas != null || Object.values(redes).every(rede => rede.completas)));
  const redesPresentes = Object.values(redes).filter(rede => rede.quantidade > 0);
  if (redesPresentes.length === 1 && redesPresentes[0].matriculas == null) {
    Object.assign(redesPresentes[0], { matriculas: total_matriculas, completas: matriculas_completas });
  }
  return {
    cd_mun, nm_mun, uf, geometry, geometriaBase: geometry, redes, instituicoes, total_ies, total_matriculas, matriculas_completas,
    qtd_federal: redes.federal.quantidade, qtd_estadual: redes.estadual.quantidade, qtd_particular: redes.particular.quantidade,
    cursos: cursos.length ? cursos : instituicoes.flatMap(ies => ies.cursos),
    fonte: p.fonte || fonteIES,
    respostas_censo: null, tem_resposta_censo: null
  };
}

function redesPresentesIES(cidade) {
  return Object.keys(REDES_IES).filter(rede => cidade.redes[rede].quantidade > 0);
}

function filtrarRedesIES(cidade, redesAtivas) {
  const presentes = redesPresentesIES(cidade);
  if (presentes.every(rede => redesAtivas.includes(rede))) return cidade;
  const redes = Object.fromEntries(Object.keys(REDES_IES).map(rede => [
    rede, redesAtivas.includes(rede) ? cidade.redes[rede] : { quantidade: 0, matriculas: null, completas: true }
  ]));
  const instituicoes = cidade.instituicoes.filter(ies => redesAtivas.includes(ies.categoria));
  return {
    ...cidade, redes, instituicoes, cursos: instituicoes.flatMap(ies => ies.cursos),
    qtd_federal: redes.federal.quantidade, qtd_estadual: redes.estadual.quantidade, qtd_particular: redes.particular.quantidade,
    total_ies: Object.values(redes).reduce((total, rede) => total + rede.quantidade, 0),
    total_matriculas: somarMatriculasIES(Object.values(redes)),
    matriculas_completas: Object.values(redes).every(rede => rede.completas)
  };
}

function filtrosCursosIES() {
  return {
    situacao: controleIES('ies-situacao').value,
    modalidade: controleIES('ies-modalidade').value,
    evidencia: controleIES('ies-evidencia').value
  };
}

function filtrarCursosIES(cidade, { situacao, modalidade, evidencia }) {
  if (!situacao && !modalidade && !evidencia) return cidade;
  const instituicoes = cidade.instituicoes.flatMap(ies => {
    const cursos = ies.cursos.filter(curso =>
      (!situacao || String(curso.situacao) === situacao) &&
      (!modalidade || curso.modalidade === modalidade) &&
      (!evidencia || (evidencia === 'documentada'
        ? Boolean(curso.evidencia) : curso.criterio === 'triagem_nome')));
    return cursos.length ? [{
      ...ies, cursos, matriculas: somarMatriculasIES(cursos),
      completas: cursos.every(curso => curso.completas && curso.matriculas != null)
    }] : [];
  });
  const redes = Object.fromEntries(Object.keys(REDES_IES).map(rede => {
    const detalhes = instituicoes.filter(ies => ies.categoria === rede);
    return [rede, {
      quantidade: detalhes.length, matriculas: somarMatriculasIES(detalhes),
      completas: detalhes.every(ies => ies.completas)
    }];
  }));
  return {
    ...cidade, redes, instituicoes, cursos: instituicoes.flatMap(ies => ies.cursos),
    qtd_federal: redes.federal.quantidade, qtd_estadual: redes.estadual.quantidade,
    qtd_particular: redes.particular.quantidade, total_ies: instituicoes.length,
    total_matriculas: somarMatriculasIES(instituicoes),
    matriculas_completas: instituicoes.every(ies => ies.completas)
  };
}

function cidadesComCursosIES() {
  const filtros = filtrosCursosIES();
  return [...municipiosIES.values()].map(cidade => filtrarCursosIES(cidade, filtros))
    .filter(cidade => cidade.total_ies > 0);
}

function elementoIES(tag, texto, classe) {
  const elemento = document.createElement(tag);
  if (texto != null) elemento.textContent = texto;
  if (classe) elemento.className = classe;
  return elemento;
}

function controleIES(id) {
  return document.getElementById(id);
}

function matriculasIES(total, completas) {
  return total == null ? 'Indisponíveis' : inteiro.format(total) + (completas ? '' : ' (parcial)');
}

function statusCensoIES(cidade) {
  if (cidade.tem_resposta_censo == null) return 'Respostas do Censo indisponíveis';
  return cidade.tem_resposta_censo ? '✓ Com resposta no Censo' : '! Sem resposta no Censo';
}

function nomesRedesIES(cidade) {
  return redesPresentesIES(cidade).map(rede => REDES_IES[rede].nome).join(', ');
}

function cruzarDadosIES() {
  const feicoesCenso = new Map((dadosGeoJSONAtual?.features || []).map(feicao =>
    [codigoMunicipalIES(feicao.properties.cd_mun), feicao]));
  respostasPorMunicipio = new Map([...feicoesCenso].map(([codigo, feicao]) => [codigo, feicao.properties]));
  for (const cidade of municipiosIES.values()) {
    const ponto = feicoesCenso.get(cidade.cd_mun)?.geometry;
    const coords = ponto?.coordinates;
    const pontoValido = ponto?.type === 'Point' && Array.isArray(coords) && coords.length >= 2 &&
      Number.isFinite(coords[0]) && Math.abs(coords[0]) <= 180 &&
      Number.isFinite(coords[1]) && Math.abs(coords[1]) <= 90;
    cidade.geometry = pontoValido ? ponto : cidade.geometriaBase;
    cidade.respostas_censo = dadosGeoJSONAtual ? numeroIES(respostasPorMunicipio.get(cidade.cd_mun)?.total_usuarios) ?? 0 : null;
    cidade.tem_resposta_censo = cidade.respostas_censo == null ? null : cidade.respostas_censo > 0;
  }
  if (estadoIES === 'pronto') atualizarPontosIES();
}

function atualizarPontosIES() {
  const redesAtivas = [...document.querySelectorAll('#ies-categorias input:checked')].map(input => input.value);
  iesVisiveis = new Map();
  const features = [];
  for (const municipio of cidadesComCursosIES()) {
    if (!municipioAtendeFiltroPainel(municipio, respostasPorMunicipio.get(municipio.cd_mun) ?? null)) continue;
    const cidade = filtrarRedesIES(municipio, redesAtivas);
    if (!cidade.total_ies) continue;
    const redes = redesPresentesIES(cidade);
    iesVisiveis.set(cidade.cd_mun, cidade);
    features.push({
      type: 'Feature', geometry: cidade.geometry,
      properties: {
        cd_mun: cidade.cd_mun, total_ies: cidade.total_ies, total_matriculas: cidade.total_matriculas ?? 0,
        respostas_censo: cidade.respostas_censo, tem_resposta_censo: cidade.tem_resposta_censo,
        cor: redes.length > 1 ? COR_MULTIPLAS_IES : REDES_IES[redes[0]]?.cor || REDES_IES.outras.cor
      }
    });
  }
  map.getSource('ies-geo').setData({ type: 'FeatureCollection', features });
  sincronizarAtalhosIES();
  if (temaLegenda === 'ies') atualizarLegenda();
  esconderTooltipMapa();
  const id = feicaoPopupAtiva?.tipo === 'ies' ? feicaoPopupAtiva.id : null;
  if (id) {
    const cidade = iesVisiveis.get(id);
    if (cidade) abrirPopupMunicipio(popupTerritorial.getLngLat(), respostasPorMunicipio.get(id) || cidade, cidade);
    else popupTerritorial?.remove();
  }
  if (controleIES('relatorio-ies').open) renderizarRelatorioIES();
}

function atualizarEstiloIES() {
  const { campo, faixas } = ESCALAS_IES[controleIES('ies-escala').value];
  map.setLayoutProperty('ies-circles', 'circle-sort-key', ['-', ['get', campo]]);
  const raios = indice => ['step', ['get', campo], faixas[0][indice],
    ...faixas.slice(1).flatMap(faixa => [faixa[0], faixa[indice]])];
  map.setPaintProperty('ies-circles', 'circle-radius', ['interpolate', ['linear'], ['zoom'],
    3.5, raios(1), 7.5, raios(2)]);
  const { com, sem, indisponivel } = CORES_COBERTURA_IES;
  const cobertura = ['case', ['==', ['get', 'tem_resposta_censo'], true], com,
    ['==', ['get', 'tem_resposta_censo'], false], sem, indisponivel];
  map.setPaintProperty('ies-circles', 'circle-color', controleIES('ies-modo').value === 'rede' ? ['get', 'cor'] : cobertura);
  atualizarLegenda();
}

function itensLegendaIES() {
  const { com, sem, indisponivel } = CORES_COBERTURA_IES;
  const cobertura = [
    { cor: com, rotulo: 'Com resposta' },
    { cor: sem, rotulo: 'Sem resposta' }
  ];
  if (!dadosGeoJSONAtual) cobertura.push({ cor: indisponivel, rotulo: 'Censo indisponível' });
  const categorias = Object.entries(REDES_IES)
    .filter(([rede]) => controleIES('ies-categoria-' + rede)?.checked)
    .map(([, { nome, cor }]) => ({ cor, rotulo: nome }));
  if (categorias.length > 1) categorias.push({ cor: COR_MULTIPLAS_IES, rotulo: 'Múltiplas redes' });
  const faixas = ESCALAS_IES[controleIES('ies-escala').value].faixas;
  return [...(controleIES('ies-modo').value === 'rede' ? categorias : cobertura),
    ...faixas.map(([, , raio, rotulo]) => ({ cor: '#64748B', rotulo, raio: raio / 2.5 }))];
}

function sincronizarAtalhosIES(alvo) {
  const inputs = [...controleIES('ies-categorias').querySelectorAll('input')];
  const botoes = [...controleIES('ies-atalhos').querySelectorAll('button')];
  const redesDoAtalho = botao => botao.dataset.redesIes.split(' ');
  if (alvo) {
    const redes = redesDoAtalho(alvo);
    for (const input of inputs) input.checked = redes.includes('todas') || redes.includes(input.value);
  }
  for (const botao of botoes) {
    const redes = redesDoAtalho(botao);
    const ativo = inputs.length > 0 && inputs.every(input => input.checked === (redes.includes('todas') || redes.includes(input.value)));
    botao.setAttribute('aria-pressed', String(ativo));
  }
}

function montarHoverIES(cidade) {
  if (!cidade) return [];
  return [
    elementoIES('strong', cidade.nm_mun + ' (' + cidade.uf + ')', 'hover-tooltip-title'),
    elementoIES('div', statusCensoIES(cidade), 'hover-tooltip-pill' + (cidade.tem_resposta_censo === false ? ' sem-resposta' : '')),
    elementoIES('p', inteiro.format(cidade.total_ies) + ' IES · Matrículas ' + matriculasIES(cidade.total_matriculas, cidade.matriculas_completas), 'hover-tooltip-total'),
    elementoIES('div', nomesRedesIES(cidade), 'hover-tooltip-area'),
    elementoIES('p', 'Clique para ver instituições e cursos →', 'hover-tooltip-cta')
  ];
}

function montarFichaIES(cidade) {
  const secao = elementoIES('section', null, 'popup-detail');
  const banner = elementoIES('div', statusCensoIES(cidade), 'ies-banner');
  if (cidade.tem_resposta_censo === false) {
    banner.classList.add('sem-resposta');
    const participar = elementoIES('a', 'Participar do Censo', 'btn-cta');
    participar.href = FORMULARIO_CENSO;
    participar.target = '_blank';
    participar.rel = 'noopener noreferrer';
    banner.append(participar);
  }
  secao.append(banner, elementoIES('h3', 'Ensino Superior (IES 2025)'),
    gradeIES([['Instituições', inteiro.format(cidade.total_ies)], ['Matrículas', matriculasIES(cidade.total_matriculas, cidade.matriculas_completas)]]),
    elementoIES('p', 'Fonte dos dados: ' + cidade.fonte, 'legend-note'));

  const lista = elementoIES('ul', null, 'ies-instituicoes');
  lista.tabIndex = 0;
  lista.setAttribute('aria-label', 'Instituições e cursos');
  for (const ies of cidade.instituicoes) {
    const item = elementoIES('li');
    const nome = ies.sigla ? ies.nome + ' (' + ies.sigla + ')' : ies.nome;
    const rede = REDES_IES[ies.categoria];
    const badge = elementoIES('span', rede.nome, 'ies-badge');
    badge.style.backgroundColor = rede.cor;
    const resumo = elementoIES('div');
    resumo.append(badge, ' · Matrículas: ' + matriculasIES(ies.matriculas, ies.completas));
    item.append(elementoIES('strong', nome), resumo);
    if (ies.site || ies.email) {
      const contatos = elementoIES('div', null, 'ies-contatos');
      if (ies.site) {
        const site = elementoIES('a', 'Site institucional');
        site.href = ies.site;
        site.target = '_blank';
        site.rel = 'noopener noreferrer';
        site.setAttribute('aria-label', 'Site institucional de ' + nome);
        contatos.append(site);
      }
      if (ies.email) {
        const email = elementoIES('a', 'Enviar e-mail');
        email.href = 'mailto:' + ies.email;
        email.setAttribute('aria-label', 'Enviar e-mail para ' + nome);
        contatos.append(email);
      }
      item.append(contatos);
    }
    if (ies.cursos.length) {
      const detalhes = elementoIES('details');
      const cursos = elementoIES('ul');
      for (const curso of ies.cursos) {
        const linhaCurso = elementoIES('li');
        linhaCurso.append(elementoIES('strong', curso.nome), (curso.modalidade ? ' · ' + curso.modalidade : '') +
          ' · Matrículas: ' + matriculasIES(curso.matriculas, curso.completas));
        if (curso.situacao === 3) linhaCurso.append(' · Em extinção');
        if (curso.evidencia) {
          linhaCurso.append(' · Disciplina documentada: ' + curso.evidencia.disciplina);
          const url = siteInstitucionalIES(curso.evidencia.url);
          if (url) {
            const fonte = elementoIES('a', 'Fonte curricular');
            fonte.href = url;
            fonte.target = '_blank';
            fonte.rel = 'noopener noreferrer';
            linhaCurso.append(' · ', fonte);
          }
        } else if (curso.criterio === 'triagem_nome') linhaCurso.append(' · Triagem pelo nome');
        cursos.append(linhaCurso);
      }
      detalhes.append(elementoIES('summary', 'Cursos (' + ies.cursos.length + ')'), cursos);
      item.append(detalhes);
    }
    lista.append(item);
  }
  if (lista.childElementCount) secao.append(lista);
  else if (cidade.cursos.length) secao.append(elementoIES('p', cidade.cursos.map(curso => curso.nome).join(', ')));
  else secao.append(elementoIES('p', 'Detalhamento de instituições e cursos indisponível.'));
  return secao;
}

function gradeIES(linhas) {
  const grade = elementoIES('dl', null, 'estado-dados');
  for (const [rotulo, valor] of linhas) {
    const celula = elementoIES('div');
    celula.append(elementoIES('dt', rotulo), elementoIES('dd', valor));
    grade.append(celula);
  }
  return grade;
}

function anexarResumoEstadualIES(conteudo, uf) {
  if (estadoIES !== 'pronto') return;
  const cidades = cidadesComCursosIES().filter(cidade => cidade.uf === uf);
  if (!cidades.length) return;
  const linhas = Object.entries(REDES_IES).map(([rede, { nome }]) => {
    const distintas = new Set();
    let semDetalhes = 0;
    for (const cidade of cidades) {
      const instituicoes = cidade.instituicoes.filter(ies => ies.categoria === rede);
      for (const ies of instituicoes) distintas.add(ies.id ?? ies.nome);
      semDetalhes += Math.max(0, cidade.redes[rede].quantidade - instituicoes.length);
    }
    return [nome, distintas.size + semDetalhes];
  });
  const cobertura = cidades.filter(cidade => cidade.tem_resposta_censo).length;
  const total = linhas.reduce((soma, [, quantidade]) => soma + quantidade, 0);
  const matriculas = somarMatriculasIES(cidades.map(cidade => ({ matriculas: cidade.total_matriculas })));
  conteudo.append(elementoIES('h3', 'Ensino Superior (IES 2025)', 'popup-detail'),
    gradeIES([
      ['Total de IES', inteiro.format(total)],
      ...linhas.filter(([rede, quantidade]) => rede !== REDES_IES.outras.nome || quantidade)
        .map(([rede, quantidade]) => [rede, inteiro.format(quantidade)]),
      ['Matrículas', matriculasIES(matriculas, cidades.every(cidade => cidade.matriculas_completas))],
      ['Cobertura acadêmica', inteiro.format(cobertura) + ' de ' + inteiro.format(cidades.length) + ' cidades com IES têm respostas no Censo']
    ]));
}

function linhasRelatorioIES() {
  const uf = controleIES('ies-rel-uf').value;
  const categoria = controleIES('ies-rel-categoria').value;
  const status = dadosGeoJSONAtual ? controleIES('ies-rel-status').value : '';
  return cidadesComCursosIES()
    .filter(cidade => municipioAtendeFiltroPainel(cidade, respostasPorMunicipio.get(cidade.cd_mun) ?? null) &&
      (!uf || cidade.uf === uf) &&
      (!categoria || cidade.redes[categoria].quantidade > 0) &&
      (!status || cidade.tem_resposta_censo === (status === 'com')))
    .map(cidade => categoria ? filtrarRedesIES(cidade, [categoria]) : cidade);
}

function selecionarCidadeIES(cidade) {
  const visivel = iesVisiveis.get(cidade.cd_mun);
  if (!visivel) {
    const redes = redesPresentesIES(cidade);
    for (const rede of redes) controleIES('ies-categoria-' + rede).checked = true;
    atualizarPontosIES();
  }
  if (!temasAtivos.has('ies')) {
    controleIES('chk-ies').checked = true;
    alternarTema('ies', true);
  }
  controleIES('relatorio-ies').close();
  const center = cidade.geometry.coordinates;
  map.flyTo({ center, zoom: Math.max(9, map.getZoom()) });
  abrirPopupMunicipio(center, respostasPorMunicipio.get(cidade.cd_mun) || cidade, cidade);
}

function renderizarRelatorioIES() {
  const resumo = controleIES('ies-resumo');
  const status = controleIES('ies-rel-status-texto');
  const tabela = controleIES('ies-rel-linhas');
  const exportar = controleIES('ies-exportar');
  if (estadoIES !== 'pronto') {
    resumo.replaceChildren();
    tabela.replaceChildren();
    exportar.disabled = true;
    status.textContent = estadoIES === 'erro' ? 'Falha ao carregar a base de IES.' : 'Carregando a base de IES…';
    return;
  }
  const cidades = cidadesComCursosIES();
  const semResposta = cidades.filter(cidade => cidade.tem_resposta_censo === false);
  const matriculasDescobertas = somarMatriculasIES(semResposta.map(cidade => ({ matriculas: cidade.total_matriculas })));
  resumo.replaceChildren(...gradeIES([
    ['Cidades com IES no Brasil', inteiro.format(cidades.length)],
    ['Com resposta no Censo', dadosGeoJSONAtual ? inteiro.format(cidades.length - semResposta.length) : 'Indisponível'],
    ['Sem resposta no Censo', dadosGeoJSONAtual ? inteiro.format(semResposta.length) : 'Indisponível'],
    ['Matrículas descobertas', dadosGeoJSONAtual
      ? matriculasIES(semResposta.length ? matriculasDescobertas : 0, semResposta.every(cidade => cidade.matriculas_completas))
      : 'Indisponíveis']
  ]).children);
  controleIES('ies-rel-status').disabled = !dadosGeoJSONAtual;
  const cidadesFiltradas = linhasRelatorioIES();
  status.textContent = inteiro.format(cidadesFiltradas.length) + ' cidades no recorte' +
    (dadosGeoJSONAtual ? '.' : ' · Dados de respostas do Censo indisponíveis.');
  exportar.disabled = !cidadesFiltradas.length;
  const fragmento = document.createDocumentFragment();
  for (const cidade of cidadesFiltradas) {
    const linha = elementoIES('tr');
    const municipio = elementoIES('td');
    const botao = elementoIES('button', cidade.nm_mun + ' (' + cidade.uf + ')');
    botao.type = 'button';
    linha.addEventListener('click', () => selecionarCidadeIES(cidade));
    municipio.append(botao);
    linha.append(municipio, elementoIES('td', nomesRedesIES(cidade)),
      elementoIES('td', inteiro.format(cidade.total_ies)),
      elementoIES('td', matriculasIES(cidade.total_matriculas, cidade.matriculas_completas)),
      elementoIES('td', cidade.respostas_censo == null ? 'Indisponível' : inteiro.format(cidade.respostas_censo)));
    fragmento.append(linha);
  }
  tabela.replaceChildren(fragmento);
}

function exportarRelatorioIES() {
  const cabecalho = ['cd_mun', 'nm_mun', 'uf', 'redes', 'total_ies', 'total_matriculas',
    'matriculas_completas', 'respostas_censo', 'tem_resposta_censo', 'longitude', 'latitude', 'fonte', 'contatos_institucionais'];
  const linhas = linhasRelatorioIES().map(cidade => [
    cidade.cd_mun, cidade.nm_mun, cidade.uf, nomesRedesIES(cidade), cidade.total_ies,
    cidade.total_matriculas, cidade.matriculas_completas, cidade.respostas_censo,
    cidade.tem_resposta_censo, ...cidade.geometry.coordinates.slice(0, 2), cidade.fonte,
    [...new Set(cidade.instituicoes.filter(ies => ies.site || ies.email)
      .map(ies => [ies.sigla || ies.nome, ies.site, ies.email].filter(Boolean).join(' · ')))].join(' | ')
  ]);
  const csv = [cabecalho, ...linhas].map(linha => linha.map(valor => {
    const texto = String(valor ?? '');
    const seguro = typeof valor === 'string' && /^[\s]*[=+\-@]/.test(texto) ? "'" + texto : texto;
    return '"' + seguro.replace(/"/g, '""') + '"';
  }).join(';')).join('\r\n');
  dispararDownload('\uFEFF' + csv, 'relatorio_ies_censo.csv', 'text/csv;charset=utf-8');
}

async function carregarBaseIES() {
  if (estadoIES === 'pronto') return true;
  if (promessaIES) return promessaIES;

  const dialogo = controleIES('relatorio-ies');
  const categorias = controleIES('ies-categorias');
  const status = controleIES('ies-carregamento');
  estadoIES = 'carregando';
  status.hidden = false;
  status.textContent = 'Carregando instituições…';
  if (dialogo.open) renderizarRelatorioIES();

  promessaIES = (async () => {
    try {
      const resposta = await fetch('./ies_qgis_por_cidade_todas_redes_2025.geojson');
      if (!resposta.ok) throw new Error('HTTP ' + resposta.status);
      const base = await resposta.json();
      if (base?.type !== 'FeatureCollection' || !Array.isArray(base.features)) throw new Error('GeoJSON de IES inválido');
      fonteIES = base.metadata?.fonte || base.metadata?.fontes?.[0] || FONTE_IES_PADRAO;
      const cidades = base.features.map(normalizarFeatureIES).filter(cidade => cidade && cidade.total_ies > 0)
        .sort((a, b) => a.nm_mun.localeCompare(b.nm_mun, 'pt-BR') || a.uf.localeCompare(b.uf));
      if (!cidades.length) throw new Error('Nenhum município válido na base de IES');
      municipiosIES = new Map(cidades.map(cidade => [cidade.cd_mun, cidade]));

      const selectUf = controleIES('ies-rel-uf');
      if (selectUf.options.length <= 1) {
        for (const uf of [...new Set(cidades.map(cidade => cidade.uf))].sort()) {
          selectUf.add(new Option(uf, uf));
        }
      }
      if (!categorias.childElementCount) {
        const presentes = new Set(cidades.flatMap(redesPresentesIES));
        const selectCategoria = controleIES('ies-rel-categoria');
        for (const [rede, { nome }] of Object.entries(REDES_IES)) {
          if (rede === 'outras' && !presentes.has(rede)) continue;
          const label = elementoIES('label', null, 'layer-item');
          const input = elementoIES('input');
          input.type = 'checkbox';
          input.id = 'ies-categoria-' + rede;
          input.value = rede;
          input.checked = true;
          label.append(input, nome);
          categorias.append(label);
          if (selectCategoria.options.length <= Object.keys(REDES_IES).length) {
            selectCategoria.add(new Option(nome, rede));
          }
        }
      }
      estadoIES = 'pronto';
      cruzarDadosIES();
      categorias.disabled = false;
      controleIES('ies-filtros-cursos').disabled = false;
      controleIES('chk-ies').disabled = false;
      controleIES('ies-modo').disabled = false;
      controleIES('ies-atalhos').disabled = false;
      controleIES('ies-criterio').textContent = base.metadata?.criterio || '';
      status.hidden = true;
      atualizarEstiloIES();
      return true;
    } catch (erro) {
      estadoIES = 'erro';
      promessaIES = null;
      status.hidden = false;
      status.textContent = 'Falha ao carregar a base de IES. Tente novamente.';
      if (dialogo.open) renderizarRelatorioIES();
      console.error('Camada de Ensino Superior:', erro);
      return false;
    }
  })();

  return promessaIES;
}

function iniciarIES() {
  const dialogo = controleIES('relatorio-ies');
  const categorias = controleIES('ies-categorias');
  controleIES('abrir-relatorio-ies').addEventListener('click', () => {
    carregarBaseIES();
    renderizarRelatorioIES();
    dialogo.showModal();
  });
  for (const id of ['ies-rel-uf', 'ies-rel-categoria', 'ies-rel-status']) {
    controleIES(id).addEventListener('change', renderizarRelatorioIES);
  }
  controleIES('ies-exportar').addEventListener('click', exportarRelatorioIES);
  categorias.addEventListener('change', atualizarPontosIES);
  const situacao = controleIES('ies-situacao');
  situacao.value = '1';
  controleIES('ies-filtros-cursos').addEventListener('change', () => {
    controleIES('ies-situacao-resumo').textContent = situacao.selectedOptions[0].textContent;
    atualizarPontosIES();
  });
  controleIES('ies-escala').addEventListener('change', atualizarEstiloIES);
  controleIES('ies-modo').addEventListener('change', atualizarEstiloIES);
  controleIES('ies-atalhos').addEventListener('click', evento => {
    const atalho = evento.target.closest('[data-redes-ies]');
    if (!atalho) return;
    sincronizarAtalhosIES(atalho);
    atualizarPontosIES();
  });

  map.addSource('ies-geo', {
    type: 'geojson', data: { type: 'FeatureCollection', features: [] },
    cluster: true, clusterMaxZoom: 2, clusterRadius: 18
  });
  map.addLayer({
    id: 'ies-circles', source: 'ies-geo', type: 'circle',
    layout: { visibility: 'none' },
    filter: ['!', ['has', 'point_count']],
    paint: {
      'circle-color': ['get', 'cor'], 'circle-opacity': 0.9,
      'circle-stroke-color': '#FFFFFF',
      'circle-stroke-width': ['interpolate', ['linear'], ['zoom'], 3.5, 1.2, 7.5, 2]
    }
  });
  map.addLayer({
    id: 'ies-clusters', source: 'ies-geo', type: 'circle',
    layout: { visibility: 'none' },
    filter: ['has', 'point_count'],
    paint: { 'circle-color': '#475569', 'circle-radius': 10, 'circle-opacity': 0.9, 'circle-stroke-color': '#FFFFFF', 'circle-stroke-width': 1.2 }
  });
  map.addLayer({
    id: 'ies-cluster-labels', source: 'ies-geo', type: 'symbol',
    layout: { visibility: 'none', 'text-field': ['to-string', ['get', 'point_count_abbreviated']], 'text-size': 10, 'text-font': ['Noto Sans Bold'] },
    filter: ['has', 'point_count'],
    paint: { 'text-color': '#FFFFFF' }
  });
  atualizarEstiloIES();

  controleIES('chk-ies').disabled = false;
  const status = controleIES('ies-carregamento');
  status.hidden = false;
  status.textContent = 'Carregada sob demanda ao ativar.';
}
