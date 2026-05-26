# Los 5 Átomos — Base Conceptual del DFE

## 1. Identidad (El "Qué")
Contenedor inmutable de datos en un punto específico del tiempo.
Propiedad fundamental: no repudiación — certeza criptográfica o notarial
de que este contenedor fue creado por una entidad X en el instante T.

## 2. Estado (El "Dónde está" lógico)
Tupla irreductible: [Responsable, Permiso].
- **Responsable**: la única entidad atómica que debe ejecutar la próxima instrucción.
- **Permiso**: el verbo atómico que el Responsable puede ejecutar.

## 3. Transición (El "Cómo se mueve")
Función de transferencia de estado. Consume [A, Permiso] y produce [B, NuevoPermiso].
Tiene 3 propiedades no negociables:
1. Entrada requerida (acción del usuario)
2. Precondición (regla de validación)
3. Efecto colateral registrado (nuevo átomo de Registro)

## 4. Registro (El Log)
Prueba de la transición. Apéndice inalterable a la identidad del contenedor.
Estructura: {Timestamp, Transición_Ejecutada, Entrada_del_Usuario, Nuevo_Estado}.
Es la trazabilidad pura — el ADN del sistema.

## 5. Interfaz (La Vista)
Lente de consulta. En un momento T, para un Usuario U, la interfaz responde:
"todos los contenedores cuyo estado actual tenga Responsable == U y Permiso != null".
La "bandeja" es solo el resultado de una query sobre los átomos de estado.
