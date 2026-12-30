# Emergency Route & Ambulance Dispatcher

A Python console simulation that prioritises emergencies by severity and assigns the nearest free ambulance over a weighted road network.

## Features

- Priority queue: highest severity first, then earliest registration
- Dijkstra's shortest path, run once per emergency, with the full route shown
- SQLite storage, so records survive restarts
- Input validation and unit tests
- Standard library only

## Requirements

Python 3.8 or later.

## Run

```
python dispatcher.py
```

Records are saved in `dispatch.db` in the current folder. Delete that file to start afresh.

## Test

```
python -m unittest -v
```

## Example

For an emergency at Bus Stand with all four ambulances free:

```
E101 -> A02 | College -> Bus Stand | 5 units
```

## How it works

1. Waiting emergencies go into a heap ordered by severity, then ID.
2. For each one, Dijkstra runs from the accident location. Roads are two-way, so one run gives the distance to every ambulance.
3. The nearest free ambulance is marked busy until the assignment is completed.

## Project structure

| File | Purpose |
| --- | --- |
| `dispatcher.py` | Road graph, dispatch logic and console menu |
| `test_dispatcher.py` | Unit tests |

## Limitations

This is an academic simulation with 8 fixed locations, 4 ambulances and illustrative distances. It has no GPS or live traffic, and dispatch is greedy rather than globally optimal. Not for real emergency use.

## Web demo

```
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. Each visitor gets a separate temporary sandbox, and no names or phone numbers are collected.

To host it, use the start command `gunicorn --workers 1 app:app`. Use one worker because sandboxes are held in memory.

**Demo only: no ambulance is sent. In a real emergency in India, call 112 or 108.**
