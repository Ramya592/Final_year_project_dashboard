from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import db_manager
import uvicorn
import threading

# Initialize FastAPI app
app = FastAPI(title="Fault Detection API")

# Ensure DB is initialized
db_manager.init_db()

class PoleUpdate(BaseModel):
    pole_id: str
    status: str  # "Green" or "Red"
    voltage: float
    current: float

@app.get("/")
def read_root():
    return {"message": "Fault Detection API is running"}

@app.post("/update-pole")
def update_pole(update: PoleUpdate):
    """
    Endpoint for hardware to update pole status.
    Expects JSON:
    {
        "pole_id": "Pole_C1",
        "status": "Red",
        "voltage": 220.0,
        "current": 45.0
    }
    """
    try:
        # Check if pole exists to avoid random inserts (optional, but good practice)
        # For now, we trust the db_manager/hardware to be consistent.
        
        # Update status
        db_manager.update_pole_status(update.pole_id, update.status)
        
        # Update sensors
        db_manager.update_pole_sensors(update.pole_id, update.voltage, update.current)
        
        print(f"API: Updated {update.pole_id} to {update.status}")
        return {"message": "Update successful", "pole_id": update.pole_id}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    # Run server on 0.0.0.0 to be accessible from local network (WiFi)
    uvicorn.run(app, host="0.0.0.0", port=8000)
