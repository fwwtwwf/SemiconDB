SELECT host,role,count(*) AS levels,
       round(100.0*count(*)/sum(count(*)) OVER (),2) AS share_pct,
       sum(qualifier='lower_bound') AS bounds
FROM level GROUP BY host,role HAVING count(*)>=2 ORDER BY levels DESC,host,role;
