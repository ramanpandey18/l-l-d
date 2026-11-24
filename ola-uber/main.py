"""
Uber / Ola LLD - interview-sized version (~150 lines).  Run: python uber_lld_short.py

Flow: request_ride -> nearest free driver auto-assigned (ASSIGNED, OTP generated)
      -> start_ride(otp) -> complete_ride        (cancel allowed before start)
"""
import itertools
import math
import random
import threading
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional


class VehicleType(Enum):
    BIKE = "BIKE"
    AUTO = "AUTO"
    CAB = "CAB"


class DriverStatus(Enum):
    OFFLINE = "OFFLINE"
    AVAILABLE = "AVAILABLE"
    ON_TRIP = "ON_TRIP"


class RideStatus(Enum):
    ASSIGNED = "ASSIGNED"
    STARTED = "STARTED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


# State machine: which transitions are legal
TRANSITIONS = {
    RideStatus.ASSIGNED: {RideStatus.STARTED, RideStatus.CANCELLED},
    RideStatus.STARTED: {RideStatus.COMPLETED},
    RideStatus.COMPLETED: set(),
    RideStatus.CANCELLED: set(),
}


class RideError(Exception):
    pass


# ----------------------------- models ------------------------------------ #
@dataclass(frozen=True)
class Location:
    lat: float
    lon: float

    def distance_km(self, o: "Location") -> float:  # haversine
        p1, p2 = math.radians(self.lat), math.radians(o.lat)
        a = (math.sin((p2 - p1) / 2) ** 2
             + math.cos(p1) * math.cos(p2) * math.sin(math.radians(o.lon - self.lon) / 2) ** 2)
        return 2 * 6371 * math.asin(math.sqrt(a))


@dataclass
class Rider:
    id: str
    name: str
    active_ride: Optional[str] = None


@dataclass
class Driver:
    id: str
    name: str
    vehicle_type: VehicleType
    location: Location
    status: DriverStatus = DriverStatus.OFFLINE


@dataclass
class Ride:
    id: str
    rider_id: str
    driver_id: str
    pickup: Location
    drop: Location
    vehicle_type: VehicleType
    otp: str
    estimated_fare: float
    status: RideStatus = RideStatus.ASSIGNED
    final_fare: Optional[float] = None

    def move_to(self, new: RideStatus) -> None:
        if new not in TRANSITIONS[self.status]:
            raise RideError(f"Illegal transition {self.status.value} -> {new.value}")
        self.status = new


# ----------------------------- strategies -------------------------------- #
class MatchingStrategy(ABC):
    @abstractmethod
    def pick(self, drivers: List[Driver], pickup: Location, vt: VehicleType,
             radius_km: float) -> Optional[Driver]: ...


class NearestDriver(MatchingStrategy):
    def pick(self, drivers, pickup, vt, radius_km):
        best = None
        for d in drivers:
            if d.status != DriverStatus.AVAILABLE or d.vehicle_type != vt:
                continue
            dist = d.location.distance_km(pickup)
            if dist <= radius_km and (best is None or dist < best[0]):
                best = (dist, d)
        return best[1] if best else None


class FareStrategy(ABC):
    @abstractmethod
    def fare(self, vt: VehicleType, distance_km: float) -> float: ...


class PerKmFare(FareStrategy):
    RATES = {VehicleType.BIKE: (20, 6), VehicleType.AUTO: (30, 10), VehicleType.CAB: (50, 14)}  # base, per km

    def fare(self, vt, distance_km):
        base, per_km = self.RATES[vt]
        return round(base + per_km * distance_km, 2)


# ----------------------------- service ----------------------------------- #
class RideService:
    def __init__(self, matching: MatchingStrategy = None, fare: FareStrategy = None, radius_km: float = 5.0):
        self.matching = matching or NearestDriver()
        self.fare = fare or PerKmFare()
        self.radius_km = radius_km
        self.riders: Dict[str, Rider] = {}
        self.drivers: Dict[str, Driver] = {}
        self.rides: Dict[str, Ride] = {}
        self._ids = itertools.count(1)
        self._lock = threading.Lock()   # makes "find driver + mark ON_TRIP" atomic

    def add_rider(self, rid, name):
        self.riders[rid] = Rider(rid, name)

    def add_driver(self, did, name, vt, loc):
        self.drivers[did] = Driver(did, name, vt, loc)

    def go_online(self, did):
        self.drivers[did].status = DriverStatus.AVAILABLE

    def go_offline(self, did):
        d = self.drivers[did]
        if d.status == DriverStatus.ON_TRIP:
            raise RideError("Driver is on a trip")
        d.status = DriverStatus.OFFLINE

    def request_ride(self, rider_id, pickup, drop, vt) -> Ride:
        with self._lock:
            rider = self.riders[rider_id]
            if rider.active_ride:
                raise RideError("Rider already has an active ride")
            driver = self.matching.pick(list(self.drivers.values()), pickup, vt, self.radius_km)
            if driver is None:
                raise RideError("No drivers available")
            driver.status = DriverStatus.ON_TRIP
            ride = Ride(f"R{next(self._ids)}", rider_id, driver.id, pickup, drop, vt,
                        otp=f"{random.randint(0, 9999):04d}",
                        estimated_fare=self.fare.fare(vt, pickup.distance_km(drop)))
            self.rides[ride.id] = ride
            rider.active_ride = ride.id
            return ride

    def start_ride(self, ride_id, otp):
        with self._lock:
            ride = self.rides[ride_id]
            if otp != ride.otp:
                raise RideError("Wrong OTP")
            ride.move_to(RideStatus.STARTED)

    def complete_ride(self, ride_id, distance_km: float = None) -> float:
        with self._lock:
            ride = self.rides[ride_id]
            ride.move_to(RideStatus.COMPLETED)
            dist = distance_km if distance_km is not None else ride.pickup.distance_km(ride.drop)
            ride.final_fare = self.fare.fare(ride.vehicle_type, dist)
            self._release(ride, driver_location=ride.drop)
            return ride.final_fare

    def cancel_ride(self, ride_id):
        with self._lock:
            ride = self.rides[ride_id]
            ride.move_to(RideStatus.CANCELLED)
            self._release(ride)

    def _release(self, ride, driver_location=None):
        driver = self.drivers[ride.driver_id]
        driver.status = DriverStatus.AVAILABLE
        if driver_location:
            driver.location = driver_location
        self.riders[ride.rider_id].active_ride = None


# ----------------------------- demo -------------------------------------- #
if __name__ == "__main__":
    svc = RideService()
    svc.add_rider("r1", "Asha")
    svc.add_driver("d1", "Ravi", VehicleType.CAB, Location(12.975, 77.599))
    svc.add_driver("d2", "Sunil", VehicleType.CAB, Location(12.990, 77.620))
    svc.go_online("d1")
    svc.go_online("d2")

    ride = svc.request_ride("r1", Location(12.9716, 77.5946), Location(13.0358, 77.5970), VehicleType.CAB)
    print(f"{ride.id} assigned to {ride.driver_id}, est fare {ride.estimated_fare}, status {ride.status.value}")
    svc.start_ride(ride.id, ride.otp)
    print("fare charged:", svc.complete_ride(ride.id), "| status:", ride.status.value)
    