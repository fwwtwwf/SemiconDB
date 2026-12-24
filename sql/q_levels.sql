SELECT host,symbol,role,energy_meV,qualifier,coalesce(note,'—') AS note,source
FROM level ORDER BY host,role,energy_meV,symbol;
