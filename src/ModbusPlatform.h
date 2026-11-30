#ifndef __ModbusPlatform_H__
#define __ModbusPlatform_H__

#include <Arduino.h>

////////////////////////////////////////////////////////////////////////////////////////////////////
// ARDUINO_MODBUS_HAVE_ETHERNET enables Modbus TCP
#if defined(IS_HAVE_ETHERNET) || defined(HAVE_ETHERNET) || defined(MDUINO) || defined(MDUINO_PLUS) || \
	defined(PLC10IOS) || defined(SPARTAN_21) || defined(SPARTAN_19R) || defined(ESP32PLC) || defined(PLC14IOS)
#define ARDUINO_MODBUS_HAVE_ETHERNET
#endif

////////////////////////////////////////////////////////////////////////////////////////////////////
// Serial TX buffer size, used to detect the end of a transmission:
//  - ARDUINO_MODBUS_TX_BUFFER_SIZE, known at compile time
//  - ARDUINO_MODBUS_RUNTIME_TX_BUFFER_SIZE, read from the serial port at runtime
#if defined(__AVR__)
	#if defined(SERIAL_TX_BUFFER_SIZE)
		#define ARDUINO_MODBUS_TX_BUFFER_SIZE SERIAL_TX_BUFFER_SIZE
	#else
		#define ARDUINO_MODBUS_TX_BUFFER_SIZE 0x7f
	#endif
#elif defined(ESP32) || defined(ARDUINO_ARCH_ZEPHYR)
	#define ARDUINO_MODBUS_RUNTIME_TX_BUFFER_SIZE
#else
	#error "arduino-Modbus: Unsupported architecture"
#endif

#endif // __ModbusPlatform_H__
