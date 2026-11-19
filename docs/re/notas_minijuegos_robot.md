# MAO: minijuegos (game01-04) y asistente automático "Angel Baby" (robot), lado cliente

Fuentes:
- `mao_luas/txt/game01..04.txt`, `friend.txt`, `system.txt`, `sys.txt`, `command.txt`, `charinfo.txt`, `autofight.txt`, `autoassist.txt`, `autopet.txt`, `autosupply.txt`, `autoother.txt`, `automall.txt`, `dead.txt`.
- `decomp.c` (direcciones FUN_xxxxxxxx), desensamblado (`fn.py`) y tabla de bindings Lua de `bao.dat` (0x845ed8..0x847218).
- Bytecode "Smart Script" `mao_luas/luas/script__game.so` (y `autorobot/autofight/autoassist/autopet/autoother/autosupply.so`). Lo desensamblé con un script propio (formato de `script_fx.js`); no ejecuté ninguna herramienta descargada.
- `ui_v5.json` y corpus `wnd01..08` (ui_v5 pierde los `OnEditChange`, sacados del corpus), `mao_test/content.db` (textos, items).

Convenciones:
- Paquete = `[u16 op][payload]`. Los offsets cuentan desde el inicio del paquete, con el op en +0.
- "string N" = `FUN_00651900(N)` = textos fuente `string`.
- `netcommand(a,b)` = C→S 0x16 `[u8 a][u32 b]` (FUN_005c7680).
- [INF] marca una inferencia.

---

# PARTE A. Minijuegos

## A.0 Resumen

- **Son 4 juegos de tablero o cartas para 2 a 4 jugadores, con rival humano.** No hay IA. Todos van por un único par de opcodes:
  - **C→S 0x10** `[u16 sub][…]`. Constructor FUN_006ce150, que escribe `0x10` y `sub`.
  - **S→C 0x20** `[u16 sub][…]` (handler FUN_0058c870).
- **El tipo de juego** se guarda en G+0x15d10 (G = DAT_00927030). Su nombre es la string `100+tipo`:

| tipo | string | juego real | clase | ventana de reglas (vestíbulo) | ventana de juego | Lua |
|---|---|---|---|---|---|---|
| 1 | 101 "Backgammon" | **Gomoku (五子棋, cinco en raya)**, 15×15. La traducción "Backgammon" es errónea | CMiniGame01 (0x3fc B) | 1001→1005 (5 páginas) | **1011** | game01 |
| 2 | 102 "Bingo" | Bingo 5×5 a dos | CMiniGame02 (0x1cc B) | 1141, 1151, 1164, 1175 | **1101** | game02 |
| 3 | 103 "Big brother" | **Big Two (大老二)**, póker de 2 a 4 jugadores | CMiniGame03 (0x25c B) | 9001→9006 | **9011** | game03 |
| 4 | 104 "Reversi" | Reversi/Othello 8×8 | CMiniGame04 (0x378 B) | 8041, 8051, 8062, 8072, 8082 | **8001** | game04 |

- **Hay también una clase CMiniGameSodoku y un comando `/sodoku`**, pero la rama del comando está vacía. Ni el servidor ni la UI crean ese juego.
- **Ningún `game.isdef` condiciona los minijuegos.** Ni game01-04.txt ni el exe consultan defines.
- **En MAO no se pueden abrir desde la interfaz** [INF fuerte]:
  - La invitación sale del panel 12232 de la ventana de amigos 2301 (lista de juegos 12233, botones 12240 y 12241, lista de jugadores 12243).
  - En MAO, 2301 solo tiene pestañas para 2302 (Friends), 2303 (Blacklist), 3201 (Mail) y 59839 (Love diary).
  - El botón de pestaña 12230 que mostraba 12232 en AO **no existe** en ui_v5. `ChangeFriendPage` (friend.txt) solo recorre esas 3 o 4 pestañas, y `mail.txt` solo oculta 12232.
  - Sin ese panel no hay forma de llegar a `game.minigameinviteex` ni a `game.inviteplayer`.
  - **Lista de juegos sin habilitar.** Aunque se llegara al panel, cada fila solo se habilita si el jugador lleva un objeto en las casillas ocultas **[GAME] 0x11b..0x124** con `動態資料1` = índice de la fila (§A.2). Ningún objeto de item.xml de MAO cumple eso: no hay objetos 隱藏 con 動態資料1 entre 0 y 3, ni objetos de juego.
- **Reparto de la lógica:**
  - El **cliente** dibuja, valida parte de las jugadas (Reversi y Big Two) y hace el reparto automático del Bingo.
  - El **servidor** decide: emparejamiento, turnos, reparto de cartas, si una jugada vale, líneas del Bingo, ganador y marcadores.
  - Reversi es un caso raro: el servidor **pregunta al cliente** si el siguiente jugador tiene jugada (§A.7).
- **Premios: el cliente no recibe ninguno.** No hay objetos, dinero ni experiencia. Solo muestra contadores de victorias, derrotas y tablas, o puntuaciones, que manda el servidor.

## A.1 Flujo común (FUN_0058c870, bindings 0x845ed8..0x845f58)

### Invitar (en MAO es inalcanzable, ver A.0)

