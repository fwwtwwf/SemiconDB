SELECT name AS table_name,
 (SELECT count(*) FROM pragma_table_info(m.name)) AS columns,
 (SELECT count(DISTINCT id) FROM pragma_foreign_key_list(m.name)) AS foreign_keys
FROM sqlite_schema m WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;
