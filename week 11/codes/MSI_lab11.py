import serial
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from collections import deque
from datetime import datetime
import csv

# Serial communication settings
PORT = "COM54"
BAUD_RATE = 9600

arduino = serial.Serial(PORT, BAUD_RATE, timeout=0)

# Store recent readings
times = deque(maxlen=150)
sensor_data = deque(maxlen=150)
noisy_data = deque(maxlen=150)
filtered_data = deque(maxlen=150)
threshold_data = deque(maxlen=150)
processing_data = deque(maxlen=150)

buffer = bytearray()

# Response latency variables
previous_above = None
previous_buzzer = None
crossing_time = None
last_latency = None
previous_time = None

# Create CSV file
filename = datetime.now().strftime(
    "LM35_results_%Y%m%d_%H%M%S.csv"
)

csv_file = open(filename, "w", newline="")
writer = csv.writer(csv_file)

writer.writerow([
    "Time_ms",
    "Sensor_C",
    "Noisy_C",
    "Filtered_C",
    "Buzzer",
    "Processing_us",
    "NoiseAmplitude_C",
    "Window",
    "Threshold_C",
    "ResponseLatency_ms"
])

csv_file.flush()

# Create graphs
fig, (ax1, ax2) = plt.subplots(
    2, 1, figsize=(11, 8)
)

sensor_line, = ax1.plot(
    [], [], color="gray", label="Sensor Temperature"
)

noisy_line, = ax1.plot(
    [], [], color="red", label="Noisy Temperature"
)

filtered_line, = ax1.plot(
    [], [], color="green", linewidth=2,
    label="Filtered Temperature"
)

threshold_line, = ax1.plot(
    [], [], "--", color="orange", label="Threshold"
)

processing_line, = ax2.plot(
    [], [], color="blue", label="Processing Time"
)

ax1.set_title("Real-Time Temperature Monitoring")
ax1.set_xlabel("Time (seconds)")
ax1.set_ylabel("Temperature (°C)")
ax1.legend(loc="upper left")
ax1.grid(True)

ax2.set_title("DSP Processing Latency")
ax2.set_xlabel("Time (seconds)")
ax2.set_ylabel("Processing Time (µs)")
ax2.legend(loc="upper left")
ax2.grid(True)

status = fig.suptitle("Waiting for Arduino data...")


def update(frame):

    global previous_above
    global previous_buzzer
    global crossing_time
    global last_latency
    global previous_time

    buffer.extend(arduino.read(arduino.in_waiting))

    while b"\n" in buffer:

        end = buffer.index(b"\n")

        line = buffer[:end].decode(
            "ascii", errors="replace"
        ).strip()

        del buffer[:end + 1]

        values = line.split(",")

        if len(values) != 9:
            continue

        try:
            time_ms = int(values[0])
            sensor_temp = float(values[1])
            noisy_temp = float(values[2])
            filtered_temp = float(values[3])
            buzzer = int(values[4])
            processing_us = int(values[5])
            noise_amplitude = float(values[6])
            window_size = int(values[7])
            threshold = float(values[8])

        except ValueError:
            continue

        # Reset data if Arduino restarts
        if previous_time is not None and time_ms < previous_time:
            times.clear()
            sensor_data.clear()
            noisy_data.clear()
            filtered_data.clear()
            threshold_data.clear()
            processing_data.clear()

            previous_above = None
            previous_buzzer = None
            crossing_time = None
            last_latency = None

        # Measure response latency
        above_threshold = noisy_temp > threshold
        response_latency = None

        if previous_buzzer == 0:

            if above_threshold and previous_above is False:
                crossing_time = time_ms

            elif not above_threshold:
                crossing_time = None

            if buzzer == 1 and crossing_time is not None:
                response_latency = time_ms - crossing_time
                last_latency = response_latency

        if buzzer == 1:
            crossing_time = None

        previous_above = above_threshold
        previous_buzzer = buzzer
        previous_time = time_ms

        # Store readings
        times.append(time_ms / 1000)
        sensor_data.append(sensor_temp)
        noisy_data.append(noisy_temp)
        filtered_data.append(filtered_temp)
        threshold_data.append(threshold)
        processing_data.append(processing_us)

        buzzer_status = "ON" if buzzer == 1 else "OFF"

        # Print results
        print(
            f"Sensor: {sensor_temp:.2f} °C | "
            f"Noisy: {noisy_temp:.2f} °C | "
            f"Filtered: {filtered_temp:.2f} °C | "
            f"Buzzer: {buzzer_status} | "
            f"Processing: {processing_us} us"
        )

        # Save readings into CSV file
        writer.writerow([
            time_ms,
            sensor_temp,
            noisy_temp,
            filtered_temp,
            buzzer,
            processing_us,
            noise_amplitude,
            window_size,
            threshold,
            "" if response_latency is None else response_latency
        ])

        csv_file.flush()

        # Update system status
        latency_text = (
            "Not measured"
            if last_latency is None
            else f"{last_latency} ms"
        )

        status.set_text(
            f"Window Size: {window_size} | "
            f"Noise: ±{noise_amplitude:.2f} °C | "
            f"Buzzer: {buzzer_status}\n"
            f"Filtered: {filtered_temp:.2f} °C | "
            f"Processing: {processing_us} µs | "
            f"Response Delay: {latency_text}"
        )

    if times:

        # Update temperature graph
        sensor_line.set_data(times, sensor_data)
        noisy_line.set_data(times, noisy_data)
        filtered_line.set_data(times, filtered_data)
        threshold_line.set_data(times, threshold_data)

        ax1.relim()
        ax1.autoscale_view()

        # Update processing latency graph
        processing_line.set_data(times, processing_data)

        ax2.relim()
        ax2.autoscale_view()


# Start real-time plotting
animation = FuncAnimation(
    fig,
    update,
    interval=200,
    cache_frame_data=False
)

plt.tight_layout(rect=[0, 0, 1, 0.90])

try:
    plt.show()

finally:
    arduino.close()
    csv_file.close()
    print(f"Experiment results saved to {filename}")