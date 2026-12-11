"""Control de motores del libro (capítulos 25 y 26): modelo del motor y PID discreto."""
from .motor import (MOTOR_EJEMPLO, Motor, Planta, constantes_tiempo, discretizar, polos,
                    regimen_permanente, respuesta_escalon, rizado_corriente, rpm, simular, simular_pwm)
from .pid import (PID, PIDIncremental, cuantizar, ganancia_ultima, metricas, polos_lazo_p,
                  simular_cascada, simular_posicion, simular_velocidad, ziegler_nichols)
