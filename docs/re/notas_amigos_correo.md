# MAO: Amigos (2301), Lista negra y Correo, comportamiento del cliente

Fuentes: `decomp.c`, `friend.txt`, `mail.txt`, `chat.txt`, `ui_v3.json` y la tabla de textos en `content.db`.
Convención: las direcciones son funciones de bao.dat. Los offsets de paquete se cuentan desde el inicio del cuerpo, con el opcode u16 en +0. Las cadenas tienen tamaño fijo y terminan en NUL. [INF] marca lo que es inferencia.

## 1. Amigos

**Estado en el cliente.** Vive en el objeto `DAT_00927030`:
- `+0x118`: mapa id→registro. `+0x134`: número de amigos. El máximo es 300 (si hay 300 o más, sale la cadena 225 "Your friends list is full.").
- `+0x198`: estado propio.
- `+0x1a0`: modo "grupos". Vale 0 por defecto, que es el árbol plano.

**Registro de amigo** (0x60 bytes):

| Offset | Contenido |
|---|---|
| +0 | Título personalizado[17] |
| +0x11 | nombre[17] |
| +0x22 | grupo[17] |
| +0x34 | estado (0..9 en línea, 10 = desconectado) |
| +0x38 | u32 sin identificar |
| +0x3c | perfil[11] |
| +0x47 | info[25] |

**Árbol 2330** (`FUN_00619c80`):
- Tiene dos nodos raíz: "Online(N)" (cadena 226) y "Offline(N)" (227).
- Cada fila muestra `"%s(%s)%s"` = `Título(Nombre)(estado)` (`FUN_00692480`). El icono es 2331+estado.
- Los textos de estado son las cadenas 301..310: (online) (busy) (afk) (sleepy) (chatty) (pvp) (playing) (happy) (sad) (angry).
- En modo grupos (`FUN_00619300`) las cabeceras son `"Grupo(enlínea/total)"`.
- El tooltip solo aparece si el amigo está en línea (`FUN_005fa660` → `FUN_0060c210`). Usa la cadena 749: "Gender/Level/Occupation/Rank/Guild/Birthday/Constellation/Blood type". Se rellena así:
  - info[0]: sexo (0 = Female, 1 = Male; cadena 740−b)
  - info[1..4]: nivel u32
  - info[6]: clase
  - info[7]: rango (1699+b)
  - info[8..]: gremio[17]
  - perfil[0]: mes−1
  - perfil[1]: día−1
  - perfil[2]: grupo sanguíneo (400+b: A, B, O, AB)
  - El signo del zodiaco se calcula a partir de la fecha.
- No muestra el mapa.

**Cabecera de la pestaña de amigos:**
- 2332: icono de mi estado.
- 2333: texto de mi estado.
- 2388: mi Título (campo `player+0x278`, el que se edita en la ficha 33862).
- 2314 abre la lista 2334, con 10 estados. `statuschange` (`0x506800`) cambia `+0x198` y marca el estado como pendiente. Un temporizador de 300 envía **C→S 0x1D** {u32 `+0x19c` (?), u32 estado} (`0x5ccaf0`).

**Añadir amigo:**
- 2304 abre el popup 2351 ("Add friend", campo de 12 caracteres). El OK llama a `friendinvite` (`0x5caca0`).
- 2308 pone el modo cursor 8. Al pulsar sobre un jugador se llama a `friendinvitebyname(nombre)` (`0x5cb1f0`, desde `0x54ea40`, caso 8). Los menús de chat y de búsqueda de promoción usan la misma vía.
- Validaciones en el cliente:
  - no puede ser uno mismo;
  - no puede estar en la lista negra (cadena 734 "%s is already in your blacklist.");
  - no puede ser ya amigo (cadena 223);
  - hay que tener menos de 300 amigos (cadena 225).
- Si pasa, envía **C→S 0x19** (0x17 bytes) {nombre[17]@2, u32 estadoPropio@0x13} y muestra la cadena 1001 "Waiting for the other party's response…".
- El invitado recibe **S→C 0x2A** {u16 código@6, nombre[17]@8} (`0x4fdfd0`). Con código 0:
  - si el que invita está en su lista negra, o ya es su amigo, el aviso se ignora sin mostrar nada;
  - si tiene activada la opción "NoFriend", el cliente responde solo con 0x1C;
  - si no, abre el popup 2356 con la cadena 186 "/c$2%s/c* invites you to join his friend list. Do you agree?".
