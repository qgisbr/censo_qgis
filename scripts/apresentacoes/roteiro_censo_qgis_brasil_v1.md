# Censo de Usuários QGIS Brasil
## Roteiro institucional para eventos · 15 slides · v1

**Recorte dos dados** · 08/12/2026, às 17h56, horário de Fortaleza. A apuração usa 792 envios com consentimento na aba `respostas` de `arquivo_respostas/respostas_censo_2026.xlsx`, um por ID de envio. A aba `arquivo` contém cinco registros históricos excluídos. Trata-se de um retrato parcial de quem respondeu ao Censo.

**Campos do evento** · `{EVENTO}`, `{DATA_EVENTO}` e `{APRESENTADOR}` a preencher para a sessão. Sugestão de apresentador para as sessões conduzidas por ele: Narcélio de Sá, da comunidade QGIS Brasil. O rodapé usa a data do recorte, distinta da data do evento.

**Em todos os slides** · Proporção 16:9, fundo branco, títulos em #2c3e50, verde #93B023 como destaque, blocos em #f4f4f4, branco #FFFFFF e a mesma tipografia sans-serif. Numeração discreta `X / 15` no canto inferior esquerdo, rodapé central `Censo QGIS Brasil · 08/12/2026 · Comunidade QGIS Brasil em cooperação com OSGeo` e logos oficiais QGIS Brasil + OSGeo no canto inferior direito. O texto para copiar aparece em blocos próprios. Rótulos, eixos e legendas integram o visual.

---

### ──────────── SLIDE 1 — CENSO QGIS BRASIL ────────────

**Layout** · Título alinhado à esquerda em dois terços da tela. Silhueta leve do Brasil à direita e faixa verde de 6 px na base. Logos no rodapé padrão.

**Texto exato**

```text
CENSO QGIS BRASIL
Quem somos, onde estamos, para onde vamos
{EVENTO} · {DATA_EVENTO}
{APRESENTADOR} · Comunidade QGIS Brasil
```

**Visual** · Silhueta neutra, em #f4f4f4, sem valores nem escala. Use o contorno da malha do IBGE descrita no guia. Montagem em PowerPoint ou Canva.

**Fala** · Olá, sou {APRESENTADOR}, da comunidade QGIS Brasil. Hoje vou apresentar um primeiro retrato de quem respondeu ao Censo, onde essas pessoas estão e como querem participar. Essas respostas ajudam a orientar o trabalho da comunidade.

### ──────────── SLIDE 2 — O QUE É O CENSO ────────────

**Layout** · Três linhas à esquerda, com uma área livre para o número e um ícone fino de formulário à direita.

**Texto exato**

```text
O QUE É O CENSO
Uma escuta da comunidade QGIS no Brasil.
Mapeamos quem usa o QGIS, onde e para quê.
As respostas orientam ações e encontros.
792 respostas
```

**Visual** · Um indicador em verde a 76 pt com rótulo em cinza-escuro. Sem eixos. Insight: o recorte reúne 792 envios válidos. Montagem em PowerPoint.

**Fala** · A comunidade QGIS Brasil realiza o Censo em cooperação com a OSGeo para conhecer melhor seu público. Nesta edição do roteiro, analisamos 792 envios registrados até 8 de dezembro, às 17h56, no horário de Fortaleza. Os resultados descrevem as pessoas que participaram da coleta até esse momento.

### ──────────── SLIDE 3 — NÚMEROS QUE FALAM ────────────

**Layout** · Três cartões lado a lado e uma faixa horizontal menor logo abaixo para a variação do ritmo. Ícones finos de pessoas, mapa, pin e linha de tendência.

**Texto exato**

```text
NÚMEROS QUE FALAM
792 respostas
290 municípios
26 de 27 UFs
−46,4% nas últimas 24h
```

