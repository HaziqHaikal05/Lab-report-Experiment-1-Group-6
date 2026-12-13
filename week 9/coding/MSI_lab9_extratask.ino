#include <SoftwareSerial.h>
#include "HUSKYLENS.h"

HUSKYLENS huskylens;
SoftwareSerial mySerial(4, 5); // RX, TX

#define RED_LED 8
#define GREEN_LED 9
#define BLUE_LED 10

void setup() {
  Serial.begin(9600);
  mySerial.begin(9600);

  pinMode(RED_LED, OUTPUT);
  pinMode(GREEN_LED, OUTPUT);
  pinMode(BLUE_LED, OUTPUT);

  digitalWrite(RED_LED, LOW);
  digitalWrite(GREEN_LED, LOW);
  digitalWrite(BLUE_LED, LOW);

  while (!huskylens.begin(mySerial)) {
    Serial.println("HuskyLens not connected!");
    delay(1000);
  }

  huskylens.writeAlgorithm(ALGORITHM_COLOR_RECOGNITION);

  Serial.println("HuskyLens Ready");
}

void loop() {

  bool redDetected = false;
  bool greenDetected = false;
  bool blueDetected = false;
  bool detected = false;

  if (!huskylens.request()) {
    Serial.println("Request failed");

    digitalWrite(RED_LED, LOW);
    digitalWrite(GREEN_LED, LOW);
    digitalWrite(BLUE_LED, LOW);

    delay(100);
    return;
  }

  while (huskylens.available()) {

    HUSKYLENSResult result = huskylens.read();

    if (result.command == COMMAND_RETURN_BLOCK) {

      if (result.ID >= 1 && result.ID <= 3) {

        detected = true;

        // Calculate object bounding box area
        long area = (long)result.width * result.height;

        // Classify object size
        String objectSize;

        if (area < 2500) {
          objectSize = "Small";
        }
        else if (area < 10000) {
          objectSize = "Medium";
        }
        else {
          objectSize = "Large";
        }

        // Identify detected colors
        if (result.ID == 1) {
          redDetected = true;
        }
        else if (result.ID == 2) {
          greenDetected = true;
        }
        else if (result.ID == 3) {
          blueDetected = true;
        }

        // Send detection data to Python
        Serial.print(result.ID);
        Serial.print(",");
        Serial.print(result.xCenter);
        Serial.print(",");
        Serial.print(result.yCenter);
        Serial.print(",");
        Serial.print(result.width);
        Serial.print(",");
        Serial.print(result.height);
        Serial.print(",");
        Serial.print(area);
        Serial.print(",");
        Serial.println(objectSize);
      }
    }
  }

  // Control LEDs based on detected colors
  digitalWrite(RED_LED, redDetected);
  digitalWrite(GREEN_LED, greenDetected);
  digitalWrite(BLUE_LED, blueDetected);

  // No learned color detected
  if (!detected) {
    Serial.println("No color detected");
  }

  delay(200);
}