- **Selección del juego.** La lista 12233 (2×2, `lsCheck`) se rellena en cada fotograma con FUN_005caa80 (`game.gamemenu`; también la llama el bucle principal FUN_0058f5d0).
  - Filas: 0 = string 741 "Backgammon", 1 = 742 "Big brother", 2 = 743 "Bingo", 3 = 744 "Reversi".
  - Fila → tipo (FUN_005ca970): 0→1, 1→3, 2→2, 3→4.
- **Invitar por menú.** Botón 12241 "Invite players on the menu" (`OnInvitePlayer` → `game.inviteplayer`, FUN_0051c990). Necesita jugador seleccionado en la lista 12243 y juego seleccionado.
- **Invitar directamente.** Botón 12240 "Invite players directly" (`OnMinigameInviteEx` → FUN_0051ca40) pone el modo cursor **7** (`CURSOR_MODE_MINIGAME`, G+0x15cdc). Al hacer clic en un personaje se llama FUN_005caa40(nombre en obj+0x230) (FUN_0054ea40, case 7).
- **Paquete de invitación.** FUN_005c9f70 muestra la string 149 "You have invited %s to start %s…" y envía:
  - **C→S 0x10 sub 0** (0x17 B): `+4 u16 tipo · +6 char nombreInvitado[16] (+1 de relleno)`.

### Recibir la invitación (S→C 0x20 sub 0)

Campos: `+4 u32 idInvitación · +8 char nombreInvitador[] · +0x19 u16 tipo · +0x1b u32 tiempo`.

- **Rechazo automático.** Si la variable Lua `NoGame` es verdadera (opción de sistema, por defecto `DefaultNoGame = false`), el cliente responde solo con `join(false)`.
- **Si no, abre el bocadillo 273** (FUN_0060ede0): string 150 "%s invites you to start\n%s. Do you want to accept the invitation?", botones 275 `OnAcceptMinigame` y 276 `OnDenyMinigame`.
  - El bocadillo dura `tiempo*60/1000`. [INF] El tiempo llega en ms y se pasa a fotogramas de 60/s.
  - Guarda idInvitación en G+0x15d0c y el tipo en G+0x15d10.
- **`game.joinminigame(b)`** → **C→S 0x10 sub 1** (9 B): `+4 u32 idInvitación (G+0x15d0c) · +8 u8 acepta`.

### Comienzo (S→C 0x20 sub 3)

Campos: `+8 u32 miId · +0xc u32 nJugadores · +0x10 u16 tipo · +0x12 jugadores[n]`, con 0x15 B por jugador: `{u32 id, char nombre[17]}`.

- **Si aún no hay objeto de juego (G+0x15d14 == 0):**
  - Crea la clase del tipo.
  - Abre la **ventana de reglas** (su vfunc +0x10) en `Wnd_MINIGAME_X/Y`, o en (ancho−300, 100) si no hay posición guardada.
  - Muestra en el canal 7 la string 147 "%s has been started.".
- **Siempre:** copia miId en obj+0x14 y la lista de jugadores en obj+0x18, y pasa el paquete al handler del juego (vfunc +0x14).

### Entrar a la partida

Las páginas de reglas tienen "Next/Previous page" (`OnChangePage`, que recrea la ventana de `appdata`), "Enter Game" (`MiniGame0X_OnStart`) y "Leave Game" (`MiniGame_OnLeave` → popup 1091 "Are you quitting the fight?").

- **`MiniGame0X_OnStart`:**
  - Destruye la ventana de reglas y crea la de juego en la misma posición.
  - Llama a `game.setminigamewnd`, pasa el objeto a la custom del tablero con `seticustom(getminigame())` y llama a `game.start()`.
- **`game.start([n])`** → **C→S 0x10 sub 3** (8 B): `+4 u32 n`. Lua siempre lo llama sin argumento, así que n = 0.

### Salir

- Cerrar la ventana (`MiniGame_OnClose`) o pulsar "Leave Game" abre el popup 1091. Su OK (`OnClose_OK`) llama a `game.leave()` → **C→S 0x10 sub 2** (4 B).
- **S→C 0x20 sub 4** (FUN_00559810): muestra la string 148 "%s has been closed." y destruye el objeto.
- Cualquier otro sub de S→C 0x20 va al handler del juego.

### Mensajes de error

Strings 170-177 ("Too many games…", "The other party is currently in the game.", "%s declined your invitation.", "The game is full…", "…has been closed…", "…has started…", y dos más), 183 "%s has left the game." y 184 "%s joins the game.".
- Ningún handler de 0x20 los usa. [INF] Los manda el servidor como mensaje genérico (S→C 0x10, id de string).

## A.2 Habilitación por objeto [GAME] (FUN_005caa80)

- **Qué comprueba.** Para cada casilla 0x11b..0x123 que tiene objeto, toma `plantilla+0x14c` (`動態資料1`) y marca `fila[動態資料1] = 1`.
  - FUN_00672c30(fila, marcado) deja en estado 3 (deshabilitada) cada fila sin marcar.
  - El volcado de depuración del cliente (decomp ~275659) etiqueta 0x11b..0x124 como `"[GAME][%d]%s (%d)"`.
- **Tooltip de la fila** (decomp ~250208): string 633 "Expires in %s" si el objeto caduca (+0x32), o 919 "Permanent use".
- **Desconocido (servidor):**
  - Qué objeto concede cada juego y cómo llega a esas casillas. Ningún objeto de item.xml de MAO encaja.
  - Si el servidor exige el objeto para aceptar la invitación.

