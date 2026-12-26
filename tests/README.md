# Testes de regressão — Censo QGIS Brasil

Suíte local sem dependências externas adicionais (usa o runner nativo `node --test` do Node.js e `unittest` do Python) e baseada exclusivamente em fixtures sintéticas (`tests/fixtures/`), sem acessar planilhas privadas de `arquivo_respostas/`.

## Como executar

Na raiz do repositório:

```bash
bash tests/run_tests.sh
```

Ou separadamente:

```bash
node --test tests/*.test.mjs
python3 -m unittest discover -s tests -p "test_*.py" -v
```

## Cobertura atual

- [`test_censo_panel.test.mjs`](test_censo_panel.test.mjs): contrato GeoJSON do painel, tratamento de falhas da API (`carregarDados`), metas (`METAS_CENSO`, `progressoMeta`, `resumoMetas`), busca (`normalizarBusca`), exportação CSV/GeoJSON e compartilhamento territorial por URL (`?uf=`, `?mun=`).
- [`test_ies.test.mjs`](test_ies.test.mjs): normalização da base IES (`ies_detalhes` como JSON string e array), validação de códigos IBGE de 7 dígitos, preservação de matrículas `null` ≠ `0`, filtros de situação/modalidade/evidência/redes, cruzamento IES × Censo e proteção anti-fórmula na exportação CSV.
- [`test_apps_script.test.mjs`](test_apps_script.test.mjs): execução de `doGet()` em [`scripts/apps-script/Code.gs`](../scripts/apps-script/Code.gs) validando contrato GeoJSON, normalizações e resposta de erro.
- [`test_python_scripts.py`](test_python_scripts.py): apuração de consentimento LGPD, duplicidade de `Submission ID`, fuso horário de Fortaleza e desempate alfabético em `analise.py`; validação de códigos IBGE e filtro `CURSOS_QGIS` em `gerar_ies_qgis_brasil.py`.
