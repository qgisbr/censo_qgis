# Metodologia de Registro de Evidências de Uso do QGIS no Ensino Superior

Este documento define o padrão metodológico do **Censo QGIS Brasil** para registrar, auditar e expandir evidências do uso de QGIS e geotecnologias em Instituições de Ensino Superior (IES), garantindo transparência metodológica e proteção de dados pessoais.

## 1. Separação entre triagem e comprovação

O projeto separa explicitamente três níveis de evidência:

| Status (`status_evidencia`) | Significado | Critério mínimo |
|---|---|---|
| `triagem_nome` | Candidato identificado automaticamente pelo nome do curso nos microdados do INEP. **Não comprova** uso efetivo de QGIS. | Correspondência ao filtro lexical em `gerar_ies_todas_redes.py`. |
| `relato_comunitario_em_verificacao` | Contribuição enviada por docentes, técnicos, estudantes ou comunidade indicando uso de QGIS/geotecnologias, ainda pendente de fonte documental pública verificável. | Descrição estruturada do curso/campus e código IBGE/INEP identificados. |
| `comprovado_documentalmente` | Uso de componente curricular ou software comprovado em documento institucional público verificável. | URL pública (`http://` ou `https://`) para ementa, PPC, horário oficial, página de laboratório ou publicação institucional + data de verificação. |

> **Regra de integridade**: relatos comunitários sem fonte pública anexada **não** são promovidos automaticamente para `comprovado_documentalmente` nem contabilizados como comprovação documental na camada pública até a conferência de fonte verificável.

## 2. Esquema do registro (`dados/evidencias_qgis.json`)

Cada entrada em [`dados/evidencias_qgis.json`](dados/evidencias_qgis.json) segue os campos abaixo:

| Campo | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `id` | `string` | Sim | Identificador único estável (ex.: `ufca-107892-topografia`). |
| `codigo_ies` | `integer \| null` | Não | Código oficial `CO_IES` no INEP. |
| `instituicao` | `string` | Sim | Nome oficial da IES (preferencialmente acompanhado de `sigla`). |
| `sigla` | `string \| null` | Não | Sigla institucional da IES. |
| `campus` | `string` | Sim | Nome do campus ou unidade acadêmica. |
| `codigo_ibge` | `string` | Sim | Código oficial IBGE do município (7 dígitos em texto). |
| `municipio` | `string` | Sim | Nome oficial do município. |
| `uf` | `string` | Sim | Sigla da UF (2 letras maiúsculas). |
| `codigo_curso` | `integer \| null` | Não | Código oficial `CO_CURSO` no INEP. |
| `curso` | `string` | Sim | Nome do curso (e grau, quando relevante). |
| `componente_curricular` | `string` | Sim | Disciplina(s) ou componente(s) associado(s). |
| `obrigatoriedade` | `string` | Sim | `obrigatoria`, `optativa`, `mista` ou `nao_informada`. |
| `uso_confirmado_qgis` | `boolean \| null` | Sim | `true` (QGIS explicitamente mencionado na fonte/relato), `false` ou `null` (disciplina de geotecnologias sem citação explícita ao QGIS na fonte consultada). |
| `laboratorio` | `string \| null` | Não | Nome/descrição do laboratório institucional, quando informado. |
| `qtd_equipamentos` | `integer \| null` | Não | Quantidade total de estações/computadores informada para o laboratório (`null` se não informada). |
| `fonte_institucional` | `object` | Sim | `{ "tipo": "ementa\|ppc\|horario_oficial\|publicacao_institucional\|pagina_laboratorio\|relato_comunitario", "url": "https://... \| null", "observacao": "..." }`. |
| `data_verificacao` | `string` | Sim | Data no formato ISO `AAAA-MM-DD`. |
| `status_evidencia` | `string` | Sim | `comprovado_documentalmente` ou `relato_comunitario_em_verificacao`. |

## 3. Como contribuir com novas evidências

Docentes, estudantes, técnicos e membros da comunidade podem enviar atualizações por **Issue** ou **Pull Request** no repositório `qgisbr/censo_qgis` informando:

1. Instituição, sigla, campus e município/UF.
2. Curso e componente curricular (obrigatório ou optativo).
3. Se há uso explícito de QGIS e, quando aplicável, nome do laboratório e número aproximado de equipamentos.
4. **Link institucional público** (ementa, PPC, página do curso/laboratório ou publicação oficial).

### Privacidade e LGPD

- **Nunca incluir** nomes pessoais de professores/alunos sem caráter público institucional, e-mails pessoais, telefones, WhatsApp ou CPFs no arquivo versionado.
- Usar exclusivamente portais e páginas institucionais públicas.

## 4. Validação automatizada

Antes de versionar novas entradas em `dados/evidencias_qgis.json`, execute:

```bash
python3 scripts/inep/validar_evidencias.py
```

O validador verifica todos os campos obrigatórios, códigos IBGE de 7 dígitos, exigência de URL `http(s)://` para registros `comprovado_documentalmente` e ausência de contatos pessoais indevidos.
