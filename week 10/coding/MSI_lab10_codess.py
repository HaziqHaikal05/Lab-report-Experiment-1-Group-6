import minimalmodbus
import serial
import tkinter as tk
import time

# Configuration
PORT = "/dev/ttyACM0"
SLAVE_ID = 1
ENABLE_PUMP = True

allow_pump = ENABLE_PUMP
need_off = True

arduino = minimalmodbus.Instrument(PORT, SLAVE_ID)

arduino.mode = minimalmodbus.MODE_RTU
arduino.serial.baudrate = 9600
arduino.serial.bytesize = 8
arduino.serial.parity = serial.PARITY_NONE
arduino.serial.stopbits = 1
arduino.serial.timeout = 1

arduino.clear_buffers_before_each_transaction = True

time.sleep(3)


# Decode signed sensor readings
def decode(value):
    if value >= 32768:
        value -= 65536

    return value / 100.0


# Dashboard
root = tk.Tk()
root.title("Modbus RTU Monitoring")
root.geometry("650x570")
root.configure(bg="#17202A")

tk.Label(
    root,
    text="MODBUS RTU MONITORING",
    font=("Arial", 22, "bold"),
    bg="#17202A",
    fg="white"
).pack(pady=20)

fields = [
    "Communication",
    "Limit Switch",
    "Acceleration X",
    "Acceleration Y",
    "Acceleration Z",
    "Gyroscope X",
    "Gyroscope Y",
    "Gyroscope Z",
    "LiDAR Distance",
    "Water Pump",
    "Pump Control"
]

labels = {}

for field in fields:

    labels[field] = tk.Label(
        root,
        text=field + ": ---",
        font=("Arial", 14),
        bg="#17202A",
        fg="white"
    )

    labels[field].pack(pady=4)


def display(field, value, colour="white"):

    labels[field].config(
        text=f"{field}: {value}",
        fg=colour
    )


# Read sensor data
def update():

    global allow_pump, need_off

    try:

        # Force pump OFF on startup or after an error
        if need_off:

            arduino.write_bit(0, 0, functioncode=5)
            need_off = False

        # Read Arduino input registers
        data = arduino.read_registers(
            0, 11, functioncode=4
        )

        limit = data[0]

        ax = decode(data[1])
        ay = decode(data[2])
        az = decode(data[3])

        gx = decode(data[4])
        gy = decode(data[5])
        gz = decode(data[6])

        distance = data[7]
        lidar_valid = data[8] == 1
        mpu_valid = data[10] == 1

        # Automatic pump control
        pump_command = int(
            allow_pump
            and limit == 1
            and lidar_valid
            and 20 <= distance <= 50
        )

        arduino.write_bit(
            0, pump_command, functioncode=5
        )

        time.sleep(0.05)

        pump_status = arduino.read_register(
            9, functioncode=4
        )

        # Display communication status
        display(
            "Communication",
            "CONNECTED",
            "#2ECC71"
        )

        display(
            "Limit Switch",
            "PRESSED" if limit else "RELEASED"
        )

        # Display MPU6050 readings
        display(
            "Acceleration X",
            f"{ax:.2f} m/s²" if mpu_valid else "Error"
        )

        display(
            "Acceleration Y",
            f"{ay:.2f} m/s²" if mpu_valid else "Error"
        )

        display(
            "Acceleration Z",
            f"{az:.2f} m/s²" if mpu_valid else "Error"
        )

        display(
            "Gyroscope X",
            f"{gx:.2f} rad/s" if mpu_valid else "Error"
        )

        display(
            "Gyroscope Y",
            f"{gy:.2f} rad/s" if mpu_valid else "Error"
        )

        display(
            "Gyroscope Z",
            f"{gz:.2f} rad/s" if mpu_valid else "Error"
        )

        # Display LiDAR distance
        display(
            "LiDAR Distance",
            f"{distance} cm" if lidar_valid else "Invalid"
        )

        # Display reported relay status
        display(
            "Water Pump",
            "ON" if pump_status else "OFF",
            "#2ECC71" if pump_status else "#E74C3C"
        )

        display(
            "Pump Control",
            "ENABLED" if allow_pump else "DISABLED"
        )

        # Terminal output
        print("\n====== SENSOR READINGS ======")

        print("Limit:", limit)

        print(
            "Acceleration:",
            ax, ay, az,
            "m/s²",
            "Valid:", mpu_valid
        )

        print(
            "Gyroscope:",
            gx, gy, gz,
            "rad/s"
        )

        print(
            "LiDAR:",
            distance if lidar_valid else "Invalid"
        )

        print("Relay output:", pump_status)

        print("============================")

        # Update every second
        root.after(1000, update)

    except Exception as e:

        print("Modbus Error:", repr(e))

        # Disable automatic pump operation after a fault
        allow_pump = False
        need_off = True

        display(
            "Communication",
            "RECONNECTING...",
            "#E74C3C"
        )

        for field in fields[1:]:
            display(field, "---")

        display("Water Pump", "UNKNOWN", "#E74C3C")
        display("Pump Control", "DISABLED")

        # Attempt to switch off the relay
        try:
            arduino.write_bit(0, 0, functioncode=5)
        except Exception:
            pass

        # Retry after Arduino communication timeout
        root.after(5000, update)


# Shutdown dashboard safely
def close_window():

    try:
        arduino.write_bit(0, 0, functioncode=5)

    except Exception:
        pass

    arduino.serial.close()
    root.destroy()


root.protocol("WM_DELETE_WINDOW", close_window)

update()
root.mainloop()
