from flask import Flask, request, redirect, url_for, render_template_string
import sqlite3

DB_NAME = "food_rescue.db"
app = Flask(__name__)

# ---------- DATABASE SETUP ----------
def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    # Donations table
    c.execute("""
        CREATE TABLE IF NOT EXISTS donations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            restaurant_name TEXT,
            item_name TEXT,
            quantity INTEGER,
            location TEXT,
            status TEXT DEFAULT 'Waiting',
            donor_status TEXT DEFAULT 'Pending',
            claimed_by INTEGER
        )
    """)

    # NGOs table
    c.execute("""
        CREATE TABLE IF NOT EXISTS ngos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ngo_name TEXT,
            location TEXT,
            contact TEXT
        )
    """)

    conn.commit()
    conn.close()

init_db()

# ---------- DB FUNCTIONS ----------
def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def fetch_waiting():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT d.id, d.restaurant_name, d.item_name, d.quantity, d.location, 
               d.status, d.donor_status, n.ngo_name
        FROM donations d
        LEFT JOIN ngos n ON d.claimed_by = n.id
        WHERE d.status='Waiting'
        ORDER BY d.id DESC
    """)
    rows = cur.fetchall()
    conn.close()
    return rows

def fetch_delivered():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT d.id, d.restaurant_name, d.item_name, d.quantity, d.location, 
               d.status, d.donor_status, n.ngo_name
        FROM donations d
        LEFT JOIN ngos n ON d.claimed_by = n.id
        WHERE d.status='Delivered'
        ORDER BY d.id DESC
    """)
    rows = cur.fetchall()
    conn.close()
    return rows

