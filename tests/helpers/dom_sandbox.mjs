import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
export const ROOT_DIR = path.resolve(__dirname, '..', '..');

class FakeClassList {
  constructor() {
    this._set = new Set();
  }
  add(...tokens) {
    tokens.forEach(t => t && this._set.add(t));
  }
  remove(...tokens) {
    tokens.forEach(t => this._set.delete(t));
  }
  toggle(token, force) {
    if (force === undefined) {
      if (this._set.has(token)) {
        this._set.delete(token);
        return false;
      }
      this._set.add(token);
      return true;
    }
    if (force) this._set.add(token);
    else this._set.delete(token);
    return Boolean(force);
  }
  contains(token) {
    return this._set.has(token);
  }
}

export class FakeElement {
  constructor(tagName = 'div', id = '') {
    this.tagName = tagName.toUpperCase();
    this.id = id;
    this.className = '';
    this.classList = new FakeClassList();
    this.style = { setProperty() {}, removeProperty() {} };
    this.dataset = {};
    this.attributes = new Map();
    this.children = [];
    this.listeners = new Map();
    this.textContent = '';
    this.innerHTML = '';
    this.value = '';
    this.checked = false;
    this.disabled = false;
    this.hidden = false;
    this.open = false;
    this.href = '';
    this.download = '';
    this.type = '';
    this.title = '';
    this.options = [];
    this.selectedIndex = 0;
    this.clientWidth = 1200;
    this.clientHeight = 800;
    this.width = 1200;
    this.height = 800;
  }

  get childElementCount() {
    return this.children.length;
  }

  get selectedOptions() {
    return [this.options[this.selectedIndex] || { textContent: this.value, value: this.value }];
  }

  setAttribute(name, value) {
    this.attributes.set(name, String(value));
    if (name === 'id') this.id = String(value);
  }

  getAttribute(name) {
    return this.attributes.get(name) ?? null;
  }

  removeAttribute(name) {
    this.attributes.delete(name);
  }

  addEventListener(type, fn) {
    if (!this.listeners.has(type)) this.listeners.set(type, []);
    this.listeners.get(type).push(fn);
  }

  removeEventListener(type, fn) {
    const list = this.listeners.get(type);
    if (!list) return;
    const idx = list.indexOf(fn);
    if (idx >= 0) list.splice(idx, 1);
  }

  append(...nodes) {
    for (const node of nodes) {
      if (node && typeof node === 'object') {
        node.parentNode = this;
        this.children.push(node);
      }
    }
  }

  appendChild(node) {
    this.append(node);
    return node;
  }

  removeChild(node) {
    const idx = this.children.indexOf(node);
    if (idx >= 0) this.children.splice(idx, 1);
    return node;
  }

  replaceChildren(...nodes) {
    this.children = [];
    this.append(...nodes);
  }

  after(...nodes) {
    if (this.parentNode) this.parentNode.append(...nodes);
  }

  before(...nodes) {
    if (this.parentNode) this.parentNode.append(...nodes);
  }

  prepend(...nodes) {
    this.append(...nodes);
  }

  remove() {
    if (this.parentNode) this.parentNode.removeChild(this);
  }

  contains(node) {
    return node === this || this.children.some(c => c === node || (c.contains && c.contains(node)));
  }

  add(option) {
    this.options.push(option);
  }

  querySelector(selector) {
    return this.querySelectorAll(selector)[0] || new FakeElement('div');
  }

  querySelectorAll(selector) {
    const matches = [];
    const visit = node => {
      for (const child of node.children || []) {
        if (matchesSelector(child, selector)) matches.push(child);
        visit(child);
      }
    };
    visit(this);
    return matches;
  }

  closest() {
    return null;
  }

  focus() {}
  blur() {}
  click() {}
  showModal() { this.open = true; }
  close() { this.open = false; }
  getBoundingClientRect() {
    return { top: 0, left: 0, right: 200, bottom: 40, width: 200, height: 40 };
  }
}

function matchesSelector(el, selector) {
  if (!el || !selector) return false;
  const trimmed = selector.trim();
  if (trimmed === 'input:checked') return el.tagName === 'INPUT' && el.checked;
  if (trimmed === 'input') return el.tagName === 'INPUT';
  if (trimmed === 'button') return el.tagName === 'BUTTON';
  if (trimmed.startsWith('.')) {
    const cls = trimmed.slice(1);
    return el.classList.contains(cls) || el.className.split(/\s+/).includes(cls);
  }
  return el.tagName.toLowerCase() === trimmed.toLowerCase();
}

