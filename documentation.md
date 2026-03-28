# Comprehensive Project Documentation: BMTC AI Navigator

## 1. Project Objective
This project aimed to build an AI-powered Natural Language interface for a BMTC bus route database. The core engineering challenge was translating natural human text directly into SQL filtering logic within Google Cloud, bypassing intermediate LLM JSON parsing.

---

## 2. Database Initialization & Schema
We provisioned a Google Cloud AlloyDB instance (`bmtc-cluster`) and securely connected to it via Cloud Shell. We created the core dataset using the following SQL constraint logic:

```sql
CREATE TABLE bus_routes (
    route_id SERIAL PRIMARY KEY,
    route_number VARCHAR(20) NOT NULL,
    route_name VARCHAR(100),
    start_point VARCHAR(100),
    end_point VARCHAR(100),
    route_type VARCHAR(50), 
    frequency_minutes INT,
    fare_ordinary_rupees INT,
    fare_ac_rupees INT
);
```

---

## 3. Data Ingestion (Dataset Values)
We populated the table with the following simulated BMTC bus route data:

```sql
INSERT INTO bus_routes (route_id, route_number, route_name, start_point, end_point, route_type, frequency_minutes, fare_ordinary_rupees, fare_ac_rupees) VALUES
(1,'500C','Electronic City Express','Kempegowda Bus Station','Electronic City Phase 1','Express',18,15,35),
(2,'401','Whitefield Direct','Kempegowda Bus Station','Whitefield ITPL Gate','Ordinary',24,20,30),
(3,'201R','Yelahanka Route','Kempegowda Bus Station','Yelahanka New Town','Ordinary',16,25,20),
(4,'300','Bannerghatta Road','Kempegowda Bus Station','Bannerghatta National Park','Ordinary',20,30,25),
(5,'KIA-8','Airport Express','Kempegowda Bus Station','Kempegowda International Airport','Vajra AC',12,30,250),
(6,'335E','Marathahalli Express','Shivajinagar','Marathahalli Bridge','Express',14,20,25),
(7,'G5','Silk Board to ITPL','Silk Board Junction','ITPL Main Gate','Express',10,15,20),
(8,'150','Koramangala Circular','BTM Layout','Koramangala 80 Feet Road','Ordinary',22,20,15);
```

---

## 4. AI Engine Integration & Challenges

### Challenge A: The Legacy Extension Bug
**The Problem**: We initially attempted to use the `alloydb_ai_nl` extension to register schemas manually using `g_manage_configuration()`. This consistently threw `Resource Not Found` errors because it was natively attempting to invoke older Vertex AI models inside Google Cloud that are incompatible with new Gemini models.
**The Solution**: By analyzing a Google "Neighbor Loop" Codelab, we abandoned the GUI-wrapper extensions. We instead utilized the raw `ai.if()` SQL function provided by the `google_ml_integration` pipeline. 

### Challenge B: Network Isolation & SSL Enforcement
**The Problem**: The Python `pg8000` driver threw a fatal `ClientAuthentication` error: `no pg_hba.conf entry... no encryption`. Google Cloud AlloyDB strictly rejects unencrypted TCP connections. Additionally, running the app locally in Cloud Shell caused a `TimeoutError [Errno 110]` because the terminal sits outside the secure Virtual Private Cloud (VPC).
**The Solution**: We explicitly injected an `ssl_context` via Python to aggressively force the connection to encrypt. We solved the VPC isolation by physically attaching the Cloud Run container deployment to the default network routing (`--vpc-egress=all-traffic`), creating a private tunnel.

---

## 5. The Application Code

### `app.py` (The AI-SQL Engine)
This file handles the forced SSL connection and translates the Natural Language prompt into a Gemini evaluation query on every single row:

