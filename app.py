import os
import ssl  # NEW: We need the SSL library
import traceback
from flask import Flask, request, jsonify, render_template
from sqlalchemy import create_engine, text

app = Flask(__name__)

# Cloud Run Database Connection Configuration
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASS = os.getenv("DB_PASS", "alloydb") # MAKE SURE this is your actual database password!
DB_HOST = os.getenv("DB_HOST", "10.97.206.2") 
DB_NAME = os.getenv("DB_NAME", "bmtc_db")

# Standard PostgreSQL connection using pg8000
DATABASE_URL = f"postgresql+pg8000://{DB_USER}:{DB_PASS}@{DB_HOST}:5432/{DB_NAME}"

# NEW: Force SSL Encryption so AlloyDB accepts our connection!
ssl_context = ssl.create_default_context()
ssl_context.check_hostname = False
ssl_context.verify_mode = ssl.CERT_NONE

engine = None
try:
    engine = create_engine(
        DATABASE_URL, 
        pool_pre_ping=True,
        connect_args={'ssl_context': ssl_context} # NEW: Apply the encryption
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
    
    if not user_query:
        return jsonify([])

    try:
        with engine.connect() as conn:
            # Converting the Natural Language query into an executable AI SQL query!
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
            
            routes = []
            for row in result:
                routes.append({
                    "route_number": row[0],
                    "start_point": row[1],
                    "end_point": row[2],
                    "route_type": row[3],
                    "fare": row[4]
                })
            return jsonify(routes)
    except Exception as e:
        print(f"Error: {traceback.format_exc()}")
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8080)), threaded=True)
