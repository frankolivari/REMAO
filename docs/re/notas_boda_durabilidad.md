# MAO: diario de amor y boda, durabilidad y reparación, duración de objetos (持續時間) y sets de equipo, lado cliente

Fuentes: `decomp.c` (direcciones FUN_xxxxxxxx), desensamblado de `bao.dat` (`fn.py`, `ins.pkl`), tabla de bindings Lua de `bao.dat` (0x845ed8..0x847218), `mao_luas/txt/friend.txt`, `marry.txt`, `chat.txt`, `item.txt`, `repair.txt`, `group.txt`, `ui_v5.json` y corpus `wnd07` (plantillas `derive` que faltan en ui_v5), `corpus/content.db` (`string`, `item`, `itemset`, `mall`, `magic`, `setting__level`, `setting__eventdef`, `material`) y `mao_test/content.db` (`textos`, `items`, `hechizos`, `guiones`).

Convenciones: [INF] marca una inferencia. Paquetes `[u16 op][payload]`; los offsets cuentan desde el inicio del paquete, op incluido. "Cadena N" = `FUN_00651900(N)` (tabla `string` del corpus; `mao_test.textos` no tiene todas, p. ej. le faltan 3114/3115). Sale por el canal de sistema 7 (FUN_005e9d20). "Registro" = el registro de objeto de 0x6f bytes de S→C op 27/28. En la entrada del paquete, offset de entrada = offset de registro + 1 (ver `notas_reforzar.md` §0). `G` = `DAT_00927030`, el objeto cliente. Cuando una cadena **no se referencia en el exe**, [INF] la manda el servidor por id con S→C op 16 (0x10, FUN_00589a10).

---

## 0. Resumen

1. **Diario de amor y boda.** El sistema está activo: `__LOVE_DIARY` está en la lista de FUN_0052e7b0.
   - El diario es una lista de 5 parejas con nivel de amor 1-9 y puntos de favor. Si el nivel es ≥ 101, la pareja está casada (nivel + 100).
   - Todo pasa por **un solo C→S 0x52** `[u16 cód][char nombre[16]][u8 0][u32 arg]`, con códigos 1-11.
   - Respuestas S→C: **op 112 (0x70)**, ack con código (FUN_005ba8f0); **op 113 (0x71)**, lista del diario (FUN_005bb270); **ops 105/107/108**, id del cónyuge (G+0x26234).
   - **`marry.l` es código muerto.** Los bindings `marryaskok`/`marryaskcancel` llaman a FUN_005d68c0, que está vacío, y la ventana 2974 no se crea nunca.
   - La acción NPC 58 solo aparece en el mapa 106 "Aegean Sea" (y su copia de prueba, el 996). Parámetros: 0 boda, 1 boda con baile, 2 divorcio, 3 repetir boda con baile.
   - El cliente no tiene título de pareja sobre la cabeza. Tiene un canal "Lover" y anillos 限定結婚. Los buffs de pareja son hechizos que pone el servidor.
2. **Durabilidad.** El cliente **nunca calcula desgaste**: la durabilidad actual (registro +0x2c) solo llega en el registro completo (op 27/28).
   - Lo que sí hace el cliente es mostrarla: tooltip "Durability cur /max(base±…)", en rojo entero si está a 0. Tiñe de rojo o amarillo el icono de la casilla (0 o < 10 %) y cambia el botón de equipo de la barra cuando algo baja del 10 %.
   - Una pieza rota **no cuenta para el set** en el tooltip.
   - Fórmula de reparación: `max(1, trunc((máx − act) / base × price × 0.1))`.
   - El ritmo de desgaste no está en ningún fichero de datos del cliente (solo `material.dura_dmg` = 1 para la recolección).
3. **Duración 持續時間.** Es la columna `time` de item.xml, plantilla **+0x138**, en minutos. El cliente **no la usa en el tooltip**. Solo la lee en la barra de tiempo de la casilla 10 (total = time·60 + 60 s).
   - Lo que el tooltip muestra es el **vencimiento absoluto por objeto, registro +0x32 (u32, época del servidor)**: "Expires in %s" (633). Con 0 = sin vencimiento ("Permanent use", 919, en las casillas ocultas).
   - Cuándo arranca la cuenta lo decide el servidor. Los indicios apuntan a "al obtener el objeto" [INF].
