Plan de Implementación: Document Flow Engine (DFE)

Visión General

Construimos un Document Flow Engine: una plataforma genérica donde cualquier proceso documental se define como datos, no como código.
 
Plataforma genérica de trámite documentario donde los flujos de trabajo son datos configurables. Caso de uso piloto: Cotización. Stack: FastAPI, Python, PostgreSQL, RabbitMQ, React, TypeScript, Docker.


Principios Rectores

Definiciones como datos. El motor no contiene lógica de negocio.

Testing desde el día 1. El motor de estados se desarrolla con pruebas.

Trazabilidad desde el día 1. Correlation ID en cada request, evento y log.

Atomicidad desde que hay mensajería. Outbox en misma transacción que Event Store.

Errores tipados. El motor nunca lanza excepciones genéricas.

Frontend dinámico por diseño. El endpoint de acciones-disponibles nace con la API.

Migraciones versionadas. Cada cambio en BD tiene su migración Alembic.

.....................................................................

Fase 0: Fundamentos   (100% DONE)

Objetivo: Asentar bases conceptuales, modelo de dominio y entorno técnico.

Duración: 1 semana

Tareas:

#	Tarea	Descripción	Artefacto

0.1	Internalizar los 5 átomos	Identidad, Estado, Transición, Registro, Interfaz. Son la base conceptual de todo el sistema.	Documento de referencia

0.2	Modelar dominio Cotización	Grafo completo de estados, transiciones, roles, bifurcaciones. Validar con stakeholders.	Diagrama + especificación

0.3	Definir stack y versiones	FastAPI 0.104+, Python 3.11+, PostgreSQL 15, RabbitMQ 3-management, React 18+, TypeScript 5+, Docker.	requirements.txt, package.json

0.4	Inicializar proyecto	Estructura de carpetas backend/frontend. Docker Compose con PostgreSQL, RabbitMQ, backend y frontend. Alembic configurado.	docker-compose.yml, .env.example

0.5	Crear BD y configurar Alembic	Inicializar Alembic. Script init.sql con extensiones.	alembic.ini, alembic/env.py

0.6	Configurar CI mínimo	GitHub Actions: linting (ruff, eslint), formateo (black, prettier).	.github/workflows/ci.yml

Criterio de salida: Equipo entiende los átomos. Grafo de Cotización validado. docker compose up arranca sin errores. Alembic listo para migraciones.

Fase 0: 100% operativa.** ✅