**Visual** · Painel de indicadores, sem eixos. Três números em #93B023 a 66–72 pt sobre branco. Faixa de variação em #f4f4f4, com número em #2c3e50 a 28–34 pt. Insight: a coleta chegou a 26 UFs, enquanto o ritmo de respostas caiu na janela mais recente. Montagem em PowerPoint.

**Fala** · O Censo já alcançou 290 municípios e 26 das 27 unidades da Federação, incluindo o Distrito Federal. Foram 244 envios nas últimas 24 horas do recorte, frente a 455 nas 24 horas anteriores. Essa diferença representa uma queda de 46,4% no volume de novos envios.

### ──────────── SLIDE 4 — EVOLUÇÃO DO CENSO ────────────

**Layout** · Linha acumulada em dois terços do slide, com a média diária em destaque à direita. Marque o pico de novos envios junto ao ponto de 7 de dezembro.

**Texto exato**

```text
EVOLUÇÃO DO CENSO
408 respostas em 07/12, o dia de maior volume
308,5 respostas por dia completo
```

**Gráfico** · Linha “Respostas acumuladas”. X = 05/12, 06/12, 07/12, 08/12. Y = acumulado, de 0 a 800. Pontos = 5, 214, 622 e 792. Novos envios por data = 5, 209, 408 e 170. Linha em #93B023, grade #f4f4f4, texto #2c3e50. Marque 05/12 e 08/12 como parciais. Insight: 07/12 teve o maior volume diário, e a média de 308,5 usa os dois dias completos, 06/12 e 07/12. Gere no Excel ou em Python com Matplotlib.

**Fala** · A linha soma as respostas ao longo do tempo. O maior avanço diário ocorreu em 7 de dezembro, com 408 novos envios. Os únicos dias completos no recorte são 6 e 7 de dezembro, e deles vem a média de 308,5. A base registra os horários de envio, sem informação sobre qual divulgação motivou cada participação.

### ──────────── SLIDE 5 — ONDE ESTAMOS ────────────

**Layout** · Mapa coroplético em dois terços da tela e coluna de três números com as siglas das UFs líderes. Inclua uma escala simples sob o mapa.

**Texto exato**

```text
ONDE ESTAMOS
Respostas por UF
94 · SP
82 · CE
66 · ES
```

**Gráfico** · Coroplético “Respostas por UF”. Sem eixos, unidade de análise = UF. Use #f4f4f4 para zero, #E8EFBD para 1–20, #C8DA74 para 21–40, #93B023 para 41–60, #738A1C para 61–80 e #536717 para 81 ou mais. Mantenha as mesmas classes nas próximas edições. Rótulos numéricos nas três chamadas em #93B023. As contagens de SP, CE e ES são as mais altas. Monte no Datawrapper ou QGIS com a malha de UFs do IBGE e a tabela abaixo.

| UF | Respostas | UF | Respostas | UF | Respostas |
| --- | ---: | --- | ---: | --- | ---: |
| AC | 5 | MA | 13 | RJ | 39 |
| AL | 15 | MG | 64 | RN | 18 |
| AM | 28 | MS | 17 | RO | 11 |
| AP | 0 | MT | 19 | RR | 3 |
| BA | 47 | PA | 54 | RS | 37 |
| CE | 82 | PB | 10 | SC | 31 |
| DF | 30 | PE | 21 | SE | 13 |
| ES | 66 | PI | 11 | SP | 94 |
| GO | 23 | PR | 34 | TO | 7 |

**Fala** · São Paulo registrou 94 respostas, seguido do Ceará, com 82, e do Espírito Santo, com 66. O Amapá ainda não registrou envios neste recorte. Como o mapa usa contagens absolutas, as cores indicam a participação na pesquisa por UF.

### ──────────── SLIDE 6 — DISTRIBUIÇÃO REGIONAL ────────────

**Layout** · Rosca com rótulos externos e um destaque de 72 pt à direita. Dê mais espaço aos nomes das regiões que às linhas de chamada.

**Texto exato**

```text
DISTRIBUIÇÃO REGIONAL
33,2%
das respostas vieram do Sudeste
```

