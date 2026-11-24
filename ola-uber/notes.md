# Uber / Ola LLD – Short Notes (75-min interview)

Files: `uber_lld_short.py` · `test_uber_lld_short.py` · this file
Run: `python uber_lld_short.py` · `python -m unittest test_uber_lld_short -v`

## 1. Time plan
| Min | Do |
|-----|----|
| 0–8 | Requirements + scope (say what you're skipping) |
| 8–15 | Entities, enums, class diagram |
| 15–55 | Code: models → strategies → `RideService` |
| 55–65 | Walk through a demo / write 2–3 tests |
| 65–75 | Concurrency + extensions + scaling questions |

## 2. Functional requirements (say these)
- Rider requests a ride (pickup, drop, vehicle type) → gets fare estimate
- System assigns the **nearest available driver** of that vehicle type within a radius
- Rider gives **OTP** to driver to start; driver completes; fare calculated
- Rider can **cancel before start**
- Driver goes online/offline; one active ride per rider and per driver

**Out of scope (state it):** payments, ratings, surge pricing, driver accept/reject, pooling, real maps, persistence.

## 3. Non-functional requirements
- **Consistency** – a driver is never assigned to two riders (lock around find + assign)
- **Low latency** – matching in <1 s (geo-index at scale)
- **Extensible** – new vehicle type / fare rule / matching rule without editing the service
- **Scalable & available** – stateless services, state in Redis/DB, shard by city
- **Secure** – OTP so the right rider gets in the right car

## 4. Design
```
RideService (facade, holds a lock)
 ├── MatchingStrategy ◄── NearestDriver          (add: HighestRated…)
 └── FareStrategy     ◄── PerKmFare              (add: Surge decorator…)
Models: Rider, Driver, Ride, Location        Enums: VehicleType, DriverStatus, RideStatus
```
Patterns: **Strategy** (matching, fare), **State** (ride transition table), **Facade** (`RideService`).

**Ride states**
```
ASSIGNED ──start(OTP)──► STARTED ──complete──► COMPLETED
    └──────cancel──────► CANCELLED        (cancel not allowed after STARTED)
```
**Driver states:** `OFFLINE → AVAILABLE → ON_TRIP → AVAILABLE`

## 5. Formulas
- Distance: Haversine (`2R·asin(√a)`, R = 6371 km). In an interview, Euclidean is fine if you say so.
- Fare: `base + per_km × distance` → BIKE 20+6/km, AUTO 30+10/km, CAB 50+14/km
- Matching: filter (AVAILABLE, same type, within radius) → pick min distance

## 6. Concurrency (they will ask)
- Race: two riders both see driver D as AVAILABLE → both assign D.
- Fix: one `Lock` around "pick driver + set ON_TRIP". Driver status is the reservation.
- Limitation: global lock serializes all cities. Scale-up: per-driver lock, Redis `SET driver:id NX EX`, or DB `UPDATE … WHERE status='AVAILABLE'`.

## 7. Edge cases (all in tests)
No driver / wrong vehicle / outside radius · wrong OTP · complete before start · cancel after start · rider books twice · driver offline while on trip · 20 concurrent requests, 1 driver → exactly 1 wins.

## 8. Extensions – one-line answers
| Ask | Answer |
|-----|--------|
| Driver accept/reject | Add `OFFERED` driver status + `REQUESTED` ride status; on reject exclude that driver and re-run matching; timeout = reject |
| Surge pricing | `SurgeStrategy(demand, supply) → multiplier`; wrap fare; lock multiplier at request time |
| Payments | `PaymentStrategy` (Cash/Wallet/Card) called in `complete_ride` |
| Notifications | Observer: service emits events, `NotificationService` subscribes |
| Ratings | After COMPLETED: rating on ride, running average on driver |
| Cancel fee | Charge if cancelled after driver assigned |
| Scale driver search | Geohash/H3/QuadTree/Redis GEO instead of scanning all drivers (O(N)) |
| Millions of location pings | Kafka → Redis GEO, keep latest position only, ping every 3–5 s |
| New vehicle type | Add enum value + rate row |
| Pooling / scheduled rides | Ride holds multiple legs / `scheduled_at` + scheduler triggers matching |

## 9. Simplifications to admit
Auto-assignment (no accept step) · straight-line distance · O(N) driver scan · in-memory only · driver location updates only at trip end.
