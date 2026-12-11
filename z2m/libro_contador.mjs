// Capítulo 48 — Converter externo de Zigbee2MQTT para el contador 47g.
// Cópialo en external_converters/, junto al configuration.yaml de Z2M,
// y activa advanced.enable_external_js (Zigbee2MQTT ≥ 2.11). Escrito
// para la API de zigbee-herdsman-converters 26.139.0 (Z2M 2.14.4).
import {Zcl} from 'zigbee-herdsman';
import * as m from 'zigbee-herdsman-converters/lib/modernExtend';

// Mismos números que proyectos/47g-cluster-propio/include/contador.h
const CLUSTER = 'libroContador';
const T = Zcl.DataType;

export default {
    zigbeeModel: ['LibroContador'],  // modelIdentifier de Basic
    model: 'LibroContador',
    vendor: 'Libro ESP32',
    description: 'Contador de pulsos con cluster propio 0xFC10 (47g)',
    extend: [
        // 1) El cluster: su número y el tipo de cada atributo
        m.deviceAddCustomCluster(CLUSTER, {
            name: CLUSTER,
            ID: 0xfc10,
            attributes: {
                pulsos: {name: 'pulsos', ID: 0x0000, type: T.UINT32},
                periodo: {name: 'periodo', ID: 0x0001,
                          type: T.UINT16, write: true,
                          min: 5, max: 3600},
                puestaACero: {name: 'puestaACero', ID: 0x0002,
                              type: T.BOOLEAN, write: true},
            },
            commands: {},
            commandsResponse: {},
        }),
        // 2) Lo que se publica en MQTT y lo que se puede ordenar
        m.numeric({
            name: 'pulsos',
            cluster: CLUSTER,
            attribute: 'pulsos',
            description: 'Pulsos desde la última puesta a cero',
            access: 'STATE_GET',
            reporting: {min: 10, max: 3600, change: 1},
        }),
        m.numeric({
            name: 'periodo',
            cluster: CLUSTER,
            attribute: 'periodo',
            description: 'Segundos entre informes',
            unit: 's',
            valueMin: 5,
            valueMax: 3600,
            access: 'ALL',
            entityCategory: 'config',
            reporting: false,
        }),
        m.binary({
            name: 'puesta_a_cero',
            cluster: CLUSTER,
            attribute: 'puestaACero',
            description: 'Escribe ON para poner el contador a cero',
            valueOn: ['ON', 1],
            valueOff: ['OFF', 0],
            access: 'SET',
            reporting: false,
        }),
    ],
};
