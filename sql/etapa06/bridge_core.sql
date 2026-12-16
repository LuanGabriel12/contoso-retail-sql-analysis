-- Input: #BridgeGroups (scope, category, channel, q0, q1, r0, r1).
-- q=NULL means absent; zero/negative quantities are present and excluded from common effects.
-- Output: #BridgeEffects. This script writes only session-local temporary tables.
SET NOCOUNT ON;
;WITH classified AS (
    SELECT *, CASE
        WHEN q0 <= 0 OR q1 <= 0 THEN 'nonpositive'
        WHEN q0 IS NULL THEN 'new'
        WHEN q1 IS NULL THEN 'discontinued'
        ELSE 'common' END AS group_status
    FROM #BridgeGroups
), totals AS (
    SELECT scope, SUM(CAST(q0 AS bigint)) AS total_qty_0, SUM(CAST(q1 AS bigint)) AS total_qty_1
    FROM classified WHERE group_status = 'common' GROUP BY scope
), prices AS (
    SELECT c.*, t.total_qty_0, t.total_qty_1,
        CAST(CAST(r0 AS decimal(20,4)) /
            NULLIF(CAST(c.q0 AS decimal(13,0)), 0) AS decimal(24,12)) AS p0,
        CAST(CAST(r1 AS decimal(20,4)) /
            NULLIF(CAST(c.q1 AS decimal(13,0)), 0) AS decimal(24,12)) AS p1,
        CAST(CAST(r0 AS decimal(20,4)) /
            NULLIF(CAST(t.total_qty_0 AS decimal(13,0)), 0) AS decimal(24,12)) AS baseline_grain
    FROM classified AS c LEFT JOIN totals AS t ON c.scope=t.scope
)
SELECT scope, category, channel, group_status, q0, q1, r0, r1, p0, p1,
    CAST(CASE WHEN group_status='common'
         THEN CAST(total_qty_1-total_qty_0 AS decimal(13,0))*baseline_grain ELSE 0 END AS decimal(29,12)) AS volume_effect,
    CAST(CASE WHEN group_status='common'
         THEN CAST(CAST(q1 AS decimal(13,0))*p0 AS decimal(29,12))
                - CAST(CAST(total_qty_1 AS decimal(13,0))*baseline_grain AS decimal(29,12))
         ELSE 0 END AS decimal(29,12)) AS mix_effect,
    CAST(CASE WHEN group_status='common'
         THEN CAST(q1 AS decimal(13,0))*CAST(p1-p0 AS decimal(24,12))
         ELSE 0 END AS decimal(29,12)) AS unit_effect,
    CAST(CASE WHEN group_status='new' THEN COALESCE(r1,0)-COALESCE(r0,0) ELSE 0 END
         AS decimal(29,12)) AS new_effect,
    CAST(CASE WHEN group_status='discontinued' THEN COALESCE(r1,0)-COALESCE(r0,0) ELSE 0 END
         AS decimal(29,12)) AS discontinued_effect,
    CAST(CASE WHEN group_status='nonpositive' THEN COALESCE(r1,0)-COALESCE(r0,0) ELSE 0 END
         AS decimal(29,12)) AS nonpositive_effect,
    CAST(COALESCE(r1,0)-COALESCE(r0,0) AS decimal(29,12)) AS observed_delta
INTO #BridgeEffects FROM prices;
