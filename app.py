import secrets
import threading
from collections import OrderedDict

from flask import Flask, redirect, render_template_string, request

from dispatcher import Dispatcher

MAX_VISITORS = 200
MAX_CASES = 50
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 4096
visitors = OrderedDict()
lock = threading.Lock()

PAGE = """<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ambulance Dispatch Simulator</title>
<style>
body{font-family:system-ui,sans-serif;max-width:720px;margin:auto;padding:16px}
.warn{background:#b00020;color:#fff;padding:12px;border-radius:8px}
table{width:100%;border-collapse:collapse;margin-bottom:16px}
td,th{border-bottom:1px solid #ddd;padding:6px;text-align:left}
input,select,button{font-size:1rem;padding:8px;margin:4px 0}
</style>
<h1>Ambulance Dispatch Simulator</h1>
<p class="warn"><b>Demo only. No ambulance will be sent.</b>
In a real emergency in India, call <b>112</b> or <b>108</b>.</p>
{% if message %}<p><b>{{ message }}</b></p>{% endif %}
<h2>New emergency</h2>
<form method="post" action="/register">
<label>Location <select name="location">
{% for p in places %}<option>{{ p }}</option>{% endfor %}
</select></label>
<label>Severity (1-10)
<input type="number" name="severity" min="1" max="10" value="5" required></label>
<button>Register</button>
</form>
<form method="post" action="/dispatch"><button>Dispatch waiting cases</button></form>
<h2>Cases</h2>
<table><tr><th>ID<th>Location<th>Severity<th>Status<th>Ambulance</tr>
{% for e in cases %}<tr><td>E{{ 100 + e.id }}<td>{{ e.location }}<td>{{ e.severity }}
<td>{{ e.status }}<td>{{ e.ambulance or "-" }}</tr>
{% endfor %}</table>
<h2>Ambulances</h2>
<table><tr><th>ID<th>Location<th>Status</tr>
{% for a in fleet %}<tr><td>{{ a.id }}<td>{{ a.location }}<td>
{% if a.emergency %}<form method="post" action="/complete">
<input type="hidden" name="ambulance" value="{{ a.id }}">
Busy <button>Complete</button></form>{% else %}Available{% endif %}</tr>
{% endfor %}</table>
</html>"""


def current(create=False):
    key = request.cookies.get("visitor")
    if key in visitors:
        visitors.move_to_end(key)
        return key, visitors[key]
    desk = Dispatcher(":memory:")
    if not create:
        return None, desk
    key = secrets.token_urlsafe(16)
    visitors[key] = desk
    if len(visitors) > MAX_VISITORS:
        visitors.popitem(last=False)
    return key, desk


def show(desk, message=""):
    return render_template_string(
        PAGE,
        message=message,
        places=desk.graph.adj,
        cases=desk.rows("emergencies"),
        fleet=desk.rows("ambulances"),
    )


@app.get("/")
def home():
    with lock:
        return show(current()[1])


@app.post("/<action>")
def act(action):
    with lock:
        key, desk = current(create=True)
        try:
            if action == "register":
                if len(desk.rows("emergencies")) >= MAX_CASES:
                    raise ValueError("Demo limit reached")
                desk.register(
                    "Demo",
                    "0000000000",
                    request.form.get("location", ""),
                    "demo",
                    request.form.get("severity", ""),
                )
                message = "Case registered"
            elif action == "dispatch":
                result = desk.dispatch()
                message = (
                    "; ".join(
                        f"E{100+e}: {a} via {' to '.join(r)} ({t} units)"
                        for e, a, r, t in result
                    )
                    or "Nothing to dispatch"
                )
            elif action == "complete":
                desk.complete(request.form.get("ambulance", ""))
                message = "Assignment completed"
            else:
                return redirect("/")
        except ValueError as error:
            message = f"Error: {error}"
        response = app.make_response(show(desk, message))
        response.set_cookie("visitor", key, httponly=True, samesite="Lax")
        return response


if __name__ == "__main__":
    app.run()
