-- Low-field reference inputs at a common total impurity concentration.
SELECT host,temperature_K,density_cm3,Eg_eV,eps_r,eps_r*8.8541878128e-14 AS epsilon_F_cm,
       Nc_cm3,Nv_cm3,ni_calc_cm3,ni_calc_cm3*ni_calc_cm3 AS ni_squared_cm6,
       e.mu_cm2_Vs AS mu_n_cm2_Vs,h.mu_cm2_Vs AS mu_p_cm2_Vs,
       e.D_classical_cm2_s AS Dn_cm2_s,h.D_classical_cm2_s AS Dp_cm2_s
FROM material JOIN intrinsic_model USING(host)
JOIN transport_model e USING(host,temperature_K)
JOIN transport_model h USING(host,temperature_K,density_cm3)
WHERE e.carrier='e' AND h.carrier='h' AND density_cm3 IN (1e14,1e15,1e16,1e17,1e18,1e19)
ORDER BY host,density_cm3;