- ✅ `docker compose up` arranca sin errores
- ✅ Backend `:8000/health` responde
- ✅ Frontend `:3000` sirve
- ✅ RabbitMQ `:15672` management responde
- ✅ PostgreSQL conecta desde backend
- ✅ Alembic configurado y listo para migraciones
- ✅ CI pipeline configurado
- ✅ Documentación conceptual (5

.....................................................................

Fase 1: Motor de Estados Núcleo

Objetivo: Implementar el motor genérico que interpreta definiciones de flujo. Testing continuo, correlation IDs, errores tipados.

Duración: 3 semanas

Tareas:

Semana 1: Modelos y Persistencia

#	Tarea	Descripción

1.1	Modelos Pydantic completos	WorkflowDefinition, Transicion, Estado, Precondicion, Disparador, todos los tipos de Destino, EventoBase y subtipos. Validación estricta.

1.2	Errores de dominio tipados	DomainError (base), TransicionNoPermitidaError, PrecondicionFallidaError, EstadoInvalidoError, RolNoAutorizadoError. Cada uno con status_code HTTP.

1.3	Migración 001: tabla events	event_id, aggregate_id, version, event_type, payload, timestamp, actor_id, workflow_id, correlation_id, metadata. Índices y restricción UNIQUE.

1.4	EventStore: escritura y lectura	guardar_eventos() (transacción, validación de secuencia). obtener_eventos() (ordenado por versión).

1.5	Migración 002: tabla workflows	workflow_id, version, definicion, activo. Clave primaria compuesta.

1.6	Seed: Cotización v1.0	Data migration que inserta la definición del flujo de cotización en workflows.

1.7	Carga de definiciones	obtener_definicion(workflow_id, version). Caché en memoria.

Semana 2: Evaluador y Reconstrucción

#	Tarea	Descripción

1.8	Evaluador de reglas	evaluar_regla(expresion, contexto). Usa simpleeval con names limitados a metadatos, contenido, funciones helper.

1.9	Tests: evaluador de reglas	Expresiones válidas, rechazo de expresiones inválidas, limitación de contexto.

1.10	reconstruir_estado()	Reproyección de eventos. Reconstruye estado_actual, metadatos, contenido, uniones_pendientes. Maneja todos los tipos de eventos.

1.11	Tests: reconstrucción de estado	Happy path, unión AND completa, unión AND pendiente, interleaving de uniones, contenedor nuevo.
Semana 3: Resolución de Destinos y API

#	Tarea	Descripción

1.12	_buscar_transicion()	Busca transición aplicable según estado actual y acción. Lanza error tipado si no existe.

1.13	_validar_precondiciones()	Evalúa precondiciones contra el contexto. Lanza error tipado con mensaje descriptivo.

1.14	_resolver_destinos() — Fijo	Genera evento EstadoCambiado.

1.15	_resolver_destinos() — Elección	Valida dominio de direccionamiento. Genera EstadoCambiado.

1.16	_resolver_destinos() — Paralelo	Genera N eventos EstadoCambiado + 1 UnionPendiente.

1.17	_resolver_destinos() — Finalización rama	Genera RamaCompletada. Verifica unión y dispara UnionCompletada si aplica.

1.18	Tests: resolución de destinos	Un test por tipo. Unión AND completa vs pendiente. Unión OR.

1.19	ejecutar_comando()	Orquesta el flujo completo. Inyecta correlation_id. Loguea con structlog.

1.20	Endpoint POST /api/contenedores	Crea contenedor con workflow_id y datos iniciales. Dispara transición automática inicial.

1.21	Endpoint POST /api/contenedores/{id}/comandos	Recibe {accion, datos}. Actor mock (sin auth aún).

1.22	Endpoint GET /health	Health check con estado de PostgreSQL.

1.23	Tests de integración: flujo Cotización	Crear contenedor, comandos secuenciales, verificar eventos y estado final. Ruta normal, VIP y ciclo de cambios.

Criterio de salida: Motor procesa flujo completo vía API. Errores tipados. Correlation ID en logs. 80%+ cobertura en motor. Eventos persistentes con integridad secuencial.

-----------------------------------------------------------------------------

Fase 2: Mensajería, Proyecciones y API de Metadatos
Objetivo: Conectar RabbitMQ con outbox atómico. Primera proyección (bandeja). Endpoint de acciones-disponibles.

Duración: 2 semanas

Tareas:

Semana 1: RabbitMQ y Outbox
#	Tarea	Descripción
2.1	Migración 003: tabla outbox	id, aggregate_id, event_type, payload, correlation_id, created_at, published, published_at, retry_count. Índice para publisher.
2.2	EventStore modificado	guardar_eventos() inserta en events y outbox en la misma transacción.
2.3	Módulo RabbitMQ	conectar_rabbitmq(), cerrar_rabbitmq(), publicar_eventos(). Robust connection. Exchange FANOUT durable.
2.4	Ciclo de vida FastAPI	Startup: conectar RabbitMQ + pool PostgreSQL. Shutdown: cerrar conexiones.
2.5	Propagación de correlation_id	El correlation_id del request se incluye en message_id y headers de RabbitMQ.
Semana 2: Proyecciones y API de Metadatos
#	Tarea	Descripción
2.6	Migración 004: tabla bandeja_tareas	contenedor_id, workflow_id, responsable_rol, responsable_usuario_id, permiso_actual, datos_relevantes, fecha_entrada, sla_limite, estado_union_id. Restricción UNIQUE. Índices.
2.7	Consumidor bandeja_consumer.py	Worker independiente. Procesa EstadoCambiado, UnionCompletada, estados terminales. Prefetch=1.
2.8	Endpoint GET /api/bandeja	Consulta bandeja_tareas por responsable_rol o responsable_usuario_id. Paginación y filtros.
2.9	Endpoint GET /api/contenedores/{id}/acciones-disponibles	Devuelve acciones aplicables en el estado actual, con schemas de datos requeridos y dominios de direccionamiento.
2.10	Tests de integración	Motor → outbox → proyección. Verificar bandeja actualizada tras comandos.
Criterio de salida: Outbox atómico funcionando. Bandeja se actualiza vía RabbitMQ. Endpoint de acciones-disponibles devuelve datos dinámicos.

Fase 3: Autenticación y Autorización
Objetivo: Proteger la API con JWT. Validación de roles en el motor.

Duración: 1 semana

Tareas:

#	Tarea	Descripción
3.1	Módulo JWT	crear_access_token(user_id, roles), decodificar_token(token). python-jose. Variables SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE.
3.2	Endpoint POST /api/login	Validación de credenciales. Usuarios mock para desarrollo. Devuelve {access_token, token_type}.
3.3	Dependencia get_current_user	OAuth2PasswordBearer. Decodifica token. Inyecta CurrentUser(user_id, roles).
3.4	Proteger endpoints	POST /comandos, GET /bandeja, GET /acciones-disponibles requieren Depends(get_current_user).
3.5	Validación de roles en motor	_buscar_transicion() verifica que responsable_rol esté en roles_usuario. Lanza RolNoAutorizadoError.
3.6	Bandeja automática por usuario	GET /api/bandeja usa current_user automáticamente.
3.7	Tests de autorización	Usuario sin rol → 403. Token expirado → 401. Usuario con rol → 200.
Criterio de salida: Solo usuarios autenticados acceden. Roles validados. Bandeja personalizada por usuario.

Fase 4: Frontend Esencial
Objetivo: Interfaz de usuario funcional y dinámica para el caso Cotización.

Duración: 3 semanas

Tareas:

Semana 1: Configuración y Autenticación
#	Tarea	Descripción
4.1	Proyecto React + TypeScript	Vite, React Router, estructura de carpetas. ESLint + Prettier.
4.2	Servicio API tipado	api.ts con login(), getBandeja(), getContenedor(), getAccionesDisponibles(), ejecutarComando(). Interceptor 401.
4.3	Pantalla de login	Formulario. Almacenar token. Redirigir a bandeja.
4.4	Contexto de autenticación	AuthContext con user, token, login(), logout().
Semana 2: Bandeja y Detalle
#	Tarea	Descripción
4.5	Componente Bandeja	Lista de tareas. Columnas: tipo, cliente, monto, permiso, fecha. Ordenable. Filtros.
4.6	Componente DetalleContenedor	Datos del contenedor. Timeline de trazabilidad en lenguaje natural.
4.7	Navegación	Bandeja → Detalle. Breadcrumbs.
Semana 3: Acciones Dinámicas
#	Tarea	Descripción
4.8	Componente ActionForm dinámico	Consulta GET /acciones-disponibles. Renderiza formulario según datos_requeridos. Selector de responsable si aplica.
4.9	Idempotencia en frontend	Genera idempotency_key por acción. Deshabilita botón tras clic. Maneja 409.
4.10	Flujo Cotización completo	Login → Bandeja → Detalle → Acción → Bandeja actualizada.
4.11	Estados de carga y errores	Spinners. Toast con mensajes del motor. Reintentos con backoff.
Criterio de salida: Flujo Cotización completo usable por múltiples roles. Formularios dinámicos. Trazabilidad visual.

Fase 5: Robustez para Producción
Objetivo: Cerrar brechas estructurales. Idempotencia, snapshots, publisher de outbox, versionado de flujos.

Duración: 2 semanas

Tareas:

#	Tarea	Descripción
5.1	Migración 005: tabla idempotencia	idempotency_key, contenedor_id, resultado, created_at. TTL de 24h.
5.2	Idempotencia en ejecutar_comando	Verifica key antes de ejecutar. Si existe, devuelve resultado almacenado.
5.3	Migración 006: tabla snapshots	aggregate_id, version, estado, metadatos, contenido, uniones.
5.4	Lógica de snapshots	Reconstruir desde último snapshot + eventos posteriores. Generar snapshot cada 50 eventos.
5.5	Publisher de outbox	Worker que lee outbox WHERE published=false FOR UPDATE SKIP LOCKED. Publica en RabbitMQ. Reintentos con backoff.
5.6	Transición a outbox puro	Eliminar publicar_eventos() directo del motor. Solo inserción en outbox.
5.7	Versionado de flujos	ContenedorCreado incluye version_flujo. Motor carga definición según versión.
5.8	Endpoint POST /api/workflows	Cargar nuevas versiones de flujo. Validación de esquema.
5.9	Endpoint POST /api/contenedores/{id}/migrar	Migrar contenedor a nueva versión. Con dry_run y confirmación.
5.10	Tests: snapshots e idempotencia	Reconstrucción equivalente con/sin snapshot. Comando duplicado → mismo resultado.
Criterio de salida: Sistema tolera caídas de RabbitMQ. Snapshots eficientes. Comandos idempotentes. Flujos versionables.

Fase 6: Operación y Monitoreo
Objetivo: Herramientas para administrar el sistema en vivo.

Duración: 2 semanas

Tareas:

#	Tarea	Descripción
6.1	Dashboard de workflows	CRUD visual de flujos. Vista del grafo. Activar/desactivar versiones. Validación de expresiones.
6.2	Dashboard de instancias	Contenedores en vuelo. Filtros. Drill-down a detalle y log.
6.3	Auditoría forense	Log de eventos con correlation_id. Exportación CSV/JSON.
6.4	Consumidor de notificaciones	Detecta [cliente, responder]. Envía email. Integración con proveedor de correo.
6.5	Monitoreo de SLAs	Worker detecta tareas vencidas. Genera alertas.
6.6	Dead-letter queue	Cola eventos.dlq. Eventos fallidos tras 3 reintentos. Consola de revisión.
6.7	Dashboard de monitoreo	Métricas: creación/hora, comandos/hora, tiempo por estado, tasa de error.
Criterio de salida: Administrador crea/modifica flujos sin código. Auditoría completa. Notificaciones y SLAs funcionando.

Fase 7: Maduración y Escalabilidad
Objetivo: Llevar la plataforma a nivel enterprise.

Duración: 3+ semanas

Tareas:

#	Tarea	Descripción
7.1	Pruebas E2E	Cypress sobre flujo Cotización completo. Múltiples roles.
7.2	Pruebas de rendimiento	Carga: 1000 contenedores en 5 min. Stress: 100 comandos/segundo.
7.3	Documentación de API	OpenAPI enriquecido. Guía de integración para nuevos workflows.
7.4	Multi-tenancy	tenant_id en contenedores, workflows y eventos. Aislamiento lógico.
7.5	Workflow Studio	Interfaz drag-and-drop para diseñar flujos. Genera JSON automáticamente.
7.6	Motor de reglas avanzado	Reglas con contexto histórico. Plugins de reglas custom.
7.7	Caché Redis	Caché de definiciones y snapshots. Invalidación por eventos.
7.8	Despliegue producción	Kubernetes, CI/CD, Vault, balanceo de carga.
7.9	Particionado de events	Particionar por mes. Archivado de contenedores cerrados.
Criterio de salida: Sistema multi-tenant. Flujos configurables visualmente. Alta disponibilidad. Rendimiento validado.

Línea de Migraciones de Base de Datos
Migración	Fase	Contenido
001	Fase 1	Tabla events
002	Fase 1	Tabla workflows + seed Cotización v1.0
003	Fase 2	Tabla outbox
004	Fase 2	Tabla bandeja_tareas
005	Fase 5	Tabla idempotencia
006	Fase 5	Tabla snapshots
MVP por Etapas
Etapa	Fases	Capacidad
MVP Técnico	F0-F3	Motor funcional vía API. Bandeja. Autenticación. Sin frontend.
MVP Usuario	F0-F4	Flujo Cotización completo con interfaz gráfica dinámica.
Producción Ready	F0-F5	Idempotencia, snapshots, outbox publisher, versionado.
Enterprise	F0-F7	Multi-tenant, Workflow Studio, rendimiento validado, Kubernetes.
Estimación Total
Fase	Semanas	Backend	Frontend
F0: Fundamentos	1	1	-
F1: Motor Núcleo	3	2	-
F2: Mensajería	2	1-2	-
F3: Auth	1	1	-
F4: Frontend	3	0.5	1-2
F5: Robustez	2	2	-
F6: Operación	2	1	1
F7: Maduración	3+	1-2	1
Total	17+ sem	2-3	1-2
Resumen de Mejoras Incorporadas
Mejora	Origen	Ubicación
Testing en F1 (no en F7)	Revisión externa	F1.9, F1.11, F1.18, F1.23
Outbox atómico en F2 (no en F5)	Revisión externa	F2.1, F2.2
Correlation IDs en F1 (no en F6)	Revisión externa	F1.19
Endpoint acciones-disponibles en F2	Revisión externa	F2.9
Errores tipados en F1	Propia + revisión	F1.2
Migraciones versionadas	Propia	F0.5, F1.3, F1.5, F2.1, F2.6, F5.1, F5.3
Dead-letter queue	Revisión externa	F6.6
Health checks	Revisión externa	F1.22
Snapshots	Propia + revisión	F5.3, F5.4
Idempotencia	Propia + revisión	F5.1, F5.2
Diagrama de Fases
text
F0: Fundamentos (1 sem)
 │
 ▼
F1: Motor Núcleo (3 sem) ─── Testing, Correlation IDs, Errores tipados
 │
 ▼
F2: Mensajería + Proyecciones + Metadata API (2 sem) ─── Outbox atómico
 │
 ▼
F3: Auth (1 sem)
 │
 ▼
F4: Frontend Dinámico (3 sem)
 │
 ▼
F5: Robustez (2 sem) ─── Idempotencia, Snapshots, Publisher, Versionado
 │
 ▼
F6: Operación (2 sem)
 │
 ▼
F7: Maduración (3+ sem)
Documento consolidado final. Sin dispersión, sin código suelto, sin versiones alternativas. Listo para ejecución secuencial.
