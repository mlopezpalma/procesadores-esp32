// Tarea de InfluxDB 2 (series temporales): cada hora, la media de
// «ambiente» pasa del bucket libro (30 días) a libro-1h (sin
// caducidad). Un año de medias horarias de una placa son 8760
// puntos por campo, frente a 3 153 600 a una lectura cada 10 s.
option task = {name: "reducir-a-1h", every: 1h, offset: 5m}

from(bucket: "libro")
  |> range(start: -task.every)
  |> filter(fn: (r) => r._measurement == "ambiente")
  |> aggregateWindow(every: 1h, fn: mean, createEmpty: false)
  |> set(key: "_measurement", value: "ambiente_1h")
  |> to(bucket: "libro-1h", org: "casa")