## A.3 Paquetes por juego (resumen)

| juego | C→S 0x10 sub | S→C 0x20 sub |
|---|---|---|
| todos | 0 invitar · 1 unirse · 2 salir · 3 empezar/otra ronda | 0 invitación · 3 comienzo/estado · 4 cierre |
| Gomoku | **0x14** `[u32 x][u32 y]` (casilla) · **0x15** rendirse (4 B) | 0x14 jugada/resultado · 0x15 nombres · 0x16 empieza · 0x17 rendición |
| Bingo | **0x1e** `[25×u32 tablero]` (0x68 B) · **0x1f** `[u32 número][u32 casilla]` | 0x1f fase de colocar · 0x20 empieza la batalla · 0x21 número cantado · 0x22 final |
| Big Two | **0x19** (0x1d B) `+4 u8 flag3♣ · +5 u32 tipoMano · +9 5×u32 carta` · **0x1a** pasar (4 B) | 2 jugador sale · 3 (lista) · 0x19 puntos · 0x1a reparto · 0x1b jugada · 0x1c fin de ronda |
| Reversi | **0x20** (0xd B) `[u32 x][u32 y][u8 pasa]` · **0x21** (10 B) respuesta `[u32 eco][u8 sinJugada][u8 b]` · **0x22** rendirse (4 B) | 0x23 empieza · 0x24 ficha puesta · 0x25 consulta "¿hay jugada?" · 0x26 final |

- **Sub 0x1ff** (C→S, 0xc B: `[u32][u32]`, FUN_0047e6d0) no está en ninguna vtable. [INF] Resto de pruebas, sin uso.

## A.4 Gomoku (tipo 1, ventana 1011, lógica en 0x47e7e0..0x47fce0)

**Reglas** (páginas 1001-1005): negras contra blancas, empiezan las negras. Gana quien alinee 5 fichas en horizontal, vertical o diagonal. Las páginas explican "tres vivo", "cuatro vivo" y "cuatro muerto" como estrategia; no prohíben ninguna jugada. Hay botón de rendirse.

**Ventana 1011** (289×330):
- 1012: tablero custom de 241×241, casillas de 16 px, 15×15.
- 1013 "Surrender": `MiniGame01_OnGiveUp` → `giveup01` → C→S sub 0x15.
- 1014/1016: nombres. 1015/1017: rótulo "Victory defeat and" (勝 負 和).
- 1021-1023 y 1024-1026: contadores.
- 1018/1019: indicador de turno (iconos 1018/1028 y 1019/1029).
- 1020: texto de estado.

**Clic (vfunc +4, FUN_0047e920):**
- Solo vale si la partida está activa (+0x6c), me toca (`jugadores[últimoQueMovió&1].id == miId`), el clic es izquierdo y la casilla `(px>>4, py>>4)` está libre.
- Marca la casilla como ocupada **en local** (sin dibujar nada) y envía sub 0x14 `[x][y]`.
- **El cliente no comprueba las 5 en raya.**

**S→C sub 0x14** (FUN_0047ec40): `+4 u32 resultado · +8 u32 x · +0xc u32 y · +0x10 u32 jugadorQueMovió (1/2) · +0x14/+0x18/+0x1c u32 marcador`.
- Que +0x10 es el índice 1-based del que movió lo indican dos cosas: se usa como `jugadores[v−1]`, y el clic comprueba `jugadores[v&1]` como siguiente.
- La ficha se coloca en `(x>>4, y>>4)` y se dibuja en `((x+9),(y+9))`. [INF] El servidor manda píxeles (casilla×16), no índices.
- Color: efecto 64101 para el jugador 1 y 64102 para el jugador 2, más el marcador de última jugada 64111.
- resultado 0: sigue (texto 1002 "It's your turn…" o 1003 "…he is thinking").
- resultado 1: gana quien movió (1004 "YA~ You win!…" y efectos 64105/64108, o 1005 "Alas~ You lost!…" y 64106/64109).
- Otro valor: tablas (1006 "Huh~ pinch with both hands!…", efectos 64107/64110).
- Al acabar, partida inactiva.
- **Marcador** [INF: victorias A, victorias B, tablas]: jugador 1 (1021-1023) = +0x14/+0x18/+0x1c; jugador 2 (1024-1026) = +0x18/+0x14/+0x1c. Esto vale cuando movió el jugador 1; si movió el 2, se intercambian +0x14 y +0x18.

**Otros subs S→C:**
- 0x15: pone los nombres y el texto 1001 "Waiting for the other party's response".
- 0x16: activa la partida; texto 1002 si soy el jugador 0, si no 1003.
- 0x17 `[u32 idQueSeRinde][u32 a][u32 b]`: 1007 "You surrendered!…" o 1008 "The other party surrendered!…", y contadores.

**Popups 1071 y 9071** (OK `OnGiveUp01_OK` → `game.start()` = otra ronda; Cancel → `leave`). En Gomoku no encontré quién crea 1071. Big Two crea 9071 (FUN_00484710 y fin de ronda).

## A.5 Bingo (tipo 2, ventana 1101, 0x47fdb0..0x481840)

