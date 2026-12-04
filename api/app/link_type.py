"""Route type of a segment, derived from the kinds of its two end sites (sites.type). Never stored or uploaded.

- both ends data_center              -> DC-DC
- one end data_center, other toc     -> DC-TOC
- one end data_center, other any     -> Metro
- everything else                    -> Trunk

Use over a query that joins sites as `a` (site A) and `b` (site B).
"""
ROUTE_TYPE_SQL = """(CASE
    WHEN a.type = 'data_center' AND b.type = 'data_center' THEN 'DC-DC'
    WHEN a.type = 'data_center' AND b.type = 'toc' THEN 'DC-TOC'
    WHEN a.type = 'toc' AND b.type = 'data_center' THEN 'DC-TOC'
    WHEN a.type = 'data_center' OR b.type = 'data_center' THEN 'Metro'
    ELSE 'Trunk'
  END)"""
