import heapq
import sqlite3

ROADS = [
    ("Hospital", "College", 3),
    ("Hospital", "Sector 62", 2),
    ("College", "Market", 4),
    ("Sector 62", "Market", 2),
    ("Market", "Railway Station", 3),
    ("Sector 62", "Sector 18", 4),
    ("Sector 18", "Railway Station", 3),
    ("College", "Bus Stand", 5),
    ("Bus Stand", "City Mall", 2),
    ("City Mall", "Railway Station", 4),
]
FLEET = [
    ("A01", "Hospital"),
    ("A02", "College"),
    ("A03", "Sector 62"),
    ("A04", "Market"),
]
MENU = (
    "\n1. Register  2. Available ambulances  3. Dispatch"
    "\n4. Complete  5. Emergencies  6. All ambulances  7. Exit"
)


class Graph:
    def __init__(self, roads):
        self.adj = {}
        for a, b, d in roads:
            self.adj.setdefault(a, []).append((b, d))
            self.adj.setdefault(b, []).append((a, d))

    def dijkstra(self, source):
        dist, parent, heap = {source: 0}, {}, [(0, source)]
        while heap:
            d, node = heapq.heappop(heap)
            if d > dist[node]:
                continue
            for nxt, w in self.adj[node]:
                if d + w < dist.get(nxt, float("inf")):
                    dist[nxt], parent[nxt] = d + w, node
                    heapq.heappush(heap, (d + w, nxt))
        return dist, parent


class Dispatcher:
    def __init__(self, path="dispatch.db"):
        self.graph = Graph(ROADS)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        with self.db:
            self.db.execute(
                "CREATE TABLE IF NOT EXISTS ambulances("
                "id TEXT PRIMARY KEY, location TEXT, emergency INTEGER)"
            )
            self.db.execute(
                "CREATE TABLE IF NOT EXISTS emergencies("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, contact TEXT, "
                "location TEXT, description TEXT, severity INTEGER, "
                "status TEXT DEFAULT 'Waiting', ambulance TEXT)"
            )
            self.db.executemany(
                "INSERT OR IGNORE INTO ambulances VALUES(?,?,NULL)", FLEET
            )

    def location(self, text):
        for place in self.graph.adj:
            if place.lower() == text.strip().lower():
                return place
        raise ValueError("Unknown location")

    def register(self, name, contact, location, description, severity):
        name, contact, description = name.strip(), contact.strip(), description.strip()
        if not name or not description:
            raise ValueError("Name and description are required")
        if len(contact) != 10 or not (contact.isascii() and contact.isdigit()):
            raise ValueError("Contact number must be 10 digits")
        if not 1 <= int(severity) <= 10:
            raise ValueError("Severity must be from 1 to 10")
        with self.db:
            cur = self.db.execute(
                "INSERT INTO emergencies"
                "(name, contact, location, description, severity) "
                "VALUES (?, ?, ?, ?, ?)",
                (name, contact, self.location(location), description, int(severity)),
            )
        return cur.lastrowid

    def dispatch(self):
        queue = [
            (-r["severity"], r["id"], r["location"])
            for r in self.db.execute("SELECT * FROM emergencies WHERE status='Waiting'")
        ]
        heapq.heapify(queue)
        free = {
            r["id"]: r["location"]
            for r in self.db.execute("SELECT * FROM ambulances WHERE emergency IS NULL")
        }
        assigned = []
        with self.db:
            while queue and free:
                _, eid, place = heapq.heappop(queue)
                dist, parent = self.graph.dijkstra(place)
                best = min(free, key=lambda a: (dist[free[a]], a))
                route = [free.pop(best)]
                total = dist[route[0]]
                while route[-1] != place:
                    route.append(parent[route[-1]])
                self.db.execute(
                    "UPDATE ambulances SET emergency=? WHERE id=?", (eid, best)
                )
                self.db.execute(
                    "UPDATE emergencies "
                    "SET status='In Progress', ambulance=? WHERE id=?",
                    (best, eid),
                )
                assigned.append((eid, best, route, total))
        return assigned

    def complete(self, ambulance):
        ambulance = ambulance.strip().upper()
        row = self.db.execute(
            "SELECT e.id, e.location FROM ambulances a "
            "JOIN emergencies e ON e.id = a.emergency WHERE a.id = ?",
            (ambulance,),
        ).fetchone()
        if row is None:
            raise ValueError("No active assignment for that ambulance")
        with self.db:
            self.db.execute(
                "UPDATE emergencies SET status='Completed' WHERE id=?", (row["id"],)
            )
            self.db.execute(
                "UPDATE ambulances SET location=?,emergency=NULL WHERE id=?",
                (row["location"], ambulance),
            )
        return row["id"]

    def rows(self, table):
        if table not in ("ambulances", "emergencies"):
            raise ValueError("Unknown table")
        return [dict(r) for r in self.db.execute(f"SELECT * FROM {table} ORDER BY id")]


def main():
    app = Dispatcher()
    while True:
        print(MENU)
        try:
            choice = input("Choice: ").strip()
            if choice == "1":
                print("Locations:", ", ".join(app.graph.adj))
                fields = (
                    "Patient name",
                    "Contact",
                    "Location",
                    "Description",
                    "Severity (1-10)",
                )
                eid = app.register(*[input(f"{f}: ") for f in fields])
                print(f"Registered E{100+eid}")
            elif choice in ("2", "6"):
                for a in app.rows("ambulances"):
                    if choice == "6" or a["emergency"] is None:
                        print(
                            a["id"],
                            a["location"],
                            "Busy" if a["emergency"] else "Available",
                            sep=" | ",
                        )
            elif choice == "3":
                result = app.dispatch()
                for eid, amb, route, total in result:
                    print(f"E{100+eid} -> {amb} | {' -> '.join(route)} | {total} units")
                if not result:
                    print("Nothing to dispatch (no waiting case or free ambulance)")
            elif choice == "4":
                print(f"E{100+app.complete(input('Ambulance ID: '))} completed")
            elif choice == "5":
                for e in app.rows("emergencies"):
                    print(
                        f"E{100+e['id']}",
                        e["name"],
                        e["location"],
                        e["severity"],
                        e["status"],
                        e["ambulance"] or "-",
                        sep=" | ",
                    )
            elif choice == "7":
                break
            else:
                print("Enter 1 to 7")
        except ValueError as error:
            print("Error:", error)
        except (EOFError, KeyboardInterrupt):
            break


if __name__ == "__main__":
    main()