def fetch_waiting_ngos():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT n.ngo_name, n.location,
               (SELECT COUNT(*) FROM donations d WHERE d.location=n.location AND d.status='Waiting') AS pending_count
        FROM ngos n
    """)
    ngos = cur.fetchall()
    conn.close()
    # Return only NGOs with no pending donations
    return [n for n in ngos if n["pending_count"] == 0]

# ---------- FLASK ROUTES ----------
@app.route("/", methods=["GET"])
def index():
    waiting = fetch_waiting()
    delivered = fetch_delivered()
    waiting_ngos = fetch_waiting_ngos()
    return render_template_string(TEMPLATE_INDEX, waiting=waiting, delivered=delivered, waiting_ngos=waiting_ngos)

@app.route("/add_donation", methods=["POST"])
def add_donation():
    restaurant_name = request.form["restaurant_name"]
    item_name = request.form["item_name"]
    quantity = int(request.form["quantity"])
    location = request.form["location"]

    conn = get_db()
    c = conn.cursor()
    # Insert with proper default values for status and donor_status
    c.execute("""
        INSERT INTO donations (restaurant_name, item_name, quantity, location, status, donor_status, claimed_by)
        VALUES (?, ?, ?, ?, 'Waiting', 'Pending', NULL)
    """, (restaurant_name, item_name, quantity, location))
    conn.commit()
    conn.close()
    return redirect(url_for("index"))

@app.route("/add_ngo", methods=["POST"])
def add_ngo():
    ngo_name = request.form["ngo_name"]
    location = request.form["location"]
    contact = request.form["contact"]

    conn = get_db()
    c = conn.cursor()
    c.execute("INSERT INTO ngos (ngo_name, location, contact) VALUES (?, ?, ?)", 
              (ngo_name, location, contact))
    ngo_id = c.lastrowid

    # Assign waiting donations to this NGO
    c.execute("SELECT id FROM donations WHERE location=? AND status='Waiting'", (location,))
    waiting_ids = c.fetchall()
    for (donation_id,) in waiting_ids:
        c.execute("""
            UPDATE donations
            SET status='Delivered', donor_status='Donated', claimed_by=?
            WHERE id=?
        """, (ngo_id, donation_id))
    conn.commit()
    conn.close()
    return redirect(url_for("index"))

# ---------- HTML TEMPLATE ----------
TEMPLATE_INDEX = """
<!DOCTYPE html>
<html>
<head>
    <title>Food Rescue Network</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { background-color: #f8f9fa; }
        h2 { margin-top: 20px; }
        .table thead { background-color: #343a40; color: white; }
        .status-waiting { background-color: #ffc107; color: black; padding: 4px 8px; border-radius: 4px; }
        .status-delivered { background-color: #28a745; color: white; padding: 4px 8px; border-radius: 4px; }
    </style>
</head>
<body class="container">

<h1 class="text-center mt-4 mb-4">🍲 Food Rescue Network</h1>

<!-- Add Donation Form -->
<div class="card p-3 mb-4">
    <h4>Add Donation</h4>
    <form method="post" action="{{ url_for('add_donation') }}">
        <div class="row">
            <div class="col"><input class="form-control" name="restaurant_name" placeholder="Restaurant Name" required></div>
            <div class="col"><input class="form-control" name="item_name" placeholder="Item Name" required></div>
            <div class="col"><input type="number" class="form-control" name="quantity" placeholder="Quantity" required></div>
            <div class="col"><input class="form-control" name="location" placeholder="Location" required></div>
            <div class="col"><button class="btn btn-primary w-100">Add</button></div>
        </div>
    </form>
</div>

<!-- Add NGO Form -->
<div class="card p-3 mb-4">
    <h4>Register NGO</h4>
    <form method="post" action="{{ url_for('add_ngo') }}">
        <div class="row">
            <div class="col"><input class="form-control" name="ngo_name" placeholder="NGO Name" required></div>
            <div class="col"><input class="form-control" name="location" placeholder="Location" required></div>
            <div class="col"><input class="form-control" name="contact" placeholder="Contact" required></div>
            <div class="col"><button class="btn btn-success w-100">Register</button></div>
        </div>
    </form>
</div>

<!-- Waiting Donations -->
<h2>⏳ Waiting Donations</h2>
<table class="table table-striped">
<thead>
<tr>
<th>ID</th><th>Restaurant</th><th>Item</th><th>Qty</th><th>Location</th><th>Status</th><th>Donor Status</th><th>Claimed By</th>
</tr>
</thead>
<tbody>
{% for d in waiting %}
<tr>
<td>{{ d.id }}</td>
<td>{{ d.restaurant_name }}</td>
<td>{{ d.item_name }}</td>
<td>{{ d.quantity }}</td>
<td>{{ d.location }}</td>
<td><span class="status-waiting">{{ d.status }}</span></td>
<td>{{ d.donor_status }}</td>
<td>{{ d.ngo_name if d.ngo_name else '-' }}</td>
</tr>
{% else %}
<tr><td colspan="8" class="text-center">No waiting donations</td></tr>
{% endfor %}
</tbody>
</table>

<!-- Delivered Donations -->
<h2>✅ Delivered Donations</h2>
<table class="table table-striped">
<thead>
<tr>
<th>ID</th><th>Restaurant</th><th>Item</th><th>Qty</th><th>Location</th><th>Status</th><th>Donor Status</th><th>Claimed By</th>
</tr>
</thead>
<tbody>
{% for d in delivered %}
<tr>
<td>{{ d.id }}</td>
<td>{{ d.restaurant_name }}</td>
<td>{{ d.item_name }}</td>
<td>{{ d.quantity }}</td>
<td>{{ d.location }}</td>
<td><span class="status-delivered">{{ d.status }}</span></td>
<td>{{ d.donor_status }}</td>
<td>{{ d.ngo_name if d.ngo_name else '-' }}</td>
</tr>
{% else %}
<tr><td colspan="8" class="text-center">No delivered donations</td></tr>
{% endfor %}
</tbody>
</table>

<!-- NGOs Waiting for Food -->
<h2>🕒 NGOs Waiting for Food</h2>
<table class="table table-striped">
<thead>
<tr><th>NGO Name</th><th>Location</th></tr>
</thead>
<tbody>
{% for n in waiting_ngos %}
<tr><td>{{ n.ngo_name }}</td><td>{{ n.location }}</td></tr>
{% else %}
<tr><td colspan="2" class="text-center">No NGOs waiting</td></tr>
{% endfor %}
</tbody>
</table>

</body>
</html>
"""

if __name__ == "__main__":
    app.run(debug=True)
