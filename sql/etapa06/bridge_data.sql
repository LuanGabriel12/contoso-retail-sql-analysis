-- Run from repository root using sqlcmd with ContosoRetailDW as the selected database.
-- Emits only aggregates. Never writes to dbo or creates persistent database objects.
SET NOCOUNT ON;
CREATE TABLE #BridgeGroups (
    scope varchar(24) NOT NULL, category nvarchar(100) NOT NULL, channel nvarchar(100) NULL,
    q0 bigint NULL, q1 bigint NULL, r0 decimal(20,4) NULL, r1 decimal(20,4) NULL
);
;WITH grouped AS (
    SELECT YEAR(f.DateKey) AS year_id, c.ProductCategoryKey, h.ChannelKey,
        GROUPING(h.ChannelKey) AS by_category,
        MIN(TRIM(c.ProductCategoryName)) AS category, MIN(TRIM(h.ChannelName)) AS channel,
        SUM(CAST(f.SalesQuantity AS bigint)) AS qty,
        CAST(SUM(CAST(f.SalesAmount AS decimal(20,4))) AS decimal(20,4)) AS revenue
    FROM dbo.FactSales AS f
    JOIN dbo.DimProduct AS p ON p.ProductKey=f.ProductKey
    JOIN dbo.DimProductSubcategory AS s ON s.ProductSubcategoryKey=p.ProductSubcategoryKey
    JOIN dbo.DimProductCategory AS c ON c.ProductCategoryKey=s.ProductCategoryKey
    JOIN dbo.DimChannel AS h ON h.ChannelKey=f.ChannelKey
    WHERE f.DateKey>='20080101' AND f.DateKey<'20100101'
    GROUP BY YEAR(f.DateKey), GROUPING SETS
        ((c.ProductCategoryKey), (c.ProductCategoryKey, h.ChannelKey))
)
INSERT INTO #BridgeGroups
SELECT CASE WHEN by_category=1 THEN 'category' ELSE 'category_channel' END,
       MIN(category), CASE WHEN by_category=0 THEN MIN(channel) END,
       SUM(CASE WHEN year_id=2008 THEN qty END), SUM(CASE WHEN year_id=2009 THEN qty END),
       SUM(CASE WHEN year_id=2008 THEN revenue END), SUM(CASE WHEN year_id=2009 THEN revenue END)
FROM grouped GROUP BY by_category, ProductCategoryKey, ChannelKey;

:r sql/etapa06/bridge_core.sql

-- Aggregated bridge reconciles against the original face-value fact amounts, not only its own slice.
DECLARE @FactDelta decimal(20,4), @Fact0 decimal(20,4), @Fact1 decimal(20,4),
        @FactQty0 bigint, @FactQty1 bigint;
SELECT @Fact0=SUM(CASE WHEN DateKey<'20090101' THEN CAST(SalesAmount AS decimal(20,4)) END),
       @Fact1=SUM(CASE WHEN DateKey>='20090101' THEN CAST(SalesAmount AS decimal(20,4)) END),
       @FactQty0=SUM(CASE WHEN DateKey<'20090101' THEN CAST(SalesQuantity AS bigint) END),
       @FactQty1=SUM(CASE WHEN DateKey>='20090101' THEN CAST(SalesQuantity AS bigint) END)
FROM dbo.FactSales WHERE DateKey>='20080101' AND DateKey<'20100101';
SET @FactDelta=@Fact1-@Fact0;
IF @Fact0 IS NULL OR @Fact1 IS NULL OR (SELECT COUNT(DISTINCT scope) FROM #BridgeEffects) <> 2
    THROW 51001, 'Both years and both scopes required.', 1;
IF EXISTS (
    SELECT scope FROM #BridgeEffects GROUP BY scope
    HAVING SUM(COALESCE(r0,0))<>@Fact0 OR SUM(COALESCE(r1,0))<>@Fact1
        OR SUM(COALESCE(q0,0))<>@FactQty0 OR SUM(COALESCE(q1,0))<>@FactQty1
        OR ABS(CAST(SUM(observed_delta) AS decimal(29,12)) -
               (CAST(SUM(volume_effect) AS decimal(29,12))
                +CAST(SUM(mix_effect) AS decimal(29,12))
                +CAST(SUM(unit_effect) AS decimal(29,12))
                +CAST(SUM(new_effect+discontinued_effect+nonpositive_effect) AS decimal(29,12))))>0.0001
        OR SUM(observed_delta)<>@FactDelta
)
    THROW 51002, 'Bridge does not reconcile with the raw fact (USD 0.0001 tolerance).', 1;

SELECT scope,category,channel,group_status,q0,q1,r0,r1,p0,p1,volume_effect,mix_effect,
       unit_effect,new_effect,discontinued_effect,nonpositive_effect,observed_delta
FROM #BridgeEffects ORDER BY scope,category,channel;
