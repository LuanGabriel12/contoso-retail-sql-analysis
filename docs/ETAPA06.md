# Etapa 06 · Receita de 2008 a 2009

**Etapa 07.** A demonstração completa com áudio permanece privada. O que ela comprova e os testes ainda pendentes estão no [adendo da validação](../reports/etapa06/VALIDACAO.md#adendo-da-etapa-07-demonstração-privada-no-power-bi-desktop). O roteiro mais curto abaixo é apenas uma referência, não o vídeo entregue.

## O que os números sustentam

A reexecução em SQL Server confirma a referência independente de V2 de 16.511.811 para 19.824.333 unidades (**+20,06%**) e de USD 4.111.233.534,6841 para USD 3.740.483.119,1823 (**−9,02% / −USD 370.750.415,5018**). Dividir as receitas pelas unidades dá USD 248,987439 para USD 188,681411 (**−24,22%**). No consolidado, a expansão de unidades representa +USD 824.776.369,5199 se mantida a receita média anterior; a variação da receita média representa −USD 1.195.526.785,0217. É uma decomposição de **dois termos**, sobre dados de referência V2. O termo de receita média incorpora a composição da rede; não é um efeito puro de preço ou de mix.

O relatório histórico aponta *Cell phones* e *Games and Toys* para investigar a concentração em produtos de menor receita unitária e *Home Appliances* e *Cameras and camcorders* para investigar perda de receita por unidade. O consolidado histórico também mostra *Online* crescendo de USD 937,07 mi em 2008 para USD 951,15 mi em 2009. A ordenação da nova execução aponta Home Appliances / Store (−USD 185,79 mi) e Cameras and camcorders / Store (−USD 131,41 mi) como as duas maiores quedas em categoria × canal. Para priorizar ação, compare as oito categorias e os quatro canais na mesma janela e ordene as quedas em USD e as contribuições em pontos de margem. Não atribua a queda a promoções ou novos preços sem estoque, exposição ao tratamento e séries de preço/condições comerciais.

**Recomendações:** (1) medir participação das faixas de SKU, receita por unidade e margem em celulares/brinquedos para separar crescimento de volume de crescimento rentável; pedir SKU × semana × canal, descontos, devoluções e custo real; (2) medir preço realizado e disponibilidade por categoria × canal em eletrodomésticos/câmeras, usando Computers, demais categorias e canais como comparação; pedir calendário promocional, disponibilidade, mudanças de sortimento e exposição. Monitorar margem comercial ponderada e devoluções, não apenas receita.

[Prévia HTML de escopo fixo](../preview/index.html) · [Resumo executivo em PDF](../reports/etapa06/resumo-executivo.pdf) · [Status de validação](../reports/etapa06/VALIDACAO.md).

## Reproduzir com o banco local

Requer ContosoRetailDW restaurado de fonte autorizada ([download oficial Microsoft](https://www.microsoft.com/en-us/download/details.aspx?id=18279)), SQL Server ativo, `sqlcmd` em sessão com leitura e acesso a tabelas temporárias, e Python 3.12+. Rode da raiz; leia a fonte, não atualize o banco. No PowerShell:

```powershell
New-Item -ItemType Directory -Force .local-contoso | Out-Null
$opts = @('-S','localhost','-E','-C','-d','ContosoRetailDW','-b','-f','65001','-r1')
$sqlsets = @{
    'bridge_data.sql'='bridge'; 'category_channel.sql'='category_channel'
    'reconciliation.sql'='reconciliation'; 'source_audit.sql'='source_audit'
}
foreach ($sql in $sqlsets.Keys) {
    sqlcmd @opts -h -1 -W -s '|' -i "sql/etapa06/$sql" > ".local-contoso/$($sqlsets[$sql]).txt" 2> ".local-contoso/$($sqlsets[$sql]).log"
    if ($LASTEXITCODE) { throw "Query failed: $sql" }
}
sqlcmd -S localhost -E -C -d tempdb -b -i sql/etapa06/bridge_tests.sql
if ($LASTEXITCODE) { throw 'Bridge regression failed' }
python scripts/etapa06.py --live .local-contoso --out .local-contoso/agregados --preview .local-contoso/preview.html
```

A opção `-C` é apenas para a instância local demonstrativa e seu certificado; em outra instância use a política TLS aprovada. Não inclua caminhos, servidor privado, backup e senha em arquivos compartilháveis. Sem banco, execute `python scripts/etapa06.py --out .local-contoso/historico --preview .local-contoso/preview-historica.html`: a prévia histórica e seus dois CSVs usam somente os totais anuais já publicados. Informe os dois destinos para não sobrescrever a prévia e os CSVs versionados. Os resultados SQL locais de rankings ficam fora do material público; revise e publique apenas agregados autorizados.

O PowerShell 7 separa dados de mensagens com -r1 e o redirecionamento de stderr. Confira os arquivos .log; avisos de valores nulos nas somas condicionais da ponte são esperados. O parser rejeita linhas de dados malformadas.

### Granularidade e precisão

A fato tem granularidade operacional por combinação de data, canal, loja, produto, promoção e moeda. Junte dimensões por chave e confira volume de linhas e chaves do fato, receita, custo e unidades antes/depois. O script `source_audit.sql` mostra tipo/escala, quantidade de moedas, nulos, sinais, devoluções e teste da fórmula de desconto em tolerância de centavos. Na V2 o faturamento oficial `SalesAmount` já refletia descontos; `ReturnAmount` é separado (não subtraído pela medida). Use `TotalCost` tal como registrado, não uma reconstrução a partir de custo unitário. Confirme moeda USD e valide o efeito de devoluções separadamente. Margem = (Σ receita − Σ custo) / Σ receita; a média de margens por linha atribui peso igual a cada linha independentemente do valor.

Valores monetários de origem são tratados como DECIMAL(20,4), volumes como BIGINT, razões como DECIMAL(24,12). Os operandos são explicitamente reduzidos antes de soma/subtração e multiplica-se DECIMAL(13,0) × DECIMAL(24,12) para evitar redução automática relevante sob o teto 38 do SQL Server. Outra base com totais maiores que os limites deve ampliar tipos revisando os intermediários. A ponte aceita resíduo até USD 0,0001 decorrente de representação numérica. Adição volumétrica e monetária entre fato e recortes é comparada separadamente e exige valores exatos nos totais de entrada.

### Efeitos e grupos

Ordem da sequência: volume mantendo mix e receita/unidade de 2008; mix no volume de 2009 e valores unitários de 2008; receita por unidade dentro de grupo com volume e mix de 2009. Para os grupos com volume positivo nos dois anos, (Q_t) é volume total desses grupos, (s_{gt}=q_{gt}/Q_t), (p_{gt}=R_{gt}/q_{gt}). Volume = (Q1−Q0) Σ(s0p0); mix = Q1 Σ((s1−s0)p0); unitário = Q1 Σ(s1(p1−p0)). No código, a contribuição de mix do grupo é q1p0 − Q1R0/Q0; a interna é q1(p1−p0). Entradas, saídas e volumes não positivos são separados e carregam R1−R0 integral, sem divisão. Valores ausentes e zero presente não são idênticos. Volume não positivo tem prioridade sobre entrada/saída para não formar uma razão sem sentido. A ordem importa; fazer mix antes do volume realoca efeito entre termos. Agrupamento por categoria e por categoria × canal são duas decomposições da mesma passagem, **não são somáveis**. Receita unitária dentro do grupo pode mudar porque a combinação de SKUs naquele grupo mudou.

### Comparar SQL e DAX sem arredondamento visual

1. Em uma janela do `Contoso_BI_V2.pbip` (cópia local ou árvore de trabalho isolada), confirme SQL corrente, atualize o modelo e abra *DAX Query View* ou ADOMD.NET; execute [a consulta DAX](../powerbi/etapa06/reconciliation.dax). Não altere o arquivo V2 para esta auditoria.
2. Opcional: use PowerShell 7 com ADOMD.NET compatível e porta Tabular da sessão local: `./scripts/Export-Dax.ps1 -Port PORTA_TABULAR -AdomdDll CAMINHO_DLL -OutputCsv .local-contoso/dax.csv`. Aponte à porta **do Tabular da sessão**, não à do SQL Server. Testar aqui dependeria de uma sessão atualizada. O script só consulta localhost; opcionalmente informe `-Catalog`.
3. Se exportar por outra ferramenta, normalize o cabeçalho para `control,entity,revenue,cost,units,profit,revenue_per_unit,weighted_margin`, inteiro no identificador e decimal com ponto, sem agrupadores ou percentuais de exibição. Use CSV com aspas em categorias com vírgula, valores brutos, sem alterar a janela 2007–2009. Rode `python scripts/etapa06.py --live .local-contoso --dax .local-contoso/dax.csv --out .local-contoso/agregados --preview .local-contoso/preview.html`.
4. Abra `.local-contoso/sql_dax_differences.csv`. A planilha guarda número SQL, DAX, diferença, tolerância e status para **cada métrica**; inclusive diferenças não nulas dentro da tolerância. Conferir os seis recortes do V2, Top/Bottom 5 lojas e Top 5 produtos vendidos (receita positiva, desempate por chave ascendente, sem excluir empate silenciosamente). Custo/receita/lucro toleram USD 0,0001 (menor granularidade da moeda de origem; razões DAX usam binário); unidades exigem exatidão; USD/unidade tolera 10⁻⁹ USD e margem decimal tolera 10⁻¹⁰ para subcasa de hardware/representação. Divergência, chave ou métrica ausente gera saída não zero. Relatar os valores, nunca afirmar “0” só porque visuais exibem duas casas.

## Roteiro de 90 segundos

- **0–20 s:** abra a prévia e mostre +20,06% em unidades, −9,02% em faturamento e USD 249 → 189 por unidade. Diga qual camada foi efetivamente executada.
- **20–45 s:** demonstre a ponte consolidada como soma com sinais, distinguindo-a das decomposições por categoria/canal. Se tiver SQL novo, use os dois recortes e não os empilhe.
- **45–65 s:** indique o que pedir para investigar SKUs de menor receita e mudanças em sortimento/canal. Mostre quais métricas confirmariam ou refutariam.
- **65–90 s:** abra a validação, aponte margem ponderada e os testes de volume/mix/unitário/entrada/saída/zero; mostre que comparar receita observada não prova causalidade.

## Perguntas de entrevista

1. **Qual a granularidade?** A venda agrega por data/canal/loja/produto/promoção/moeda. Um join 1:N não controlado amplia totais. Compare chaves, contagem e medidas antes e depois em `source_audit.sql`.
2. **Por que a margem é ponderada?** Margem é lucro agregado dividido por faturamento; uma venda grande deve contribuir mais do que uma venda pequena. A consulta soma os dois componentes, não calcula média de razões.
3. **Como o contexto de filtros é controlado?** A consulta DAX aplica explicitamente 2007–2009 e filtros combinados, usando medidas existentes da estrela. Para rankings, desempate determinístico pela chave. A prévia HTML tem escopo fixo e não simula interação PBI.
4. **Como a ponte pode fechar com mais unidades e menos receita?** No consolidado histórico, o ganho de USD 824,78 mi ficou abaixo do efeito médio unitário de −USD 1.195,53 mi. No T-SQL os grupos comuns separam mix do unitário e a diferença dos grupos fora do comum fecha o resíduo.
5. **Isso demonstra que uma promoção derrubou a receita?** Não. O valor unitário pode variar pelo mix de produtos, desconto, disponibilidade ou canal. Teste hipóteses com níveis granulares e, para causalidade, comparação controlada de exposição e desfecho; não credite mudanças sem esses dados.


### Diagnóstico de precisão executado no Desktop

Na exportação das medidas originais, a média por unidade veio em quatro casas decimais e excedeu a tolerância de 10⁻⁹ em 33 linhas. Não altere a tolerância: preserve o CSV de diferenças bruto. Exporte novamente com o mesmo comando do passo 2, acrescido de `-PrecisionDiagnostic` e use outro caminho em `-OutputCsv`. O diagnóstico recalcula no motor Tabular apenas o quociente, convertendo as duas medidas base para Double antes de DIVIDE. Rode a comparação com esse novo CSV e preserve o resultado separado. Com ambas as comparações, use:

```powershell
python scripts/Summarize-SqlDax.py .local-contoso/diff-original.csv .local-contoso/diff-precision.csv .local-contoso/resumo-diagnostico
```

O comparador escreve `sql_dax_differences.csv` em cada execução, inclusive se a comparação original retornar código 1 por divergência de precisão; copie cada execução para o arquivo correspondente antes da próxima. O diagnóstico não reescreve o PBIP nem oculta diferenças do relatório.

## Variante local do Power BI Desktop (sem substituir a V2)

A partir da raiz de uma cópia limpa, execute o comando abaixo com Python 3.12+. O gerador usa por padrão os arquivos públicos `reports/etapa06/bridge_scopes.csv` e `reports/etapa06/annual.csv`; ele não consulta SQL Server. Use um destino ainda inexistente. Abrir e validar o resultado no Power BI Desktop é uma etapa separada:

```powershell
python scripts/build_contoso_pbip.py --out "$env:TEMP/Contoso-Etapa06-V3-Desktop"
```

Abra o arquivo `Contoso_BI_V2.pbip` **da nova pasta**, não o da V2 no repositório. O gerador preserva a V2 versionada de três páginas. Na cópia, ajusta a expressão da medida de receita por unidade (Double antes da divisão; formato de tela ainda com duas casas) e prepara uma quarta página de escopo fixo. O parâmetro de texto `PastaAgregadosEtapa06` aponta para os dois CSVs agregados na máquina em que o gerador roda (pode ser definido com `--aggregates`); o caminho gerado nunca entra no Git. Não há relacionamento entre a ponte e as tabelas do modelo. Só sete movimentos entram no visual: início de 2008 e seis efeitos. O **Total** nativo soma esses movimentos e representa 2009, sem incluir 2009 de novo como entrada. O carregamento da ponte falha se não fechar com o valor anual de 2009.

O projeto original usa PBIR-Legacy. A Microsoft [não oferece suporte à edição externa do report.json legado](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report). Por isso, a confirmação visual em Desktop é necessária e a definição gerada não substitui um visual salvo pelo próprio aplicativo. Se uma versão do Desktop rejeitar o visual, crie o Waterfall nativo na cópia com Etapa no eixo e Receita e efeitos (USD mi) no valor, ordene Etapa crescente NA ordem do modelo e confira se Total é o encerramento de 2009. A versão testada no Desktop exibiu a ponte e o Total; a captura foi revisada em privado e não substitui a verificação de interações.

Após atualizar no Desktop, execute a exportação normal **sem** `-PrecisionDiagnostic`. [Consultas complementares](../powerbi/etapa06/validation_variant.dax) conferem os recortes, os sete movimentos e o total da ponte no motor. Interações visuais são uma validação distinta: confirme 2008/Online (USD 937.069.110,9298; 3.942.776 unidades), 2009/Store/Computers (USD 617.083.601,3369; 2.099.168 unidades), cruzamento por seleção em um gráfico, navegação nas três páginas V2 e restauração dos filtros. Na ponte fixa, navegar dos recortes até a nova página não deve mudar o valor final.

No canal Store, Eletrodomésticos e Câmeras perderam juntos USD 317.198.317,5531. As seis categorias restantes compensaram USD 19.950.011,3048 líquidos e a queda final foi USD 297.248.306,2483. Os valores são contribuições contábeis no recorte, não evidência causal.


Para gravar a demonstração manualmente, abra apenas a variante, capture apenas a janela do Power BI, oculte notificações, perfis e detalhes de conexão e siga o roteiro de 90 segundos acima. Antes de compartilhar, confira imagem e áudio do arquivo gravado. Nenhuma gravação foi feita nesta rodada.