4. **Sets.** **Corrección a REMAO:** las columnas `two..nine` de itemset.xml son **ids de item.xml**, no de magic.xml. Son 530 objetos "Set effect: …" (ids 6001+, todos presentes en update22), con stats planos y, en 224 casos, un 常駐法術 con 觸發方式.
   - El cliente muestra el nombre del set con "(n / total)", las piezas (en amarillo las puestas) y cada bono "N Pieces bonus:" en naranja si está activo y en gris si no, con las stats del objeto bono.
   - Aplicar los bonos a las stats del personaje lo hace el servidor [INF].

---

## 1. Diario de amor (愛情日記) y boda

### 1.1 Activación y ventanas
- `game.isdef('__LOVE_DIARY')` devuelve verdadero (FUN_0052e7b0 incluye `"__LOVE_DIARY"`). Efectos:
  - pestaña **59825 "Love diary"** de la ventana de amigos 2301 (`appdata` 59839);
  - opción **2395 "Join love diary"** del menú 2389 (`OnClickChatOptionLove` → `lovecommand(nombre, 1, 0)`);
  - botón de canal **958 "Lover"** en el selector de canal 415 (`SYSTEM_CUR_SPEECH = 5`).
- **59839** es la página del diario (275×481). Tiene 5 filas, **59840..59844**, que derivan de la plantilla 59826 (wnd07). Controles de cada fila:

  | id | clase | uso |
  |---|---|---|
  | 59827 | BASE 48×48 | retrato. FUN_005603e0(..., nombre, u8@+0x1a, u8@+0x19, 1, 4, charId) [INF: clase/sexo] |
  | 59828 | STATIC | "Love index:" |
  | 59829 | STATIC | "Companion". Visible solo si nivel ≥ 101 (casados) |
  | 59830 | STATIC | "Favorability" |
  | 59831 | PROGRESS | favor: valor = puntos, máximo = level.xml `愛情` de la fila nivel+1. Tooltip FUN_005f7950 |
  | 59832 | BUTTON | "Let the love heat up!" → `OnLoveLevelUp` → `lovecommand('', 5, charId)`. Tooltip FUN_005f7680 |
  | 59833 | BUTTON | nombre. Color de texto 0x753c si en línea, 0x7548 si no (u8@+0x1f). `OnLoverOption` abre el menú 2389 |
  | 59834 | BUTTON | "Return to the dead group" → `OnCreateBrokenUpWnd` → ventana 59857 |
  | 59861..59865 | iconos | corazones: `nivel/2` llenos (icono 0xc36b) y, si el nivel es impar, uno medio (0xc36c). Tooltip FUN_005f72c0 "Level %d %s" (3059). 59866 existe pero no se usa |

  El appdata de la fila (+0xd0) es el **charId** del amante.
- **59821**: invitación recibida. Texto 2984 "%s invites you to add each other to your love diary." y botones 59823/59824 → `lovecommand('', 2|3, 0)`.
- **59857**: romper. Texto "Are you sure you want to say goodbye? (The favorability level will return to 0)". 59859 → `lovecommand('', 6, charId)`.
- **59850**: elegir con quién casarse. Texto "Choose the person you want to marry:", nombre en 59852, ◀▶ 59853/59854. `updatemarryplayer` (FUN_0050c6f0):
  - con −1/0/+1 recorre las 5 filas;
  - al abrir elige la primera fila con **3 < nivel < 100** (nivel ≥ 4 "In love" y sin casar);
  - al ciclar solo exige nivel > 3.
  - Sure → `lovecommand(título de 59852, 8, 0)`; Cancel → `lovecommand('', 11, 0)`.
- **59870**: petición recibida. Título `nombre .. ':' .. cadena 3027` ("Are you willing to join hands with me for a lifetime?"). Sure → `lovecommand('', 9, 0)`; Cancel → `lovecommand('', 10, 0)`.
- **marry.l es código muerto.** `OnMarryAskOK/Cancel` cuelgan de los botones 2976/2977 de la ventana 2974, que nadie crea. Sus bindings `marryaskok` (0x846d00 → FUN_005266a0) y `marryaskcancel` (→ FUN_00526730) llaman a FUN_005d68c0, que es `ret 8` sin cuerpo.

### 1.2 C→S 0x52 `lovecommand(nombre, cód, arg)`
Binding 0x845fd0 → FUN_0050c8e0 → FUN_005ca140. Son 25 bytes:
`[u16 0x52][u16 cód@2][char nombre[16]@4][u8 0@0x14][u32 arg@0x15]`. Solo se envía si existe el jugador local.

