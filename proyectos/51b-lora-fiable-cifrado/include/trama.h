// Trama del proyecto 51b: cabecera en claro (autenticada), nonce,
// datos cifrados con AES-128-GCM y etiqueta de 8 bytes.
//
//  0     1      2       3-4   5-16    17…        últimos 8
// tipo origen destino  sec   nonce   cifrado    etiqueta GCM
#pragma once
#include <Arduino.h>
#include <mbedtls/gcm.h>

constexpr uint8_t TIPO_DATOS = 1, TIPO_ACK = 2;
constexpr uint8_t DIFUSION = 0xFF;
constexpr size_t CABECERA = 5, NONCE = 12, ETIQUETA = 8;
constexpr size_t SOBRECARGA = CABECERA + NONCE + ETIQUETA;   // 25 B

struct Trama {
  uint8_t tipo, origen, destino;
  uint16_t sec;
  uint8_t datos[200];
  size_t largo;
};

// Cifra t en buf; devuelve los bytes que hay que transmitir.
size_t sellar(mbedtls_gcm_context &gcm, const Trama &t, uint8_t *buf) {
  buf[0] = t.tipo;
  buf[1] = t.origen;
  buf[2] = t.destino;
  buf[3] = t.sec & 0xFF;
  buf[4] = t.sec >> 8;
  esp_fill_random(buf + CABECERA, NONCE);   // generador físico
  mbedtls_gcm_crypt_and_tag(&gcm, MBEDTLS_GCM_ENCRYPT, t.largo,
                            buf + CABECERA, NONCE, buf, CABECERA,
                            t.datos, buf + CABECERA + NONCE, ETIQUETA,
                            buf + CABECERA + NONCE + t.largo);
  return SOBRECARGA + t.largo;
}

// Comprueba la etiqueta y descifra; false si la trama no es auténtica.
bool abrir(mbedtls_gcm_context &gcm, const uint8_t *buf, size_t n,
           Trama &t) {
  if (n < SOBRECARGA || n - SOBRECARGA > sizeof t.datos) return false;
  t.largo = n - SOBRECARGA;
  int e = mbedtls_gcm_auth_decrypt(&gcm, t.largo, buf + CABECERA, NONCE,
                                   buf, CABECERA, buf + n - ETIQUETA,
                                   ETIQUETA, buf + CABECERA + NONCE,
                                   t.datos);
  if (e != 0) return false;
  t.tipo = buf[0];
  t.origen = buf[1];
  t.destino = buf[2];
  t.sec = buf[3] | (buf[4] << 8);
  return true;
}
