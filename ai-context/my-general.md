
---

## Lo que realmente construimos

No construimos un **Sistema de Cotizaciones**. Construimos un **Document Flow Engine**: una plataforma genérica donde cualquier proceso documental se define como datos, no como código.

---

### ¿Qué otros flujos puede manejar sin tocar el motor?

Cada uno de estos es simplemente una fila nueva en la tabla `workflows`:

| Flujo | Ejemplos de estados y bifurcaciones |
|:---|:---|
| **Aprobación de vacaciones** | Empleado solicita → Jefe aprueba → RRHH registra. Bifurcación por días: < 5 días solo jefe, > 5 días también gerente. |

| **Reclamo de garantía** | Cliente reclama → Soporte evalúa → Técnico diagnostica → Legal autoriza → Respuesta al cliente. Paralelo: técnico y legal simultáneo. |

| **Onboarding de empleado** | RRHH crea perfil → IT asigna equipo → Facilities prepara espacio → Manager asigna mentor. Paralelo AND: todos completan antes del día 1. |

| **Aprobación de crédito** | Solicitud → Analista evalúa → Comité aprueba/rechaza. Bifurcación estática por monto: < $10k analista, > $10k comité completo. |

| **Gestión de contratos** | Borrador → Revisión legal → Negociación → Firma cliente → Firma interna → Archivo. Ciclos de revisión con cliente. |

| **Órdenes de compra** | Solicitud → Cotizaciones (paralelo: 3 proveedores) → Evaluación → Aprobación por monto → Emisión. |

| **Incidencias de TI** | Reporte → Triaje → Asignación → Resolución → Verificación → Cierre. Escalamiento automático por SLA vencido. |

---

### La diferencia fundamental

| Sistema tradicional | Document Flow Engine |

|:---|:---|

| Cada proceso = una aplicación nueva | Cada proceso = una fila en `workflows` |

| Los estados están en `if/else` del código | Los estados son datos en JSON |

| Cambiar un flujo requiere deploy | Cambiar un flujo es editar una definición |

| 6 procesos = 6 codebases | 6 procesos = 1 codebase + 6 configuraciones |

| La auditoría es un módulo aparte | La auditoría es el Event Store mismo |

---

### Lo que hace falta para cada nuevo flujo

Nada en el motor. Solo:

1. **Modelar el grafo** de estados, transiciones y bifurcaciones (Escalón 2).
2. **Insertar la definición** en la tabla `workflows` (una fila nueva).
3. **Si es necesario**, crear un consumidor RabbitMQ específico (ej. para generar un documento PDF automático, o integrar con un sistema externo).
4. **El frontend** lo detecta automáticamente porque consulta `GET /acciones-disponibles`.

---

### La confirmación está en la arquitectura

Revisa los 4 pilares que definimos en el Escalón 3:

| Pilar | ¿Sabe algo de "cotización"? |
|:---|:---|

| **Motor de Estados** | No. Interpreta definiciones genéricas de flujo. |

| **Event Store** | No. Guarda eventos con `aggregate_id` y `workflow_id`. |

| **Gestor de Contenido** | No. Almacena `metadatos` y `contenido` como JSONB genérico. |

| **Proyector de Vistas** | No. Actualiza `bandeja_tareas` basado en eventos, sin lógica de negocio. |

El único lugar donde existe la palabra "cotización" es en una fila de la tabla `workflows` y en el seed de datos.

---

Esto es lo que distingue una aplicación de una plataforma. Y es lo que construimos.
