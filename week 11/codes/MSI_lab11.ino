const int SENSOR_PIN = A0;
const int POT_PIN = A1;
const int BUZZER_PIN = 9;

const int NUM_SAMPLES = 5;
const float TEMP_THRESHOLD = 30.0;
const float MAX_NOISE_C = 3.0;
const unsigned long SAMPLE_MS = 200;

const bool ACTIVE_BUZZER = false;
const bool PLOT_MODE = false;

float samples[NUM_SAMPLES] = {0};
int sampleIndex = 0;
int count = 0;

unsigned long lastSample = 0;
bool buzzerOn = false;

void setup() {
  Serial.begin(9600);
  pinMode(BUZZER_PIN, OUTPUT);
  digitalWrite(BUZZER_PIN, LOW);

  if (!PLOT_MODE) {
    Serial.println(
      "Time_ms,Sensor_C,Noisy_C,Filtered_C,Buzzer,Processing_us,NoiseAmplitude_C,Window,Threshold_C"
    );
  }
}

void loop() {
  unsigned long now = millis();

  if (now - lastSample < SAMPLE_MS) return;
  lastSample = now;

  unsigned long start = micros();

  // Read LM35 temperature
  int sensorValue = analogRead(SENSOR_PIN);
  float voltage = sensorValue * (5.0 / 1023.0);
  float sensorTemp = voltage * 100.0;

  // Read potentiometer
  int potValue = analogRead(POT_PIN);

  // Generate adjustable simulated noise
  float noiseAmplitude = potValue * (MAX_NOISE_C / 1023.0);
  float noise = (random(-100, 101) / 100.0) * noiseAmplitude;
  float noisyTemp = sensorTemp + noise;

  // Moving Average Filter
  samples[sampleIndex] = noisyTemp;
  sampleIndex = (sampleIndex + 1) % NUM_SAMPLES;

  if (count < NUM_SAMPLES) {
    count++;
  }

  float sum = 0;

  for (int i = 0; i < count; i++) {
    sum += samples[i];
  }

  float filteredTemp = sum / count;

  // Buzzer control
  bool alarm = filteredTemp > TEMP_THRESHOLD;

  if (alarm != buzzerOn) {
    if (ACTIVE_BUZZER) {
      digitalWrite(BUZZER_PIN, alarm ? HIGH : LOW);
    } else {
      if (alarm) {
        tone(BUZZER_PIN, 2000);
      } else {
        noTone(BUZZER_PIN);
      }
    }

    buzzerOn = alarm;
  }

  // Measure processing latency
  unsigned long processingUs = micros() - start;

  // Arduino Serial Plotter output
  if (PLOT_MODE) {
    Serial.print("Sensor:");
    Serial.print(sensorTemp, 2);

    Serial.print("\tNoisy:");
    Serial.print(noisyTemp, 2);

    Serial.print("\tFiltered:");
    Serial.print(filteredTemp, 2);

    Serial.print("\tThreshold:");
    Serial.println(TEMP_THRESHOLD, 2);
  }

  // Python serial output
  else {
    Serial.print(now);
    Serial.print(",");

    Serial.print(sensorTemp, 2);
    Serial.print(",");

    Serial.print(noisyTemp, 2);
    Serial.print(",");

    Serial.print(filteredTemp, 2);
    Serial.print(",");

    Serial.print(buzzerOn ? 1 : 0);
    Serial.print(",");

    Serial.print(processingUs);
    Serial.print(",");

    Serial.print(noiseAmplitude, 2);
    Serial.print(",");

    Serial.print(NUM_SAMPLES);
    Serial.print(",");

    Serial.println(TEMP_THRESHOLD, 2);
  }
}