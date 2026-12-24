-- Compare at a common dose within each role. D = donor, A = acceptor.
SELECT host,role,symbol,energy_meV,density_cm3,100*ionized_fraction AS ionized_pct,
       n_cm3,p_cm3,sigma_S_cm,rho_ohm_cm,
       100*(rho_ohm_cm/min(rho_ohm_cm) OVER (PARTITION BY host,role)-1) AS rho_above_min_pct
FROM effects WHERE (role='A' AND density_cm3=1e17) OR (role='D' AND density_cm3=1e16)
ORDER BY host,role,rho_ohm_cm,symbol;