**Gráfico** · Rosca “Participação por região”, sem eixos. Rótulos diretos por região e percentual: Sudeste 263 (33,2%), Nordeste 230 (29,0%), Norte 108 (13,6%), Sul 102 (12,9%) e Centro-Oeste 89 (11,2%). Sudeste em #93B023, Nordeste em #536717 e demais fatias em cinzas distintos. Trace separadores brancos e use rótulos em #2c3e50. Insight: o Sudeste reúne cerca de um terço dos envios, seguido do Nordeste. Gere no Excel ou Flourish.

**Fala** · A distribuição regional ajuda a enxergar o que o ranking de estados esconde. O Sudeste concentra 33,2% das respostas, e o Nordeste responde por 29,0%. As cinco regiões estão presentes no recorte, e os percentuais publicados podem somar 99,9% por arredondamento.

### ──────────── SLIDE 7 — QUEM SOMOS ────────────

**Layout** · Barras horizontais no centro, com pictogramas pequenos junto aos nomes das áreas. Use folha, edifícios, graduação, trigo e caminhão. Uma silhueta discreta pode ocupar o espaço à direita, sem competir com o gráfico.

**Texto exato**

```text
QUEM SOMOS
As cinco áreas de atuação mais citadas
Meio ambiente lidera com 561 marcações
```

**Gráfico** · Barras horizontais “Áreas de atuação”. X = número de marcações, iniciando em zero. Y = áreas em ordem decrescente: Meio Ambiente e Recursos Naturais 561, Planejamento Urbano e Gestão Territorial 414, Educação e Pesquisa 245, Agricultura e Agronegócio 177 e Infraestrutura, Logística e Transportes 112. Primeira barra #93B023, demais em cinza, números nas pontas. Insight: meio ambiente e planejamento territorial são as duas áreas mais marcadas. Gere no Excel ou Matplotlib.

**Fala** · Meio ambiente é a área mais citada, com 561 marcações, e planejamento urbano e gestão territorial vêm em seguida, com 414. Educação e pesquisa aparecem em terceiro. A pergunta permitia marcar várias áreas, por isso uma pessoa pode contribuir para mais de uma barra.

### ──────────── SLIDE 8 — VÍNCULO INSTITUCIONAL ────────────

**Layout** · Rosca à esquerda, com lista compacta ligada ao gráfico, e chamada de 70 pt à direita. Separe os rótulos das fatias pequenas com linhas-guia.

**Texto exato**

```text
VÍNCULO INSTITUCIONAL
65,0%
em órgãos públicos ou universidades
```

**Gráfico** · Rosca “Vínculo principal”, sem eixos. Órgão Público 277 (35,0%), Universidade 238 (30,1%), Empresa Privada 180 (22,7%), Autônomo/Consultor 55 (6,9%), Outro 35 (4,4%), ONG/Terceiro Setor 6 (0,8%) e Estudante 1 (0,1%). Use #93B023 para Órgão Público, verde-escuro para Universidade e cinzas para os demais. Rótulos externos com categoria e percentual. Insight: órgão público e universidade, juntos, representam 515 de 792 respostas, ou 65,0% calculados sobre os totais. Gere no Excel ou no Flourish.

**Fala** · Órgão público é o vínculo principal mais declarado, seguido de universidade e empresa privada. Somados, órgão público e universidade reúnem 515 respostas. A opção Universidade inclui estudantes e docentes que escolheram esse vínculo, enquanto Estudante corresponde à categoria própria da tabulação.

### ──────────── SLIDE 9 — SISTEMA OPERACIONAL ────────────

**Layout** · Três barras horizontais com os ícones de Windows, Linux e macOS, eixo fixo de 0 a 100% e rótulos ao final das barras.

**Texto exato**

```text
SISTEMA OPERACIONAL
Windows lidera · Linux aparece em 12,9% das respostas
Seleção múltipla
```

