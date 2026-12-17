-- First add up next week's needs for each component.
CREATE TEMP VIEW component_demand AS
SELECT n.item_id, SUM(n.quantity) AS required
FROM fact_production_need n
CROSS JOIN report_settings s
WHERE n.required_on > s.as_of
  AND n.required_on <= date(s.as_of, '+7 days')
GROUP BY n.item_id;

-- Then match each component to its stock. A missing stock row remains unknown.
CREATE TEMP VIEW component_shortages AS
SELECT i.item_name, i.unit, d.required, s.on_hand - s.reserved AS available,
       MAX(d.required - (s.on_hand - s.reserved), 0) AS gap
FROM component_demand d
JOIN dim_item i ON d.item_id = i.item_id
LEFT JOIN fact_inventory_snapshot s ON d.item_id = s.item_id;
