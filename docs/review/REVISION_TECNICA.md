# Revisión técnica de Tidal Studio

Cuaderno de revisión. Aquí se registran evidencias, propuestas y criterios de aceptación; no se implementan cambios. Los enlaces a código apuntan al commit revisado para que sigan siendo comprobables cuando avance `main`.

## 2026-12-08 · Maestro, medición local e instalador de macOS

**Base:** [`main` · `2ae1e05`](https://github.com/vsalesa/tidal-studio/commit/2ae1e05d5a085abb97055436373c0d79050525a2), con v0.36.4. Revisión estática: no se ejecutaron modelos, instaladores ni pruebas de regresión para estos hallazgos.

### M-01 · Alta · El benchmark puede aprobar con cobertura local cero

[El banco de pruebas](https://github.com/vsalesa/tidal-studio/blob/2ae1e05d5a085abb97055436373c0d79050525a2/tools/intent_bench.py#L36-L75) usa `100.0` como precisión si no se ejecuta ninguna orden, y su código de salida no comprueba ni el número de ejecuciones ni la cobertura. Si el modelo arranca pero se abstiene en todos los casos, el banco informa cobertura 0 %, precisión 100 % y sale con éxito. Es un resultado posible por la lógica del código, no una medición del modelo actual. El banco mide la pasarela del modelo local, no el parser determinista ni el flujo completo.

**Propuesta:** informar «precisión no medible» si no hay ejecuciones. Hacer que la abstención total no apruebe, conservar el requisito de cero ejecuciones incorrectas y medir una línea base antes de fijar un umbral de cobertura superior a cero.

**Aceptación:** con un modelo simulado, abstenerse siempre no aprueba; ejecutar erróneamente una orden tampoco; una ejecución correcta en un caso esperado da una medida de precisión y cobertura coherente. No requiere inferencia de pago.

### M-02 · Alta · El silencio cuenta como éxito del especialista

[Enrutamiento del chat](https://github.com/vsalesa/tidal-studio/blob/2ae1e05d5a085abb97055436373c0d79050525a2/server/app.py#L984-L1005) y [registro de aceptación](https://github.com/vsalesa/tidal-studio/blob/2ae1e05d5a085abb97055436373c0d79050525a2/server/agentquality.py#L92-L101). Si el siguiente mensaje no se atribuye a una queja, Maestro intenta marcar como aceptada la última respuesta pendiente de un especialista, sin filtrar por canción ni sesión. [El monitor](https://github.com/vsalesa/tidal-studio/blob/2ae1e05d5a085abb97055436373c0d79050525a2/server/agentquality.py#L177-L230) cuenta esa señal como aceptación. Así, cambiar de tema o de canción puede sesgar la comparación de calidad entre motores.

**Propuesta:** mantener «sin feedback» separado de aceptar; vincular el voto explícito al ID de respuesta, con su canción y sesión.

**Aceptación:** abrir otra canción o hacer otra consulta no crea un acierto. Elegir una opción suma solo para la respuesta elegida y no aumenta el contador por duplicado.

### I-01 · Alta · El DMG de SuperCollider no queda fijado

[Empaquetado de macOS](https://github.com/vsalesa/tidal-studio/blob/2ae1e05d5a085abb97055436373c0d79050525a2/packaging/macos/build.sh#L49-L63). En una compilación limpia se elige un DMG de la publicación `latest` y se monta tras descargarlo, sin verificar una huella esperada en ese tramo. El mismo commit podría empaquetar otra versión de SuperCollider en otra fecha. La disponibilidad del paquete ya publicado no demuestra reproducibilidad del siguiente.

**Propuesta:** fijar versión, nombre del artefacto compatible y SHA-256 esperado. Actualizar esos valores juntos, mediante un cambio revisable.

**Aceptación:** dos compilaciones limpias del mismo commit seleccionan el mismo DMG; una huella incorrecta detiene el empaquetado antes del montaje.

### M-03 · Media · El tempo validado y el tempo aplicado pueden diferir

[Validación y ejecución de la ruta local](https://github.com/vsalesa/tidal-studio/blob/2ae1e05d5a085abb97055436373c0d79050525a2/server/gateway.py#L91-L151). El código redondea el BPM para cotejarlo con el mensaje y lo trunca al pasarlo a la acción. El [PR #155](https://github.com/vsalesa/tidal-studio/pull/155) ya está fusionado y corrigió el «120 BPM» no solicitado; este es un caso residual distinto, no una reapertura de ese PR.

**Propuesta:** validar y aplicar una única representación de BPM. Mientras el contrato de la acción sea entero, rechazar los valores fraccionarios en la ruta local en vez de reinterpretarlos.

**Aceptación:** con un modelo simulado, un BPM entero válido se aplica exactamente; uno fraccionario no cambia el tempo por esa ruta; se preservan el bloqueo de tempo y la ruta determinista.

## Cómo se mantiene

- Cada actualización parte del `main` vigente, aunque esta rama de documentación no avance al ritmo del código.
- Un hallazgo solo se marca como resuelto con evidencia verificable. Si hay un PR abierto, enlazarlo e indicar su estado sin darlo por aplicado.
- Priorizar hallazgos nuevos y cambios de estado; no repetir comprobaciones sin novedad en el historial.
