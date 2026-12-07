import serial
import matplotlib.pyplot as plt
import threading
import time

ser = serial.Serial('COM61', 9600, timeout=1)

temperatures = []
timestamps = []
start_time = time.time()
running = True
fan_off_confirmed = threading.Event()


def receive_data():
    while running:
        data = ser.readline().decode(
            'utf-8', errors='ignore'
        ).strip()

        if not data:
            continue

        try:
            temperature = float(data)

            temperatures.append(temperature)
            timestamps.append(time.time() - start_time)

            print(f"Temperature: {temperature:.2f} °C")

        except ValueError:
            print(f"ESP32: {data}")

            if data == "Fan is OFF":
                fan_off_confirmed.set()


receiver = threading.Thread(
    target=receive_data, daemon=True
)
receiver.start()

print("Bluetooth connected!")
print("Available commands:")
print("FAN ON")
print("FAN OFF")
print("EXIT")

try:
    while True:
        command = input().strip().upper()

        if command == "EXIT":
            break

        elif command in ["FAN ON", "FAN OFF"]:
            ser.write((command + '\n').encode('utf-8'))
            print(f"Command sent: {command}")

        else:
            print("Invalid command")

except KeyboardInterrupt:
    pass

finally:
    # Automatically turn off the fan before exiting
    fan_off_confirmed.clear()
    ser.write(b'FAN OFF\n')

    print("Turning off fan...")

    if fan_off_confirmed.wait(timeout=5):
        print("Fan successfully turned off.")
    else:
        print("Warning: Fan OFF not confirmed.")

    running = False
    receiver.join()
    ser.close()

    print("Bluetooth disconnected.")

    # Display temperature graph
    plt.plot(timestamps, temperatures, marker='o')
    plt.title('LM35 Temperature Monitoring')
    plt.xlabel('Time (s)')
    plt.ylabel('Temperature (°C)')
    plt.grid()
    plt.show()