- Aceptar envía **C→S 0x1B** {u32 estadoPropio@2}. Rechazar envía **C→S 0x1C** (vacío).
- Los códigos de 0x2A los recibe el que invitó: 0xB → cadena 182 "%s is not currently in this world."; 0xC → 224 "%s's friend list is full."; 0xE → 230.
- **S→C 0x2B** es el resultado del alta (`0x4fe5c0`). Con código 0 lleva {u32 id@8, título@0xc, nombre@0x1d, u32 estado@0x2e, info[25]@0x3d} y muestra la cadena 228 "%s has been added to the friend list.". Los códigos 0xB y 0xC dan los mismos mensajes que arriba; 0xD da la cadena 229 "Failed to join friends!".
- **S→C 0x2C** {nombre@6} es el rechazo y muestra la cadena 230 "%s is not ready to add you…".

**Borrar amigo:**
- 2309 pide tener una fila seleccionada (si no, cadena 326 "Please choose your friends correctly.").
- Abre el popup 2372 con la cadena 200 "Are you sure you want to remove %s…".
- El OK envía **C→S 0x1E** {u32 idAmigo} (`0x5cb820`) y lo quita en el cliente al momento.
- **S→C 0x2E** {u32 id@6} quita un amigo sin mostrar mensaje (lo que recibe la otra parte [INF]).

**Lista y presencia (S→C):**
- **0x28**: lista completa. {u32 n@6 (1..300), n entradas de 42 bytes @10: u32 id, nombre[17], grupo[17], u32 extra}. Todos llegan como desconectados (estado 10).
- **0x29**: amigo en línea (`0x4fd730`). {u8 flag@6, título[17]@7, u32 estado@0x18, u32 id@0x1c, perfil[11]@0x20, info[25]@0x2b, nombre[17]@0x44}. La fila sube a la sección Online. Si flag==0, el cliente responde **C→S 0x1A** {u32 id, u32 miEstado}. Interpretación probable: el servidor le pide "dime tu estado" [INF].
- **0x2D**: actualización {u32 id@6, título@0xa, u32 extra@0x1b, u32 estado@0x1f}.
- **0x2F**: desconexión {u32 id@6}. Pone estado 10 y pasa la fila a Offline.
- **0x30**: actualiza la info {u32 id@6, info[25]@10}.
- No se encontró ningún aviso de chat tipo "X se ha conectado" en estos manejadores.

**Susurro:**
- 2311 (`friendsay`, `0x507710`) solo copia el nombre al campo de destino del susurro (`SetTell`). No comprueba si el amigo está en línea.
- `friendmessage` envía 0x120 para abrir un chat multi‑persona (ventana 2910 "Instant messaging", máximo 10). Ningún botón de 2301 lo usa.

**Grupos:**
- Existen manejadores (popups 2360, 2363, 2366, 2376, 2385) y paquetes C→S: **0x1F** renombrar {viejo[17]@2, nuevo[17]@0x13}, **0x20** mover {u32 id@2, grupo[17]@6}, **0x21** borrar {grupo[17]@2}.
- Ninguna ventana de la UI llama a `OnFGroup*`. El botón de modo 2383 tampoco está colgado de 2302. En MAO, por tanto, no se usan desde la UI. Basta con que el servidor guarde el campo "grupo" y lo mande en 0x28 [INF].
- El menú 2389 (Whisper / Share Team / Alone Team / Guild Invite / Join love diary) lo abre `OnFriendOption`, pero no aparece enlazado en la UI.

**__FRIEND_ONLINE_BUFF** (sí, existe):
- La pestaña muestra el texto 61212: "Hurry up and add friends! Having many friends online can help you increase your chance of dropping treasure!".
- El servidor manda **S→C 0x1E** "UpdateData2" {u32 objId@2, u8 n@6, n×{u8 clave, u32 a, u32 b}}. Con clave 94, a=4 y b=idCadena se abre la ventana 61213 "Friend Online Rewards" con ese texto (`0x5bcb80`).
- Textos por tramo:
  - 3471: 5 amigos, +5 % de botín
  - 3472: 10 amigos, +11 %
  - 3473: 20 amigos, +18 %
  - 3474: 30 amigos, +20 % y un 5 % de equipo verde aleatorio
