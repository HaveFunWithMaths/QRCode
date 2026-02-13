from flask import Flask, redirect, request, render_template_string
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import json
import requests

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///analytics.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Database Model
class Scan(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    place_id = db.Column(db.String(100), nullable=False)
    source_url = db.Column(db.String(500), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    ip_address = db.Column(db.String(50), nullable=True)
    user_agent = db.Column(db.String(500), nullable=True)
    city = db.Column(db.String(100), nullable=True)
    country = db.Column(db.String(100), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "place_id": self.place_id,
            "timestamp": self.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "ip": self.ip_address,
            "city": self.city,
            "country": self.country,
            "device": self.user_agent
        }

with app.app_context():
    db.create_all()

def get_location(ip):
    try:
        if ip == '127.0.0.1':
            return "Localhost", "Localhost"
        response = requests.get(f"http://ip-api.com/json/{ip}")
        data = response.json()
        if data['status'] == 'success':
            return data.get('city', 'Unknown'), data.get('country', 'Unknown')
    except:
        pass
    return "Unknown", "Unknown"

@app.route('/scan/<place_id>')
def scan(place_id):
    # Destination mapping - in a real app, this could be in the DB
    destinations = {
        "gaur_nitai": "https://www.google.com/maps/search/?api=1&query=Gaur+Nitai+Home&query_place_id=ChIJJ_BJPgCXyzsRNafL2Vt8F-s",
        "main_entrance": "https://www.google.com/maps/search/?api=1&query=Main+Entrance",
    }
    
    target_url = destinations.get(place_id, "https://www.google.com")
    
    # Track analytics
    ip = request.remote_addr
    ua = request.headers.get('User-Agent')
    city, country = get_location(ip)
    
    new_scan = Scan(
        place_id=place_id,
        source_url=target_url,
        ip_address=ip,
        user_agent=ua,
        city=city,
        country=country
    )
    db.session.add(new_scan)
    db.session.commit()
    
    return redirect(target_url)

@app.route('/dashboard')
def dashboard():
    scans = Scan.query.order_by(Scan.timestamp.desc()).all()
    
    # Simple statistics
    total_scans = len(scans)
    scans_by_place = {}
    scans_by_day = {}
    
    for s in scans:
        scans_by_place[s.place_id] = scans_by_place.get(s.place_id, 0) + 1
        day = s.timestamp.strftime("%Y-%m-%d")
        scans_by_day[day] = scans_by_day.get(day, 0) + 1

    html_template = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>QR Analytics Dashboard</title>
        <style>
            body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #f4f7f6; margin: 0; padding: 20px; color: #333; }
            .container { max-width: 1000px; margin: auto; background: white; padding: 30px; border-radius: 12px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); }
            h1 { color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 10px; }
            .stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin-bottom: 30px; }
            .stat-card { background: #3498db; color: white; padding: 20px; border-radius: 8px; text-align: center; }
            .stat-card h3 { margin: 0; font-size: 14px; opacity: 0.8; }
            .stat-card p { margin: 10px 0 0; font-size: 24px; font-weight: bold; }
            table { width: 100%; border-collapse: collapse; margin-top: 20px; }
            th, td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
            th { background-color: #f8f9fa; color: #2c3e50; }
            tr:hover { background-color: #f1f1f1; }
            .tag { padding: 4px 8px; border-radius: 4px; font-size: 12px; font-weight: bold; background: #e0e0e0; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>QR Scan Analytics</h1>
            
            <div class="stats-grid">
                <div class="stat-card">
                    <h3>Total Scans</h3>
                    <p>{{ total_scans }}</p>
                </div>
                <div class="stat-card" style="background: #27ae60;">
                    <h3>Today's Scans</h3>
                    <p>{{ today_count }}</p>
                </div>
                <div class="stat-card" style="background: #e67e22;">
                    <h3>Unique Places</h3>
                    <p>{{ unique_places }}</p>
                </div>
            </div>

            <h2>Recent Activity</h2>
            <table>
                <thead>
                    <tr>
                        <th>Time</th>
                        <th>Place ID</th>
                        <th>Location</th>
                        <th>Device</th>
                        <th>IP</th>
                    </tr>
                </thead>
                <tbody>
                    {% for scan in scans %}
                    <tr>
                        <td>{{ scan.timestamp.strftime('%Y-%m-%d %H:%M:%S') }}</td>
                        <td><span class="tag">{{ scan.place_id }}</span></td>
                        <td>{{ scan.city }}, {{ scan.country }}</td>
                        <td style="font-size: 11px; max-width: 200px; overflow: hidden; text-overflow: ellipsis;">{{ scan.user_agent }}</td>
                        <td>{{ scan.ip_address }}</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </body>
    </html>
    """
    
    today_str = datetime.utcnow().strftime("%Y-%m-%d")
    today_count = scans_by_day.get(today_str, 0)
    unique_places = len(scans_by_place)
    
    return render_template_string(html_template, 
                                 scans=scans, 
                                 total_scans=total_scans, 
                                 today_count=today_count, 
                                 unique_places=unique_places)

if __name__ == '__main__':
    print("Starting Analytics Server...")
    print("Dashboard available at: http://127.0.0.1:5000/dashboard")
    print("QR Scan endpoint: http://127.0.0.1:5000/scan/<place_id>")
    app.run(debug=True, port=5000)
