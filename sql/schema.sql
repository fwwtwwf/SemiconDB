CREATE TABLE source (
 id TEXT PRIMARY KEY CHECK(length(trim(id))>0),
 database_name TEXT NOT NULL, url TEXT NOT NULL CHECK(url LIKE 'https://%'),
 locator TEXT NOT NULL
) STRICT;
CREATE TABLE material (
 host TEXT PRIMARY KEY CHECK(length(trim(host))>0), formula TEXT NOT NULL UNIQUE,
 alloy INTEGER NOT NULL CHECK(alloy IN (0,1)),
 temperature_K INTEGER NOT NULL CHECK(temperature_K=300),
 Eg_eV REAL NOT NULL CHECK(Eg_eV>0),
 Nc_cm3 REAL NOT NULL CHECK(Nc_cm3>0), Nv_cm3 REAL NOT NULL CHECK(Nv_cm3>0),
 ni_ref_cm3 REAL NOT NULL CHECK(ni_ref_cm3>0), eps_r REAL NOT NULL CHECK(eps_r>1),
 chi_eV REAL NOT NULL CHECK(chi_eV>0), lattice_A REAL NOT NULL CHECK(lattice_A>0),
 band_source TEXT NOT NULL REFERENCES source, basic_source TEXT NOT NULL REFERENCES source
) STRICT;
CREATE TABLE interface (
 left_host TEXT NOT NULL REFERENCES material, right_host TEXT NOT NULL REFERENCES material,
 abs_dEc_eV REAL NOT NULL CHECK(abs_dEc_eV>=0), abs_dEv_eV REAL NOT NULL CHECK(abs_dEv_eV>=0),
 source TEXT NOT NULL REFERENCES source, PRIMARY KEY(left_host,right_host), CHECK(left_host<>right_host)
) STRICT;
CREATE TABLE element (
 symbol TEXT PRIMARY KEY CHECK(symbol GLOB '[A-Z]' OR symbol GLOB '[A-Z][a-z]')
) STRICT;
CREATE TABLE level (
 id INTEGER PRIMARY KEY, host TEXT NOT NULL REFERENCES material,
 symbol TEXT NOT NULL REFERENCES element, role TEXT NOT NULL CHECK(role IN ('D','A')),
 energy_meV REAL NOT NULL CHECK(energy_meV>0),
 qualifier TEXT NOT NULL CHECK(qualifier IN ('listed','approx','lower_bound')),
 note TEXT CHECK(length(trim(note))>0), source TEXT NOT NULL REFERENCES source,
 UNIQUE(host,symbol,role)
) STRICT;
CREATE TABLE mobility_fit (
 host TEXT NOT NULL REFERENCES material, carrier TEXT NOT NULL CHECK(carrier IN ('e','h')),
 mu_min REAL NOT NULL CHECK(mu_min>0), mu_max REAL NOT NULL CHECK(mu_max>mu_min),
 nref_cm3 REAL NOT NULL CHECK(nref_cm3>0), exponent REAL NOT NULL CHECK(exponent>0),
 t1 REAL NOT NULL, t2 REAL NOT NULL, source TEXT NOT NULL REFERENCES source,
 PRIMARY KEY(host,carrier)
) STRICT;
CREATE TABLE spectrum (
 id INTEGER PRIMARY KEY, host TEXT NOT NULL REFERENCES material,
 wavelength_nm REAL NOT NULL CHECK(wavelength_nm>0),
 optical_n REAL NOT NULL CHECK(optical_n>0), optical_k REAL NOT NULL CHECK(optical_k>=0),
 source TEXT NOT NULL REFERENCES source, UNIQUE(host,wavelength_nm)
) STRICT;
-- Computed data are kept apart from the input records.
CREATE TABLE intrinsic_model (
 host TEXT PRIMARY KEY REFERENCES material, ni_calc_cm3 REAL NOT NULL CHECK(ni_calc_cm3>0)
) STRICT;
CREATE TABLE transport_model (
 host TEXT NOT NULL, carrier TEXT NOT NULL, temperature_K INTEGER NOT NULL CHECK(temperature_K>0),
 density_cm3 REAL NOT NULL CHECK(density_cm3>0), mu_cm2_Vs REAL NOT NULL CHECK(mu_cm2_Vs>0),
 D_classical_cm2_s REAL NOT NULL CHECK(D_classical_cm2_s>0),
 PRIMARY KEY(temperature_K,host,carrier,density_cm3),
 FOREIGN KEY(host,carrier) REFERENCES mobility_fit(host,carrier)
) STRICT, WITHOUT ROWID;
CREATE TABLE ionization_model (
 level_id INTEGER NOT NULL REFERENCES level, density_cm3 REAL NOT NULL CHECK(density_cm3>0),
 ionized_fraction REAL NOT NULL CHECK(ionized_fraction>0 AND ionized_fraction<=1),
 n_cm3 REAL NOT NULL CHECK(n_cm3>0), p_cm3 REAL NOT NULL CHECK(p_cm3>0),
 sigma_S_cm REAL NOT NULL CHECK(sigma_S_cm>0), rho_ohm_cm REAL NOT NULL CHECK(rho_ohm_cm>0),
 PRIMARY KEY(level_id,density_cm3)
) STRICT, WITHOUT ROWID;
CREATE VIEW effects AS
 SELECT l.host, l.symbol, l.role, l.energy_meV, i.density_cm3,
   i.ionized_fraction, i.density_cm3*i.ionized_fraction AS ionized_cm3,
   i.n_cm3, i.p_cm3, i.sigma_S_cm, i.rho_ohm_cm, l.source
 FROM ionization_model i JOIN level l ON i.level_id=l.id;