- El efecto en sí lo aplica el servidor [INF].

## 2. Lista negra (pestaña 2303)

- **2336 "Secret word list"** es una mala traducción de 密語名單, la "lista de susurros". Guarda los últimos interlocutores de susurro, solo en el cliente (`+0x158`, máximo 100, se descarta el más antiguo).
- La rellena el manejador de susurros **S→C 0x129** (`0x58e4b0`). El paquete lleva {u16 res@6, emisor[17]@8, receptor[17]@0x19, u16 flags@0x2a, texto@0x2c}. Con res≠0 sale la cadena 180 "%s is not in this world.".
- **2337 "Blacklist"** es la lista de jugadores bloqueados (`+0x178`, máximo 100; al llenarse sale la cadena 323 "Your blacklist is full."). Se muestran 22 por página. Los botones de página 2324..2327 no están colgados de la UI.
- **Añadir:**
  - Botón 2322: toma el nombre seleccionado en 2336 y abre el popup 2379 con la cadena 202 "Are you sure you want to blacklist %s?". El OK (`0x5cc930`) lo pasa de 2336 a 2337.
  - Desde el chat: `addtoblacklist(nombre)` (`0x50caf0`) muestra la cadena 206 "%s has been added to the blacklist".
  - Desde el correo: botón 3224.
  - Validaciones: no puede ser uno mismo (cadena 204) y no puede ser amigo (cadena 223).
  - Envía **C→S 0x106** (0x28 bytes) {u8 0@6, nombre[17]@0x17}.
- **Quitar:** botón 2323 → popup 2381 con la cadena 203 → **C→S 0x107** (mismo formato). El nombre vuelve a 2336.
- **S→C 0x41**: lista negra guardada en el servidor {u32 n@6, nombres seguidos, cada uno terminado en NUL, @10}. **C→S 0x108** (petición) existe, pero el cliente nunca la envía. El servidor debe mandar 0x41 al entrar [INF].
- **Efectos que aplica el cliente:**
  - descarta sin aviso los susurros de jugadores bloqueados, salvo con flags&8 (GM/sistema [INF]);
  - descarta el chat de los tipos 0, 1, 2 y 4 (`0x5e93c0`);
  - ignora las invitaciones de amistad.
- El servidor también debe aplicarlo al correo: el envío devuelve el error 3 (cadena 220 "…has been blacklisted by %s"). En el cliente no se ve ningún filtro de invitaciones de grupo o comercio.

## 3. Correo (pestaña 3201)

Un único `mailcommand(0, appdata, fila, 0)` (`0x52fbc0`) despacha todos los valores de appdata:

| appdata | Acción |
|---|---|
| 1 | Al abrir 2301: configura columnas (77, 120, 40) |
| 2321 / 3226 | Abre la recepción. Si hay correo pendiente (flag puesto al iniciar y por S→C 0x42), envía **C→S 0x101** {miNombre[17]@6} para pedir la lista |
| 3211/3251, 3212/3252, 3213/3253 | Ordenar por remitente/destinatario, asunto o fecha, todo en el cliente. Un segundo clic invierte el orden |
| 3214/3254 | Seleccionar fila. Si el cuerpo no está en caché, **C→S 0x102** {u8 0@6, u32 idCorreo@0x17} |
| 3221 | Responder: rellena la escritura con destinatario = remitente, asunto "RE: "+asunto y el cuerpo citado |
| 3222 | Reenviar: asunto "FW: …", cuerpo original, destinatario vacío |
| 3223/3261 | "Store": guarda un **XML local** en `Mail\inbox\<remitente>_<aammdd>_NNN.xml` (cadena 212). Sin red |
| 3224 | "Black name" = AddMib: popup 3291 con la cadena 205 "Do you want to add %s to the blacklist?". El OK (3293) envía 0x106 |
| 3225/3262 | Popup 3281 "Are you sure you want to delete the message?". El OK (3283) en recepción envía **C→S 0x103** {u8 0, u32 id@0x17}; en la copia de seguridad borra el fichero local |
| 3227 | Escribir: limpia los campos |
| 3228 | Página de copia de seguridad: lista los ficheros locales `Mail\send\*`. **Sin servidor** |
| 3231 | Ventana 3331 de destinatario: listas Amigos (3335) y Gremio (3337). El OK pone el primer nombre en 3232 |
| 3233 | Ventana 3301 de copias (CC): Amigos/Gremio → "Copy list", máximo 50. Coste = 100×nCC, en rojo si no hay oro |
| 3311/3312/3316 | Copias: añadir, quitar, aceptar. Al aceptar, 3234 = nombres separados por ";" y 3238 = coste |
| 3341/3342/3346 | Lo mismo para el destinatario |
| 3242 | Enviar (`0x5336f0`), detallado abajo |
| 3243 | Borrar el cuerpo |

