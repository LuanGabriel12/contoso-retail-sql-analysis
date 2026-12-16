# Retomada da Etapa 06: evidência de execução

## O que foi validado

- SQL Server **17.0.1000.7**, ContosoRetailDW, collation `SQL_Latin1_General_CP1_CI_AS`, login integrado local. Leitura com sqlcmd; nenhuma configuração, dado de origem ou projeto V2 foi alterado.
- Revisão independente incorporada: corrigiu colisão de aliases sem distinção entre maiúsculas e minúsculas, passou a verificar os 33 controles/entidades e melhorou verificações de cobertura e fechamento. **17 testes Python**, **8 fixtures executadas no SQL Server**, **6 scripts verificados com ScriptDom**.
- Quatro consultas executadas: auditoria de origem, ponte, finanças por grupo e reconciliação SQL. A etapa de reconciliação **SQL** produziu 33 linhas; a comparação de 198 valores só está fechada quando houver exportação DAX real e verificada.
- Chrome 159 em 1280 × 900 e viewport 390 × 844: sem overflow de página, gráficos presentes, zero violações nas regras axe WCAG A/AA amostradas. É a **prévia HTML**, não a interface Power BI. PDF A4 de duas páginas, exportado dessa prévia.

## Validação financeira

- DimCurrency confirma chave 1 = USD; nenhuma outra moeda na janela. A fato e o join com as dimensões preservam 3.406.089 linhas/chaves distintas, total de vendas, custo e unidades; zero duplicatas no grão, zero nulos e valores não positivos nas métricas centrais.
- `SalesAmount` e `TotalCost` são money com escala 4; `SalesQuantity` é int. Na janela de 2008/09, 571.680/477.808 linhas têm desconto positivo e 149.037/125.456 linhas têm devolução positiva, respectivamente. O faturamento usado é o registrado, sem subtrair devoluções novamente; esta apresentação não é relatório de receita líquida de devoluções.
- Verificação de USD 0,01: nenhuma divergência observada na fórmula de desconto; 142.312 e 71.283 registros divergem de custo unitário × quantidade bruta nos anos 2008/09. Usamos o `TotalCost` registrado em vez de recalculá-lo.
- Margem = (receita − custo) / receita: 56,87% → 56,57%, aproximadamente −0,31 ponto percentual. Receita média por unidade = receita / quantidade: USD 248,99 → USD 188,68. Um efeito unitário não prova mudança de preço, promoção ou causalidade.

## Resultados (USD)

| Escopo | Volume | Mix | Receita por unidade | Novos/saídas/não positivos | Variação |
|---|---:|---:|---:|---:|---:|
| Categoria | +824.776.369,5199 | −465.047.079,8643 | −730.479.705,1574 | 0 | −370.750.415,5018 |
| Categoria × canal | +824.776.369,5199 | −450.332.556,1797 | −745.194.228,8420 | 0 | −370.750.415,5018 |

Todos os grupos fecham dentro de USD 0,0001. Os efeitos de granularidades diferentes são **alternativas**, não parcelas a somar. Priorize Home Appliances / Store (−USD 185,79 mi) e Cameras and camcorders / Store (−USD 131,41 mi). O canal Store caiu USD 297,25 mi; Online subiu USD 14,08 mi.

## Pendências visual e DAX

O fluxo de validação financeira foi executado em SQL Server. Nenhuma comparação DAX, atualização do PBIP, teste de filtros Power BI ou vídeo de demonstração é apresentada como concluída até que a respectiva execução seja observada. O PBIP V2 é preservado. A [metodologia](../../docs/ETAPA06.md) inclui comandos, critérios e roteiro da demonstração.

## Evidências portáteis

[Anual](annual.csv) · [Dois efeitos consolidados](portfolio_bridge.csv) · [Escopos](bridge_scopes.csv) · [Grupos](category_channel_bridge.csv) · [Finanças por grupo](group_finance.csv) · [HTML](../../preview/index.html) · [PDF](resumo-executivo.pdf) · [Chrome](preview-desktop.png). Nenhum dado de cliente, linha transacional ou detalhe local acompanha estas evidências.