export function createPanelContext({
  search = '',
  canonical = 'https://qgisbr.github.io/censo_qgis/index.html',
  fetchImpl = async () => ({ ok: false, status: 500, json: async () => ({}) })
} = {}) {
  const elementsById = new Map();
  const downloads = [];
  const sources = new Map();
  const layers = new Map();

  const getOrCreate = (id, tag = 'div') => {
    if (!elementsById.has(id)) {
      const el = new FakeElement(tag, id);
      if (id === 'chk-uf') el.checked = true;
      if (id === 'ies-situacao') el.value = '1';
      if (id === 'ies-escala') el.value = 'ies';
      if (id === 'ies-modo') el.value = 'cobertura';
      elementsById.set(id, el);
    }
    return elementsById.get(id);
  };

  // Pre-seed known composite elements queried via querySelector inside functions
  for (const id of ['meta-respostas', 'meta-municipios']) {
    const bloco = getOrCreate(id, 'div');
    const prog = new FakeElement('progress');
    const frac = new FakeElement('span');
    frac.className = 'meta-fracao';
    const res = new FakeElement('span');
    res.className = 'meta-resumo';
    bloco.append(prog, frac, res);
  }

  const canonicalLink = new FakeElement('link');
  canonicalLink.href = canonical;

  const btnRefresh = new FakeElement('button');
  btnRefresh.className = 'btn-refresh';

  const btnCloseLayers = new FakeElement('button');
  btnCloseLayers.className = 'btn-close-layers';
  getOrCreate('layer-control').append(btnCloseLayers);

  const layerCheckboxes = ['censo', 'heat', 'coropletico', 'densidade-mun', 'ies'].map(val => {
    const inp = new FakeElement('input');
    inp.type = 'checkbox';
    inp.name = 'tema';
    inp.value = val;
    inp.checked = val === 'censo';
    return inp;
  });

  const body = new FakeElement('body');
  const document = {
    body,
    activeElement: null,
    getElementById: id => getOrCreate(id),
    createElement: tag => new FakeElement(tag),
    createDocumentFragment: () => new FakeElement('fragment'),
    addEventListener() {},
    querySelector(sel) {
      if (sel === 'link[rel=canonical]') return canonicalLink;
      if (sel === '.btn-refresh') return btnRefresh;
      if (sel === '.btn-close-layers') return btnCloseLayers;
      if (sel === '.sidebar-actions') return getOrCreate('sidebar-actions');
      return new FakeElement('div');
    },
    querySelectorAll(sel) {
      if (sel === 'input[name="tema"]') return layerCheckboxes;
      if (sel === '#ies-categorias input:checked') {
        return getOrCreate('ies-categorias').querySelectorAll('input:checked');
      }
      if (sel === '#ies-categorias input') {
        return getOrCreate('ies-categorias').querySelectorAll('input');
      }
      return [];
    }
  };

  const mapContainer = new FakeElement('div', 'map-container');
  class FakeMap {
    constructor() {
      this._handlers = new Map();
      this._zoom = 4;
    }
    on(event, fn) {
      if (!this._handlers.has(event)) this._handlers.set(event, []);
      this._handlers.get(event).push(fn);
    }
    addControl() {}
    getContainer() { return mapContainer; }
    getCanvas() { return new FakeElement('canvas'); }
    getZoom() { return this._zoom; }
    getSource(id) { return sources.get(id) || null; }
    addSource(id, spec) {
      const src = {
        spec,
        data: spec.data,
        setData(d) { this.data = d; }
      };
      sources.set(id, src);
    }
    getLayer(id) { return layers.get(id) || null; }
    addLayer(spec) {
      layers.set(spec.id, {
        ...spec,
        layout: { ...(spec.layout || {}) },
        paint: { ...(spec.paint || {}) }
      });
    }
    moveLayer() {}
    setLayoutProperty(id, prop, val) {
      const l = layers.get(id);
      if (l) l.layout[prop] = val;
    }
    setPaintProperty(id, prop, val) {
      const l = layers.get(id);
      if (l) l.paint[prop] = val;
    }
    setFilter(id, filter) {
      const l = layers.get(id);
      if (l) l.filter = filter;
    }
    setLayerZoomRange() {}
    setFeatureState() {}
    removeFeatureState() {}
    queryRenderedFeatures() { return []; }
    flyTo() {}
    fitBounds() {}
    resize() {}
  }

  class FakePopup {
    setLngLat(ll) { this._ll = ll; return this; }
    getLngLat() { return this._ll || [0, 0]; }
    setDOMContent(c) { this._content = c; return this; }
    addTo() { return this; }
    remove() {}
    on() {}
    isOpen() { return false; }
    getElement() { return new FakeElement('div'); }
  }

  class FakeLngLatBounds {
    constructor() { this._empty = true; }
    extend() { this._empty = false; return this; }
    isEmpty() { return this._empty; }
  }

  const maplibregl = {
    Map: FakeMap,
    Popup: FakePopup,
    LngLatBounds: FakeLngLatBounds,
    NavigationControl: class {},
    FullscreenControl: class {},
    GeolocateControl: class {},
    ScaleControl: class {}
  };

  const createdBlobs = [];
  class FakeBlob {
    constructor(parts, options = {}) {
      this.parts = parts;
      this.type = options.type || '';
      this.textContent = parts.map(p => String(p)).join('');
    }
  }

  const CustomURL = class extends URL {
    static createObjectURL(blob) {
      const id = `blob:test-${createdBlobs.length}`;
      createdBlobs.push({ id, blob });
      return id;
    }
    static revokeObjectURL() {}
  };

  // Capture downloads triggered by dispararDownload()
  const origAppendChild = body.appendChild.bind(body);
  body.appendChild = node => {
    if (node.tagName === 'A' && node.download) {
      const entry = createdBlobs.find(b => b.id === node.href);
      downloads.push({
        filename: node.download,
        content: entry ? entry.blob.textContent : '',
        type: entry ? entry.blob.type : ''
      });
    }
    return origAppendChild(node);
  };

  const sandbox = {
    console: { log() {}, warn() {}, error() {} },
    Intl,
    Math,
    Date,
    JSON,
    Map,
    Set,
    Array,
    Object,
    Number,
    String,
    Boolean,
    RegExp,
    Error,
    Promise,
    URL: CustomURL,
    URLSearchParams,
    Blob: FakeBlob,
    Option: class { constructor(text, value) { this.textContent = text; this.value = value; } },
    document,
    location: { search, href: canonical + search },
    navigator: { clipboard: { writeText: async () => {} } },
    maplibregl,
    fetch: (...args) => fetchImpl(...args),
    setInterval: () => 1,
    clearInterval: () => {},
    setTimeout: fn => { fn(); return 1; },
    clearTimeout: () => {},
    requestAnimationFrame: fn => { fn(); return 1; },
    getComputedStyle: () => ({ fontFamily: 'sans-serif' }),
    matchMedia: () => ({ matches: false, addEventListener() {} })
  };
  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;

  const context = vm.createContext(sandbox);

  const iesCode = fs.readFileSync(path.join(ROOT_DIR, 'ies.js'), 'utf8');
  vm.runInContext(iesCode, context, { filename: 'ies.js' });

  const html = fs.readFileSync(path.join(ROOT_DIR, 'index.html'), 'utf8');
  const scriptMatches = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];
  const mainScript = scriptMatches.at(-1)[1];
  vm.runInContext(mainScript, context, { filename: 'index.html' });

  const api = vm.runInContext(`({
    // index.html
    API_URL,
    FORMULARIO_CENSO,
    METAS_CENSO,
    progressoMeta,
    resumoMetas,
    atualizarMetas,
    normalizarBusca,
    baixarCSV,
    baixarGeoJSON,
    carregarDados,
    abrirLinkInicial,
    gerarTextoCompartilhamento,
    aplicarFiltro,
    limparFiltro,
    indexarRankings,
    municipioAtendeFiltroPainel,
    getDadosGeoJSONAtual: () => dadosGeoJSONAtual,
    setDadosGeoJSONAtual: v => { dadosGeoJSONAtual = v; },
    getFiltroAtivo: () => filtroAtivo,
    setMapaPronto: v => { mapaPronto = v; },
    setMalhasIniciaisCarregadas: v => { malhasIniciaisCarregadas = v; },
    setLinkInicialProcessado: v => { linkInicialProcessado = v; },
    setEstadoCatalogo: v => { estadoCatalogo = v; },
    setCatalogoMunicipal: v => { catalogoMunicipal = v; },
    setUltimaAtualizacao: v => { ultimaAtualizacao = v; },
    getUltimaAtualizacao: () => ultimaAtualizacao,
    // ies.js
    REDES_IES,
    numeroIES,
    listaIES,
    codigoMunicipalIES,
    categoriaIES,
    normalizarCursosIES,
    somarMatriculasIES,
    siteInstitucionalIES,
    normalizarFeatureIES,
    filtrarRedesIES,
    filtrarCursosIES,
    cidadesComCursosIES,
    matriculasIES,
    cruzarDadosIES,
    linhasRelatorioIES,
    exportarRelatorioIES,
    iniciarIES,
    carregarBaseIES,
    alternarTema,
    getMunicipiosIES: () => municipiosIES,
    setMunicipiosIES: v => { municipiosIES = v; },
    getEstadoIES: () => estadoIES,
    setEstadoIES: v => { estadoIES = v; }
  })`, context);

  return {
    api,
    document,
    elementsById,
    downloads,
    sources,
    layers,
    setFetch(fn) {
      fetchImpl = fn;
    },
    setLocationSearch(s) {
      sandbox.location.search = s;
    }
  };
}
