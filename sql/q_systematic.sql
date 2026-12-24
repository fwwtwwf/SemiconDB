WITH numbered AS (
 SELECT host,wavelength_nm,optical_n,optical_k,
        row_number() OVER (PARTITION BY host ORDER BY wavelength_nm) AS sample_no
 FROM spectrum
)
SELECT * FROM numbered WHERE (sample_no-1)%100=0 ORDER BY host,wavelength_nm;