**Reglas** (1141-1175):
- Cada jugador coloca los números 1-25 en su cuadrícula 5×5.
- Luego, por turnos, cada uno elige un número. Se tacha en las dos cuadrículas [INF: el servidor lo reparte con sub 0x21].
- 5 tachados en fila, columna o diagonal hacen una línea. **Gana el primero en llegar a 5 líneas.**

**Ventana 1101:**
- 1129: cuadrícula custom de 190×190, casillas de 38 px.
- Botones: 1110 "Rollback" (`setnumback`), 1111 "Clear" (`numclearall`), 1112 "Automatic arrangement" (`autoselectnum`), 1113 "Confirm" (`sendstart`).
- 1118/1119: iconos de líneas (1110+n). 1127/1128: continuar o salir.

**Fase 1, colocar** (+0x6c = 1, la abre S→C sub 0x1f):
- Cada clic en una casilla vacía pone el siguiente número (contador +0x70, de 1 a 25). Texto 1009 'Place the number "%d"…'.
- **Rollback:** quita el último número. **Clear:** vacía todo.
- **Reparto automático (todo en el cliente, FUN_00481700):** coloca 1..15 en casillas al azar entre las 25, y 16..25 al azar en las 10 que quedan.
- **Confirm** solo funciona con los 25 números puestos (+0x70 == 26). Envía sub 0x1e con los 25 u32 (el número de cada casilla, en orden) y muestra 1010 "Wait, the other party hasnt arranged it yet!".

**Fase 2, batalla** (S→C sub 0x20 `[u32 idQueEmpieza]`):
- En mi turno, clic en una casilla cuyo número no se ha cantado → sub 0x1f `[u32 número][u32 índiceCasilla]`.
- **S→C sub 0x21** `[u32 idTurno][u32 númeroCantado][u32 líneasJ1][u32 líneasJ2]`: tacha el número en mi cuadrícula y pinta los iconos de líneas.
  - **Las líneas las cuenta el servidor.**
  - Texto 1011 "It's your turn, click on the number…" o 1003.

**Final** (S→C sub 0x22): `+4 resultado` (3 = tablas; si no, índice+1 del ganador), `+8` y `+0x10` contadores.
- Textos 1004/1005/1006. Muestra 1127/1128.
- "Continuar" llama a `initgame` (reinicio local) y a `start`.

## A.6 Big Two (tipo 3, ventana 9011, 0x4819c0..0x484d00)

**Reglas** (9001-9006, 2 a 4 jugadores):
- Empieza quien tiene el **3 de tréboles** (string 1020). Se juega en sentido antihorario.
- Hay que jugar el mismo tipo de mano y más alta, o pasar.
- Orden de valores: 2 > A > K > … > 3. Orden de palos: picas > corazones > diamantes > tréboles.
- Tipos: carta suelta, pareja, escalera, full, póker ("Iron Branch") y escalera de color.

**Codificación de las cartas:**
- `código = palo*13 + rango`.
- Palo 3 = tréboles. [INF] El orden de palos que da el código no está verificado.
- Rango: 0 = A, 1 = 2, 2 = 3, …, 12 = K, **según la escalera A-10-J-Q-K = {0,9,10,11,12}**.
- El 3♣ es el **código 41 (0x29)**.
- Iconos: 0x233d + código.

**Reparto** (S→C sub 0x1a): `[u32 índiceQuienEmpieza][13×u32 cartas]`.
- Si tengo el 41, mi primera jugada debe incluirlo: flag +0x6e = 0 hasta que lo seleccione.
- Texto 1020. Cartas boca abajo de los rivales: efectos 64166+i.

**Selección** (`MiniGame03_OnSelect`, botones 9021-9033, appdata 0-12, `selectcard03`):
- Solo en mi turno. Máximo 5 cartas; la carta seleccionada sube 12 px.

**Validación de la mano en el cliente** (FUN_004826a0):

| nº cartas | tipo +0xfc |
|---|---|
| 1 | 1 suelta |
| 2 de igual rango | 2 pareja |
| 3 o 4 | 0 (inválido) |
| 5 consecutivas, o {A,10,J,Q,K} | 3 escalera; **6 si además son del mismo palo** |
| 5 con 4 iguales | 5 póker |
| 5 con 3+2 | 4 full |

[INF] Las 5 cartas están ordenadas por rango.

**Cuándo se habilita "Play" (9013):**
- Mesa vacía (+0x100 == 0): tipo ≠ 0 y, si aplica, 3♣ incluido.
- Mismo tipo que la mesa: FUN_00482c40 compara con la mano de la mesa.
- Tipo 6: siempre.
- Tipo 5: siempre que la mesa no sea un 6.

**Jugar** (`selectok03`) → sub 0x19 `+4 u8 flag3♣ · +5 u32 tipo · +9 5×u32 códigos (−1 = vacío)`.
**Pasar** (9014 "Jump over", `pass03`) → sub 0x1a.

**S→C sub 0x1b** (FUN_004831e0), jugada de alguien:
- Campos: `+4 u8 · +5 u8 nuevaMano · +6 u32 turno · +10 u32 tipoMesa · +0xe 5×u32 cartas`.
- Textos 1021 "It's your turn…", 1022 "Wait for other players…", 1023 "Congratulations on your win!…" y 1024 "Game over!…".

