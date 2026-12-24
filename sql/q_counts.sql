SELECT 'material' AS table_name, count(*) AS rows FROM material
UNION ALL SELECT 'interface',count(*) FROM interface
UNION ALL SELECT 'source',count(*) FROM source
UNION ALL SELECT 'element',count(*) FROM element
UNION ALL SELECT 'level',count(*) FROM level
UNION ALL SELECT 'spectrum',count(*) FROM spectrum
UNION ALL SELECT 'mobility_fit',count(*) FROM mobility_fit
UNION ALL SELECT 'intrinsic_model',count(*) FROM intrinsic_model
UNION ALL SELECT 'transport_model',count(*) FROM transport_model
UNION ALL SELECT 'ionization_model',count(*) FROM ionization_model;