**Envío (3242):**
- Comprobaciones en el cliente:
  - destinatario (cadena 213), asunto (214) y cuerpo (215) no vacíos;
  - filtros de palabras (cadenas 3151 y 3152);
  - oro ≥ 100×nCC (si no, cadena 216 "Not enough money to send the letter.").
- Si la casilla 3240 "Keep a copy" está marcada, guarda una copia local.
- Paquete **C→S 0x100** (`0x5ca350`), con longitud variable (u16):

| Offset | Contenido |
|---|---|
| @6 | destinatario[17] |
| @0x17 | u32 nCC |
| @0x30 | asunto[33] |
| @0x5b | cuerpo, terminado en NUL (máximo 0x800) |
| tras el cuerpo | nCC nombres, cada uno terminado en NUL |

- Límites de la UI: destinatario de 12 caracteres, asunto de 32 y cuerpo de 14 líneas × 40.
- **Sin adjuntos ni envío de oro**: el único coste es 100 de oro por CC [INF: lo cobra el servidor].

**S→C del correo:**
- **0x3C** resultado del envío {u16 código@6, nombre@10}:
  - 0: cadena 217 "Sending letter successfully"
  - 1: cadena 218 "…%s role does not exist"
  - 2: cadena 219 "…mailbox is full"
  - 3: cadena 220 (lista negra)
  - otro: cadena 221
- **0x3D** lista de cabeceras {u32 n@6, n entradas de 0x40 bytes @10: u32 id, remitente[17], asunto[33]@0x15, u32 fecha unix@0x36, u32 flags@0x3a (bit0 = leído)}. Las filas se actualizan por id. Con más de 89 correos sale la cadena 222 "…about to reach the limit" (límite de unos 100 [INF]).
- **0x3E** cuerpo {u16 res@6, u32 id@8, texto@0x48; los bytes 0xc..0x47 no se identificaron}. Marca el correo como leído.
- **0x3F** borrado {u32 id@6, u16 res@10}: si res es 0 quita la fila y selecciona la siguiente.
- **0x40** {u32 noLeídos@6}: si es mayor que 0 muestra el icono 3351/3352 de correo nuevo. Al pulsarlo se abre la recepción.
- **0x42** correo nuevo, sin campos: pone el flag de "volver a pedir" y muestra el icono.

**Columnas de la lista:** Remitente (o Destinatario en la copia de seguridad) | Asunto | `MM/DD`. Debajo van el remitente, el asunto y el cuerpo (MSTATIC de 8 líneas). El icono de no leído se oculta cuando todos los correos tienen el bit0 activo.

## 4. Secundario

- **59839 Love diary:** solo es visible si está definido `__LOVE_DIARY`. Tiene 5 huecos (59840..59844) y usa `lovecommand(nombre, código, x)` con los códigos 2/3 (responder), 5 (subir nivel), 6 (romper), 8..11 (matrimonio) y `setui_update(34)`.
- **1202 Salas de chat:** lista de salas (nombre, jefe, número de personas) con los botones New / Join / Renew y `chatroom*` (refresh, add, join, leave, send, kick, master). Los botones de pestaña 1200 y 12230 no están colgados de 2301, así que en esta versión no se llega a ella [INF].
