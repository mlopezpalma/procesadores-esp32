// Capítulo 32, proyecto 32a — El ESP32 como nodo de ROS 2 (micro-ROS).
// El nodo «robot_esp32» publica /odom (nav_msgs/Odometry, 20 Hz) e
// /imu (sensor_msgs/Imu, 50 Hz) y se suscribe a /cmd_vel
// (geometry_msgs/Twist). Habla con el agente micro-ROS del PC por
// WiFi (UDP) o por el puerto serie. Si el agente desaparece, borra
// sus entidades y espera a que vuelva. Sin robot, la pose se simula
// integrando cmd_vel; con el robot de 29a se toma de su odometría.
#include <Arduino.h>
#include <micro_ros_platformio.h>
#include <rcl/rcl.h>
#include <rclc/executor.h>
#include <rclc/rclc.h>
#include <rmw_microros/rmw_microros.h>
#include <geometry_msgs/msg/twist.h>
#include <nav_msgs/msg/odometry.h>
#include <sensor_msgs/msg/imu.h>
#include "cinematica.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

constexpr uint32_t ODOM_MS = 50, IMU_MS = 20;  // 20 Hz y 50 Hz
constexpr uint32_t ORDEN_CADUCA_MS = 500;  // sin cmd_vel: se para
constexpr float G = 9.81f;

rcl_allocator_t asignador;
rclc_support_t soporte;
rcl_node_t nodo;
rcl_publisher_t pubOdom, pubImu;
rcl_subscription_t subCmd;
rclc_executor_t ejecutor;
nav_msgs__msg__Odometry odom;
sensor_msgs__msg__Imu imu;
geometry_msgs__msg__Twist cmd;
char marcoOdom[] = "odom", marcoBase[] = "base_link";
char marcoImu[] = "imu_link";

Diferencial robot;
Pose pose;                            // pose simulada (o la de 29a)
float vOrden = 0, wOrden = 0;         // última orden recibida
uint32_t tOrden = 0;

void alRecibirCmd(const void* m) {  // lo llama el ejecutor
  const auto* t = static_cast<const geometry_msgs__msg__Twist*>(m);
  vOrden = t->linear.x;
  wOrden = t->angular.z;
  tOrden = millis();
}

void texto(rosidl_runtime_c__String& s, char* c) {
  s.data = c;
  s.size = strlen(c);
  s.capacity = s.size + 1;
}

void sellar(builtin_interfaces__msg__Time& t) {  // hora del agente
  const int64_t ns = rmw_uros_epoch_nanos();
  t.sec = ns / 1000000000;
  t.nanosec = ns % 1000000000;
}

bool crearEntidades() {
  asignador = rcl_get_default_allocator();
  if (rclc_support_init(&soporte, 0, nullptr, &asignador) != RCL_RET_OK)
    return false;
  rclc_node_init_default(&nodo, "robot_esp32", "", &soporte);
  // Odometry ocupa más que la MTU (512 B): necesita el flujo fiable,
  // que fragmenta. Imu cabe en un paquete: «best effort».
  rclc_publisher_init_default(&pubOdom, &nodo,
      ROSIDL_GET_MSG_TYPE_SUPPORT(nav_msgs, msg, Odometry), "odom");
  rclc_publisher_init_best_effort(&pubImu, &nodo,
      ROSIDL_GET_MSG_TYPE_SUPPORT(sensor_msgs, msg, Imu), "imu");
  rclc_subscription_init_default(&subCmd, &nodo,
      ROSIDL_GET_MSG_TYPE_SUPPORT(geometry_msgs, msg, Twist),
      "cmd_vel");
  ejecutor = rclc_executor_get_zero_initialized_executor();
  rclc_executor_init(&ejecutor, &soporte.context, 1, &asignador);
  rclc_executor_add_subscription(&ejecutor, &subCmd, &cmd,
                                 &alRecibirCmd, ON_NEW_DATA);
  rmw_uros_sync_session(1000);  // reloj común con el agente
  return true;
}

