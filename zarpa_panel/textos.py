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
    "[CI]{usuario} se cambia por el nombre de quien entra y {id_usuario} por su ID. "
    "Si entran varios a la vez, los saludo en un solo mensaje.\n"
    "\n"
    "[CU]Pruebas\n"
    "[C]!panel prueba: compruebo que puedo leer AltAmino"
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