**Fin de ronda** (sub 0x1c):
- Puntos por jugador `+4 n×u32`, multiplicados ×100 en +0x140.
- Panel 9016: "Ranking / Player name / Score in this round / Cumulative total score".
- Popup 9071 para continuar.

**Otros subs:**
- Sub 0x19 `[n×u32]` pone puntos totales en +0x144. El constructor los inicia a 100000, y se pone 100000 al hueco de quien se va (sub 2) [INF].
- Sub 3 (además del genérico): `+0xc` = número de jugadores.

**Desconocido (servidor):**
- Reparto real de las cartas.
- Validación de la jugada y comparación por palo.
- Fórmula de puntos de la ronda.
- Qué significan los 100000.

## A.7 Reversi (tipo 4, ventana 8001, 0x484d00..0x487900)

**Reglas** (8041-8082):
- Quien abre la partida juega con negras, quien se une con blancas. Empiezan las negras.
- Solo se puede poner ficha donde se flanquean fichas rivales en alguna de las 8 direcciones; las flanqueadas se voltean.
- Si no hay jugada, se pulsa Skip. La partida acaba con el tablero lleno o si nadie puede mover. Gana quien tenga más fichas.

**Ventana 8001:**
- 8015: tablero custom de 215×215, casillas de 27 px.
- 8016 "Jump over" (`game04pass`) y 8017 "Surrender" (`game04surrender` → sub 0x22).
- 8018/8019: continuar o salir (`initgame04` + `start`).

**Clic** (FUN_00485750):
- Solo en mi turno y en casilla vacía.
- FUN_00485890(x,y,0) cuenta las fichas que voltearía (**validación en el cliente**). Si es >0, envía sub 0x20 `[x][y][0]`.
- Pasar: sub 0x20 `[0][0][1]`.

**S→C sub 0x23** `[u32 colorTurno]`: empieza. Texto 1013 "It's your turn…" o 1003.

**S→C sub 0x24** (FUN_004854b0), ficha puesta:
- Campos: `+4 colorTurno · +8 x · +0xc y · +0x14 u8 · +0x15 u8 pasó`.
- El cliente pone la ficha y **voltea él mismo** (FUN_00486760 con aplicar = 1) [INF].
- Texto 1017 "You have no place to go, so press the skip button!" si no hay jugada.

**S→C sub 0x25** (FUN_00485230), **consulta al cliente** `[u32 modo][u32 colorSiguiente][u32 x][u32 y]`:
- modo 1: simula la ficha en (x,y) con el color actual y comprueba si colorSiguiente tiene alguna jugada. Responde **C→S sub 0x21** `[u32 modo][u8 sinJugada][u8 0]`.
- Otro modo: solo comprueba colorSiguiente y responde `[modo][sinJugada][sinJugada]`.
- [INF] El servidor delega en los clientes la regla "no hay jugada / fin".

**S→C sub 0x26** (final): `+4` resultado (3 = tablas), `+0x14/+0x18` = fichas negras y blancas, `+0x1c` u8 rendición, `+8` contadores.
- Textos 1014-1016 "Black%dWhite%d, you win/lose/ties!…", 1018 "Both sides have no chess points…", 1007/1008.

## A.8 Qué se puede portar solo con datos del cliente

- **Sí:**
  - Ventanas, textos, sprites y efectos (ids 64101-64111, 64166+).
  - Reglas de los cuatro juegos: están en las páginas de ayuda y son estándar.
  - Validación local de Reversi y Big Two.
  - Reparto automático del Bingo.
  - Formato de todos los paquetes.
- **El servidor original decidía (no está en ningún fichero):**
  - Emparejamiento y límites ("Too many games…", lleno, ya empezado).
  - Turnos y quién empieza.
  - Detección de 5 en raya, líneas de Bingo y validación de Big Two/Reversi en el servidor.
  - Reparto de cartas.
  - Puntuación de Big Two.
  - Qué significan exactamente los contadores.
  - Si existe algún premio.
  - Qué objeto [GAME] da acceso.
- **Recomendación para REMAO:** en MAO original los juegos no son accesibles (no hay pestaña de juegos ni objetos [GAME]). Lo fiel es **no exponerlos**. Si se quieren como extra, todo lo de arriba se diseñaría desde cero.

---

# PARTE B. Asistente automático "Angel Baby" / "Angel Guardian Spirit" (robot)

## B.0 Resumen

- **Está activo.**
  - `game.isdef`: `__ROBOT` y `__ROBOT2` están en la lista de FUN_0052e7b0; `__ROBOT_MALL` no.
  - Defines de los scripts (nativa 0x20d = FUN_004dcb30): `__ROBOT_ENABLE`, `__ANGEL_WALK`, `__TAIWAN`, `__WORD_CARD`, `__DATA11MAP` y `__PS4_STREAM` valen 1.
  - Por tanto `__ROBOT2_PLUS`, `__ROBOT_MALL` y `__CHINA` son falsos dentro de los scripts.
- **Es un bot que se ejecuta entero en el cliente.**
  - Los scripts "Smart Script" (`script\game.so` y `script\autosupply.so`) controlan el propio personaje. Usan acciones normales (moverse, atacar, lanzar magias, usar objetos, sentarse, hablar con NPC, comprar, vender, reparar, depositar, revivir) **con los mismos paquetes que el juego manual**.
  - No hay coste, objeto, tiempo de pago ni permiso del servidor que el cliente compruebe.
