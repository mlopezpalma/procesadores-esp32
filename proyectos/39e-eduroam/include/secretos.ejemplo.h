// Copia este archivo como secretos.h (no se sube al repositorio) y
// pon tus datos de eduroam. El certificado de la CA y el dominio del
// servidor RADIUS te los da tu institución (o la herramienta CAT de
// eduroam, cat.eduroam.org). Sin ellos la placa no sabría si habla
// con el servidor de verdad o con un AP falso que roba claves.
#pragma once
constexpr const char* EAP_SSID = "eduroam";
// Identidad exterior (viaja sin cifrar): anónima, con tu dominio.
constexpr const char* EAP_IDENTIDAD = "anonymous@universidad.es";
constexpr const char* EAP_USUARIO = "nombre.apellido@universidad.es";
constexpr const char* EAP_CLAVE = "mi-clave";
// true: EAP-TTLS con PAP dentro; false: PEAP con MSCHAPv2.
constexpr bool EAP_USAR_TTLS = false;
// Nombre que debe llevar el certificado del servidor RADIUS.
constexpr const char* EAP_DOMINIO = "radius.universidad.es";
// Certificado raíz de la CA del servidor RADIUS, en PEM.
constexpr const char* EAP_CA_PEM = "";
