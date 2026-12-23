# Implement Bloom filters to skip negative DB lookups: background

## Notes
Standard Bloom filters have **zero false negatives** (if properly updated) and a tunable **false positive** rate `p`—only 'definitely absent' is conclusive.

## Result format
A properly sized, double-hashed Bloom filter cutting negative DB/disk lookups by >=99 % with zero false negatives.

## Failure cases
- False-positive rate climbs rapidly above target `p`: item count exceeded `n` or hash function has poor avalanche distribution—switch to xxHash64/MurmurHash3 and rebuild with larger `m`.
- Users report newly created items returning 404: writes bypassed the filter or asynchronous CDC lagged—fall back directly to the authoritative store whenever lag is detected, and update the filter synchronously (or dual-write during rebuilds) before exposing keys.

## Sources (checked 2026-12-23)
- Redis Stack Documentation: Bloom Filter Probabilistic Data Structure (https://redis.io/docs/latest/develop/data-types/probabilistic/bloom-filter/)
- RocksDB Official Wiki: RocksDB Bloom Filter Sizing & Implementation (https://github.com/meta/rocksdb/wiki/RocksDB-Bloom-Filter)
