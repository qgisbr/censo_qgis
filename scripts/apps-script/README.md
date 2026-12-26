# Backend Google Apps Script — Censo QGIS Brasil

Cópia de referência do backend original recuperada no passo **7.4** do plano de continuidade ([`Code.gs`](Code.gs)). O script é vinculado diretamente à planilha privada (`SpreadsheetApp.getActiveSpreadsheet()`) e não contém chaves de API, IDs de planilha ou dados pessoais.

## Estrutura de abas e leitura

- **`ABA_PRINCIPAL = 'respostas'`**: aba processada por padrão.
- **`ABA_LEGADA = 'arquivo'`**: ignorada enquanto `INCLUIR_ABA_LEGADA = false`.
- O mapeamento de colunas é dinâmico por regex sobre o cabeçalho da linha 1:
  - `Estado (UF) onde reside`
  - `Município (XX)` (27 colunas, `AC`..`TO`)
  - `Há quanto tempo usa o QGIS?`
  - `Em qual área temática você aplica o QGIS com mais frequência?` (resumo + colunas booleanas `(opção)`, ignorando `Outro`/`Outra`)
  - `Qual é o seu principal vínculo de trabalho ou estudo atual?`
  - `Em qual sistema operacional você usa o QGIS?` (resumo + colunas booleanas `(opção)`, ignorando `Outro`/`Outra`)

## Regras de agregação e georreferenciamento

- **Seleção de registros**: inclui todas as linhas com `UF` preenchida, algum campo `Município (XX)` preenchido e correspondência na tabela de coordenadas por chave normalizada `UF-MUNICIPIO` (sem acentos, maiúsculas).
- **Mínimo de publicação**: `1` resposta por município (sem corte mínimo).
- **Normalização de SO**: `Linux*` → `Linux`, `Windows*` → `Windows`, `macOS*` → `macOS`; demais valores são preservados como texto (deduplicados por linha).
- **Coordenadas (`obterCoordenadasIBGE`)**:
  1. Consulta `https://servicodados.ibge.gov.br/api/v1/localidades/municipios` para obter `id` (7 dígitos), `nome` e `UF`.
  2. Consulta `https://raw.githubusercontent.com/kelvins/municipios-brasileiros/main/json/municipios.json` e faz o cruzamento pelo código IBGE de 7 dígitos para obter `latitude` e `longitude` (`EPSG:4326`).
  3. Tenta salvar no `CacheService` (`ibge_sedes_v4`, TTL 6 h) apenas se o JSON tiver menos de `95.000` bytes.

## Contrato GeoJSON retornado por `doGet(e)`

Em sucesso, retorna `application/json` no formato:

```json
{
  "type": "FeatureCollection",
  "metadata": {
    "total_respostas": 1773,
    "total_municipios": 564,
    "total_ufs": 27,
    "por_uf": { "SP": 244 },
    "sistema_operacional": { "Windows": 1683, "Linux": 223 },
    "areas_tematicas": { "Acadêmico": 500 },
    "vinculos": { "Universidade (Estudante ou Docente)": 400 },
    "tempo_uso": { "De 3 a 5 anos": 350 },
    "atualizado_em": "2026-12-26T00:00:00.000Z"
  },
  "features": [
    {
      "type": "Feature",
      "geometry": { "type": "Point", "coordinates": [-38.54, -3.73] },
      "properties": {
        "cd_mun": "2304400",
        "nm_mun": "Fortaleza",
        "uf": "CE",
        "total_usuarios": 70,
        "top_areas": "Área A (30); Área B (20); Área C (10)",
        "top_setor": "Setor A (25); Setor B (15)",
        "top_so": "Windows (65); Linux (10); macOS (3)"
      }
    }
  ]
}
```

- `top_areas` e `top_so`: até **3** categorias ordenadas por frequência decrescente (`"Não informado"` quando vazio).
- `top_setor`: até **2** categorias ordenadas por frequência decrescente (`"Não informado"` quando vazio).
- Em erro capturado no `try/catch`, retorna `{ "erro": "<mensagem>" }`.

## Procedimento de implantação / restauração

1. Abrir a planilha privada `respostas_censo_2026` no Google Sheets (com a aba `respostas` alimentada pelo Tally).
2. Acessar **Extensões → Apps Script** e colar o conteúdo de `Code.gs`.
3. Salvar e clicar em **Implantar → Nova implantação → App da Web**:
   - **Executar como**: proprietário da planilha (conta responsável).
   - **Quem pode acessar**: `Qualquer pessoa` (para leitura pública da API agregada pelo frontend estático).
4. Autorizar as permissões solicitadas (`SpreadsheetApp`, `UrlFetchApp`, `CacheService`).
5. Copiar a URL `/exec` gerada e atualizar `API_URL` em `index.html` apenas se for criada uma nova implantação.

## Pontos técnicos identificados na auditoria do código

1. **Consentimento e duplicidade vs. `relatorios/analise.py`**:
   - Diferentemente de `relatorios/analise.py` (que filtra explicitamente a coluna de consentimento LGPD `=== True` e valida unicidade de `Submission ID`), o Apps Script atual **não filtra explicitamente pela coluna de consentimento nem deduplica por `Submission ID`** — assume que o formulário Tally só envia respostas com consentimento obrigatório e sem duplicatas. Se houver linhas sem consentimento na aba `respostas`, haverá divergência entre o mapa ao vivo e os relatórios PDF.
2. **Seleção da coluna de município**:
   - O loop percorre todas as 27 colunas `Município (XX)` e pega o **primeiro** valor não vazio, sem validar se a coluna corresponde à `UF` selecionada na linha. Se um respondente trocar de UF no formulário e algum valor anterior persistir, pode ocorrer descasamento com a chave `UF-MUNICIPIO` (fazendo a linha ser descartada em `if (!geo) continue`).
3. **Cache de coordenadas ineficaz (`< 95.000` bytes) e fragilidade ao IBGE**:
   - O objeto JSON dos 5.570 municípios ultrapassa com folga o limite de 95 KB do `CacheService`, portanto `cache.put('ibge_sedes_v4', ...)` nunca grava. Como consequência, toda requisição `doGet()` faz dois `UrlFetchApp.fetch` externos (latência observada ~4 s) e falhará com erro de `JSON.parse` sempre que a API do IBGE retornar HTTP `503` (HTML). Uma melhoria futura natural é ler as coordenadas da própria aba `IBGE_Municipios` da planilha ou particionar/armazenar em cache por UF.
4. **Sem alteração aplicada ainda**:
   - `Code.gs` foi preservado exatamente como está em produção para fins de backup e documentação (passo **7.4**). Qualquer ajuste acima deve ser aprovado antes de reimplantar no Google Apps Script.