| cód | origen | nombre / arg |
|---|---|---|
| 1 | "Join love diary" (2395) | nombre del invitado |
| 2 / 3 | aceptar / rechazar la invitación (59823/59824) | — |
| 5 | subir nivel de amor (59832) | arg = charId del amante |
| 6 | romper (59859) | arg = charId |
| 8 | proponer matrimonio (59855) | nombre elegido en 59850 |
| 9 / 10 | aceptar / rechazar la propuesta (59872/59873) | — |
| 11 | cancelar la elección (59856) | — |

El Lua no usa los códigos 4 ni 7.

### 1.3 S→C op 113 (0x71): lista del diario (FUN_005bb270)
`[u16 op][u16 ok@2][time64 fechaBoda@4][5 entradas × 0x24 @0xc]`, 192 bytes. Con `ok ≠ 1` se borra la copia local (G+0x144a0, 0xb4 bytes).

Entrada (offset dentro de la entrada / copia en G):

| off | tipo | uso |
|---|---|---|
| +0x00 | char[17] | nombre (G+0x144a0+i·0x24) |
| +0x11 | u32 | charId (0 = hueco libre) |
| +0x15 | u32 | puntos de favor |
| +0x19 | u8 | dato del retrato [INF] |
| +0x1a | u8 | dato del retrato [INF] |
| +0x1b | u16 | **nivel de amor 1..9**, +100 si casados |
| +0x1d | u16 | sin uso visto |
| +0x1f | u8 | en línea |
| +0x20 | u32 | última vez que se añadió favor (unix). Tooltip "%m/%d %H:%M" |

La fecha de boda se guarda en G+0x14558/0x1455c y sale en el tooltip 3114 "Wedding anniversary: %s" (`%Y/%m/%d`) cuando hay nivel ≥ 101. Al final se llama `setui_update(34)`. La UI ordena las filas por nivel y, a igual nivel, por puntos (de mayor a menor).

**Tooltips:**
- Barra 59831 (FUN_005f7950): 3114 si casados, 3115 "Likeability: %u/%u" (puntos / `愛情[nivel+1]`), 3048 "Last added time:" + fecha, y 3047 "When you don't care about the other person for more than two days, the favorability level will be reduced by 20. Play dungeons together… Send gifts…".
- Botón 59832 (FUN_005f7680): con nivel < 9, 3046 "Upgrade conditions:%sx%d" con objeto = FUN_005f7560(nivel) y cantidad = 1. Con nivel ≥ 9, 3045 "Reached the highest level".

**Requisitos de subida que conoce el cliente:**

| de nivel → a | nombre del nivel destino (cadena) | objeto ×1 | `愛情` (level.xml exp10, fila destino) |
|---|---|---|---|
| 1 Acquaintance (2993) → 2 | Ambiguous (2994) | 4982 Puff Thump Thump Arrow | 1000 |
| 2 → 3 | First love (2995) | 4983 Gut Strings | 3000 |
| 3 → 4 | In love (2996) | 4984 Laurel Wreath | 6000 |
| 4 → 5 | Fall in love (2997) | 4985 Broken Chain | 11000 |
| 5 → 6 | Oath (3041) | 4986 Sea Conch Shell | 17000 |
| 6 → 7 | Happiness (3042) | 4987 Holy Grail | 26000 |
| 7 → 8 | Selfless (3043) | 4988 Broken Silver Arrow | 35000 |
| 8 → 9 | Guard (3044) | 4989 Seal Of Honor | 46000 |
| 9 | — | — | 999999999 (tope) |

- La tabla se carga en FUN_006b85e0 (level.xml, `exp1..exp14`, 0x970 bytes por columna). El cliente lee `DAT_00a8b808[nivel·8]` = columna 9 (`exp10` = 愛情), fila nivel+1.
- [INF] La subida pide puntos ≥ umbral y el objeto. Lo comprueba el servidor (cadenas 3008 "%sx%s is required to upgrade!", 3011, 3016, 3009, 3022, 3060).

### 1.4 S→C op 112 (0x70): ack del diario (FUN_005ba8f0)
`[u16 op]…[u16 cód@6][char nombre@8][u32 valor@0x19]`. Con cód ≥ 90 sale "Ack errcode = %d"; la entrada 90 de la tabla (2978) es inalcanzable.

