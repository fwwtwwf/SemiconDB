SELECT symbol,density_cm3,ionized_fraction,p_cm3,rho_ohm_cm
FROM effects WHERE host='InGaAs' AND role='A' AND density_cm3 BETWEEN 1e15 AND 1e17
ORDER BY energy_meV,density_cm3;
