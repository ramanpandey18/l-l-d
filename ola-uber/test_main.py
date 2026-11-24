"""Run: python -m unittest test_uber_lld_short -v"""
import threading
import unittest

from uber_lld_short import (DriverStatus, Location, RideError, RideService, RideStatus, VehicleType)

PICKUP = Location(12.9716, 77.5946)
DROP = Location(13.0358, 77.5970)   # ~7 km away
NEAR = Location(12.9750, 77.5990)
MID = Location(12.9900, 77.6200)
FAR = Location(13.2000, 77.9000)    # outside 5 km radius
CAB = VehicleType.CAB


def make(*drivers):
    svc = RideService()
    svc.add_rider("r1", "Asha")
    svc.add_rider("r2", "Bob")
    for did, loc, vt in drivers:
        svc.add_driver(did, did, vt, loc)
        svc.go_online(did)
    return svc


class TestRides(unittest.TestCase):
    def test_nearest_driver_assigned(self):
        svc = make(("far", MID, CAB), ("near", NEAR, CAB))
        ride = svc.request_ride("r1", PICKUP, DROP, CAB)
        self.assertEqual(ride.driver_id, "near")
        self.assertEqual(svc.drivers["near"].status, DriverStatus.ON_TRIP)

    def test_no_driver_cases(self):
        svc = make(("bike", NEAR, VehicleType.BIKE), ("faraway", FAR, CAB))
        with self.assertRaises(RideError):
            svc.request_ride("r1", PICKUP, DROP, CAB)       # wrong type / out of radius

    def test_full_flow_and_driver_freed(self):
        svc = make(("d1", NEAR, CAB))
        ride = svc.request_ride("r1", PICKUP, DROP, CAB)
        svc.start_ride(ride.id, ride.otp)
        fare = svc.complete_ride(ride.id)
        self.assertEqual(ride.status, RideStatus.COMPLETED)
        self.assertAlmostEqual(fare, 50 + 14 * PICKUP.distance_km(DROP), places=1)
        self.assertEqual(svc.drivers["d1"].status, DriverStatus.AVAILABLE)
        self.assertEqual(svc.drivers["d1"].location, DROP)
        self.assertIsNone(svc.riders["r1"].active_ride)

    def test_wrong_otp(self):
        svc = make(("d1", NEAR, CAB))
        ride = svc.request_ride("r1", PICKUP, DROP, CAB)
        with self.assertRaises(RideError):
            svc.start_ride(ride.id, "wrong")

    def test_illegal_transitions(self):
        svc = make(("d1", NEAR, CAB))
        ride = svc.request_ride("r1", PICKUP, DROP, CAB)
        with self.assertRaises(RideError):
            svc.complete_ride(ride.id)                      # not started
        svc.start_ride(ride.id, ride.otp)
        with self.assertRaises(RideError):
            svc.cancel_ride(ride.id)                        # already started

    def test_cancel_frees_driver_and_rider(self):
        svc = make(("d1", NEAR, CAB))
        ride = svc.request_ride("r1", PICKUP, DROP, CAB)
        svc.cancel_ride(ride.id)
        self.assertEqual(svc.drivers["d1"].status, DriverStatus.AVAILABLE)
        svc.request_ride("r1", PICKUP, DROP, CAB)           # can book again

    def test_one_active_ride_per_rider(self):
        svc = make(("d1", NEAR, CAB), ("d2", MID, CAB))
        svc.request_ride("r1", PICKUP, DROP, CAB)
        with self.assertRaises(RideError):
            svc.request_ride("r1", PICKUP, DROP, CAB)

    def test_driver_cannot_go_offline_on_trip(self):
        svc = make(("d1", NEAR, CAB))
        svc.request_ride("r1", PICKUP, DROP, CAB)
        with self.assertRaises(RideError):
            svc.go_offline("d1")

    def test_estimate_vs_vehicle_type(self):
        svc = make(("b", NEAR, VehicleType.BIKE), ("c", NEAR, CAB))
        bike = svc.request_ride("r1", PICKUP, DROP, VehicleType.BIKE)
        cab = svc.request_ride("r2", PICKUP, DROP, CAB)
        self.assertLess(bike.estimated_fare, cab.estimated_fare)

    def test_concurrent_requests_one_driver(self):
        svc = RideService()
        n = 20
        for i in range(n):
            svc.add_rider(f"r{i}", f"R{i}")
        svc.add_driver("d1", "D", CAB, NEAR)
        svc.go_online("d1")
        ok, barrier = [], threading.Barrier(n)

        def book(i):
            barrier.wait()
            try:
                ok.append(svc.request_ride(f"r{i}", PICKUP, DROP, CAB))
            except RideError:
                pass

        ts = [threading.Thread(target=book, args=(i,)) for i in range(n)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        self.assertEqual(len(ok), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
