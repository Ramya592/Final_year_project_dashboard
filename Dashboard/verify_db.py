import sqlite3
import pandas as pd
import os

DB_FILE = "pole_data.db"

def verify_db():
    if not os.path.exists(DB_FILE):
        print(f"Error: {DB_FILE} does not exist.")
        return

    conn = sqlite3.connect(DB_FILE)
    try:
        # Check tables
        tables = pd.read_sql("SELECT name FROM sqlite_master WHERE type='table'", conn)
        print("Tables found:", tables['name'].tolist())

        # Check poles data
        poles = pd.read_sql("SELECT * FROM poles", conn)
        print("\nPoles Data preview:")
        print(poles[['region', 'area', 'pole_id', 'status', 'lat', 'lon']].head())
        
        # Check count
        print(f"\nTotal poles: {len(poles)}")
        
        # Check for specific Chennai/Kancheepuram data
        chennai = poles[poles['region'] == 'Chennai']
        kancheepuram = poles[poles['region'] == 'Kancheepuram']
        madurai = poles[poles['region'] == 'Madurai']
        coimbatore = poles[poles['region'] == 'Coimbatore']
        
        print(f"Chennai poles: {len(chennai)}")
        print(f"Kancheepuram poles: {len(kancheepuram)}")
        print(f"Madurai poles: {len(madurai)}")
        print(f"Coimbatore poles: {len(coimbatore)}")
        
        # Verify specific coordinates
        p1 = poles[poles['pole_id'] == 'Pole_C1'].iloc[0]
        print(f"\nPole_C1 Coords: {p1['lat']}, {p1['lon']}")
        assert p1['lat'] == 13.0441
        
        # Verify total regions
        regions = poles['region'].unique()
        print(f"Regions found: {regions}")
        assert len(regions) >= 4
        
    except Exception as e:
        print(f"Verification failed: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    verify_db()
