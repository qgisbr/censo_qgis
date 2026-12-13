# 🗺️ Censo de Usuários QGIS Brasil — Mapa Interativo em Tempo Real

[![Licença: CC BY-SA 4.0](https://img.shields.io/badge/Dados-CC%20BY--SA%204.0-589632.svg)](https://creativecommons.org/licenses/by-sa/4.0/)
[![Código: MIT](https://img.shields.io/badge/C%C3%B3digo-MIT-93b023.svg)](LICENSE)
[![Comunidade: QGIS Brasil](https://img.shields.io/badge/Comunidade-QGIS%20Brasil-2d5a12.svg)](https://br.qgis.org)

Repositório oficial do painel geográfico e pipeline de dados abertos do **Censo Nacional de Usuários QGIS Brasil**, iniciativa conduzida pela comunidade **QGIS Brasil** em cooperação institucional com a **ABrGeo (OSGeo Brasil)**.

O projeto coleta informações sobre o perfil, distribuição territorial e formas de uso do QGIS no país, processa e anonimiza as respostas em tempo real e exibe os resultados em um mapa interativo aberto à comunidade.

🔗 **Links Rápidos:**
- 📝 **Participe do Censo (Formulário):** [tally.so/r/ArLEON](https://tally.so/r/ArLEON)
- 🌐 **Portal Oficial da Comunidade:** [br.qgis.org](https://br.qgis.org)

---

## 🏗️ Arquitetura e Fluxo de Dados

A solução foi projetada para operar com **custo zero de servidor**, alta disponibilidade e total conformidade com a **Lei Geral de Proteção de Dados (LGPD)**:

```text
┌──────────────┐     ┌─────────────────────┐     ┌────────────────────────┐     ┌─────────────────────────┐
│   Tally.so   │ ──▶ │    Google Sheets    │ ──▶ │  Google Apps Script    │ ──▶ │   WebMap (MapLibre GL)  │
│ (Formulário) │     │ (Planilha Privada)  │     │ (API GeoJSON + LGPD)   │     │   GitHub Pages / Site   │
└──────────────┘     └─────────────────────┘     └────────────────────────┘     └─────────────────────────┘

## Relatório diário

Consulte o [gerador e o histórico de edições](relatorios/README.md) para emitir o relatório a partir da planilha local do Censo.

## Apresentação institucional

Use o [gerador de PDF](apresentacoes/README.md) para montar a apresentação institucional de 15 slides a partir da planilha local. Consulte o [histórico das apresentações](apresentacoes/historico/changelog_apresentacoes.md) para acompanhar as edições.
