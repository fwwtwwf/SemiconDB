SELECT 'level.note' AS field,sum(note IS NULL) AS missing FROM level
UNION ALL SELECT 'level.energy_meV',sum(energy_meV IS NULL) FROM level
UNION ALL SELECT 'material.ni_ref_cm3',sum(ni_ref_cm3 IS NULL) FROM material;
