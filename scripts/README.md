# Scripts e automações do Censo QGIS Brasil

Este diretório reúne os códigos reproduzíveis de suporte ao painel público, separados dos dados privados mantidos localmente em `arquivo_respostas/` (excluído do Git).

| Pasta | Finalidade |
|---|---|
| [`apps-script/`](apps-script/README.md) | Backend Google Apps Script da API GeoJSON em tempo real e documentação do contrato de dados. |
| [`relatorios/`](relatorios/README.md) | Análise estatística (`analise.py`) e geradores em PDF dos relatórios diários executivos e da prévia pública. |
| [`apresentacoes/`](apresentacoes/README.md) | Gerador em PDF da apresentação institucional de 15 slides, roteiro visual, assets e changelog. |
| [`inep/`](inep/README.md) | Scripts de download e processamento dos microdados do Censo da Educação Superior (INEP). |

## Separação de dados privados

- Planilhas exportadas do Tally/Google Sheets, cruzamentos nominais, microdados brutos do INEP, artes locais e PDFs emitidos ficam em `arquivo_respostas/` (fora do controle de versão).
- Os scripts desta pasta leem entradas privadas e gravam saídas locais em `arquivo_respostas/` por padrão, sem versionar dados pessoais.