- **Solo hay 2 paquetes propios del robot**, y ninguno es necesario para que funcione:
  1. **C→S 0x16 `[30][1]`** (`netcommand(30,1)`) desde el hilo `AutoNotifyServer` de game.so.
     - Cuando el robot pasa a "en marcha", espera `random(1800,3600)` ticks del VM [INF: 60/s → 30-60 s] y lo envía **una vez** por arranque de los hilos (cada vez que se entra en un mapa).
     - El texto de depuración del script dice "sec send Notify net command to server.".
  2. **C→S 0x51** (2 B, sin payload; FUN_005d6b20). Al marcar "Autoattack" (960 → `game.checkautofight(true)`, FUN_0052a7c0) se arma un temporizador FUN_00488190(36000) que lo envía [INF: cada 36000 ticks de 1/60 s ≈ 10 min, periódico]. Desmarcar lo cancela.
     - **S→C 0x6E** (FUN_005ba8a0) desactiva este aviso: pone DAT_0091cbf6 = 1 y cancela el temporizador.
  - **Desconocido (servidor):** qué hacía el servidor con `0x16[30]` y con `0x51`. [INF] Contabilidad o antibot. ¿Cuándo enviaba 0x6E?
- **Cómo se abre:**
  - Botón 45004 "Angel Baby [Alt+R]" del submenú radial de WND_COMMAND 116 (`OnCommandCommand4`, command.txt), o su gemelo 49814 del menú PS3.
  - Botón 181 "Angel Guardian Spirit [Alt+R]" (`OnClickWizard`), que charinfo.txt crea en la ficha antigua 158 si `__ROBOT` está definido.
  - Tecla: ranura 0x11 de la tabla de teclas (+0x504) con modificador → `CreateRobotWindow` (0x551d37). Según el tooltip es Alt+R.
  - `/jackauto` solo para GM (flag 0x80000000 en char+0x228). `/robot` y `/jack1` no hacen nada.
- **Activar o pausar la caza:** casilla 14219 "Start hunting mode" o **Alt+D** (decomp ~176467, que llama a `OnOpenOrCloseRobot` sin abrir la ventana).

## B.1 Ciclo de vida en el exe

- **Al terminar de entrar en un mapa** (S→C 0x1B, FUN_00582dc0) se llama a FUN_004cfe40:
  - Lee la variable de robot 2200 `DATAID_AUTOROBOT_ISOPEN_CHECK`.
  - Pone el estado global `DAT_014a64c4` a 0 (en marcha) o −1 (en pausa).
  - Lanza los hilos `AutoFight`, `AutoAssist`, `AutoPet`, `AutoOther` y `AutoSupply` (FUN_0071b400). Cada uno lanza a su vez sus sub-hilos.
  - [INF] `DAT_014a64c4` es la variable de sistema 37 del VM (op 0xa 37 en los scripts; 0x14a6430 + 37×4).
- **Pausa y reanudación:** `game.setrobotisrun(b)` (FUN_00525550) pone el estado a −1 o 0 (FUN_00562980/5629b0).
- **Parada:** FUN_004cff20 pone el estado a 1 (`g_nRobotQuit`) y mata los hilos de `script\game.so` y `script\autosupply.so` (FUN_0071ca90).
  - Ocurre al cambiar de mapa (S→C 0x0F, FUN_00588110), en S→C 0x168 (FUN_00596200) y al salir del juego (FUN_00546770).
- **Qué script se usa** [INF]: el exe solo nombra `game.so` y `autosupply.so`. `game.so` es el más completo (75 funciones: AutoMall, WeaponElf, runAutoSupportTeamMate, KeepRangeNew…) y cuadra con la UI de MAO.
  - `autorobot.so`, `autofight.so`, `autoassist.so`, `autopet.so` y `autoother.so` son versiones antiguas con las mismas funciones.
  - No sé qué fichero gana si varios definen `AutoFight`. La lista de scripts cargados (sección `script` de system.xml) no está en el corpus.

## B.2 Ajustes: "variables de robot" y fichero local

- **Almacén propio en el exe**, con clases `CRobotVarInt/Bool/String/IntList/Int2List/Int64/StringList`.
  - Bindings: `get/setrobotvar_int|bool|string|intlist|int2list|stringlist`, `robotvar_add_*`, `robotvar_clear_list`, `robotvar_getnum_list`, `remove*`.
  - Los scripts las leen con las nativas 0x180-0x189.
- **Persistencia solo local:** `save\data\RobotData_%d_%s_%s_%d.data`.
  - Los dos `%s` salen de FUN_006bb0c0(+0x28,+0x50). [INF] Servidor y personaje.
  - El último `%d` es el **perfil 1-3** (`CURRENT_SCRIPT_ID`; botones 59767/59768 rotan 1↔3, texto 2932 "Profile" + n). Existe también una variante sin perfil.
  - Formato binario: registros `[u32 id][u8 tipo]` + valor (1 int, 2 bool, 3 string, 4 intlist, 5 int2list, 7 int64, y otro para stringlist).
  - Se guarda al cerrar la ventana, al cambiar de perfil y en `OnSaveRobotDataFile` (string 2933 "Profile saved successfully."). Se carga al abrir (2934).
  - **No viaja al servidor.**
