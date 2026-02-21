import sqlite3
import datetime

DB_FILE = "pole_data.db"

def get_connection():
    # Increase timeout to wait for lock to release
    return sqlite3.connect(DB_FILE, check_same_thread=False, timeout=30)

def init_db():
    conn = get_connection()
    # Enable Write-Ahead Logging (WAL) for better concurrency
    conn.execute('PRAGMA journal_mode=WAL;')
    c = conn.cursor()
    
    # FORCE RESET FOR SCHEMA UPDATE
    c.execute('DROP TABLE IF EXISTS poles')
    
    c.execute('''
        CREATE TABLE IF NOT EXISTS poles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            region TEXT,
            area TEXT,
            street TEXT, -- New Column
            pole_id TEXT,
            voltage REAL,
            current REAL,
            status TEXT, -- 'Green', 'Red'
            lat REAL,
            lon REAL,
            last_updated DATETIME,
            assigned_to TEXT,
            proof_image TEXT, -- Path to uploaded image
            verification_status TEXT -- 'None', 'Pending', 'Verified'
        )
    ''')
    
    # Migrations for new columns
    try:
        c.execute('SELECT proof_image FROM poles LIMIT 1')
    except sqlite3.OperationalError:
        c.execute('ALTER TABLE poles ADD COLUMN proof_image TEXT')
        c.execute('ALTER TABLE poles ADD COLUMN verification_status TEXT DEFAULT "None"')

    # Check if we have data (we won't, because we dropped it)
    c.execute('SELECT count(*) FROM poles')
    count = c.fetchone()[0]
    if count == 0:
        seed_data(conn)
        
    conn.commit()
    conn.close()

def submit_proof(pole_id, image_path):
    conn = get_connection()
    c = conn.cursor()
    now = datetime.datetime.now()
    c.execute('''
        UPDATE poles 
        SET proof_image = ?, verification_status = 'Pending', last_updated = ? 
        WHERE pole_id = ?
    ''', (image_path, now, pole_id))
    conn.commit()
    conn.close()

def get_pending_approvals():
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('SELECT * FROM poles WHERE verification_status = "Pending"')
    rows = c.fetchall()
    conn.close()
    return rows

def approve_rectification(pole_id):
    conn = get_connection()
    c = conn.cursor()
    now = datetime.datetime.now()
    c.execute('''
        UPDATE poles 
        SET status = 'Green', verification_status = 'Verified', assigned_to = NULL, last_updated = ? 
        WHERE pole_id = ?
    ''', (now, pole_id))
    conn.commit()
    conn.close()

def seed_data(conn):
    c = conn.cursor()
    now = datetime.datetime.now()
    
    # Define Regions and Base Coordinates
    regions = {
        "Chennai": (13.0827, 80.2707),
        "Kancheepuram": (12.8342, 79.7036),
        "Madurai": (9.9252, 78.1198),
        "Coimbatore": (11.0168, 76.9558)
    }
    
    poles_to_insert = []
    
    for r_name, (lat_base, lon_base) in regions.items():
        for z in range(1, 4): # 3 Zones
            zone_name = f"Zone {z}"
            for s in range(1, 4): # 3 Streets
                street_name = f"Street {s}"
                for p in range(1, 4): # 3 Poles per street
                    pole_id = f"P_{r_name[:3].upper()}_Z{z}_S{s}_P{p}"
                    
                    # Coordinate math
                    lat = lat_base + (z * 0.01) + (s * 0.001) + (p * 0.0001)
                    lon = lon_base + (z * 0.01) + (s * 0.001) + (p * 0.0001)
                    
                    volt = 230.0
                    curr = 10.0
                    
                    # Randomize some faults
                    status = 'Green'
                    if p == 1 and s == 1 and z == 1: # Force at least one fault per region
                        status = 'Red'
                    
                    poles_to_insert.append((r_name, zone_name, street_name, pole_id, volt, curr, status, lat, lon, now))

    c.executemany('''
        INSERT INTO poles (region, area, street, pole_id, voltage, current, status, lat, lon, last_updated)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', poles_to_insert)
            
    print(f"Database seeded with {len(poles_to_insert)} poles.")

def get_all_poles():
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('SELECT * FROM poles')
    rows = c.fetchall()
    conn.close()
    return rows

def get_poles_by_status(status):
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('SELECT * FROM poles WHERE status = ?', (status,))
    rows = c.fetchall()
    conn.close()
    return rows

def get_unique_regions():
    conn = get_connection()
    c = conn.cursor()
    c.execute('SELECT DISTINCT region FROM poles')
    rows = [row[0] for row in c.fetchall()]
    conn.close()
    return rows

def get_zones_by_region(region):
    conn = get_connection()
    c = conn.cursor()
    c.execute('SELECT DISTINCT area FROM poles WHERE region = ?', (region,))
    rows = [row[0] for row in c.fetchall()]
    conn.close()
    return rows

def get_streets_by_zone(region, zone):
    conn = get_connection()
    c = conn.cursor()
    c.execute('SELECT DISTINCT street FROM poles WHERE region = ? AND area = ?', (region, zone))
    rows = [row[0] for row in c.fetchall()]
    conn.close()
    return rows

def get_poles_by_street(region, zone, street):
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('SELECT * FROM poles WHERE region = ? AND area = ? AND street = ?', (region, zone, street))
    rows = c.fetchall()
    conn.close()
    return rows

def update_pole_status(pole_id, status):
    conn = get_connection()
    c = conn.cursor()
    now = datetime.datetime.now()
    c.execute('''
        UPDATE poles 
        SET status = ?, last_updated = ? 
        WHERE pole_id = ?
    ''', (status, now, pole_id))
    conn.commit()
    conn.close()

def update_pole_sensors(pole_id, voltage, current):
    conn = get_connection()
    c = conn.cursor()
    now = datetime.datetime.now()
    c.execute('''
        UPDATE poles 
        SET voltage = ?, current = ?, last_updated = ? 
        WHERE pole_id = ?
    ''', (voltage, current, now, pole_id))
    conn.commit()
    conn.close()

def assign_pole(pole_id, lineman):
    conn = get_connection()
    c = conn.cursor()
    now = datetime.datetime.now()
    c.execute('''
        UPDATE poles 
        SET assigned_to = ?, last_updated = ? 
        WHERE pole_id = ?
    ''', (lineman, now, pole_id))
    conn.commit()
    conn.close()

def get_assigned_poles(lineman):
    """Get active Red poles assigned to a specific lineman."""
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('SELECT * FROM poles WHERE assigned_to = ? AND status = "Red"', (lineman,))
    rows = c.fetchall()
    conn.close()
    return rows

def get_unassigned_red_poles():
    """Get active Red poles that have no assignment."""
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('SELECT * FROM poles WHERE status = "Red" AND (assigned_to IS NULL OR assigned_to = "")')
    rows = c.fetchall()
    conn.close()
    return rows

if __name__ == "__main__":
    init_db()
