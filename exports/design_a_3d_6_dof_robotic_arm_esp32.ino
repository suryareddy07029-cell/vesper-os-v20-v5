// VESPER OS v10 — Auto-Generated ESP32/Arduino Controller for Design A 3D 6-Dof Robotic Arm
#include <Wire.h>
#include <Arduino.h>

const int SDA_PIN = 8;
const int SCL_PIN = 9;
const int ESTOP_PIN = 4;

void setup() {
  Serial.begin(115200);
  Wire.begin(SDA_PIN, SCL_PIN);
  pinMode(ESTOP_PIN, INPUT_PULLUP);
  Serial.println("VESPER Firmware Online: Design A 3D 6-Dof Robotic Arm");
}

void loop() {
  if (digitalRead(ESTOP_PIN) == LOW) {
    Serial.println("EMERGENCY_STOP_ACTIVE");
    delay(250);
    return;
  }
  if (Serial.available()) {
    String cmd = Serial.readStringUntil('\n');
    Serial.print("ACK_JOINT_CMD: ");
    Serial.println(cmd);
  }
  delay(20);
}
