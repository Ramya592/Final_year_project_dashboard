import serial
import time
import threading
import db_manager
import random

COM_PORT = 'COM3'
BAUD_RATE = 9600

def monitor_serial_loop():
    print(f"Starting Serial Monitor on {COM_PORT}...")
    try:
        ser = serial.Serial(COM_PORT, BAUD_RATE, timeout=1)
        while True:
            if ser.in_waiting > 0:
                try:
                    line = ser.readline().decode('utf-8').strip()
                    print(f"Serial received: {line}")
                    if "FAULT" in line:
                        # Logic to determine WHICH pole is faulty. 
                        # For this specific task, if any FAULT is received, we'll just toggle a random pole or a specific one for demo.
                        # Since the prompt implies a single arduino, we might just fault 'Pole_C1' for demo purposes 
                        # or parse more info if available. 
                        # Let's assume the message is explicitly "FAULT" and we default to the first pole for now,
                        # or better, random existing pole to show dynamic behavior.
                        
                        poles = db_manager.get_all_poles()
                        if poles:
                            target_pole = poles[0]['pole_id'] # Default to first one for reliability in demo
                            print(f"FAULT detected! Updating {target_pole} to Red.")
                            db_manager.update_pole_status(target_pole, 'Red')
                            
                except UnicodeDecodeError:
                    pass
            time.sleep(0.1)
            
    except serial.SerialException as e:
        print(f"Could not open {COM_PORT}: {e}")
        print("Running in SIMULATION MODE.")
        simulation_loop()

def simulation_loop():
    """Fallback simulation if COM port is not available"""
    while True:
        # Simulate simulated sensor data updates
        poles = db_manager.get_all_poles()
        for pole in poles:
            # Jitter voltage and current
            new_voltage = 230.0 + random.uniform(-5, 5)
            new_current = 10.0 + random.uniform(-2, 2)
            db_manager.update_pole_sensors(pole['pole_id'], new_voltage, new_current)
            
        time.sleep(5) 

def start_background_thread():
    thread = threading.Thread(target=monitor_serial_loop, daemon=True)
    thread.start()

if __name__ == "__main__":
    # Test run
    db_manager.init_db()
    monitor_serial_loop()
