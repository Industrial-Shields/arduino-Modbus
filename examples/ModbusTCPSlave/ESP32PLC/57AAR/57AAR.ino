/*
 * Copyright (c) 2025 Industrial Shields. All rights reserved
 *
 * This program is free software: you can redistribute it and/or modify
 * it under the terms of the GNU Lesser General Public License as published
 * by the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
 * GNU Lesser General Public License for more details.
 *
 * You should have received a copy of the GNU Lesser General Public License
 * along with this program. If not, see <http://www.gnu.org/licenses/>.
 */

#include <Ethernet.h>
#include <ModbusTCPSlave.h>



// Baudrate used by the USB serial communication
#define USB_SERIAL_BAUDRATE               9600
// Ethernet's MAC
#define ETHERNET_MAC                      { 0xDE, 0xAD, 0xBE, 0xEF, 0xFE, 0xEE }
// Modbus slave IP
#define ETHERNET_IP                       IPAddress(10, 10, 10, 4);
// Modbus slave port
#define ETHERNET_PORT                     502
// The Modbus address of the slave
#define MODBUS_ADDRESS                    31


// Modbus registers mapping
// Pin mapping for ESP32 PLC 57AAR IO+
uint32_t digitalOutputsPins[] = {
  Q0_0, Q0_1, Q0_2, Q0_3, Q0_4, Q1_0, Q1_1, Q1_2,
  Q1_3, Q1_4, Q2_0,
  // Uncomment to enable
  // R2_1, R2_2, R2_3, R2_4, R2_5, R2_6, R2_7, R2_8
};
uint32_t digitalInputsPins[] = {
  I0_0, I0_1, I0_2, I0_3, I0_4, I0_5, I0_6, I1_0,
  I1_1, I1_2, I1_3, I1_4, I1_5, I1_6, I2_0, I2_1
};
uint32_t analogOutputsPins[] = {
  A0_5, A0_6, A0_7, A1_5, A1_6, A1_7, A2_1, A2_2
};
uint32_t analogInputsPins[] = {
  I0_7, I0_8, I0_9, I0_10, I0_11, I0_12, I1_7, I1_8,
  I1_9, I1_10, I1_11, I1_12, I2_2, I2_3, I2_4, I2_5
};


// Ethernet configuration values
static uint8_t mac[6] = ETHERNET_MAC;
static IPAddress ip = ETHERNET_IP;
static uint16_t port = ETHERNET_PORT;


#define numDigitalOutputs (sizeof(digitalOutputsPins) / sizeof(uint32_t))
#define numDigitalInputs (sizeof(digitalInputsPins) / sizeof(uint32_t))
#define numAnalogOutputs (sizeof(analogOutputsPins) / sizeof(uint32_t))
#define numAnalogInputs (sizeof(analogInputsPins) / sizeof(uint32_t))

bool digitalOutputs[numDigitalOutputs];
bool digitalInputs[numDigitalInputs];
uint16_t analogOutputs[numAnalogOutputs];
uint16_t analogInputs[numAnalogInputs];


// Define the ModbusTCPSlave object
ModbusTCPSlave modbus(port);

////////////////////////////////////////////////////////////////////////////////////////////////////
void setup() {
  Serial.begin(USB_SERIAL_BAUDRATE);

  // Init variables, inputs and outputs
  for (int i = 0; i < numDigitalOutputs; ++i) {
    pinMode(digitalOutputsPins[i], OUTPUT);
    digitalOutputs[i] = false;
    digitalWrite(digitalOutputsPins[i], digitalOutputs[i]);
  }
  for (int i = 0; i < numDigitalInputs; ++i) {
    pinMode(digitalInputsPins[i], INPUT);
    digitalInputs[i] = digitalRead(digitalInputsPins[i]);
  }
  for (int i = 0; i < numAnalogOutputs; ++i) {
    pinMode(analogOutputsPins[i], OUTPUT);
    analogOutputs[i] = 0;
    analogWrite(analogOutputsPins[i], analogOutputs[i]);
  }
  for (int i = 0; i < numAnalogInputs; ++i) {
    pinMode(analogInputsPins[i], INPUT);
    analogInputs[i] = analogRead(analogInputsPins[i]);
  }

  // Init Ethernet
  Ethernet.begin(mac, ip);
  Serial.print("Local IP is: ");
  Serial.println(Ethernet.localIP());

  // Init ModbusTCPSlave object
  modbus.setCoils(digitalOutputs, numDigitalOutputs);
  modbus.setDiscreteInputs(digitalInputs, numDigitalInputs);
  modbus.setHoldingRegisters(analogOutputs, numAnalogOutputs);
  modbus.setInputRegisters(analogInputs, numAnalogInputs);

  modbus.begin();
}

////////////////////////////////////////////////////////////////////////////////////////////////////
void loop() {
  // Update inputs
  for (int i = 0; i < numDigitalInputs; ++i) {
    digitalInputs[i] = digitalRead(digitalInputsPins[i]);
  }
  for (int i = 0; i < numAnalogInputs; ++i) {
    analogInputs[i] = analogRead(analogInputsPins[i]);
  }

  // Process modbus requests
  modbus.update();

  // Update outputs
  for (int i = 0; i < numDigitalOutputs; ++i) {
    digitalWrite(digitalOutputsPins[i], digitalOutputs[i]);
  }
  for (int i = 0; i < numAnalogOutputs; ++i) {
    analogWrite(analogOutputsPins[i], analogOutputs[i]);
  }
}
