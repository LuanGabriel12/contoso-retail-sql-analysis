-- Per-year aggregates for all categories / channels; ranks are not a causal interpretation.
SET NOCOUNT ON;
;WITH grouped AS (
  SELECT YEAR(f.DateKey) AS year_id, GROUPING(ch.ChannelKey) AS by_category,
         GROUPING(c.ProductCategoryKey) AS by_channel, MIN(TRIM(c.ProductCategoryName)) AS category,
         MIN(TRIM(ch.ChannelName)) AS channel,
         SUM(CAST(f.SalesAmount AS decimal(20,4))) AS revenue,
         SUM(CAST(f.TotalCost AS decimal(20,4))) AS cost,
         SUM(CAST(f.SalesQuantity AS bigint)) AS units
  FROM dbo.FactSales AS f
  JOIN dbo.DimProduct AS p ON p.ProductKey=f.ProductKey
  JOIN dbo.DimProductSubcategory AS s ON s.ProductSubcategoryKey=p.ProductSubcategoryKey
  JOIN dbo.DimProductCategory AS c ON c.ProductCategoryKey=s.ProductCategoryKey
  JOIN dbo.DimChannel AS ch ON ch.ChannelKey=f.ChannelKey
  WHERE f.DateKey>='20080101' AND f.DateKey<'20100101'
  GROUP BY YEAR(f.DateKey), GROUPING SETS ((c.ProductCategoryKey),(ch.ChannelKey),(c.ProductCategoryKey,ch.ChannelKey))
), normalized AS (
  SELECT CASE WHEN by_category=1 THEN 'category' WHEN by_channel=1 THEN 'channel' ELSE 'category_channel' END AS scope,
         year_id, CASE WHEN by_channel=0 THEN category END AS category, CASE WHEN by_category=0 THEN channel END AS channel,
         CAST(revenue AS decimal(20,4)) AS revenue, CAST(cost AS decimal(20,4)) AS cost, units
  FROM grouped
)
SELECT scope,year_id,category,channel,revenue,cost,units,revenue-cost AS profit,
       CAST(revenue/NULLIF(CAST(units AS decimal(13,0)),0) AS decimal(24,12)) AS revenue_per_unit,
       CAST((revenue-cost)/NULLIF(revenue,0) AS decimal(24,12)) AS weighted_margin
FROM normalized ORDER BY scope,year_id,category,channel;
