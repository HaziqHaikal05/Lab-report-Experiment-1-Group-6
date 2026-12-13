import serial
import time

# Arduino serial connection
arduino = serial.Serial("COM54", 9600, timeout=0.1)
time.sleep(2)

# Output interval in seconds
OUTPUT_INTERVAL = 3

# Learned color IDs
colors = {
    1: "Red",
    2: "Green",
    3: "Blue"
}

detected_objects = {}
last_output = time.monotonic()

print("HuskyLens Color Detection System")
print("Waiting for color detection...")
print("--------------------------------")

try:
    while True:

        if arduino.in_waiting > 0:

            data = arduino.readline().decode(
                "utf-8", errors="ignore"
            ).strip()

            if "," in data:

                values = data.split(",")

                if len(values) == 7:

                    try:
                        color_id = int(values[0])
                        x = int(values[1])
                        y = int(values[2])
                        width = int(values[3])
                        height = int(values[4])
                        area = int(values[5])
                        object_size = values[6]

                        # Store latest reading for each color
                        detected_objects[color_id] = (
                            x, y, width, height,
                            area, object_size
                        )

                    except ValueError:
                        pass

        # Display results every 3 seconds
        if time.monotonic() - last_output >= OUTPUT_INTERVAL:

            print("\nTime:", time.strftime("%H:%M:%S"))
            print("--------------------------------")

            if detected_objects:

                for color_id, obj in detected_objects.items():

                    x, y, width, height, area, object_size = obj

                    color = colors.get(color_id, "Unknown")

                    print(f"Detected Color: {color}")
                    print(f"Color ID: {color_id}")
                    print(f"Position: X = {x}, Y = {y}")
                    print(f"Width: {width} pixels")
                    print(f"Height: {height} pixels")
                    print(f"Object Area: {area} pixels squared")
                    print(f"Object Size: {object_size}")
                    print(f"{color} LED: ON when detected")
                    print("--------------------------------")

            else:
                print("No color detected during interval")
                print("--------------------------------")

            detected_objects.clear()
            last_output = time.monotonic()

        time.sleep(0.01)

except KeyboardInterrupt:
    print("\nProgram stopped.")

finally:
    arduino.close()
