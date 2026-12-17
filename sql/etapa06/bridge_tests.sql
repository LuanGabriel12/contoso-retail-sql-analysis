-- Cases with independent hand-derived expectations. Can run in any database (temporary tables only).
SET NOCOUNT ON;
CREATE TABLE #BridgeGroups (
    scope varchar(24) NOT NULL, category nvarchar(100) NOT NULL, channel nvarchar(100) NULL,
    q0 bigint NULL, q1 bigint NULL, r0 decimal(20,4) NULL, r1 decimal(20,4) NULL
);
INSERT INTO #BridgeGroups VALUES
 ('pure_volume','A',NULL,10,20,100,200),
 ('pure_volume','B',NULL,20,40,400,800),
 ('pure_mix','A',NULL,10,20,100,200),
 ('pure_mix','B',NULL,20,10,400,200),
 ('pure_unit','A',NULL,10,10,100,130),
 ('pure_unit','B',NULL,20,20,400,380),
 ('entry','A',NULL,NULL,10,NULL,150),
 ('exit','A',NULL,10,NULL,150,NULL),
 ('nonpositive','A',NULL,0,10,8,100),
 ('nonpositive','B',NULL,-2,2,-12,15),
 ('combined','A',NULL,10,20,100,240),
 ('combined','B',NULL,10,10,200,180),
 ('combined','C',NULL,NULL,4,NULL,25),
 ('combined','D',NULL,5,NULL,12,NULL),
 ('precision','A',NULL,3,7,10,23);

:r sql/etapa06/bridge_core.sql

CREATE TABLE #Expected (
 scope varchar(24), volume decimal(29,12), mix decimal(29,12), unit decimal(29,12),
 new_effect decimal(29,12), discontinued decimal(29,12), nonpositive decimal(29,12), delta decimal(29,12)
);
INSERT INTO #Expected VALUES
 ('pure_volume',500,0,0,0,0,0,500),
 ('pure_mix',0,-100,0,0,0,0,-100),
 ('pure_unit',0,0,10,0,0,0,10),
 ('entry',0,0,0,150,0,0,150),
 ('exit',0,0,0,0,-150,0,-150),
 ('nonpositive',0,0,0,0,0,119,119),
 ('combined',150,-50,20,25,-12,0,133),
 ('precision',13.333333333333,0,-0.333333333333,0,0,0,13);
;WITH actual AS (
 SELECT scope,SUM(volume_effect) AS volume,SUM(mix_effect) AS mix,SUM(unit_effect) AS unit,
        SUM(new_effect) AS new_effect,SUM(discontinued_effect) AS discontinued,
        SUM(nonpositive_effect) AS nonpositive,SUM(observed_delta) AS delta
 FROM #BridgeEffects GROUP BY scope
)
SELECT COALESCE(a.scope,e.scope) AS scope,
 CASE WHEN a.scope IS NOT NULL AND e.scope IS NOT NULL
           AND ABS(a.volume-e.volume)<0.00000001 AND ABS(a.mix-e.mix)<0.00000001
           AND ABS(a.unit-e.unit)<0.00000001 AND ABS(a.new_effect-e.new_effect)<0.00000001
           AND ABS(a.discontinued-e.discontinued)<0.00000001
           AND ABS(a.nonpositive-e.nonpositive)<0.00000001 AND ABS(a.delta-e.delta)<0.00000001
      THEN 'PASS' ELSE 'FAIL' END AS status
INTO #Asserts FROM actual AS a FULL JOIN #Expected AS e ON a.scope=e.scope;
SELECT scope,status FROM #Asserts ORDER BY scope;
IF (SELECT COUNT(*) FROM #Asserts)<>8 OR EXISTS (SELECT 1 FROM #Asserts WHERE status='FAIL')
 THROW 51010, 'Bridge synthetic regression failed.', 1;
