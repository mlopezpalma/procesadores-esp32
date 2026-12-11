// Capítulo 47 — Implementación del endpoint con el cluster propio
// 0xFC10.
#include "contador.h"

ContadorZigbee::ContadorZigbee(uint8_t endpoint) : ZigbeeEP(endpoint) {
  _device_id = ESP_ZB_HA_SIMPLE_SENSOR_DEVICE_ID;
  // Clusters obligatorios (Basic e Identify) más el propio
  _cluster_list = esp_zb_zcl_cluster_list_create();
  esp_zb_cluster_list_add_basic_cluster(
      _cluster_list, esp_zb_basic_cluster_create(NULL),
      ESP_ZB_ZCL_CLUSTER_SERVER_ROLE);
  esp_zb_cluster_list_add_identify_cluster(
      _cluster_list, esp_zb_identify_cluster_create(NULL),
      ESP_ZB_ZCL_CLUSTER_SERVER_ROLE);

  uint32_t pulsos = 0;
  bool cero = false;
  esp_zb_attribute_list_t *attrs =
      esp_zb_zcl_attr_list_create(CLUSTER_CONTADOR);
  esp_zb_custom_cluster_add_custom_attr(
      attrs, ATTR_PULSOS, ESP_ZB_ZCL_ATTR_TYPE_U32,
      ESP_ZB_ZCL_ATTR_ACCESS_READ_ONLY |
          ESP_ZB_ZCL_ATTR_ACCESS_REPORTING,
      &pulsos);
  esp_zb_custom_cluster_add_custom_attr(
      attrs, ATTR_PERIODO, ESP_ZB_ZCL_ATTR_TYPE_U16,
      ESP_ZB_ZCL_ATTR_ACCESS_READ_WRITE, &_periodo);
  esp_zb_custom_cluster_add_custom_attr(
      attrs, ATTR_PUESTA_A_CERO, ESP_ZB_ZCL_ATTR_TYPE_BOOL,
      ESP_ZB_ZCL_ATTR_ACCESS_READ_WRITE, &cero);
  esp_zb_cluster_list_add_custom_cluster(
      _cluster_list, attrs, ESP_ZB_ZCL_CLUSTER_SERVER_ROLE);

  _ep_config = {.endpoint = _endpoint,
                .app_profile_id = ESP_ZB_AF_HA_PROFILE_ID,
                .app_device_id = ESP_ZB_HA_SIMPLE_SENSOR_DEVICE_ID,
                .app_device_version = 0};
}

bool ContadorZigbee::ponerPulsos(uint32_t pulsos) {
  return setClusterAttribute(
             CLUSTER_CONTADOR, ESP_ZB_ZCL_CLUSTER_SERVER_ROLE,
             ATTR_PULSOS, &pulsos) == ESP_ZB_ZCL_STATUS_SUCCESS;
}

bool ContadorZigbee::informar() {
  esp_zb_zcl_report_attr_cmd_t informe = {};
  // a los destinos enlazados
  informe.address_mode = ESP_ZB_APS_ADDR_MODE_DST_ADDR_ENDP_NOT_PRESENT;
  informe.zcl_basic_cmd.src_endpoint = _endpoint;
  informe.clusterID = CLUSTER_CONTADOR;
  informe.attributeID = ATTR_PULSOS;
  informe.direction = ESP_ZB_ZCL_CMD_DIRECTION_TO_CLI;
  // sin código de fabricante en la cabecera ZCL
  informe.manuf_specific = 0;
  return reportClusterAttribute(&informe);
}

// La pila llama aquí cuando otro nodo escribe un atributo de este
// endpoint
void ContadorZigbee::zbAttributeSet(
    const esp_zb_zcl_set_attr_value_message_t *m) {
  if (m->info.cluster != CLUSTER_CONTADOR) return;
  if (m->attribute.id == ATTR_PERIODO &&
      m->attribute.data.type == ESP_ZB_ZCL_ATTR_TYPE_U16) {
    uint16_t p = *(uint16_t *)m->attribute.data.value;
    _periodo = constrain(p, PERIODO_MIN_S, PERIODO_MAX_S);
    log_i("Periodo nuevo: %u s", _periodo);
  } else if (m->attribute.id == ATTR_PUESTA_A_CERO &&
             *(bool *)m->attribute.data.value) {
    if (_alPonerACero) _alPonerACero();
  }
}
