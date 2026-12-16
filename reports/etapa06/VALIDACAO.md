# Retomada da Etapa 06: evidência de execução

## Adendo da Etapa 07: demonstração privada no Power BI Desktop

A referência é o **vídeo completo com áudio (2 min 44 s; 163,503 s medidos)**, conferido em privado. A gravação mostra 2008 + Online (~0:24), 2009 + Store + Computers (~0:36), a exibição do total geral novamente (~0:48), seleção de categoria em Produtos (~0:54–1:12), recorte Store em Lojas (~1:18–1:30) e cascata nativa da rede (~1:36–2:30). Os cortes não comprovam a sequência completa de reset sincronizado. O arquivo não foi incluído no Git nem publicado.

Não confundir a versão V2 preservada, a variante nativa do Power BI Desktop e a prévia HTML de agregados. Não foram reexecutados SQL Server nem a exportação DAX nesta revisão documental. Permanecem sem cobertura exaustiva todos os segmentadores, interações entre visuais, reset sincronizado entre páginas e foco pelo teclado. O histórico abaixo permanece inalterado.

## O que foi validado

- SQL Server **17.0.1000.7**, ContosoRetailDW, collation `SQL_Latin1_General_CP1_CI_AS`, login integrado local. Leitura com sqlcmd; nenhuma configuração, dado de origem ou projeto V2 foi alterado.
- Revisão independente incorporada: corrigiu colisão de aliases sem distinção entre maiúsculas e minúsculas, passou a verificar os 33 controles/entidades e melhorou verificações de cobertura e fechamento. **17 testes Python**, **8 fixtures executadas no SQL Server**, **6 scripts verificados com ScriptDom**.
- Quatro consultas executadas: auditoria de origem, ponte, finanças por grupo e reconciliação SQL. A etapa de reconciliação **SQL** produziu 33 linhas, detalhadas abaixo na comparação das 198 células SQL/DAX.
- Chrome 159 em 1280 × 900 e viewport 390 × 844: sem overflow de página, gráficos presentes, zero violações nas regras axe WCAG A/AA amostradas. É a **prévia HTML**, não a interface Power BI. PDF A4 de uma página, exportado dessa prévia.

## Validação financeira

- DimCurrency confirma chave 1 = USD; nenhuma outra moeda na janela. A fato e o join com as dimensões preservam 3.406.089 linhas/chaves distintas, total de vendas, custo e unidades; zero duplicatas no grão, zero nulos e valores não positivos nas métricas centrais.
- `SalesAmount` e `TotalCost` são money com escala 4; `SalesQuantity` é int. Na janela de 2008/09, 571.680/477.808 linhas têm desconto positivo e 149.037/125.456 linhas têm devolução positiva, respectivamente. O faturamento usado é o registrado, sem subtrair devoluções novamente; esta apresentação não é relatório de receita líquida de devoluções.
- Verificação de USD 0,01: nenhuma divergência observada na fórmula de desconto; 142.312 e 71.283 registros divergem de custo unitário × quantidade bruta nos anos 2008/09. Usamos o `TotalCost` registrado em vez de recalculá-lo.
- Margem = (receita − custo) / receita: 56,87% → 56,57%, aproximadamente −0,30 ponto percentual. Receita média por unidade = receita / quantidade: USD 248,99 → USD 188,68. Um efeito unitário não prova mudança de preço, promoção ou causalidade.

## Resultados (USD)

| Escopo | Volume | Mix | Receita por unidade | Novos/saídas/não positivos | Variação |
|---|---:|---:|---:|---:|---:|
| Categoria | +824.776.369,5199 | −465.047.079,8643 | −730.479.705,1574 | 0 | −370.750.415,5018 |
| Categoria × canal | +824.776.369,5199 | −450.332.556,1797 | −745.194.228,8420 | 0 | −370.750.415,5018 |

Todos os grupos fecham dentro de USD 0,0001. Os efeitos de granularidades diferentes são **alternativas**, não parcelas a somar. Priorize Home Appliances / Store (−USD 185,79 mi) e Cameras and camcorders / Store (−USD 131,41 mi). O canal Store caiu USD 297,25 mi; Online subiu USD 14,08 mi.

## Reconciliação real com Power BI Desktop

A cópia isolada do PBIP foi atualizada no Power BI Desktop 2.160.1151.0. O modelo Tabular retornou 3.406.089 linhas na fato. O exportador ADOMD em localhost consultou as medidas originais; depois executou uma segunda consulta de diagnóstico no mesmo motor. Não alteramos medidas da V2 nem aumentamos tolerâncias.

