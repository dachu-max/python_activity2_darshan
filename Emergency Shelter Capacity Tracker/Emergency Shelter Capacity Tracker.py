"""
Emergency Shelter Capacity Tracker (prototype)

Features
  1. Register shelters (location, capacity, facilities)
  2. Record arrivals and departures (by person ID)
  3. Suggest a shelter with enough room + requested facilities
  4. Show occupancy % and list of full shelters

Edge cases handled
  - Arrival exceeds capacity
  - Departure exceeds current occupancy / person not in that shelter
  - Shelter lacks a required facility
  - Duplicate person ID (already sheltered somewhere, or repeated in one request)

Run:  python shelter_tracker.py          -> interactive menu
      python shelter_tracker.py --demo   -> scripted demo of all edge cases
"""

import sys


# ----------------------------------------------------------------- errors ---
class ShelterError(Exception):
    """Base class for all tracker errors."""


class DuplicateShelterError(ShelterError):
    pass


class ShelterNotFoundError(ShelterError):
    pass


class CapacityExceededError(ShelterError):
    pass


class DepartureExceedsOccupancyError(ShelterError):
    pass


class MissingFacilityError(ShelterError):
    pass


class DuplicatePersonError(ShelterError):
    pass


# ------------------------------------------------------------------ model ---
class Shelter:
    def __init__(self, shelter_id, location, capacity, facilities):
        if capacity <= 0:
            raise ValueError("Capacity must be a positive integer.")
        self.shelter_id = shelter_id
        self.location = location
        self.capacity = capacity
        self.facilities = {f.strip().lower() for f in facilities if f.strip()}
        self.occupants = set()  # person IDs currently inside

    @property
    def occupancy(self):
        return len(self.occupants)

    @property
    def available(self):
        return self.capacity - self.occupancy

    @property
    def occupancy_pct(self):
        return self.occupancy / self.capacity * 100

    @property
    def is_full(self):
        return self.occupancy >= self.capacity


class ShelterTracker:
    def __init__(self):
        self.shelters = {}       # shelter_id -> Shelter
        self.person_location = {}  # person_id -> shelter_id (global duplicate check)

    # 1. Register ------------------------------------------------------------
    def register_shelter(self, shelter_id, location, capacity, facilities=()):
        if shelter_id in self.shelters:
            raise DuplicateShelterError(f"Shelter '{shelter_id}' already exists.")
        self.shelters[shelter_id] = Shelter(shelter_id, location, capacity, facilities)
        return self.shelters[shelter_id]

    def _get(self, shelter_id):
        try:
            return self.shelters[shelter_id]
        except KeyError:
            raise ShelterNotFoundError(f"Shelter '{shelter_id}' not found.")

    # 2. Arrivals / departures ----------------------------------------------
    def record_arrival(self, shelter_id, person_ids, required_facilities=()):
        """Admit people. All-or-nothing: nothing changes if any check fails."""
        shelter = self._get(shelter_id)
        person_ids = list(person_ids)

        # Duplicate within the same request
        repeated = {p for p in person_ids if person_ids.count(p) > 1}
        if repeated:
            raise DuplicatePersonError(
                f"Person ID(s) repeated in request: {sorted(repeated)}")

        # Duplicate across the system (already in a shelter)
        already = {p: self.person_location[p] for p in person_ids
                   if p in self.person_location}
        if already:
            details = ", ".join(f"{p} (in {s})" for p, s in already.items())
            raise DuplicatePersonError(f"Already sheltered: {details}")

        # Required facilities
        need = {f.strip().lower() for f in required_facilities if f.strip()}
        missing = need - shelter.facilities
        if missing:
            raise MissingFacilityError(
                f"{shelter_id} lacks required facility: {sorted(missing)}")

        # Capacity
        if len(person_ids) > shelter.available:
            raise CapacityExceededError(
                f"{shelter_id} has {shelter.available} free spot(s); "
                f"{len(person_ids)} arriving.")

        for p in person_ids:
            shelter.occupants.add(p)
            self.person_location[p] = shelter_id

    def record_departure(self, shelter_id, person_ids):
        """Release people. All-or-nothing."""
        shelter = self._get(shelter_id)
        person_ids = list(person_ids)

        if len(person_ids) > shelter.occupancy:
            raise DepartureExceedsOccupancyError(
                f"{shelter_id} has only {shelter.occupancy} occupant(s); "
                f"{len(person_ids)} departing.")

        not_here = [p for p in person_ids if p not in shelter.occupants]
        if not_here:
            raise DepartureExceedsOccupancyError(
                f"Not registered in {shelter_id}: {not_here}")

        for p in person_ids:
            shelter.occupants.remove(p)
            del self.person_location[p]

    # 3. Suggest -------------------------------------------------------------
    def suggest_shelter(self, party_size, required_facilities=(), location=None):
        """Return the best matching Shelter, or None.

        Candidates must have enough free spots and all required facilities.
        Ranking: same location first (if given), then most free capacity.
        """
        need = {f.strip().lower() for f in required_facilities if f.strip()}
        candidates = [s for s in self.shelters.values()
                      if s.available >= party_size and need <= s.facilities]
        if not candidates:
            return None

        def rank(s):
            same_loc = location is not None and s.location.lower() == location.lower()
            return (not same_loc, -s.available)

        return min(candidates, key=rank)

    # 4. Reports -------------------------------------------------------------
    def full_shelters(self):
        return [s for s in self.shelters.values() if s.is_full]

    def occupancy_report(self):
        lines = [f"{'ID':<8}{'Location':<16}{'Occ/Cap':<10}{'Occ %':>7}  "
                 f"{'Status':<7} Facilities"]
        lines.append("-" * 78)
        for s in self.shelters.values():
            status = "FULL" if s.is_full else "open"
            lines.append(
                f"{s.shelter_id:<8}{s.location:<16}"
                f"{s.occupancy}/{s.capacity:<8}{s.occupancy_pct:>6.1f}%  "
                f"{status:<7} {', '.join(sorted(s.facilities)) or '-'}")
        full = self.full_shelters()
        lines.append("")
        lines.append("Full shelters: " +
                     (", ".join(s.shelter_id for s in full) if full else "none"))
        return "\n".join(lines)


