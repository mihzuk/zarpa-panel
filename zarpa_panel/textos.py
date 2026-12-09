"""Mensajes que el panel envía a los chats.

Usan los códigos de formato de Amino al principio de cada línea: [C] centrado, [B] negrita,
[I] cursiva, [U] subrayado y [S] tachado, combinables ([CB], [CI]...). Cada código afecta solo a
su línea, así que cada línea lleva el suyo. Títulos en [CB], secciones en [CU], notas en [CI].
"""

AYUDA = (
    "[CB]Panel de Zarpa\n"
    "[CI]Los ajustes de esta comunidad. Solo para el staff.\n"
    "\n"
    "[CU]Bienvenida\n"
    "[C]El mensaje que envío cuando alguien entra a un chat.\n"
    "[C]!panel bienvenida ver: cómo está ahora\n"
    "[C]!panel bienvenida activar: empiezo a darla\n"
    "[C]!panel bienvenida apagar: dejo de darla; el texto se guarda\n"
    "[C]!panel bienvenida texto ¡Hola, {usuario}!: cambia el mensaje\n"
    "[C]!panel bienvenida probar: te la enseño aquí, sin activarla\n"
    "[CI]{usuario} menciona a quien entra y {id_usuario} pone su ID. "
    "Si entran varios a la vez, los saludo en un solo mensaje.\n"
    "\n"
    "[CU]Solo en este chat\n"
    "[C]Añade aquí tras bienvenida para que este chat tenga la suya:\n"
    "[C]!panel bienvenida aquí apagar: aquí no la doy\n"
    "[C]!panel bienvenida aquí texto ¡Hola!: otro mensaje aquí\n"
    "[C]!panel bienvenida aquí quitar: vuelve a la de la comunidad\n"
    "\n"
    "[CU]Pruebas\n"
    "[C]!panel prueba: compruebo que puedo leer AltAmino"
)
CHAT_SIGUE_COMUNIDAD = "[CI]Este chat usa la de la comunidad."
CHAT_TIENE_LA_SUYA = "[CI]Este chat tiene ajustes propios."
CHAT_ACTIVADA = (
    "[CB]Bienvenida activada en este chat\n"
    "[CI]Aunque la comunidad la tenga apagada."
)
CHAT_APAGADA = (
    "[CB]Bienvenida apagada en este chat\n"
    "[CI]En los demás chats sigue como esté en la comunidad."
)
CHAT_TEXTO_GUARDADO = (
    "[CB]Este chat ya tiene su propio mensaje\n"
    "[CI]Míralo con !panel bienvenida aquí probar."
)
CHAT_QUITADA = (
    "[CB]Este chat vuelve a usar la bienvenida de la comunidad\n"
    "[CI]Sus ajustes propios se borraron."
)
PRUEBAS_AYUDA = (
    "[CB]Pruebas de lectura\n"
    "[CI]Solo para el staff; no cambian nada.\n"
    "[C]!panel prueba perfil: leo tu perfil\n"
    "[C]!panel prueba chat: leo este chat"
)
SOLO_STAFF = "[CI]Solo el staff de esta comunidad puede usar el panel."
BIENVENIDA_ACTIVADA = (
    "[CB]Bienvenida activada\n"
    "[C]La daré en los chats de esta comunidad donde estoy.\n"
    "[CI]Puedes verla antes con !panel bienvenida probar."
)
BIENVENIDA_APAGADA = (
    "[CB]Bienvenida apagada\n"
    "[CI]El texto se queda guardado para cuando la actives."
)
TEXTO_GUARDADO = (
    "[CB]Mensaje de bienvenida guardado\n"
    "[CI]Míralo con !panel bienvenida probar."
)
TEXTO_VACIO = "[CI]Escribe el mensaje después: !panel bienvenida texto ¡Hola, {usuario}!"
TEXTO_LARGO = "[CI]El mensaje es demasiado largo: como mucho, {maximo} caracteres."
ESTADO_ACTIVA = "[CB]La bienvenida está activada"
ESTADO_APAGADA = (
    "[CB]La bienvenida está apagada\n"
    "[CI]Enciéndela con !panel bienvenida activar."
)
MENSAJE_ACTUAL = "[CU]Mensaje"
PREVIA = "[CU]Vista previa"
OTROS = "{cantidad} más"
PRUEBA_PERFIL_OK = "[C]Prueba de perfil correcta: {nombre}."
PRUEBA_CHAT_OK = "[C]Prueba del chat correcta: {titulo} ({miembros})."
PRUEBA_FALLIDA = "[CI]Falló la prueba de {prueba}: {error}."
PLANTILLA_INICIAL = (
    "[CB]¡Bienvenido/a, {usuario}!\n"
    "[C]Consulta las normas antes de escribir."
)
