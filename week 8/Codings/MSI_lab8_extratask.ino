#include "BluetoothSerial.h"

BluetoothSerial bluetooth;

#define LM35PIN 34
#define LEDPIN 23

void setup() {
  Serial.begin(9600);
  bluetooth.begin("ESP32_LM35");

  pinMode(LM35PIN, INPUT);
  pinMode(LEDPIN, OUTPUT);

  digitalWrite(LEDPIN, LOW);

  Serial.println("LM35 Bluetooth Monitoring Ready");
}

void loop() {
  // Read temperature
  float voltage = analogReadMilliVolts(LM35PIN);
  float temp = voltage / 10.0;

  // Receive Bluetooth commands
  if (bluetooth.available()) {
    String cmd = bluetooth.readStringUntil('\n');
    cmd.trim();
    cmd.toUpperCase();

    if (cmd == "FAN ON") {
      digitalWrite(LEDPIN, HIGH);
      bluetooth.println("Fan is ON");
    }

    else if (cmd == "FAN OFF") {
      digitalWrite(LEDPIN, LOW);
      bluetooth.println("Fan is OFF");
    }
  }

  // Send temperature through Bluetooth
  bluetooth.println(temp);

  // Display temperature on Serial Monitor
  Serial.print("Temp: ");
  Serial.print(temp);
  Serial.println(" °C");

  delay(2000);
}