| Execução | Linhas / células | Iguais | Dentro da tolerância, não iguais | Fora da tolerância |
|---|---:|---:|---:|---:|
| Medidas originais | 33 / 198 | 132 | 33 | 33 |
| Diagnóstico com divisão Double | 33 / 198 | 135 | 63 | 0 |

Os seis recortes e as três listas têm as mesmas entidades. Os três rankings também mantêm a mesma ordem por receita bruta e chave, conferida no diagnóstico. Receita, custo, lucro e unidades tiveram diferença **exatamente zero** nas duas rodadas. As divergências da medida original ocorrem só em receita/unidade: **33/33** iguais ao SQL arredondado em quatro casas; o maior delta absoluto é **USD 0,000048775367**. Por exemplo, no total, SQL 232,812301427283 e DAX 232,8123. No diagnóstico, a expressão DAX DIVIDE converte as medidas base para Double antes da divisão; o maior delta foi USD 0,0000000000005. O máximo da margem foi 0,0000000000004926, dentro da tolerância original.

[Resumo agregado das 198 células](sql_dax_summary.csv) · [108 valores brutos agregados (medidas originais)](sql_dax_original_aggregates.csv) · [108 valores brutos agregados (diagnóstico)](sql_dax_double_aggregates.csv). Os valores dos rankings por loja/SKU não acompanham o material público.

## Validação visual e pendências

O Power BI Desktop exibiu a Visão Executiva com o modelo carregado. Os gráficos da ponte são da **prévia HTML**, não foram acrescentados ao PBIP V2. Não declaramos validação de todas as interações, mudanças visuais nas três páginas ou gravação de 90 segundos. Confira o roteiro e a lista de testes em [ETAPA06.md](../../docs/ETAPA06.md).

## Evidências portáteis

[Anual](annual.csv) · [Dois efeitos consolidados](portfolio_bridge.csv) · [Escopos](bridge_scopes.csv) · [Grupos](category_channel_bridge.csv) · [Finanças por grupo](group_finance.csv) · [HTML](../../preview/index.html) · [PDF](resumo-executivo.pdf) · [Chrome](preview-desktop.png). Nenhum dado de cliente, linha transacional ou detalhe local acompanha estas evidências.
## Variante atualizada no Power BI Desktop

A cópia isolada foi aberta e atualizada no Power BI Desktop 2.160.1151.0. A V2 original e os dois resultados históricos acima permanecem intactos. Uma terceira execução usou **exportação normal**, sem a opção de diagnóstico: a medida da variante converte os dois operandos de DIVIDE em Double e preserva a formatação de tela com duas casas. O resultado do modelo é numérico, não texto formatado.

| Comparação direta da medida atualizada | Resultado |
|---|---:|
| Chaves / métricas comparadas | 33 × 6 = 198 |
| Iguais exatamente | 135 |
| Diferenças não nulas dentro da tolerância original | 63 |
| Fora da tolerância / ausentes | 0 |
| Ordem de rankings por receita bruta e chave | 3 de 3 iguais |
| Maior diferença absoluta de receita por unidade | USD 0,0000000000005 |

Em tabelas desconectadas, o motor importou **sete** linhas na ponte fixa de categoria × canal, sem uma segunda barra de entrada para 2009. O acumulado bruto foi USD **3.740.483.119,1823072**, diferença de **+USD 0,0000072** do saldo auditado de 2009. Novos, descontinuados e volumes não positivos retornaram zero. A prova abaixo distingue consulta de modelo e validação do visual.

- [Resumo comparativo](variant_measure/summary_original_and_variant.csv) · [Valores brutos agregados da variante](variant_measure/aggregates.csv) · [Contextos DAX](variant_measure/contexts.csv) · [Sete movimentos](variant_measure/waterfall.csv) · [Saldo calculado](variant_measure/ending.csv).
- Recorte **2008 / Online**: USD 937.069.110,9298 e 3.942.776 unidades. Recorte **2009 / Store / Computers**: USD 617.083.601,3369 e 2.099.168 unidades. Estes são resultados no motor, não prova dos cliques nos slicers.
- O Waterfall nativo **foi visto renderizado** em captura da variante atual enviada pelo proprietário: quatro abas, página Ponte 2008–09 · Rede inteira selecionada, início 2008, as seis etapas, os três zeros e a barra Total separada, próxima a USD 3.740,48 milhões. As altas e quedas aparecem em cores distintas, sem corte visível na captura. A evidência foi revisada em privado; não foi anexada ao PR. Não equivale a verificar a navegação entre as três abas, os slicers, filtros cruzados, reset ou uma gravação. Os prints antigos da V2 e a [prévia HTML](../../preview/index.html) não foram usados como prova do novo gráfico.