# Altair GraphQL - Aprobaciones

## Endpoint
- http://127.0.0.1:5502/graphql

## Query de salud
```graphql
query {
  health
}
```

## Total de registros
```graphql
query {
  total
}
```

## Primeros 20 registros
```graphql
query {
  aprobaciones(limit: 20, offset: 0) {
    timestamp
    fechaSolicitud
    solicitante
    proveedor
    numeroFactura
    monto
    estadoFinal
  }
}
```

## Filtro por proveedor y estado
```graphql
query {
  aprobaciones(limit: 50, proveedor: "PROVEEDOR 1", estadoFinal: "APROBADO") {
    numeroFactura
    proveedor
    monto
    estadoFinal
    fechaSolicitud
  }
  total(proveedor: "PROVEEDOR 1", estadoFinal: "APROBADO")
}
```

## Filtro por texto de factura
```graphql
query {
  aprobaciones(factura: "FAC-2026") {
    numeroFactura
    proveedor
    estadoFinal
  }
}
```

## Headers (si activas token)
En Altair > Set Headers:
- `Authorization`: `Bearer TU_TOKEN`

O con header personalizado:
- `X-API-Key`: `TU_TOKEN`