- **Valores por defecto** (los aplica Lua la primera vez, con las banderas `*_ISMODIFIED`/`*_INITIAL`):
  - Radio de caza 1002 = 20; enemigos mínimos 1034 = 3.
  - Carga 1505 = 800; huecos 1506 = 0; espera 1510 = 60.
  - Mascota: recoger con HP < 40 %, saciedad < 20 y afecto < 20.
  - "Autoattack" 1001 siempre se pone a falso al crear la ventana.
- **Límites de las cajas:**
  - `CheckRobotValueLimit` (autofight.txt) recorta 962, 970 y 10052. El descompilado está roto en las constantes. [INF] 962: 0-99 (`MAX_AUTOFIGHTRANGE = 100`, caja de 3 dígitos); 970: 0-100; 10052: 0-20 (como en `OnEditNumGroupAttack`).
  - HP, MP y porcentajes en general: 0-100. SP: 0-10.
  - Cantidad a comprar: `MAX_SHOOPINGNUM = 2000`.
  - Nombre a seguir: hasta 12 caracteres. Nombre de objeto: hasta 32.

## B.3 Ventana 14200 "Angel Baby" (475×503) y lo que hace cada opción

Pestañas (radio, `OnRadioRobotChange`): 14210 "Combat" → página 959, 14212 "Aid" → 24600, 14214 "Supply" → 10054, 14216 "Mall" → 10096, 14218 "Course" → 14300.
- **La pestaña "Mall" y su página se ocultan** porque `__ROBOT_MALL` no está definido. Además, sus bindings (`automallrequestmalldata`, `automallloadmallitem`, `automallchangeordernum`) son funciones vacías que devuelven 0 (0x5290e0..0x529100).

**Controles comunes:**
- 14219 "Start hunting mode" [Alt+D] (`OnClickOpenCloseRobot` → `OnOpenOrCloseRobot`):
  - Pone la variable 2000 (`DATAID_USED_TP_ITEM`) a falso.
  - Llama a `setrobotisrun(b)` y guarda la variable 2200.
  - Muestra 1961 "Start hunting elves." o 1962 "The hunt for elves is suspended." en el historial y en el chat.
- 59766 muestra el perfil; 59767/59768 cambian de perfil.

### Combat (959)

| control | variable | qué hace en el cliente |
|---|---|---|
| 960 "Autoattack" | 1001 | Al marcar: fija el centro de caza (`autofightsetorgpos`, 1025/1026) y el mapa (1030), pone 2000 a falso y arma el aviso C→S 0x51. Los hilos AutoFight buscan monstruos en el radio, eligen blanco, se acercan y atacan |
| 962 "Area" (edit) | 1002 | radio de búsqueda (por defecto 20) |
| 10047 "Set" [Alt+C] / 10048 "Check" | 1031 | `SetAutoFightCenterPoint` + mapa del escenario (`CreateStageMapWnd`) para fijar o ver el centro (string 1984) |
| 966 "Skill 1" / 967 "Skill 2" (arrastrar magia; clic derecho la borra) | 1020/1021 | magia de apertura y magia normal (`robotdropskill`) |
| 970 + 972 "Keep MP(%)" | 1016/1004 | no gastar MP por debajo de ese % |
| 973 "Keep your distance from monsters" | 1005 | mantener distancia (KeepRange/KeepRangeNew); para personajes a distancia |
| 10050 "SP skill" | 1032 | magia cuando sobra SP |
| 10052 + 10053 "Only for the above enemies" | 1034/1035 | magia de área cuando atacan ≥ n monstruos (HitByLotsMonsterSensor) |
| 14100 "Auto revive in town" | 2100 | al morir: `netcommand(2,0)` (nativa 0x1d4, solo si el estado es 7 = muerto). [INF] Revivir en la ciudad |
| 59761 "Auto Revival Scroll" | 2118 | revivir con pergamino (runAutoResurrection) |
| 14116 "Auto accept revivals" | 2116 | si otro me ofrece resurrección: `netcommand(2,1)` (nativa 0x1d5, la misma que el OK del diálogo de muerte) |
| 59778 "Use weapon wizard" | 1039 | usar espíritus de arma, primero los de más nivel (CheckWeaponElf; en ciudad, DoAutoRouteWeaponElfProc) |
| 997 "Use items to return when attacked by boss" | 1012 | si ataca un jefe, usa el objeto de regreso (1507). Con esto activo no ataca jefes |

### Aid (24600)