| cód | efecto |
|---|---|
| 0, 1 | 2982 "The other party is not online." |
| 2 | 2979 "%s is already being invited by others." |
| 3 / 4 | 2980 / 2981 (mi diario está lleno / el suyo) |
| 5 | 2983 "Waiting for %s's response..." |
| 6 | abre la invitación 59821 con 2984 |
| 7 | "%s has been added…". El texto depende de `valor`: < 11 → 2999, < 26 → 3000, < 41 → 3001, < 46 → 3002, ≥ 46 → 3003 [INF: favor o afinidad inicial que fija el servidor] |
| 8 | 3061 "%s sent you a good guy card..." (rechazo) |
| 9 | 2987 "You are already in %s's love diary." |
| 11 | 2985 "Separation is not the end, but another beginning." |
| 12 | 3004 el favor bajó `valor` |
| 13 | 3005 "Can only be used on objects in the love diary." |
| 14 | 3006 el favor subió `valor` |
| 15 | 3010 "…improved from "%s" to "%s"!" (nombres de nivel `valor`−1 → `valor`, módulo 100) |
| 16 | Lua `CreateMarryWnd()` → 59850 [INF: tras la acción NPC 58 con éxito] |
| 17 | 3023 "Married partners cannot directly say goodbye" (no se puede romper con el cónyuge) |
| 18 | Lua `CreateMarryAskWnd(nombre)` → 59870 (le llega a la otra persona) |
| 19 | 3039 "Only people of the opposite sex can be invited to join the love diary." |

**Cónyuge:** G+0x26234 = charId del cónyuge (0 = soltero).
- op 105 (0x69, FUN_005ba500) lo pone desde u32@6;
- op 107 (0x6b, FUN_005ba540) desde u32@2;
- op 108 (0x6c, FUN_005ba570) lo borra;
- op 106 es un stub.

Usos de G+0x26234:
- Tooltip de objetos con flag 0x100000 **限定結婚** (FUN_0060a1e0): 3050 "Only available for marriage", en rojo si G+0x26234 == 0. Son los anillos 4996 "Eternity Wedding Band" y 4997 "Love Diamond Ring" (accesorio nv 80, 耐久 100, 常駐法術 6417/6418, no comerciables) y las tarjetas de favor 4927-4932/4976-4981 (使用公式 42, hechizos 6366-6371).
- Canal Lover (habla 5): sin cónyuge sale 1843 "You are not married yet.". Con cónyuge envía **C→S 0x126** `[u16][u16 len][…][u8 0x0d@6][u32 charIdCónyuge@7][texto@0xf, ≤ 0x78]`. Al recibir chat de tipo 13 sale 1846 "Your partner %s is online~"; el formato de canal es 1845 `[mate]`.
- FUN_005faa60 (ventana 24250, 948 "Do you want to accept %s's summons…", respuestas `netcommand(24, 1|0)` = C→S 0x16 `[u8 24][u32 1|0]`) solo actúa con cónyuge. No se le encontró llamador directo [INF: la invocación de pareja, objeto 4969 "Love Call"].

No hay título de pareja sobre la cabeza: no aparece ninguna cadena ni código que dibuje el nombre del cónyuge en el personaje.

### 1.5 Grabado del diamante (antes de la boda)
- 4990 "Oath Carving Knife" (`動態資料1` = 1) se usa sobre el objeto **4993 "Aikola: Diamond"**. Modo de cursor 0x24 en FUN_005097b0, comprobado por FUN_006bae80(param1 == 1 && destino == 0x1381):
  - si no aplica, sale 3034 "Unable to annotate this item";
  - si ya está grabado (registro en memoria +0x1f0 ≠ 0), sale 3035;
  - si no, abre **58851** "Please enter the words you want to engrave:" (MEDIT de 48 caracteres).
- `OnWriteToItemOk` → `writingcomment` (FUN_0050d840) → **C→S 0x53**, 262 bytes: `[u16 0x53][u16 slotCuchillo@2][u16 slotDiamante@4][char texto[255]@6][u8 0]`.
- El texto grabado sale en el tooltip del objeto como `/c$9%s/c*` (puntero en registro +0x1f0, texto en +0x14).
- [INF] El servidor lo copia al anillo de la pareja al casarse (descripción de 4993).

