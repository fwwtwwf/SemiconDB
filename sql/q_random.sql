SELECT host,wavelength_nm,optical_n,optical_k FROM spectrum
WHERE wavelength_nm BETWEEN 900 AND 1700 ORDER BY random() LIMIT 10;