**Gráfico** · Barras “Sistemas usados com QGIS”. X = percentual sobre 792 respostas, de 0 a 100%. Y = Windows 756 (95,5%), Linux 102 (12,9%) e macOS 36 (4,5%). Windows em #93B023, demais em cinza. Rótulos com percentual, incluindo vírgula decimal. Registre “Outro” em nota: 1 resposta (0,1%). Insight: Windows está presente na grande maioria dos envios. Gere no Excel ou Canva.

**Fala** · Windows aparece em 95,5% das respostas, e 102 pessoas indicaram uso de Linux. Como era possível marcar mais de um sistema, os percentuais podem ultrapassar 100% quando somados. A pergunta mede o uso de plataformas e, isoladamente, não mede o nível de experiência técnica dos respondentes.

### ──────────── SLIDE 10 — TEMPO DE USO DO QGIS ────────────

**Layout** · Barras em ordem de experiência, com chamada lateral de 70 pt. Um rótulo curto em cinza acomoda a categoria de quem ainda não usa.

**Texto exato**

```text
TEMPO DE USO DO QGIS
20,2%
nas duas faixas de entrada
```

**Gráfico** · Barras “Experiência declarada”. X = percentual de respondentes, a partir de zero. Y = Iniciante (<1 ano) 63 (8,0%), 1 a 2 anos 97 (12,2%), 3 a 5 anos 219 (27,7%), 5 a 10 anos 229 (28,9%), mais de 10 anos 181 (22,9%) e Ainda não usa 3 (0,4%). Use #93B023 nas duas primeiras barras e cinza nas demais. Insight: 160 respondentes estão nas duas primeiras faixas, ou 20,2% do total. Gere no Excel ou Matplotlib.

**Fala** · A faixa mais numerosa é a de cinco a dez anos de uso. Ao mesmo tempo, 160 pessoas estão nas duas primeiras faixas, um público relevante para materiais de entrada. A opção do formulário é “De 1 a 2 anos”, e foi esse o intervalo usado no gráfico.

### ──────────── SLIDE 11 — ENGAJAMENTO ────────────

**Layout** · Três barras alinhadas à esquerda e um cartão grande à direita para o potencial imediato de voluntariado.

**Texto exato**

```text
ENGAJAMENTO
399
interessados em organizar eventos com contato autorizado
```

**Gráfico** · Barras “Interesse em colaborar”. X = percentual de respostas válidas por pergunta, de 0 a 100%. Y = ajudar em eventos 57,8% (446/771), associar-se 36,8% (287/780), doar ou adquirir produtos 54,0% (424/785). Primeira barra #93B023, demais em cinza. Rótulos visíveis em percentual, bases nas notas. Insight: entre os interessados em organizar eventos, 399 autorizaram contato por e-mail. Gere no Excel ou no Flourish.

**Fala** · Ajudar a organizar eventos foi a opção com maior percentual de respostas afirmativas entre as três mostradas. Das 446 pessoas interessadas, 399 autorizaram contato por e-mail. Os percentuais usam o total de respostas válidas de cada pergunta. Na opção de doação ou compra, cada pessoa foi contada uma vez, inclusive se manifestou interesse pelas duas formas de apoio.

### ──────────── SLIDE 12 — O QUE A COMUNIDADE DIZ ────────────

**Layout** · Nuvem de palavras à esquerda. À direita, três linhas de síntese e um cartão cinza-claro com trecho de uma resposta anônima.

**Texto exato**

```text
O QUE A COMUNIDADE DIZ
Positivo · QGIS útil no trabalho
Construtivo · Encontros, oficinas e cursos
Crítico · Canais difíceis de encontrar
“Já consegui excelentes resultados com o software.”
```

**Visual** · Nuvem “Termos mais citados”, sem eixos. Use as dez frequências: qgis (23), comunidade (13), evento (8), ferramenta (7), software (7), brasil (5), função (4), geoprocessamento (4), parabéns (4), plugin (4). Escale o tamanho pela frequência, com #93B023 nos três primeiros termos e #2c3e50 nos demais. Monte no Flourish ou no Canva, mantendo a escrita horizontal. Insight: comunidade e eventos aparecem entre os termos mais frequentes.

