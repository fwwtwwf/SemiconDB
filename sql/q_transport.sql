WITH paired AS (
 SELECT host,density_cm3,
   max(CASE WHEN carrier='e' THEN mu_cm2_Vs END) AS mu_n,
   max(CASE WHEN carrier='h' THEN mu_cm2_Vs END) AS mu_p,
   max(CASE WHEN carrier='e' THEN D_classical_cm2_s END) AS D_n,
   max(CASE WHEN carrier='h' THEN D_classical_cm2_s END) AS D_p
 FROM transport_model WHERE temperature_K=300 GROUP BY host,density_cm3
)
SELECT * FROM paired ORDER BY host,density_cm3;
