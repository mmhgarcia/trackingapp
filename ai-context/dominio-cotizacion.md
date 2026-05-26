# Modelo de Dominio: Cotización — Especificación Formal

## Roles
| Rol | Descripción |
|-----|-------------|
| sistema | Motor automático. Clasifica, genera documentos, notifica. |
| cliente | Solicitante externo. Solo al inicio y al final. |
| ejecutivo_junior | Cotiza solicitudes estándar. |
| ejecutivo_senior | Cotiza solicitudes VIP/alto monto. |
| ingeniero_tecnico | Apoyo para items complejos. |
| gerente_comercial | Aprueba márgenes y descuentos. |
| asesor_legal | Aprueba términos y condiciones. |

## Contenedores
### Solicitud_Cotizacion (disparador externo)
```
{id, creado_por, timestamp, datos: {cliente_nombre, cliente_tipo, items, plazo, condiciones}}
```

### Propuesta_Cotizacion (viaja por el flujo interno)
```
{id, solicitud_origen_id, version_flujo, metadatos: {monto_estimado, tipo_cliente, ...},
 contenido: {items_cotizados, margen, terminos, precio_total, ...}}
```

## Máquina de Estados (12 estados, 15 transiciones)

### [sistema, clasificar] — T0 (automática)
- monto > 50000 OR corporativo → [ejecutivo_senior, cotizar]
- else → [ejecutivo_junior, cotizar]

### [ejecutivo_junior, cotizar]
- T1a (dinámica): solicitar_apoyo → [ingeniero_tecnico, cotizar_item]
- T1b (manual): completar → [ejecutivo_junior, enviar_a_revision]

### [ingeniero_tecnico, cotizar_item]
- T1c (manual): devolver → [ejecutivo_junior, cotizar]

### [ejecutivo_senior, cotizar]
- T1d (manual): completar → [ejecutivo_senior, enviar_a_revision]

### [ejecutivo_junior, enviar_a_revision]
- T2a (paralela AND): enviar → {[gerente_comercial, aprobar_margen], [asesor_legal, aprobar_terminos]}

### [ejecutivo_senior, enviar_a_revision]
- T2b (simple): enviar → [gerente_comercial, aprobar_margen]

### [gerente_comercial, aprobar_margen]
- T3a (manual): aprobar → marca rama completada
- T3a_r (manual): rechazar → [ejecutivo_junior, cotizar] (retroceso)

### [asesor_legal, aprobar_terminos]
- T3b (manual): aprobar → marca rama completada
- T3b_c (manual): aprobar_con_cambios → marca rama completada
- T3b_r (manual): rechazar → [ejecutivo_junior, cotizar] (retroceso)

### T_union_aprobacion (disparada al completarse ambas ramas AND)
→ [sistema, generar_documento]

### [sistema, generar_documento]
- T4 (automática): generar PDF → [cliente, responder]

### [cliente, responder]
- T5a (manual): aceptar → [sistema, cerrado_aceptado]
- T5b (manual): rechazar → [sistema, cerrado_rechazado]
- T5c (manual): solicitar_cambios → [sistema, clasificar] (reinicio)

## Tipos de Bifurcación
| Transición | Tipo | Lógica |
|------------|------|--------|
| T0_clasificar | Estática (Árbol) | Motor evalúa metadatos |
| T1a_solicitar_apoyo | Dinámica (Río) | Ejecutivo elige ingeniero |
| T2a_enviar_revision | Paralela (Delta) | AND: ambos deben aprobar |
| T5c_solicitar_cambios | Cíclica | Reinicia en clasificar |
