SELECT host,count(*) AS points,min(wavelength_nm) AS start_nm,max(wavelength_nm) AS end_nm,
       min(optical_n) AS min_index,max(optical_n) AS max_index,source
FROM spectrum GROUP BY host,source ORDER BY points DESC;
