-- dbo read only. Financial grains, missing keys, joins, raw calculation checks.
SET NOCOUNT ON;
SELECT OBJECT_NAME(object_id) AS table_name, name AS column_name, TYPE_NAME(user_type_id) AS data_type,
       precision, scale, is_nullable
FROM sys.columns WHERE object_id=OBJECT_ID('dbo.FactSales')
  AND name IN ('SalesAmount','TotalCost','SalesQuantity','DiscountAmount','ReturnAmount','ReturnQuantity','CurrencyKey')
ORDER BY name;

SELECT YEAR(DateKey) AS yr, COUNT_BIG(*) AS row_count, COUNT(DISTINCT CurrencyKey) AS currencies,
       SUM(CASE WHEN CurrencyKey<>1 OR CurrencyKey IS NULL THEN 1 ELSE 0 END) AS non_usd,
       SUM(CASE WHEN SalesAmount IS NULL OR TotalCost IS NULL OR SalesQuantity IS NULL THEN 1 ELSE 0 END) AS null_metrics,
       SUM(CASE WHEN DiscountAmount>0 THEN 1 ELSE 0 END) AS discounted_rows,
       SUM(CASE WHEN ReturnQuantity>0 THEN 1 ELSE 0 END) AS returned_rows,
       SUM(CASE WHEN SalesAmount<=0 OR TotalCost<=0 OR SalesQuantity<=0 THEN 1 ELSE 0 END) AS nonpositive_metrics,
       SUM(CASE WHEN ABS(SalesAmount - (UnitPrice*SalesQuantity-DiscountAmount))>0.01 THEN 1 ELSE 0 END) AS revenue_formula_mismatches,
       SUM(CASE WHEN ABS(TotalCost - (UnitCost*SalesQuantity))>0.01 THEN 1 ELSE 0 END) AS cost_vs_gross_mismatches,
       SUM(CASE WHEN ABS(TotalCost - (UnitCost*(SalesQuantity-ReturnQuantity)))>0.01 THEN 1 ELSE 0 END) AS cost_vs_net_mismatches,
       SUM(CAST(DiscountAmount AS decimal(20,4))) AS discounts_usd,
       SUM(CAST(ReturnAmount AS decimal(20,4))) AS returns_usd
FROM dbo.FactSales WHERE DateKey>='20070101' AND DateKey<'20100101'
GROUP BY YEAR(DateKey) ORDER BY yr;

WITH fact AS (
    SELECT SalesKey, DateKey, ProductKey, ChannelKey, StoreKey, PromotionKey, CurrencyKey,
           CAST(SalesAmount AS decimal(20,4)) AS rev, CAST(TotalCost AS decimal(20,4)) AS cost, SalesQuantity
    FROM dbo.FactSales WHERE DateKey>='20070101' AND DateKey<'20100101'
), joined AS (
    SELECT f.* FROM fact AS f
    JOIN dbo.DimDate AS d ON d.DateKey=f.DateKey
    JOIN dbo.DimProduct AS p ON p.ProductKey=f.ProductKey
    JOIN dbo.DimProductSubcategory AS s ON s.ProductSubcategoryKey=p.ProductSubcategoryKey
    JOIN dbo.DimProductCategory AS c ON c.ProductCategoryKey=s.ProductCategoryKey
    JOIN dbo.DimChannel AS h ON h.ChannelKey=f.ChannelKey
    JOIN dbo.DimStore AS st ON st.StoreKey=f.StoreKey
), population AS (
    SELECT 'fact' AS stage, COUNT_BIG(*) AS n, COUNT_BIG(DISTINCT SalesKey) AS keys,
        SUM(rev) AS revenue, SUM(cost) AS cost, SUM(CAST(SalesQuantity AS bigint)) AS units FROM fact
    UNION ALL
    SELECT 'joined',COUNT_BIG(*),COUNT_BIG(DISTINCT SalesKey),SUM(rev),SUM(cost),SUM(CAST(SalesQuantity AS bigint)) FROM joined
)
SELECT * FROM population;
SELECT COUNT_BIG(*) AS duplicate_grains FROM (
 SELECT DateKey,ChannelKey,StoreKey,ProductKey,PromotionKey,CurrencyKey
 FROM dbo.FactSales WHERE DateKey>='20070101' AND DateKey<'20100101'
 GROUP BY DateKey,ChannelKey,StoreKey,ProductKey,PromotionKey,CurrencyKey HAVING COUNT_BIG(*)>1
) AS d;