| control | variable | acción |
|---|---|---|
| 14051 "Automatically use auxiliary skills or props" | 2051 | runUseAssistSkill: lanza los buffs de la lista |
| 14060 lista + 14126 (casilla magia/objeto) + 14075-14078 (Own / Teammate / Own pet / Teammate's pet) + 14072 añadir / 14073 quitar | 2060 (int2list: tipo y valor, máscara de objetivos) | `assistlistadditem` / `robotvar_add_int2list` / `assistlistremoveitem` |
| 59789 "Follow" + 59790 nombre | 4004 / 4007 | AutoFollow: seguir a ese personaje |
| 14110 "Auto revive teammates" | 2110 | runAutoHelpResurrection: lanza la resurrección a compañeros (hay que tener el hechizo) |
| 2455 "Heal teammates" + 2456 "When HP(%) <" + 2459 (magia) + 2457 "Only heal stalked character" | 4009 / 4010 / 4012-4013 / 4011 | runAutoSupportTeamMate: cura al compañero, o solo al que sigo |
| 24608 "Automatically take back pets" + 24610 HP< / 24613 Satiety< / 24616 Intimacy< | 5004 / 5005-5007 | runCheckPetClose: recoge la mascota (acción normal) |

### Supply (10054); el script es `autosupply.so` / AutoSupply de game.so

| control | variable | acción |
|---|---|---|
| 10063 "Return to city when out of pots" | 1500 (el script lee 1521) | se agotan las pociones del **auto-beber** → objeto de regreso |
| 10065 "Return to city when equipment broken" | 1502 | arma o dos piezas rotas → regreso |
| 10067 "Weight <" + 10055 | 1504 / 1505 | carga baja → regreso |
| 10071 "Bag slots <" + 10068 | 1506 | pocos huecos → regreso |
| 10070 "Teleport item" (arrastrar) | 1507 | objeto de regreso a la ciudad |
| 10072 "Repair" + 59763-59765 (descuento) | 1508 / 1525 | en ciudad, con el reparador: **C→S 0x3C** `[u8 %]`, con 1→10, 2→30, 3→50 y 0 = no usar (strings 2928-2931; nativa 0x179). Va precedido de C→S 0x0B `[u8 10]` [INF: abrir función de NPC] |
| 10073 "Use Market Teleportation Scroll to return" | 1509 | tras abastecerse, vuelve al punto marcado; si no, se queda (string 2000) |
| 10075 "Buy items in bulk" + lista 10076 + 10079 cantidad | 1511 / 1512 / 1517 | con el vendedor: compra con **C→S 0x27** (nativas 0x174/0x175, WND_NPCSALE). Munición: 1523/1524 (DoAutoRouteBulletProc) |
| 10080 "Process loot" + lista 10081 + 10087 Store / 10089 Sell / 10093 Remove + 10091/10092 por nombre + 10058 "Backpack" (minibolsa 10095) | 1513 / 1516 / 1518 | vende con **C→S 0x28** (nativa 0x177) o deposita en el banco (nativa 0x178, WND_BANK). El 3 = "discard" no tiene botón (10088 no existe) |

- En ciudad (runInTownBehavior), si `__WORD_CARD` (vale 1), visita también al canjeador de tarjetas de palabras: C→S 0x134 (nativa 0x176, WND_WORD_PRIZE).
- El paseo hasta cada NPC usa la ruta automática del exe (nativas 0x250/0x251 → FUN_005c6520/005c6570) y busca un NPC visible cuyo obj+0x22c es el tipo pedido (nativa 0x17a). Luego lanza el script `R011`.

### Course (14300)

- Lista 14301: historial (`insertstringtohistory`), lista de strings DATAID_HISTORY_LOG_LIST.
- 14304: borrar el historial.
- 59777: `robotlogcurrentinfo`, añade al historial un resumen del personaje.

### Funciones con ventana pero no instanciadas en MAO

- `CreateRobotWindow` solo crea las páginas 959, 24600, 10054 y 14300 (más 10096 si `__ROBOT_MALL`).
- Las ventanas 14000 (asistencia antigua: curar HP/MP con 2001-2032 y modo de resurrección), 2401 (AutoOther: auto-invitar/aceptar grupo 4001-4003) y 14310 (auto-recolección 2311-2323) existen en ui_v5, pero **nadie las crea**.
- [INF] Sus variables se quedan en falso/0 y los hilos correspondientes no hacen nada. Salvo un fichero de ajustes heredado.

## B.4 Auto-beber (no es parte del robot, pero lo usa)

- Ventana 58500 (WND_TINYDRINK, `__TINYDRINK` definido; main.txt). Se arrastra un objeto con `itemcommandputautodrink`, FUN_00520240.
- Guarda las variables de robot 6000-6018 (TINYDRINK_HP1/2 y MP1/2: id, % y tipo).
- El robot solo las consulta para "sin pociones → volver" (IsSatisfyHP/MPItemCondition).

## B.5 ¿Se puede implementar solo con datos del cliente?

- **Sí, entero, como un bot local que controla el personaje.** Lo que necesita:
  - Las reglas de cada hilo (están en `script__game.so`, desensamblable).
  - Las acciones normales que ya existen en el port: moverse, atacar, magia, objetos, sentarse/levantarse (`netcommand(4|5,0)`), fijar blanco (`netcommand(0xc,netId)`), revivir (`netcommand(2,x)`), comprar (0x27), vender (0x28), reparar (0x3C), banco y canje 0x134.
  - Los textos y la UI 14200.
  - Guardado de ajustes en local: en la web, por cuenta o en el navegador.
- **No hace falta soporte del servidor.**
- **Desconocido (servidor):**
  1. Qué hacía con C→S 0x16 `[30][1]` (aviso de robot activo).
  2. Qué hacía con C→S 0x51 (aviso periódico con "Autoattack" activo).
  3. Cuándo enviaba S→C 0x6E.
  4. Si penalizaba el uso del robot. [INF] Antibot o pago: no hay ningún rastro en el cliente. La string 2043 "Don't even think about taking away the robot! !" no la usa nadie.
- **Recomendación:** implementar el robot en el cliente web y que el servidor ignore 0x16[30] y 0x51. Mientras no haya datos del servidor original, no inventar consecuencias.
