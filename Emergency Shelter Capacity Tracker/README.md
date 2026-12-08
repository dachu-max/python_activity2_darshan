# Emergency Shelter Capacity Tracker

A Python prototype for tracking shelter capacity during a severe-weather simulation. Shelters have fixed capacities, people arrive and depart, and the system suggests where to send new arrivals.

## Requirements

- Python 3.7 or newer
- No external libraries

## How to Run

```bash
# Scripted demo that exercises every feature and edge case
python shelter_tracker.py --demo

# Interactive menu
python shelter_tracker.py
```

## Features

| # | Requirement | Method |
|---|-------------|--------|
| 1 | Register shelters with location, capacity and facilities | `register_shelter(id, location, capacity, facilities)` |
| 2 | Record arrivals and departures | `record_arrival(shelter_id, person_ids, required_facilities)` / `record_departure(shelter_id, person_ids)` |
| 3 | Suggest a shelter with enough room and the requested facility | `suggest_shelter(party_size, required_facilities, location)` |
| 4 | Display occupancy % and list of full shelters | `occupancy_report()` / `full_shelters()` |

## Usage Example

```python
from shelter_tracker import ShelterTracker

t = ShelterTracker()
t.register_shelter("S1", "Downtown", 5, ["medical", "food"])
t.register_shelter("S2", "Riverside", 3, ["food"])

t.record_arrival("S1", ["P1", "P2"])
t.record_departure("S1", ["P1"])

shelter = t.suggest_shelter(2, required_facilities=["medical"])
print(shelter.shelter_id)        # S1

print(t.occupancy_report())
```

## Interactive Menu

```
1. Register shelter
2. Record arrival
3. Record departure
4. Suggest shelter
5. Occupancy report / full shelters
0. Exit
```

Enter multiple person IDs or facilities as comma-separated values, e.g. `P1, P2, P3` or `medical, food`.

## Edge Cases Handled

| Edge case | Behavior |
|-----------|----------|
| Arrival exceeds capacity | Rejected with `CapacityExceededError`, showing how many spots are free |
| Departure exceeds current occupancy | Rejected with `DepartureExceedsOccupancyError` |
| Departing person is not in that shelter | Rejected with `DepartureExceedsOccupancyError`, listing the IDs |
| Shelter lacks a required facility | Rejected with `MissingFacilityError`, listing what is missing |
| Duplicate person ID (already in a shelter) | Rejected with `DuplicatePersonError` |
| Duplicate person ID within one request | Rejected with `DuplicatePersonError` |
| Duplicate shelter ID | Rejected with `DuplicateShelterError` |
| Unknown shelter ID | Rejected with `ShelterNotFoundError` |
| No shelter matches a suggestion request | `suggest_shelter` returns `None` |

All arrivals and departures are **all-or-nothing**: if any check fails, no state is changed.

## Design Notes

- **One shelter per person.** A person ID can only be in one shelter at a time. This is tracked globally in `person_location`, which makes the duplicate-ID check fast.
- **Occupants are stored as a set of person IDs**, so occupancy is always the set size and cannot drift out of sync with the individual records.
- **Facilities are case-insensitive** (`"Medical"` and `"medical"` match).
- **Suggestion ranking:** candidates must have enough free spots and all requested facilities. Among them, a shelter in the preferred location wins, then the one with the most free space.
- **Custom exceptions** all inherit from `ShelterError`, so callers can catch everything with one `except ShelterError`.

## Project Structure

```
shelter_tracker.py   # Data model, tracker logic, demo and interactive menu
README.md            # This file
```

## Possible Extensions

- Timestamped log of every arrival and departure
- Save and load data as JSON
- Unit tests with `unittest` or `pytest`
- Distance-based suggestions using coordinates instead of location names
