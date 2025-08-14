from flask import Flask, request, redirect, url_for, render_template_string
import sqlite3

app = Flask(__name__)
DB_FILE = "donations.db"

# ---------- DATABASE SETUP ----------
def init_db():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()

    # Donations table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS donations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            donor_name TEXT,
            donor_type TEXT,
            item TEXT,
            quantity INTEGER,
            location TEXT,
            status TEXT DEFAULT 'Waiting',
            claimed_by INTEGER
        )
    ''')

    # NGOs table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS ngos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ngo_name TEXT,
            location TEXT
        )
    ''')

    conn.commit()
    conn.close()

# ---------- DB FUNCTIONS ----------
def fetch_pending():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
        SELECT id, donor_name, donor_type, item, quantity, location 
        FROM donations WHERE status='Waiting'
    """)
    rows = cur.fetchall()
    conn.close()
    return rows

def fetch_delivered():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
        SELECT d.id, d.donor_name, d.donor_type, d.item, d.quantity, d.location, n.ngo_name
        FROM donations d
        LEFT JOIN ngos n ON d.claimed_by = n.id
        WHERE d.status='Delivered'
    """)
    rows = cur.fetchall()
    conn.close()
    return rows

def fetch_waiting_ngos():
    """
    Fetch NGOs waiting for donations (no pending donations in their location)
    """
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
        SELECT n.ngo_name, n.location,
               (SELECT COUNT(*) FROM donations d WHERE d.location=n.location AND d.status='Waiting') AS pending_count
        FROM ngos n
    """)
    ngos = cur.fetchall()
    conn.close()
    # Only NGOs with no pending donations
    waiting_ngos = [n for n in ngos if n[2] == 0]
    return waiting_ngos

def add_donation(donor_name, donor_type, item, quantity, location):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO donations (donor_name, donor_type, item, quantity, location) 
        VALUES (?, ?, ?, ?, ?)
    """, (donor_name, donor_type, item, quantity, location))
    conn.commit()
    conn.close()

def add_ngo(ngo_name, location):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("INSERT INTO ngos (ngo_name, location) VALUES (?, ?)", (ngo_name, location))
    ngo_id = cur.lastrowid

    # Assign waiting donations in this location to this NGO
    cur.execute("SELECT id FROM donations WHERE location=? AND status='Waiting'", (location,))
    waiting_ids = cur.fetchall()
    for (donation_id,) in waiting_ids:
        cur.execute("""
            UPDATE donations
            SET status='Delivered', claimed_by=?
            WHERE id=?
        """, (ngo_id, donation_id))

    conn.commit()
    conn.close()

# ---------- FLASK ROUTES ----------
@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        if "donor_name" in request.form:
            add_donation(
                request.form["donor_name"],
                request.form["donor_type"],
                request.form["item"],
                int(request.form["quantity"]),
                request.form["location"]
            )
        elif "ngo_name" in request.form:
            add_ngo(
                request.form["ngo_name"],
                request.form["ngo_location"]
            )

    pending = fetch_pending()
    delivered = fetch_delivered()
    waiting_ngos = fetch_waiting_ngos()

    html = render_template_string("""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Food Donation Tracker</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
        <style>
            h2 { margin-top: 20px; }
            .status-waiting { background-color: #ffc107; color: black; padding: 4px 8px; border-radius: 4px; }
            .status-delivered { background-color: #28a745; color: white; padding: 4px 8px; border-radius: 4px; }
        </style>
    </head>
    <body class="container mt-4">
        <h1 class="text-center mb-4">🍲 Food Donation Tracker</h1>

        <!-- Add Donation Form -->
        <div class="card p-3 mb-4">
            <h4>Add Donation</h4>
            <form method="post">
                <div class="row g-2">
                    <div class="col"><input class="form-control" name="donor_name" placeholder="Donor Name" required></div>
                    <div class="col">
                        <select class="form-control" name="donor_type">
                            <option>Individual</option>
                            <option>Restaurant</option>
                            <option>Organization</option>
                        </select>
                    </div>
                    <div class="col"><input class="form-control" name="item" placeholder="Item" required></div>
                    <div class="col"><input type="number" class="form-control" name="quantity" placeholder="Quantity" required></div>
                    <div class="col"><input class="form-control" name="location" placeholder="Location" required></div>
                    <div class="col"><button class="btn btn-primary w-100">Add Donation</button></div>
                </div>
            </form>
        </div>

        <!-- Register NGO Form -->
        <div class="card p-3 mb-4">
            <h4>Register NGO</h4>
            <form method="post">
                <div class="row g-2">
                    <div class="col"><input class="form-control" name="ngo_name" placeholder="NGO Name" required></div>
                    <div class="col"><input class="form-control" name="ngo_location" placeholder="Location" required></div>
                    <div class="col"><button class="btn btn-success w-100">Register NGO</button></div>
                </div>
            </form>
        </div>

        <!-- Waiting Donations -->
        <h2>⏳ Waiting Donations</h2>
        <table class="table table-striped">
            <thead class="table-dark">
                <tr><th>ID</th><th>Donor</th><th>Type</th><th>Item</th><th>Quantity</th><th>Location</th><th>Status</th><th>Claimed By</th></tr>
            </thead>
            <tbody>
                {% for d in pending %}
                <tr>
                    <td>{{ d[0] }}</td>
                    <td>{{ d[1] }}</td>
                    <td>{{ d[2] }}</td>
                    <td>{{ d[3] }}</td>
                    <td>{{ d[4] }}</td>
                    <td>{{ d[5] }}</td>
                    <td><span class="status-waiting">Waiting</span></td>
                    <td>-</td>
                </tr>
                {% else %}
                <tr><td colspan="8" class="text-center">No waiting donations</td></tr>
                {% endfor %}
            </tbody>
        </table>

        <!-- Delivered Donations -->
        <h2>✅ Delivered Donations</h2>
        <table class="table table-striped">
            <thead class="table-dark">
                <tr><th>ID</th><th>Donor</th><th>Type</th><th>Item</th><th>Quantity</th><th>Location</th><th>Status</th><th>Claimed By</th></tr>
            </thead>
            <tbody>
                {% for d in delivered %}
                <tr>
                    <td>{{ d[0] }}</td>
                    <td>{{ d[1] }}</td>
                    <td>{{ d[2] }}</td>
                    <td>{{ d[3] }}</td>
                    <td>{{ d[4] }}</td>
                    <td>{{ d[5] }}</td>
                    <td><span class="status-delivered">Delivered</span></td>
                    <td>{{ d[6] if d[6] else '-' }}</td>
                </tr>
                {% else %}
                <tr><td colspan="8" class="text-center">No delivered donations</td></tr>
                {% endfor %}
            </tbody>
        </table>

        <!-- Waiting NGOs -->
        <h2>🕒 NGOs Waiting for Food</h2>
        <table class="table table-striped">
            <thead class="table-dark">
                <tr><th>NGO Name</th><th>Location</th></tr>
            </thead>
            <tbody>
                {% for n in waiting_ngos %}
                <tr>
                    <td>{{ n[0] }}</td>
                    <td>{{ n[1] }}</td>
                </tr>
                {% else %}
                <tr><td colspan="2" class="text-center">No NGOs waiting</td></tr>
                {% endfor %}
            </tbody>
        </table>

    </body>
    </html>
    """, pending=pending, delivered=delivered, waiting_ngos=waiting_ngos)

    return html

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
