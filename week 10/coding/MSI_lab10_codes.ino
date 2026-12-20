#include <Wire.h>
#include <Adafruit_MPU6050.h>
#include <Adafruit_Sensor.h>
#include <NeoSWSerial.h>
#include <ModbusRTUSlave.h>

// Pin configuration
#define LIMIT_PIN 2
#define LIDAR_RX 4
#define LIDAR_TX 5
#define RELAY_PIN 7

// TF-Luna UART communication
NeoSWSerial lidar(LIDAR_RX, LIDAR_TX);

// MPU6050 I2C communication
Adafruit_MPU6050 mpu;

// Modbus RTU communication
ModbusRTUSlave modbus(Serial);

uint16_t registers[11] = {0};
bool coils[1] = {false};

bool mpuReady = false;
bool lidarValid = false;

uint16_t distance = 0;

unsigned long lastMPURead = 0;
unsigned long lastLidarRead = 0;
unsigned long lastCommunication = 0;

uint8_t frame[9];
uint8_t frameIndex = 0;

// Convert decimal readings to Modbus registers
uint16_t encodeValue(float value) {
  return (uint16_t)((int16_t)(value * 100));
}

// Read TF-Luna UART data
void readLidar() {

  while (lidar.available()) {

    uint8_t incoming = lidar.read();

    // First header byte
    if (frameIndex == 0) {
      if (incoming != 0x59) {
        continue;
      }
    }

    // Second header byte
    if (frameIndex == 1) {
      if (incoming != 0x59) {
        frameIndex = 0;
        continue;
      }
    }

    frame[frameIndex++] = incoming;

    // TF-Luna sends a 9-byte data frame
    if (frameIndex == 9) {

      frameIndex = 0;

      uint8_t checksum = 0;

      for (int i = 0; i < 8; i++) {
        checksum += frame[i];
      }

      if (checksum == frame[8]) {

        uint16_t measuredDistance =
          frame[2] | ((uint16_t)frame[3] << 8);

        uint16_t strength =
          frame[4] | ((uint16_t)frame[5] << 8);

        lastLidarRead = millis();

        // Check measurement validity
        lidarValid =
          strength >= 100 &&
          strength != 65535 &&
          measuredDistance >= 20 &&
          measuredDistance <= 800;

        distance = lidarValid ?
                   measuredDistance : 0;
      }
    }
  }

  // Detect missing LiDAR data
  if (millis() - lastLidarRead > 500) {
    lidarValid = false;
    distance = 0;
    frameIndex = 0;
  }
}

void setup() {

  // Limit switch
  pinMode(LIMIT_PIN, INPUT_PULLUP);

  // Active-LOW relay initially OFF
  digitalWrite(RELAY_PIN, LOW);
  pinMode(RELAY_PIN, OUTPUT);

  // Initialise I2C
  Wire.begin();
  Wire.setClock(100000);

  // Disable Arduino internal I2C pull-ups
  // Requires suitable external 3.3V pull-ups
  digitalWrite(SDA, LOW);
  digitalWrite(SCL, LOW);

#ifdef WIRE_HAS_TIMEOUT
  Wire.setWireTimeout(25000, true);
#endif

  // Initialise MPU6050
  mpuReady = mpu.begin(0x68);

  if (mpuReady) {

    mpu.setAccelerometerRange(
      MPU6050_RANGE_8_G
    );

    mpu.setGyroRange(
      MPU6050_RANGE_500_DEG
    );

    mpu.setFilterBandwidth(
      MPU6050_BAND_21_HZ
    );
  }

  digitalWrite(SDA, LOW);
  digitalWrite(SCL, LOW);

  // Initialise TF-Luna UART
  lidar.begin(9600);
  pinMode(LIDAR_RX, INPUT);
  digitalWrite(LIDAR_RX, LOW);

  // Configure Modbus
  modbus.configureInputRegisters(
    registers, 11
  );

  modbus.configureCoils(coils, 1);

  Serial.begin(9600, SERIAL_8N1);
  modbus.begin(1, 9600, SERIAL_8N1);
}

void loop() {

  // Read limit switch
  bool limitPressed =
    digitalRead(LIMIT_PIN) == LOW;

  registers[0] = limitPressed ? 1 : 0;

  // Read TF-Luna
  readLidar();

  registers[7] = distance;
  registers[8] = lidarValid ? 1 : 0;

  // Read MPU6050 every 200 milliseconds
  if (millis() - lastMPURead >= 200) {

    lastMPURead = millis();
    registers[10] = 0;

    if (mpuReady) {

      sensors_event_t a, g, temp;

      if (mpu.getEvent(&a, &g, &temp)) {

        registers[1] =
          encodeValue(a.acceleration.x);

        registers[2] =
          encodeValue(a.acceleration.y);

        registers[3] =
          encodeValue(a.acceleration.z);

        registers[4] =
          encodeValue(g.gyro.x);

        registers[5] =
          encodeValue(g.gyro.y);

        registers[6] =
          encodeValue(g.gyro.z);

        registers[10] = 1;
      }
    }
  }

  // Process Modbus requests
  if (modbus.poll()) {
    lastCommunication = millis();
  }

  // Communication timeout protection
  if (millis() - lastCommunication > 4000) {
    coils[0] = false;
  }

  // Check pump activation conditions
  bool safeCondition =
    limitPressed &&
    lidarValid &&
    distance >= 20 &&
    distance <= 50;

  bool pumpOn =
    coils[0] && safeCondition;

  // Control active-LOW relay
  digitalWrite(
    RELAY_PIN,
    pumpOn ? HIGH : LOW
  );

  // Store pump status
  registers[9] = pumpOn ? 1 : 0;
}
