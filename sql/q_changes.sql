WITH decades AS (
 SELECT host,carrier,density_cm3,mu_cm2_Vs,
        lag(mu_cm2_Vs) OVER (PARTITION BY host,carrier ORDER BY density_cm3) AS previous
 FROM transport_model WHERE temperature_K=300
 AND density_cm3 IN (1e14,1e15,1e16,1e17,1e18,1e19)
)
SELECT *,round(100*(mu_cm2_Vs/previous-1),2) AS change_pct FROM decades
ORDER BY host,carrier,density_cm3;