void destruirEntidades() {
  rmw_context_t* ctx = rcl_context_get_rmw_context(&soporte.context);
  rmw_uros_set_context_entity_destroy_session_timeout(ctx, 0);
  (void)rcl_subscription_fini(&subCmd, &nodo);
  (void)rcl_publisher_fini(&pubOdom, &nodo);
  (void)rcl_publisher_fini(&pubImu, &nodo);
  (void)rclc_executor_fini(&ejecutor);
  (void)rcl_node_fini(&nodo);
  (void)rclc_support_fini(&soporte);
}

void publicarOdom(float v, float w) {
  sellar(odom.header.stamp);
  odom.pose.pose.position.x = pose.x;
  odom.pose.pose.position.y = pose.y;
  odom.pose.pose.orientation.z = sinf(pose.th / 2);  // cuaternión
  odom.pose.pose.orientation.w = cosf(pose.th / 2);  // de guiñada
  odom.twist.twist.linear.x = v;
  odom.twist.twist.angular.z = w;
  (void)rcl_publish(&pubOdom, &odom, nullptr);
}

void publicarImu(float v, float w) {
  // IMU simulada: gravedad y aceleración centrípeta v·w hacia el
  // centro del giro. Con una IMU real, aquí van sus lecturas.
  sellar(imu.header.stamp);
  imu.linear_acceleration.x = 0;
  imu.linear_acceleration.y = v * w;
  imu.linear_acceleration.z = G;
  imu.angular_velocity.z = w;
  (void)rcl_publish(&pubImu, &imu, nullptr);
}

void setup() {
#ifdef TRANSPORTE_SERIE
  Serial.begin(921600);  // 115 200 baudios no dan abasto (ver texto)
  set_microros_serial_transports(Serial);  // el puerto es del agente
#else
  Serial.begin(115200);
  IPAddress agente(AGENTE_IP[0], AGENTE_IP[1], AGENTE_IP[2],
                   AGENTE_IP[3]);
  set_microros_wifi_transports((char*)WIFI_SSID, (char*)WIFI_CLAVE,
                               agente, AGENTE_PUERTO);
#endif
  texto(odom.header.frame_id, marcoOdom);
  texto(odom.child_frame_id, marcoBase);
  texto(imu.header.frame_id, marcoImu);
  odom.pose.covariance[0] = odom.pose.covariance[7] = 1e-3;  // x, y
  odom.pose.covariance[35] = 1e-2;                           // guiñada
  imu.orientation_covariance[0] = -1;  // sin orientación: «no usar»
}

void loop() {
  static enum { ESPERA, CONECTADO } estado = ESPERA;
  static uint32_t tPing = 0, tOdom = 0, tImu = 0, tAntes = millis();
  const uint32_t ahora = millis();
  // 1. Conexión con el agente: lo busca, y si se pierde, lo rehace
  if (ahora - tPing > (estado == ESPERA ? 500u : 1000u)) {
    tPing = ahora;
    const bool hay = rmw_uros_ping_agent(100, 1) == RMW_RET_OK;
    if (estado == ESPERA && hay && crearEntidades()) {
      estado = CONECTADO;
    } else if (estado == CONECTADO && !hay) {
      destruirEntidades();
      estado = ESPERA;
    }
  }
  // 2. Robot simulado: integra la orden (cero si ha caducado)
  const bool valida = ahora - tOrden < ORDEN_CADUCA_MS;
  float v = valida ? vOrden : 0, w = valida ? wOrden : 0;
  limitarRuedas(robot, v, w);
  const float dt = (ahora - tAntes) * 1e-3f;
  tAntes = ahora;
  avanzarPose(pose, v * dt, w * dt);
  if (estado != CONECTADO) return;
  // 3. Publicar y atender la suscripción
  if (ahora - tOdom >= ODOM_MS) { tOdom = ahora; publicarOdom(v, w); }
  if (ahora - tImu >= IMU_MS) { tImu = ahora; publicarImu(v, w); }
  rclc_executor_spin_some(&ejecutor, RCL_MS_TO_NS(5));
}