# ------------------------------------------------------------------- demo ---
def _try(label, fn, *args, **kwargs):
    try:
        result = fn(*args, **kwargs)
        print(f"[OK]    {label}")
        return result
    except ShelterError as e:
        print(f"[ERROR] {label}\n        -> {type(e).__name__}: {e}")


def run_demo():
    t = ShelterTracker()
    print("=== Registering shelters ===")
    t.register_shelter("S1", "Downtown", 5, ["medical", "food", "pets"])
    t.register_shelter("S2", "Riverside", 3, ["food"])
    t.register_shelter("S3", "Hilltop", 4, ["medical", "wheelchair"])
    _try("Duplicate shelter ID", t.register_shelter, "S1", "Elsewhere", 10)

    print("\n=== Normal arrivals ===")
    _try("2 arrive at S1", t.record_arrival, "S1", ["P1", "P2"])
    _try("3 arrive at S2 (fills it)", t.record_arrival, "S2", ["P3", "P4", "P5"])

    print("\n=== Edge cases ===")
    _try("Arrival exceeds capacity (S1 free=3, 4 arrive)",
         t.record_arrival, "S1", ["P6", "P7", "P8", "P9"])
    _try("Departure exceeds occupancy (S1 has 2, 3 leave)",
         t.record_departure, "S1", ["P1", "P2", "P99"])
    _try("Person not in this shelter (P3 is in S2)",
         t.record_departure, "S1", ["P3"])
    _try("Missing facility (S2 has no 'medical')",
         t.record_arrival, "S2", ["P10"], ["medical"])
    _try("Duplicate person ID (P1 already in S1)",
         t.record_arrival, "S3", ["P1"])
    _try("Duplicate ID inside one request",
         t.record_arrival, "S3", ["P20", "P20"])

    print("\n=== Suggestions ===")
    for size, fac, loc in [(2, ["medical"], None), (1, ["food"], "Riverside"),
                           (3, ["wheelchair"], None), (1, ["pets"], None)]:
        s = t.suggest_shelter(size, fac, loc)
        print(f"Party of {size}, needs {fac}, near {loc}: "
              f"{s.shelter_id + ' (' + s.location + ')' if s else 'NO MATCH'}")

    print("\n=== Departure, then report ===")
    _try("P3 leaves S2", t.record_departure, "S2", ["P3"])
    print()
    print(t.occupancy_report())


# ------------------------------------------------------------ interactive ---
def _split(text):
    return [x.strip() for x in text.split(",") if x.strip()]


def run_menu():
    t = ShelterTracker()
    menu = """
=== Emergency Shelter Tracker ===
1. Register shelter
2. Record arrival
3. Record departure
4. Suggest shelter
5. Occupancy report / full shelters
0. Exit
"""
    while True:
        print(menu)
        choice = input("Choose: ").strip()
        try:
            if choice == "1":
                sid = input("Shelter ID: ").strip()
                loc = input("Location: ").strip()
                cap = int(input("Capacity: "))
                fac = _split(input("Facilities (comma-separated): "))
                t.register_shelter(sid, loc, cap, fac)
                print("Registered.")
            elif choice == "2":
                sid = input("Shelter ID: ").strip()
                ids = _split(input("Person IDs (comma-separated): "))
                need = _split(input("Required facilities (optional): "))
                t.record_arrival(sid, ids, need)
                print("Arrival recorded.")
            elif choice == "3":
                sid = input("Shelter ID: ").strip()
                ids = _split(input("Person IDs (comma-separated): "))
                t.record_departure(sid, ids)
                print("Departure recorded.")
            elif choice == "4":
                size = int(input("Party size: "))
                need = _split(input("Required facilities (optional): "))
                loc = input("Preferred location (optional): ").strip() or None
                s = t.suggest_shelter(size, need, loc)
                if s:
                    print(f"Suggested: {s.shelter_id} in {s.location} "
                          f"({s.available} spots free)")
                else:
                    print("No shelter matches those requirements.")
            elif choice == "5":
                print(t.occupancy_report())
            elif choice == "0":
                break
            else:
                print("Invalid choice.")
        except ShelterError as e:
            print(f"Error: {e}")
        except ValueError as e:
            print(f"Invalid input: {e}")


if __name__ == "__main__":
    run_demo() if "--demo" in sys.argv else run_menu()