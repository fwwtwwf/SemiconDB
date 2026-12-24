SELECT host,formula,temperature_K,Eg_eV,eps_r,chi_eV,lattice_A,Nc_cm3,Nv_cm3,
       ni_ref_cm3,ni_calc_cm3,round(100*(ni_calc_cm3/ni_ref_cm3-1),2) AS ni_difference_pct
FROM material JOIN intrinsic_model USING(host) ORDER BY Eg_eV;
