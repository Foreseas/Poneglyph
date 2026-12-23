---
name: query-geospatial-data-with-postgis
description: "Use this when storing and querying locations (nearest stores, within radius, inside polygon) in PostgreSQL/PostGIS or similar. Covers geography vs geometry types, SRID 4326 and lon/lat order, ST_DWithin with indexes instead of ST_Distance filters, KNN ordering with <->, and projections for area/length."
metadata:
  version: "1.0.1"
  tags: "postgis, geospatial, geography, srid, st-dwithin, knn, location-queries"
  example-task: "Find stores within 5 km of a user, sorted by distance; our query using ST_Distance(...) < 5000 on 2M rows scans everything and returns wrong results near poles."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Query geospatial data with postgis

## Decision table

| Situation | Do |
| --- | --- |
| Global lat/lon data, distances in meters | geography(Point, 4326) |
| Radius filter | ST_DWithin(geog, point, meters) (uses GiST index); not ST_Distance < x |
| Nearest N | ORDER BY geog <-> point LIMIT N (KNN with GiST) |
| Heavy planar analysis in a region | geometry with a suitable projected SRID |

## Commands and code

```sql
CREATE TABLE store (id bigint PRIMARY KEY, geog geography(Point, 4326));
CREATE INDEX ON store USING gist (geog);
SELECT id, ST_Distance(geog, p) AS m
FROM store, (SELECT ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography AS p) q
WHERE ST_DWithin(geog, p, 5000)
ORDER BY geog <-> p LIMIT 20;  -- sphere distance; re-sort by ST_Distance for spheroid accuracy
```

## Pitfalls

- ST_MakePoint takes (longitude, latitude); swapping them is the most common bug.
- geometry in SRID 4326 measures distances in degrees, not meters.
- Functions on the column (ST_Distance(...) < x) prevent index use.
- Polygons crossing the antimeridian need special handling or geography type.