**Fala** · A leitura dos 88 comentários reúne elogios à utilidade do QGIS, pedidos por encontros e oficinas e relatos de dificuldade para localizar canais da comunidade. Também aparecem sugestões de cursos acessíveis e críticas a aspectos da interface. A nuvem resume frequência de termos, e os três tópicos são uma síntese qualitativa da primeira edição.

### ──────────── SLIDE 13 — ONDE NOS ENCONTRAR ────────────

**Layout** · Três barras com pin pequeno junto à cidade e uma chamada de agenda na parte inferior. Use os nomes escritos por extenso.

**Texto exato**

```text
ONDE NOS ENCONTRAR
Cidades mais sugeridas para encontros
Agenda regional · acompanhe os canais da comunidade
```

**Gráfico** · Barras “Sugestões de cidade”. X = menções, iniciando em zero. Y = Fortaleza/CE 76, São Paulo/SP 62 e Vitória/ES 46. Fortaleza em #93B023, demais em cinza, números nas pontas. Insight: Fortaleza lidera as sugestões de sede. Gere no Excel ou Canva. Inclua um próximo encontro somente quando houver data e local confirmados em fonte oficial.

**Fala** · Fortaleza foi a cidade mais sugerida, seguida de São Paulo e Vitória. Uma mesma resposta podia mencionar mais de uma cidade. As sugestões ajudam a planejar futuros encontros, e as datas confirmadas serão divulgadas nos canais da comunidade.

### ──────────── SLIDE 14 — CONCLUSÕES ────────────

**Layout** · Três blocos largos em cinza-claro, com ícones de verificação, ação e colaboração. Use uma linha de texto por bloco, com o título em negrito.

**Texto exato**

```text
CONCLUSÕES
O que aprendemos · O Censo alcançou 26 UFs.
O que vamos fazer · Reforçar a divulgação no Amapá e em Roraima.
Como participar · Responda, compartilhe e ajude a organizar encontros.
```

**Visual** · Três blocos de síntese, sem eixos. Ícones finos em #93B023, texto em #2c3e50 e fundos #f4f4f4. Insight: o próximo esforço de divulgação pode priorizar localidades com participação baixa. Montagem em PowerPoint ou Canva.

**Fala** · A pesquisa alcançou quase todas as UFs e já aponta caminhos para mobilização. Nossa proposta é reforçar a divulgação no Amapá, que ainda não tem envios, e em Roraima, com três respostas. Quem puder ajudar pode compartilhar o formulário com redes locais ou colaborar na organização de encontros.

### ──────────── SLIDE 15 — FAÇA PARTE DO CENSO QGIS BRASIL ────────────

**Layout** · CTA à esquerda, QR Code grande à direita e logos no rodapé padrão. Deixe a URL do formulário visível para quem estiver acompanhando à distância.

**Texto exato**

```text
FAÇA PARTE DO CENSO QGIS BRASIL
Responda pelo QR Code ou em tally.so/r/ArLEON
Associe-se · Voluntarie-se · Compartilhe
qgisbrasil.org · YouTube @QGISBrasil · LinkedIn /company/qgisbrasil
Obrigado!
```

**Visual** · QR Code sugerido para `https://tally.so/r/ArLEON`, em preto sobre branco e com margem livre de quatro módulos. Dê ao código cerca de um quinto da largura do slide. Gere o QR no Canva ou em Python e insira em alta resolução. O destino consta no README e no botão de participação do painel do projeto.

**Fala** · Aponte a câmera para o código ou abra o endereço do formulário. Compartilhe o Censo com colegas, grupos de estudo e redes de geotecnologias. Obrigado por ajudar a comunidade QGIS Brasil a conhecer melhor quem usa o software no país.

---

## 🛠️ GUIA DE MONTAGEM

