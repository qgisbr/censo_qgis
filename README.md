# 🗺️ Censo de Usuários QGIS Brasil — Mapa Interativo em Tempo Real

[![Licença: CC BY-SA 4.0](https://img.shields.io/badge/Dados-CC%20BY--SA%204.0-589632.svg)](https://creativecommons.org/licenses/by-sa/4.0/)
[![Código: MIT](https://img.shields.io/badge/C%C3%B3digo-MIT-93b023.svg)](LICENSE)
[![Comunidade: QGIS Brasil](https://img.shields.io/badge/Comunidade-QGIS%20Brasil-2d5a12.svg)](https://br.qgis.org)

Repositório oficial do painel geográfico e pipeline de dados abertos do **Censo Nacional de Usuários QGIS Brasil**, iniciativa conduzida pela comunidade **QGIS Brasil** em cooperação institucional com a **ABrGeo (OSGeo Brasil)**.

O projeto coleta informações sobre o perfil, distribuição territorial e formas de uso do QGIS no país, processa e anonimiza as respostas em tempo real e exibe os resultados em um mapa interativo aberto à comunidade.

- [Abrir o mapa interativo do Censo](https://qgisbr.github.io/censo_qgis/index.html)
- [Responder ao Censo](https://tally.so/r/ArLEON)
- [Conhecer a comunidade QGIS Brasil](https://br.qgis.org)

## Funcionalidades

| Recurso | O que o painel oferece |
|---|---|
| Mapa de respostas | Círculos proporcionais, mapa de calor, densidade por UF e respostas por cidade. As camadas podem ser combinadas. |
| Navegação cartográfica | Busca por município, escolha do mapa base, geolocalização e limites do IBGE. Os limites municipais são ativados automaticamente acima do zoom 6, com controle manual. |
| Indicadores e filtros | Rankings de UFs e municípios, participação territorial, sistemas operacionais e áreas temáticas. O painel acompanha o recorte selecionado. |
| Metas do Censo | Acompanhamento das metas de respostas e de municípios alcançados, com referência à edição de 2014. |
| Ensino Superior (IES 2025) | Camada complementar com instituições, cursos, matrículas e sites disponíveis. Há filtros por rede, situação do curso, modalidade e evidência curricular. O relatório **IES × Censo** cruza a oferta de cursos com a cobertura do Censo e exporta o recorte em CSV. |
| Compartilhamento | Convites personalizados por município, UF ou Brasil, com atalhos para WhatsApp, LinkedIn e X. Os links territoriais abrem o recorte correspondente no mapa. |
| Exportação | Dados nacionais agregados em CSV e GeoJSON, além do mapa e da legenda em PNG. |
| Histórico e privacidade | [Mapa da edição de 2014](https://qgisbr.github.io/censo_qgis/censo_2014.html) e [política de privacidade do Censo](https://qgisbr.github.io/censo_qgis/privacidade.html). |

## Como replicar a experiência

Use o **Modelo de Pesquisa Territorial** para criar uma pesquisa por município voltada à sua comunidade, evento ou projeto. O repositório inclui uma demonstração com dados fictícios e tutoriais para definir a cobertura, gerar o formulário no Tally, georreferenciar as respostas com Google Sheets e Apps Script e publicar o mapa no GitHub Pages. [Acessar o repositório modelo](https://github.com/narceliodesa/censo-territorial-modelo)

## Arquitetura e fluxo de dados

```text
┌──────────────┐     ┌─────────────────────┐     ┌────────────────────────┐     ┌─────────────────────────┐
│   Tally.so   │ ──▶ │    Google Sheets    │ ──▶ │  Google Apps Script    │ ──▶ │   WebMap (MapLibre GL)  │
│ (Formulário) │     │ (Planilha Privada)  │     │ (API GeoJSON + LGPD)   │     │   GitHub Pages / Site   │
└──────────────┘     └─────────────────────┘     └────────────────────────┘     └─────────────────────────┘
```

1. O Tally recebe as respostas e as envia a uma planilha privada no Google Sheets.
2. O Google Apps Script processa os registros e disponibiliza contagens agregadas em uma API GeoJSON.
3. O mapa, publicado no GitHub Pages e construído com MapLibre GL JS, consulta a API e atualiza os indicadores periodicamente.

## Estrutura do repositório

- **Raiz**: arquivos públicos do painel web publicados pelo GitHub Pages (`index.html`, `ies.js`, `censo_2014.html`, `privacidade.html`, `obrigado.html` e bases GeoJSON agregadas).
- **[`scripts/`](scripts/README.md)**: códigos reproduzíveis de suporte — backend Google Apps Script (`scripts/apps-script/`), geração de relatórios (`scripts/relatorios/`), apresentações institucionais (`scripts/apresentacoes/`) e processamento INEP (`scripts/inep/`).
- **`arquivo_respostas/`** *(privado, ignorado pelo Git)*: planilhas individuais, cruzamentos nominais, microdados brutos e PDFs gerados localmente, mantidos fora do repositório público em conformidade com a política de privacidade.
