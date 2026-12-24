INSERT INTO source SELECT * FROM raw.sources;
INSERT INTO material SELECT * FROM raw.materials;
INSERT INTO interface SELECT * FROM raw.interface;
INSERT INTO element SELECT DISTINCT trim(symbol) FROM raw.dopants;
INSERT INTO level(host,symbol,role,energy_meV,qualifier,note,source)
 SELECT host, trim(symbol), role,
        CASE unit WHEN 'eV' THEN 1000.0*energy WHEN 'meV' THEN energy END,
        qualifier, NULLIF(trim(note),''), source
 FROM raw.dopants ORDER BY host, role, symbol;
INSERT INTO mobility_fit SELECT * FROM raw.mobility;
INSERT INTO spectrum(host,wavelength_nm,optical_n,optical_k,source)
 SELECT host,
    CASE format WHEN 'm_n_k' THEN 1e9*coordinate WHEN 'eV_eps1_eps2' THEN 1239.841984332/coordinate END,
    CASE format WHEN 'm_n_k' THEN a ELSE real_index(a,b) END,
    CASE format WHEN 'm_n_k' THEN b ELSE imag_index(a,b) END,
    source
 FROM raw.spectra;