**Ferramenta recomendada** · PowerPoint com um Mestre de Slides para controlar posições, fontes, logo e rodapé. Google Slides e Canva também funcionam com o mesmo grid. Monte os gráficos simples no Excel ou Matplotlib, a rosca no Excel ou Flourish e o mapa no QGIS ou Datawrapper. Exporte gráficos em SVG quando a ferramenta aceitar ou em PNG com pelo menos 1.600 px de largura. Use sempre dados agregados nos gráficos externos.

| Papel | HEX | Aplicação |
| --- | --- | --- |
| Verde QGIS | `#93B023` | Números de 60–80 pt, primeira série, faixas e ícones |
| Cinza-escuro | `#2c3e50` | Títulos, rótulos, texto e eixos |
| Cinza-claro | `#f4f4f4` | Cartões, grades e categoria zero no mapa |
| Branco | `#FFFFFF` | Fundo, separadores e elementos grandes sobre verde |
| Apoio cartográfico e séries | `#E8EFBD`, `#C8DA74`, `#738A1C`, `#536717` | Rampa do mapa e distinção de séries |
| Cinzas de dados | `#62717F`, `#909BA6`, `#ABB5BD`, `#C1CAD0`, `#D7DEE2` | Barras secundárias e fatias, sempre com rótulo |

**Tipografia e grid** · Montserrat Semibold para títulos de 42–52 pt e números de 60–80 pt. Open Sans para legendas e corpo, com Arial como alternativa. Use 24–30 pt nas chamadas, 16–20 pt nos rótulos do gráfico e 12–14 pt no rodapé. Reserve margens laterais de aproximadamente 5% e dê a cada gráfico uma área que comporte seus rótulos. Use cinza-escuro para texto pequeno sobre fundo claro. Reserve o branco sobre verde para letras grandes e elementos gráficos.

**Ícones** · Use uma única família visual. No Font Awesome, procure map, globe, location-dot, users, gear e heart. No Flaticon, escolha uma coleção linear com os mesmos símbolos e confira a atribuição aplicável. Para os gráficos, use pictogramas de área de atuação e sistema operacional com peso visual equivalente.