### 1.6 Guion NPC (acción 58 EVENT_ACT_MARRY, mapa 106 "Aegean Sea"; el 996 es una copia)
eventdef: `EVENT_ACT_MARRY 58` con parámetro "婚禮動作" (ComboMarry; el corpus no trae los valores). `EVENT_COND_MARRY 35` = está casado. `EVENT_COND_MAX_LOVER_RANK 68` = [comparar, nivel] sobre el nivel de amor más alto. `EVENT_COND_MEMORIALDAY 69` = aniversario. Los triggers se evalúan en orden y el primero que se cumple salta a su 成立.
- **Diálogo 1000001** "(marry)", sin baile, **58[0]**. Antes se comprueba:
  - SEX == 0 (mujer) → 5710 "The man needs to propose to the woman";
  - MARRY → 5709 "You are already married.";
  - BAGITEM 4993 > 1 → 5900 "Both parties only need to prepare one Akara diamond each";
  - 4993 == 0 y 4994 == 0 → 5685 (falta la Engagement Stone);
  - MAX_LOVER_RANK ≤ 3 → 5899 "Your favorability… still needs to be strengthened!".
- **1000002** "(Wedding and post-wedding dance)" → **58[1]**. Las mismas comprobaciones; el cuarto trigger añade 4995 == 0 (4995 "Ball Butler Calling Book").
- **1000058/1000061** divorcio → **58[2]**:
  - sin 4948 "Divorce Certificate" → 5868;
  - no casado → 5881;
  - texto 5869: el cónyuge se borra del diario, se pierden el favor y las recompensas y el anillo deja de servir. Según 4948, no hace falta el consentimiento del otro.
- **1000151** repetir boda y baile sin grabar de nuevo → **58[3]**: no casado → 5903; sin 4995 → 5902; con 4993 → 5909.
- **1000156** repetir boda y baile regrabando → **58[3]**: no casado → 5903; sin 4995 → 5902; 4993 > 1 → 5900; 4993 == 0 → 5908. [INF] El servidor distingue las dos ramas por la presencia del diamante.

Objetos de la boda, según sus descripciones:
- 4993 Aikola Diamond: uno por cada contrayente; se descompone en 45 fragmentos.
- 4994 Engagement Stone: "only the man can prepare it".
- 4995 Ball Butler Calling Book: el baile da a los invitados +20 % de exp y de exp de habilidad durante media hora y a los novios el doble durante 2 h, hasta ×2.5 según asistentes. Hechizo 6394 "Wedding blessings".

### 1.7 Lo que decide el servidor (desconocido)
- Toda la lógica: invitar, aceptar o rechazar, y las comprobaciones de sexo (3039), cupo (5), en línea y "ya está".
- Cuánto favor dan regalos o mazmorras en grupo (3062/3063 son topes diarios) y su valor numérico.
- La caída de −20 tras 2 días sin cuidar al otro (3047): la cifra está en el texto, el mecanismo es del servidor.
- El `valor` del código 7.
- El consumo de objetos en boda y divorcio. Los textos 3017-3033, 3072/3073 y 1818-1848 no se referencian en el cliente: los envía el servidor.
- La ceremonia (diálogos del sacerdote, distancia 1836/1991) y la entrega de anillos y buffs: 6399/6400 "Guardian Angel: …" solo con la pareja en línea, 3326 "Cupid's Guardian" anula la penalización de durabilidad al morir, 3327, 3328.
- El comportamiento real de cada parámetro de la acción 58, y si la novia también tiene que hablar con el NPC.

---

## 2. Durabilidad (耐久) y reparación

Base ya documentada en `notas_reforzar.md` §0-§1 (registro, S→C op 80/111, C→S 0x3B/0x3C, cupones). Aquí se amplía y se verifica.

### 2.1 Datos
- Plantilla: `dur` (耐久) = **+0x118**, columna 0x46 del cargador FUN_006a4d10; `break` (耐久破壞) = +0x114, sin valores en el item.xml de update22.
- Registro: **+0x2c u16** durabilidad actual; **+0x2e i32** delta del máximo [INF: negativo = máximo perdido].
- En memoria: **+0x74 u16 base**. FUN_00497880 copia `dur` a +0x2c y a +0x74 al crear. FUN_004978d0 suma el verde de tipo 43 (`0x2b`) **solo si la base ≠ 0**.
- **máx = max(0, base + delta)** (FUN_00497a30).
- Nadie más escribe +0x2c en el cliente: ni una resta ni un paquete parcial. **El cliente nunca calcula desgaste.** Cada cambio llega con el registro entero (op 27/28).

