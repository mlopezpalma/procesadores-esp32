// Pines del robot 75a en la XIAO ESP32S3 Sense. La cámara ocupa sus
// propios pines dentro de la placa (placa_camara.h del 67e); quedan
// once en el borde y los once se usan. D2 es el GPIO3, pin de arranque
// (variantes.json): va a una entrada del TB6612, que no lo fuerza.
#pragma once

// TB6612FNG: AIN1/AIN2 motor izquierdo, BIN1/BIN2 motor derecho
constexpr int PIN_I1 = 1, PIN_I2 = 2;  // D0, D1
constexpr int PIN_D1 = 3, PIN_D2 = 4;  // D2, D3
// Bus I2C: MPU-6050 (0x68), VL53L0X (0x29) e INA219 (0x40)
constexpr int PIN_SDA = 5, PIN_SCL = 6;  // D4, D5
// Encoders en cuadratura (PCNT)
constexpr int ENC_IA = 7, ENC_IB = 8;    // D8, D9
constexpr int ENC_DA = 9, ENC_DB = 43;   // D10, D6
// Radar HLK-LD2450: solo su TX → RX del ESP32 (UART1)
constexpr int PIN_RADAR_RX = 44;         // D7
