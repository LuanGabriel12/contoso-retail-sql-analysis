# Validação Etapa 06

**Estado: implementação e validação parcial.** A execução desta rodada não confirmou números novos de SQL Server nem DAX sobre ContosoRetailDW. As evidências da V2 foram preservadas e identificadas como históricas.

## Base e ferramentas

- Checkout principal local: `4b9f35edd3865bc747c78b46a93ac13f611e2293`, limpo ao iniciar. Nova worktree em `feat/contoso-revenue-bridge`, base pública `c12fce4e6340e28162199dfc29dbcd3bb0669cd6` (licença de código e resumo inglês em relação à cópia local). Nenhum arquivo da árvore V2 foi substituído.
- Windows, Python 3.12.7 (binário 3.12.7150.1013), PowerShell 7.7, sqlcmd 17.0.1000.7 com ODBC Driver 18; Power BI Desktop Microsoft Store 2.160.1151.0 e SSMS 22 ScriptDom 18.0.56.2/gramática T-SQL 170.
- A instância padrão `MSSQLSERVER` estava **Stopped**, inicialização manual. Tentativa de iniciar o serviço foi rejeitada por Windows (“Cannot open MSSQLSERVER service”). `sqlcmd` com autenticação integrada expirou. Não houve tentativa de restaurar o banco, alterar configuração do serviço ou expor a instância. Para retomar, iniciar o serviço autorizado no Windows e confirmar o banco; depois abrir a cópia local PBIP e atualizar o modelo.
- A vistoria do diretório do projeto não encontrou cache, PBIX ou ABF populado para abrir em alternativa, nem sessão Tabular ativa. Power BI **instalado** não equivale a modelo carregado: DAX, recálculo, filtros, reset, marcas finais não foram verificados. As antigas imagens da V2 não são evidências desta etapa.

## Resultados desta execução

| Verificação | Resultado |
|---|---|
| Referência histórica e álgebra consolidada | Valores anuais V2 transcritos, médias/calculadora Decimal executadas. Δ USD −370.750.415,5018; volume +824.776.369,5199; receita média −1.195.526.785,0217. Esta última inclui mix. Não é teste da instância. |
| Oráculo Decimal independente | **10/10**: volume puro, mix puro, unitário puro, entrada, saída, volume zero/negativo, cenário combinado, precisão, erro/ausência e delta baixo no comparador SQL/DAX, origem histórica corretamente marcada. |
| Gramática T-SQL | **6/6** com Microsoft ScriptDom 170; expansão local de `:r` antes de analisar. Não substitui execução do SQL Server nem valida seu resultado numérico. |
| Sintaxe PowerShell | `Check-Tsql.ps1` e `Export-Dax.ps1` passaram no parser do PowerShell. O adaptador ADOMD não foi executado sem sessão Tabular. |
| Comparador SQL vs. DAX | Implementado e provado em fixture independente (diferenças brutas, tolerâncias e chaves ausentes). A comparação atual dos **6 recortes + 3 rankings** continua pendente por falta das duas exportações reais. |
| Prévia HTML | Chrome 159.0.8154.60 em 1280×900 e viewport 390×844; presença da ponte e resumo, sem overflow horizontal de página, 0 violações axe nas regras WCAG 2/2.1 A/AA selecionadas. Não é inspeção de Power BI nem auditoria completa de acessibilidade. |
| PDF executivo | 1 página A4 exportada do HTML no Chrome. Verificação de 1 página e presença de seções inicial e final via PyMuPDF. |
| Gravação curta | **Pendente**: sem relatório Power BI carregado, não foi feita gravação que pudesse se passar por demo real. Roteiro de 90 segundos em [ETAPA06.md](../../docs/ETAPA06.md). |

## Revisão estática das três páginas do PBIP

As coordenadas dos contêineres lidas no JSON caem dentro de 1280×720; rótulo legível, corte de texto e visual real não podem ser inferidos só da geometria.

| Página | Observado em definição | Alteração proposta depois do refresh |
|---|---|---|
| Visão Executiva | 13 visuais (5 cartões, 3 slicers, evolução mensal, canal, categoria, consolidado e cabeçalho). Slicers no topo compartilham visualmente o espaço do título. | Destacar “Receita em USD / unidades”, períodos iniciais e controle de limpar filtros. Inserir a ponte somente após reconciliar valores, explicitando escopo fixo ou conectando aos filtros. |
| Produtos e Categorias | 12 visuais; margem por categoria, rankings, detalhamento e filtros. | Explicar a ponderação, distinguir Bottom de itens vendidos sem vendas, usar desempate explícito e ajustar largura dos nomes longos. |
| Lojas, Canais e Períodos | 12 visuais; sazonalidade, top e bottom, sumarização por canal. | Separar tipos de loja/canal e meses ativos, usar datas ordenadas por chave, títulos com unidade e textos alternativos para gráficos. |

Antes de trocar o PBIP, atualizar, conferir o valor bruto, testar filtros isolados e combinados (2008 Online, 2009 Store Computers), voltar ao estado inicial e validar rótulos/contraste/foco no Desktop. A ponte HTML tem escopo fixo claramente declarado e vem de agregados já publicados, não de capturas anteriores. Não faça Publish to web.

## Arquivos

- [SQL T-SQL](../../sql/etapa06/): auditoria de esquema/qualidade, controles, desempenho anual por categoria e canal, ponte aditiva e regressão sintética.
- [Consulta DAX](../../powerbi/etapa06/reconciliation.dax) e [exportador localhost](../../scripts/Export-Dax.ps1).
- [Prévia](../../preview/index.html), [PDF de 1 página](resumo-executivo.pdf), [captura HTML em Chrome](preview-desktop.png), [anual histórico](annual.csv), [ponte histórica](portfolio_bridge.csv).
- [Roteiro e instruções](../../docs/ETAPA06.md), [oráculo/testes](../../scripts/test_etapa06.py), [workflow](../../.github/workflows/contoso-evidence.yml). O workflow usa dados sintéticos: não requer a base de dados nem o Power BI.