### 2.2 Qué muestra
- **Tooltip** (FUN_006061c0, solo si `flag & 0x81ff` y `dur` > 0), con la cadena 2269 "Durability %d /":
  1. la actual;
  2. el máximo en verde `/c#00FF00` si > `dur` de la plantilla, en rojo `/c#FF0000` si <, normal si es igual;
  3. si (base − `dur`) ≠ 0 o delta ≠ 0: `(dur` + el verde 43 en verde `+N` + el delta en verde `+N` o rojo `-N` + `)`;
  4. **con actual == 0 toda la línea va en rojo** (cadena 1602 `/C#FF0000%s/C*`, FUN_0060bf20).

  Ejemplo: `Durability 0 /95(100-5)` en rojo.
- **Icono de casilla equipada** (FUN_0060ff30; casillas 1-12 y 0x2ab-0x2ac), con base ≠ 0:
  - tinte **rojo** (255,0,0,100) si máx == 0 o actual == 0;
  - **amarillo** (225,225,0,100) si `actual·100/máx ≤ 9`;
  - si no, sin tinte.

  Guarda el aviso en +0xd7 y llama a `setui_update(24)`.
- **Barra de comandos** (FUN_00628b40(1), WND_COMMAND control 124): el icono pasa de 0x7c a **0xcb35** si alguna pieza de 1-12 o 0x2ab-0x2ac tiene `actual·100/máx < 10`.
- **Robot**: la condición 0x17d (FUN_004e4240) es verdadera si el arma (casilla 3) está a 0 o si hay ≥ 2 piezas más a 0. Solo cuentan las piezas con `flag & 0x81ff` y `dur` > 0. [INF] El guion de auto-juego la usa para volver a reparar; `repairall` lo usa con AS_INT_REPAIR_DISCOUNT.
- **A 0 de durabilidad**, la única regla de juego que aplica el cliente es que **la pieza no cuenta para el set** (§4.3: `dur == 0` o actual ≠ 0). [INF] Que las stats se anulen lo decide el servidor: el cliente no recalcula stats de personaje con la durabilidad.

### 2.3 Reparación (ventana 2900, CWndRepairList 2901)
- Acción NPC **28 EVENT_ACT_OPEN_REPAIR** (33 guiones). eventdef: parámetro "修理費用" (ComboRepair). Vale 1 solo en el mapa 445.
- El servidor contesta con S→C op 80 `[u16][u8 gratis@2]` (FUN_005a6570); op 111 la cierra.
- Lista (FUN_00635c90): las casillas 0x16-0x2e, 0x2f-0xdd, 1-12 y 0x2ab-0x2ac con actual < máx. **Coste por fila**, verificado en el ensamblador de 0x635f93:

  `coste = max(1, ftol( (máx − actual) / base × price × 0.1 ))`

  - `price` = plantilla +0x144;
  - `base` = u16 +0x74;
  - 0.1 es el double @0x843310 = 0.10000000149011612 (un float 0.1 ampliado). Puede cambiar el truncado en casos límite.
  - Si es gratis, coste = 0.
  - El total va en 2904 y el oro del jugador en 2903. El tooltip de fila es 398 "Repair fee: %d".
- **C→S 0x3B** (`repairone`, FUN_005d2d50): `[u16 0x3b][u64 UID@2][u8 desc@10]`, la fila seleccionada. **C→S 0x3C** (`repairall` "Repair current equipment", FUN_005d2ee0): `[u16 0x3c][u8 desc@2]`. Los dos exigen que la lista no esté vacía.
  - desc = 50/30/10 según el índice 0/1/2 de la radio 59001-59003, si la casilla 59000 está marcada. El appdata 5/7/9 de los botones no se usa.
  - El cliente no aplica el descuento ni sabe qué incluye "repair all": lo decide el servidor [INF].

### 2.4 Lo que decide el servidor (desconocido)
- **Cuánto se gasta y cuándo** (golpes dados o recibidos, muerte, recolección). Ningún fichero del cliente da el ritmo de combate ni de muerte.
- Lo único en datos es `material.xml dura_dmg` (耐久破壞 de recolección): 1 en 91 recursos y 0 en 16 [INF: puntos por recolección]. Y el verde de tipo 42 "Durable damage" (2364), cuyo efecto no está en el cliente.
- Los avisos 916 "%s durability is less than %s%%!" (el umbral lo manda el servidor) y 917 "%s has been damaged!".
- La penalización al morir (3326 la anula), el efecto en las stats con 0, el requisito de nivel 2356, la aplicación del cupón y la recuperación del delta máximo (修理鎚, 使用公式 21).

