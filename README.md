# Food-Rescue-Network
🍲 Food Donation & Rescue Tracker
A Python Flask web application that tracks food donations from individuals, restaurants, and organizations, and matches them with NGOs in need.  
The app uses SQLite for storage and Bootstrap for a clean, responsive interface.

📌 Features
Track donations with donor name, type, food item, quantity, and location
Register NGOs and automatically assign pending donations in their area
Separate views for waiting and delivered donations
List NGOs that are waiting for food
Responsive Bootstrap-based design

🔧 Requirements
Python 3.7+
Flask
SQLite (included in Python)

📦 Installation
Clone the repository or download the script

Install dependencies
pip install flask

Run the application
python donation.py
# or
python app.py

Access in your browser
http://127.0.0.1:5000

🚀 Deployment (Free Hosting on Render)
Push your code to GitHub
Create a requirements.txt:
flask

Create a Procfile:
web: python donation.py

Deploy via https://render.com by connecting your GitHub repository

🗄 Database
donations – Stores donation details and status
ngos – Stores registered NGO information

📷 Screenshots
(Add screenshots of your running app here)