```python
import os
import ssl 
import traceback
from flask import Flask, request, jsonify, render_template
from sqlalchemy import create_engine, text

app = Flask(__name__)

DB_USER = os.getenv("DB_USER", "postgres")
DB_PASS = os.getenv("DB_PASS", "YOUR_PASSWORD") 
DB_HOST = os.getenv("DB_HOST", "10.97.206.2") 
DB_NAME = os.getenv("DB_NAME", "bmtc_db")

DATABASE_URL = f"postgresql+pg8000://{DB_USER}:{DB_PASS}@{DB_HOST}:5432/{DB_NAME}"

# Forge SSL Encryption Context to bypass AlloyDB Rejection
ssl_context = ssl.create_default_context()
ssl_context.check_hostname = False
ssl_context.verify_mode = ssl.CERT_NONE

engine = None
try:
    engine = create_engine(
        DATABASE_URL, 
        pool_pre_ping=True,
        connect_args={'ssl_context': ssl_context} 
    )
except Exception as e:
    print(f"Init Error: {e}")

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/search', methods=['POST'])
def search():
    if not engine:
        return jsonify({"error": "Database not initialized"}), 500
        
    data = request.json
    user_query = data.get('query', '')
    if not user_query: return jsonify([])

    try:
        with engine.connect() as conn:
            # Native In-Database Semantic SQL filtering
            search_sql = text("""
                SELECT route_number, start_point, end_point, route_type, fare_ordinary_rupees
                FROM bus_routes 
                WHERE ai.if(
                    prompt => 'The user asked: "' || :user_query || '". Does this bus route match their specific request? Route Type corresponds to: "' || route_type || '", Route covers: "' || start_point || ' to ' || end_point || '". Answer YES or NO.',
                    model_id => 'gemini-2.5-flash'
                )
                LIMIT 10
            """)
            result = conn.execute(search_sql, {"user_query": user_query})
            routes = [{"route_number": r[0], "start_point": r[1], "end_point": r[2], "route_type": r[3], "fare": r[4]} for r in result]
            return jsonify(routes)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8080)), threaded=True)
```

### `templates/index.html` (The Web Interface)
```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>BMTC AI Navigator</title>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600&display=swap" rel="stylesheet">
    <style>
        :root { --bg-color: #0f172a; --glass-bg: rgba(30, 41, 59, 0.7); --accent: #38bdf8; }
        body { font-family: 'Outfit', sans-serif; background-color: var(--bg-color); color: white; display: flex; flex-direction: column; align-items: center; padding: 2rem; }
        .container { width: 100%; max-width: 800px; margin-top: 50px; }
        h1 { text-align: center; color: var(--accent); }
        .search-box { display: flex; background: var(--glass-bg); padding: 8px; border-radius: 25px; align-items: center; }
        .search-box textarea { flex: 1; background: transparent; border: none; color: white; padding: 15px; font-size: 1.2rem; resize: none; overflow-y: auto; }
        .search-box button { background: var(--accent); color: #0f172a; padding: 15px 30px; border-radius: 40px; cursor: pointer; border: none; }
        #results { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 1.5rem; margin-top: 2rem; }
        .route-card { background: var(--glass-bg); border-radius: 20px; padding: 1.5rem; border: 1px solid rgba(255,255,255,0.1); }
        .route-number { font-size: 2rem; color: var(--accent); }
    </style>
</head>
<body>
<div class="container">
    <h1>BMTC AI Navigator</h1>
    <div class="search-box">
        <textarea id="query" rows="3" placeholder="e.g. Find me cheap AC buses to ITPL..."></textarea>
        <button onclick="searchRoutes()">Search</button>
    </div>
    <div id="results"></div>
</div>
<script>
    async function searchRoutes() {
        const query = document.getElementById('query').value;
        const res = await fetch('/api/search', {
            method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ query })
        });
        const data = await res.json();
        const html = data.map(r => `<div class="route-card"><div class="route-number">${r.route_number}</div><div>${r.start_point} to ${r.end_point}</div></div>`).join('');
        document.getElementById('results').innerHTML = html;
    }
</script>
</body>
</html>
```

### `requirements.txt`
```text
Flask==3.0.0
SQLAlchemy==2.0.23
pg8000==1.30.3
```

### `Dockerfile`
```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["python", "app.py"]
```