---

## 3. Duración de objetos 持續時間 vs. validez del mall

### 3.1 Dónde están los campos
- **item.xml `time` = 持續時間** (cabecera `_data1_12646`), en minutos → **plantilla +0x138** (`local_18[0x4e]` en FUN_006a4d10). En update22 la tienen 1669 objetos: 1440×375, 43200×236, 10080×199, 4320×139, 60×116…; 513 son 隱藏 y 274 紙娃娃.
- **Registro +0x32 u32 = instante de vencimiento** (unix del servidor), +0x33 en la entrada del paquete. **0 = sin vencimiento.** Solo lo fija el servidor.
- Reloj: S→C **op 94 (0x5E)** `[u16][u32 horaServidor@2]` (FUN_005a8f30) → `DAT_0092704c = servidor − local`.
- **Restante = +0x32 − (ahora_local + DAT_0092704c)**, con mínimo 0 (FUN_005618b0).
- **mall.xml** (FUN_006acdf0): entrada +0x1c = `time_limit` (有效期限, minutos) y entrada +4 `flag` bit **0x8 = 立即計時**. El servidor puede sobrescribir la tabla con S→C op 96 (0x60, `__SERVERMALL`).

### 3.2 Qué muestra
- **Tooltip de objeto** (FUN_0060b1f0, dentro de FUN_0060ca20): si +0x32 ≠ 0, sale 633 **"Expires in %s"**, con el restante formateado por FUN_006019c0: `"%d days"` (629) + `"%d hours"` + `"%d minutes"` + `"%d seconds"`, sin las partes a 0 y sin separador; con ≤ 0 sale "0 seconds". **Con +0x32 == 0 no sale nada**, aunque la plantilla tenga 持續時間.
- Casillas ocultas (privilegios 0x11b-0x124 en el tooltip del icono de estado FUN_005f7f90; misión 0xde-0x119 y 0x26f-0x2aa, y la tarjeta de puesto 0x125, en el volcado FUN_00635730): "Expires in %s" o, si +0x32 == 0, **919 "Permanent use"**.
- **"Time-sensitive" = +0x32 ≠ 0**, no la plantilla. El tooltip de runas (FUN_0060ca20 @0x60def8):
  - categoría 46 紙娃娃: 3631 "Can be exchanged for runic experience (non time sensitive)" si +0x32 == 0 y `sacrifice` ≠ −1; si no, 3634;
  - resto: 3630 si +0x32 == 0 y `sacrifice` > 0; si no, 3633.
  - El sistema de runas los rechaza (3632).
- **Casilla 10** (FUN_005900e0, HUD; [INF] máquina o montura): barra de restante = FUN_005618b0(+0x32) sobre un total de **plantilla.time × 60 + 60 s**, con cuenta atrás local entre refrescos (G+0x26860..0x26870). Es el único sitio donde el cliente lee 持續時間.

### 3.3 Cuándo arranca la cuenta (lo decide el servidor)
El cliente solo recibe +0x32 ya fijado y no tiene ninguna regla de "al equipar" ni "al conectar". Indicios:
- 9462/9463 "Temple Stone" (持續時間 20): "Props can only exist for 20 minutes", y el NPC dice "within 20 minutes after you get it" → **al obtenerlo**.
- Los marcadores diarios ocultos 4998/4999 (1440) y las tarjetas de puesto ocultas (1440/10080/43200) solo tienen sentido contando desde la obtención.
- La "+60 s" de la barra de la casilla 10 sugiere que el servidor fija `+0x32 = inicio + time·60 + 60` [INF].
- Para la ropa (紙娃娃) no hay ningún indicio de "desde que se equipa": item.xml no tiene un flag que lo distinga. [INF] Se usa "desde la obtención".

**Diferencia con el mall**: 有效期限 + 立即計時 es una propiedad de la *oferta* (minutos y "empieza al comprar"). 持續時間 es de la *plantilla* y vale venga de donde venga. En update22 solo coinciden 3 entradas (6872-6874 "Monster Breath", con los mismos minutos) y todas las ofertas con 有效期限 tienen 立即計時. [INF] Una oferta con 有效期限 y sin 立即計時 contaría al usarla o equiparla, pero no hay ningún ejemplo en los datos. En ambos casos lo que ve el cliente es lo mismo: +0x32.

