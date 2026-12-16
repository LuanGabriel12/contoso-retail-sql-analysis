-- Nine controls compatible with powerbi/etapa06/reconciliation.dax.
-- The ranked controls include exactly five sold entities, ordered by revenue then ascending key.
SET NOCOUNT ON;
WITH dim AS (
    SELECT f.DateKey, d.CalendarYear AS yr, TRIM(ch.ChannelName) AS channel,
        TRIM(pc.ProductCategoryName) AS category, f.StoreKey, f.ProductKey,
        CAST(f.SalesAmount AS decimal(20,4)) AS rev, CAST(f.TotalCost AS decimal(20,4)) AS cost,
        CAST(f.SalesQuantity AS bigint) AS units
    FROM dbo.FactSales AS f JOIN dbo.DimDate AS d ON d.DateKey=f.DateKey
    JOIN dbo.DimChannel AS ch ON ch.ChannelKey=f.ChannelKey
    JOIN dbo.DimProduct AS p ON p.ProductKey=f.ProductKey
    JOIN dbo.DimProductSubcategory AS sc ON sc.ProductSubcategoryKey=p.ProductSubcategoryKey
    JOIN dbo.DimProductCategory AS pc ON pc.ProductCategoryKey=sc.ProductCategoryKey
    WHERE d.CalendarYear BETWEEN 2007 AND 2009
), groups AS (
    SELECT CASE WHEN GROUPING(yr)=0 AND GROUPING(channel)=1 THEN '02-year'
            WHEN GROUPING(yr)=1 AND GROUPING(channel)=0 THEN '03-channel'
            WHEN GROUPING(yr)=1 AND GROUPING(category)=0 THEN '04-category'
            WHEN GROUPING(yr)=0 AND GROUPING(channel)=0 AND GROUPING(category)=1 THEN '05-2008-online'
            WHEN GROUPING(yr)=0 AND GROUPING(channel)=0 AND GROUPING(category)=0 THEN '06-2009-store-computers'
            ELSE '01-total' END AS control,
        CASE WHEN GROUPING(yr)=0 AND GROUPING(channel)=1 THEN CAST(yr AS nvarchar(100))
            WHEN GROUPING(yr)=1 AND GROUPING(channel)=0 THEN channel
            WHEN GROUPING(yr)=1 AND GROUPING(category)=0 THEN category
            ELSE 'all' END AS entity,
        SUM(rev) AS revenue,SUM(cost) AS cost,SUM(units) AS units
    FROM dim
    GROUP BY GROUPING SETS ((),(yr),(channel),(category),(yr,channel),(yr,channel,category))
    HAVING (GROUPING(yr)=1 OR GROUPING(channel)=1)
        OR (GROUPING(category)=1 AND yr=2008 AND channel='Online')
        OR (GROUPING(category)=0 AND yr=2009 AND channel='Store' AND category='Computers')
), store_groups AS (
    SELECT StoreKey, SUM(rev) AS revenue,SUM(cost) AS cost,SUM(units) AS units FROM dim
    GROUP BY StoreKey HAVING SUM(rev)>0
), product_groups AS (
    SELECT ProductKey, SUM(rev) AS revenue,SUM(cost) AS cost,SUM(units) AS units FROM dim
    GROUP BY ProductKey HAVING SUM(rev)>0
), store_rank AS (
    SELECT *, ROW_NUMBER() OVER(ORDER BY revenue DESC, StoreKey ASC) AS best,
              ROW_NUMBER() OVER(ORDER BY revenue ASC, StoreKey ASC) AS worst FROM store_groups
), product_rank AS (
    SELECT *, ROW_NUMBER() OVER(ORDER BY revenue DESC, ProductKey ASC) AS best FROM product_groups
), all_groups AS (
    SELECT * FROM groups
    UNION ALL SELECT '07-top-store', CAST(StoreKey AS nvarchar(100)), revenue,cost,units FROM store_rank WHERE best<=5
    UNION ALL SELECT '08-bottom-store', CAST(StoreKey AS nvarchar(100)),revenue,cost,units FROM store_rank WHERE worst<=5
    UNION ALL SELECT '09-top-product', CAST(ProductKey AS nvarchar(100)),revenue,cost,units FROM product_rank WHERE best<=5
), values_cast AS (
    SELECT control,entity,CAST(revenue AS decimal(20,4)) AS revenue,
           CAST(cost AS decimal(20,4)) AS cost,units,
           CAST(CAST(revenue AS decimal(20,4))-CAST(cost AS decimal(20,4)) AS decimal(20,4)) AS profit
    FROM all_groups
)
SELECT control,entity,revenue,cost,units,profit,
       CAST(revenue/NULLIF(CAST(units AS decimal(13,0)),0) AS decimal(24,12)) AS revenue_per_unit,
       CAST(profit/NULLIF(CAST(revenue AS decimal(20,4)),0) AS decimal(24,12)) AS weighted_margin
FROM values_cast ORDER BY control,entity;