**Logos e QR Code** · Use o logo local `arquivo_respostas/artes_censo/logo_oficial_qgis_brasil.png`. Obtenha a versão oficial do logo OSGeo do capítulo brasileiro em SVG e mantenha a assinatura e a área de proteção originais. Alinhe ambos pela altura visual e use fundo branco. Para o QR, use a URL do formulário indicada no slide 15 e teste antes do evento. [OSGeo Brasil](https://osgeobrasil.org.br/) · [Logo OSGeo Brasil](https://osgeobrasil.org.br/images/OSGEO_Brasil.svg)

**Checklist antes de apresentar**

- [ ] Preencher nome e data do evento, apresentador e data da base no rodapé.
- [ ] Reconciliar mapa, cartões e roscas com o total do recorte. Conferir denominadores, arredondamentos e perguntas de seleção múltipla.
- [ ] Identificar datas parciais e a janela de 24 horas. Vincular um pico a uma ação de divulgação somente com evidência.
- [ ] Confirmar que as conclusões e propostas correspondem ao recorte. Revisar a citação anônima, as datas de encontros e os links.
- [ ] Conferir limite de seis linhas de texto editorial, área livre nos cantos, logos, numeração e leitura em projeção. Rotular a informação que também é comunicada por cor.
- [ ] Testar QR e URL no celular e no PDF. Conferir a versão exportada em 16:9 e registrar a edição no changelog.

---

## 🗂️ WORKSPACE E REUTILIZAÇÃO

Estrutura de referência para as próximas edições. A tabela registra os arquivos existentes e os destinos previstos para quando a apresentação for montada.

| Caminho em `/censo_qgis_brasil/` | Conteúdo desta edição ou uso previsto |
| --- | --- |
| `dados/censo_bruto_{AAAA-MM-DD}.csv` ou `.xlsx` | Recorte de 08/12/2026 em `arquivo_respostas/respostas_censo_2026.xlsx` no projeto atual. A base bruta permanece na área privada. |
| `apresentacoes/templates/template_mestre.pptx` | O PDF usa o mestre implementado em `scripts/apresentacoes/gerar_apresentacao.py`. Este roteiro documenta a sequência e os critérios de montagem em outras ferramentas. |
| `apresentacoes/geradas/apresentacao_censo_{EVENTO}_{AAAA-MM-DD}.pdf` | A v1 está em `arquivo_respostas/apresentacoes/geradas/apresentacao_censo_institucional_2026-12-08_v1.pdf`. Capa institucional, com evento a definir. |
| `apresentacoes/graficos/{tipo}_{AAAA-MM-DD}.png` | Destino para a linha, o mapa, as roscas, as barras e a nuvem. Se houver várias imagens do mesmo tipo, use `{tipo}_{tema}_{AAAA-MM-DD}.png`. |
| `relatorios_diarios/relatorio_censo_{AAAA-MM-DD}.pdf` | Referência disponível em `arquivo_respostas/relatorios/historico/2026-12-08_relatorio_diario_censo_qgis_brasil_ed01_v2.pdf`. |
| `assets/logos/qgis_brasil.png` e `osgeo.png` | Logo QGIS Brasil disponível em `arquivo_respostas/artes_censo/`. Fonte oficial do logo OSGeo Brasil no guia. |
| `assets/icones/` | Mapa, globo, pin, pessoas, engrenagem e coração da família visual escolhida para o mestre. |
| `assets/paleta/paleta_censo.png` e `HEX.md` | Cores e papéis definidos no guia. A amostra visual pode ser exportada a partir do mestre. |
| `historico/changelog_apresentacoes.md` | Registro desta geração disponível em [changelog_apresentacoes.md](historico/changelog_apresentacoes.md), dentro de `scripts/apresentacoes/` no projeto atual. |
| `README.md` | Entrada do projeto. Este roteiro reúne a especificação para montagem e para novas edições. |

### Como gerar uma nova apresentação

1. Use o [gerador de PDF](README.md) para manter os 15 slides, os tipos de gráfico, as posições, a paleta, a tipografia e as assinaturas. Para montagem manual, duplique o mestre visual e use este roteiro.
2. Use a exportação do novo recorte e reaplique a apuração já documentada em `scripts/relatorios/analise.py` e `scripts/relatorios/README.md`. Substitua números, rótulos, séries, chamadas, notas de fala e datas que dependem da base. Preencha os campos do evento. Mantenha nas notas a base de cada indicador.
3. Revise o resumo qualitativo e escolha uma citação anônima da edição. Para informação ausente, use “dado não disponível” no espaço previsto. Referencie próximo encontro apenas com data e local confirmados.
4. Salve a versão com o evento e a data no nome e acrescente a entrada no changelog. Marque revisão de uma mesma versão ou aumente a versão do roteiro conforme o novo recorte, preservando os arquivos anteriores.

### Fontes da edição v1

- Indicadores e tabelas · Planilha `arquivo_respostas/respostas_censo_2026.xlsx`, abas `respostas`, `arquivo` e `IBGE_Municipios`.
- Leitura qualitativa · Relatório Diário do Censo QGIS Brasil · edição 1, revisão visual (`arquivo_respostas/relatorios/historico/2026-12-08_relatorio_diario_censo_qgis_brasil_ed01_v2.pdf`).
- Território · [Malhas do IBGE](https://www.ibge.gov.br/geociencias/organizacao-do-territorio/malhas-territoriais/15774-malhas.html).
- Formulário, portal e redes · [Formulário do Censo](https://tally.so/r/ArLEON) · [QGIS Brasil](https://qgisbrasil.org/) · [YouTube](https://www.youtube.com/@QGISBrasil) · [LinkedIn](https://br.linkedin.com/company/qgisbrasil).