### 3.4 Desconocido (servidor)
El momento de inicio real, qué pasa al llegar a 0 (borrar o desactivar; el cliente no tiene ni mensaje ni acción propia) y si la cuenta corre desconectado. Según el corpus: no hay cadena "ha caducado" para objetos, solo 2007 para cajas fuertes.

---

## 4. Sets de equipo (itemset.xml / 套裝定義檔)

### 4.1 Columnas y carga (FUN_006afe90, estructura de 0x48 bytes, tabla DAT_013b4934[1..1000])
`[0]` nombre (id de cadena); `[1..9]` piezas `head, body, mainhand, offhand, hands, feet, back, trinket1, trinket2` (頭部 身體 主手 副手 手部 腳部 背部 飾品1 飾品2); `[10..17]` bonos `two..nine` (兩樣…九樣).
- Al cargar, cada pieza recibe **plantilla +0x184 = id de set**.
- update22 tiene 471 sets. Columnas de bono usadas: 兩樣 420, 三樣 388, 四樣 405, 五樣 118, ninguna más allá. Por número de piezas: 4 → 243, 5 → 126, 6 → 48, 2 → 29, 3 → 22, 7 → 2.

### 4.2 Los bonos son objetos de item.xml (corrección a REMAO)
- FUN_0060b3a0 resuelve cada bono con **DAT_013b48bc (la tabla de item.xml)**. Los 530 ids distintos existen todos en update22 como objetos con prefijo **"Set effect:"** (`原型介面` 70000, marcados 頭部裝備).
  - Ejemplos: 6001 "HP 1" hp 39 (最大值), 6011 "MP 1" mp 34, 6021 "AP 1" atk_avg 28, 6041 "DF 1" def 1, 6051 "MA 1" matk 28.
  - 224 llevan **常駐法術 + 觸發方式 + 施展機率 (+ 最短觸發間隔)**. Ejemplo: 29284 "Angel's Thunder", 攻擊觸發, 2 %, hechizo 23485. Por disparo: 使用裝備觸發 61, 受擊 59, 攻擊 56… 192 de los 198 hechizos existen en `hechizos` (faltan 13225, 13226, 13231, 15438, 15443, 15444).
- La nota de REMAO ("apunta a hechizos que no son los bonos") buscó esos ids en magic.xml: magic 6001 es "Spider Trap I activated". **El dato correcto está en item.xml**: los bonos se derivan enteros de los ficheros del cliente.

### 4.3 Tooltip (dentro de FUN_0060ca20, solo para piezas con `flag & 0x81ff` y +0x184 ≠ 0)
1. **FUN_0060b7d0**: línea en blanco y 1600 `"/C#FFFFFF%s ( %d / %d )"` = nombre del set, piezas puestas y total de piezas (columnas 1-9 no nulas).
2. **FUN_0060bbb0**: cada pieza del set. Si está puesta (FUN_0060be20 busca en las casillas 1-9 y 0x2ab-0x2ac el mismo id con el mismo set) va en 1601 `"/C#FFDD01%s%s"` (amarillo, prefijo + nombre); si no, `"%s%s"` sin color. Si falta la plantilla, "Unknow Item".
3. **FUN_0060b3a0**: para k = 0..7 con bono: una línea en blanco (solo antes del primero), la cabecera `"%d%s"` con k+2 y 2444 "Pieces bonus:", en **naranja `/c#e09000` si piezas ≥ k+2** y en **gris `/c#808080`** si no. Después, las stats del objeto bono con los mismos generadores del tooltip normal (FUN_00602db0, FUN_00604760 y FUN_006064d0 para el hechizo).

**Cuenta de piezas** (la misma en FUN_0060b3a0 y FUN_0060b7d0): casillas 1-9 con plantilla.+0x184 == set y (`dur == 0` o actual ≠ 0, así que **una pieza rota no cuenta**).
- Casillas 8 y 9 (accesorios) suman como máximo 1 entre las dos.
- Casillas 3 y 4 (arma y mano izquierda) solo suman si el id es distinto del anterior: dos armas iguales cuentan como una.
- Si no se contó ningún accesorio, también vale uno de las casillas 0x2ab-0x2ac (máximo 1).

### 4.4 Lo que decide el servidor
La aplicación real de los bonos a las stats y de los procs: [INF] las stats del personaje vienen del servidor. Cuántas piezas activan cada bono sigue la regla del tooltip (k+2), y [INF] el servidor usa la misma. Queda por ver si el servidor cuenta piezas rotas o repetidas igual que el cliente.
