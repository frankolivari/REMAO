# MAO: Runas / sacrificio de equipo (符石, ventana 62000) y Esencia de disfraces / "ruleta" de cristalización (裝扮晶焠, ventana 66500), lado cliente

Fuentes:
- `decomp.c` y desensamblado de `bao.dat` (direcciones FUN_xxxxxxxx).
- Bindings Lua: tabla 0x846aa0..0x846ae8 (runas) y 0x847150..0x8471b8 (disfraces).
- `mao_luas/txt/rune.txt` y `clothesresolve.txt`.
- `ui_v4.json` y `ui_v5.json`. Este último tiene la clave `plantillas` con las plantillas `derive` que faltan en ui_v4.
- Corpus `wnd08`/`wndtext08`, `runerule`, `runedrop`, `clothesrule`, `item`, `setting__eventdef`.
- `mao_test/content.db`: tablas `textos` (string/msg) y `guiones`.

Convenciones:
- [INF] marca una inferencia.
- Los offsets de paquete cuentan desde el inicio del paquete, con el opcode u16 en +0.
- `netcommand(a,b)` (FUN_005c7680) = **C→S 0x16 `[u16 0x16][u8 a][u32 b]`** (7 B).
- `netcommand2(a,b,c)` (FUN_005c7700) = **C→S 0x2F `[u16 0x2f][u8 a][u32 b][u32 c]`** (11 B).
- "jugador" = objeto devuelto por `FUN_004f33e0(...+0x2b98)` (mi personaje).

---

## 0. Resumen

**Los dos sistemas están compilados, cargados y funcionan en el cliente MAO, pero los datos de MAO no tienen ninguna forma normal de abrirlos.**

- **Sin condiciones de compilación.** Ningún `game.isdef` los condiciona. La única comprobación es `game.isdef('__ENG')` en rune.txt, que bajaría MAX_RUNE_PAGE de 13 a 4, y `__ENG` **no está** en la lista de FUN_0052e7b0. Por tanto MAX_RUNE_PAGE = **13**.
- **Datos cargados al arrancar.** El cargador maestro FUN_006b8730 lee `runerule` (FUN_006a8100), `runedrop` (FUN_006a8630) y `clothesrule` (FUN_006a8aa0) siempre. Las tablas son DAT_013b48e4 [1..25], DAT_013b48ec [1..199] y DAT_013b48f4 [0..22].
- **Ningún guion de NPC usa las acciones 122 ni 126.**
  - Revisados los 375 guiones de `guiones` (19.883 `<動作>`): ni `EVENT_ACT_OPEN_EQ_SACRIFICE` (122, "打開裝備獻祭介面") ni `EVENT_ACT_OPEN_CLOTHES_WND` (126, "打開裝扮晶焠介面").
  - Los diálogos de NPC que los explican existen en `msg` 6169-6191 y 6201-6215 (p. ej. 6179 "I want to open the rune stone making table.", 6215 "Open the makeup essentials console."). Ningún guion los referencia.
  - [INF] Sistemas heredados de la versión taiwanesa, sin punto de entrada en MAO.
- **No hay botón de menú ni tecla rápida** para ninguno de los dos.
- **Formas de abrirlos que sí existen:**
  - Runas: comando de chat **`/rune`**, solo GM (`jugador+0x228 & 0x80000000`; FUN_00556300 llama a `CreateRuneMainWnd`). También al recibir **S→C op 378 (0x17a)**.
  - Disfraces: solo al recibir **S→C op 386 (0x182)**.
  - [INF] El servidor original enviaba 378 / 386 como respuesta a las acciones de NPC 122 / 126.

---

## 1. Runas (符石) y sacrificio de equipo — ventana 62000

### 1.1 Concepto

1. El jugador pone un equipo con refuerzo **+3 o más** en la casilla de sacrificio y pulsa "Runestone production".
2. El servidor destruye el equipo y, con cierta probabilidad, le da una runa.
   - El **tipo** sale de la tabla `runedrop`, fila = campo `sacrifice` (符石對應) del objeto.
   - El **nivel** (página) sale del nivel del objeto.
   - La **calidad** sale del +N.
3. Las runas no son objetos. Son **bits del personaje**.
4. El jugador **equipa** runas (clic derecho) hasta un máximo de casillas que depende del **nivel de "poder rúnico"** (符能等級, "Rune energy level").
5. Ese nivel sube **sacrificando disfraces** (紙娃娃, categoría 46) con el botón "Improve talisman power".

### 1.2 Identificador de runa, calidad y almacenamiento

- **Identificador:** `runeId = (página-1)*25 + tipo`, con tipo 1..25 (fila de runerule) y página 1..16 (1..400).
  - FUN_005b1b50: página = ceil(id/25). FUN_005b1ba0: tipo = id%25 o 25.
  - Etiqueta "Lv" = página×20: Lv20 = objetos de nivel 1-20, Lv40 = 21-40, etc. (msg 6185). La UI solo navega las páginas 1..13 (Lv20..Lv260).
- **Calidad** (2 bits por runa): 0 = no la tiene, 1 = Normal (一般), 2 = Refinada (精練), 3 = Perfecta (完美).
  - Cadenas 3549/3550/3551 "Lv%d Normal/Refined/Perfect Runestone-%s".
  - Calidad según el +N del equipo sacrificado (FUN_00613420): <3 → 0, 3-5 → 1, 6-8 → 2, ≥9 → 3. Coincide con msg 6189.
  - msg 6202: solo se tiene una runa por (página, tipo); la de mayor calidad sustituye a la menor.
- **Página que da un objeto** (FUN_006124b0 / FUN_006133d0): `págIdx = (L%20==0) ? L/20-1 : L/20`, con L = nivel del objeto (plantilla+0x40). El id sale como `págIdx*25 + tipo`.
- **Almacenamiento en el jugador.** Subobjeto en jugador+0x3a30. FUN_005220b0 es `this`-call sobre él (+0x209c ⇒ jugador+0x5acc).

| jugador+ | tipo | contenido |
|---|---|---|
| 0x5acc | u8[100] | bitfield de calidades. Byte `(id-1)/4`, bits `((id-1)%4)*2` (2 bits por runa, ids 1..400) |
| 0x5b3c/0x5b40 | vector<u32> | ids de las runas **equipadas** (inicio/fin) |
| 0x5b48 | u32 | nivel de poder rúnico |
| 0x5b4c | u8 | casillas equipables máximas |
| 0x5b4d | u8 | nº de runas equipadas |
| 0x5b50 | u32 | experiencia de poder rúnico |
| 0x5b54 | i32[19] | suma de estadísticas, **solo para mostrar** (FUN_005b2120; nadie más lo lee) |

### 1.3 Datos

#### `runerule` (25 filas útiles; cargador FUN_006a7c80, registro de 0x34 B)
- Campos: +0 id, +4 name (cadena), +8 icon (原型介面), +0xc/0x14/0x1c/0x24/0x2c ability_type 1..5, +0x10/... ability_value 1..5.
- **ability_value se guarda como float = valor/100.** En MAO todas las filas valen 100, o sea ×1.0.
- Enum de tipos (cabeceras `_update22_26/27`):

| n | atributo | multiplicador | cadena del nombre |
|---|---|---|---|
| 0 | HP最大值 | 20 | 561 "Maximum HP" |
| 1 | 物攻 | 1 | 2129 "Attack" |
| 2 | 物防 | 0,8 | 2114 "Defense" |
| 3 | 精準 (accuracy) | 1 | 2117 "Accuracy" |
| 4 | 格擋 | 1 | 2125 "Block" |
| 5 | 爆擊 | 1 | 2126 "Critical" |
| 6 | (sin uso) | 1 | 2126 |
| 7 | 火焰抗性 | 2 | 2122 "Fire Res" |
| 8 | 雷電抗性 | 2 | 2121 "Lightning Res" |
| 9 | 直接傷害 | 1 | 2266 "Direct Damage" |
| 10 | MP最大值 | 1,5 | 562 "Max MP" |
| 11 | 魔攻 (matk) | 1 | 2115 "Spell" |
| 12 | 魔防 (mdef) | 0,8 | 2116 "Ward" |
| 13 | 靈敏 (agility) | 0,8 | 2118 "Agility" |
| 14 | 體質 | 1,5 | 2119 "Stamina" |
| 15 | 心靈 | 1,5 | 2120 "Soul" |
| 16 | (sin uso) | 1 | 2120 |
| 17 | 寒冰抗性 | 2 | 2123 "Ice Res" |
| 18 | 暗影抗性 | 2 | 2124 "Shadow Res" |

- Los nombres de cadena salen de FUN_00613c30. Los multiplicadores son los doubles de FUN_00613970: 20.0 @0x8420c8, 0.8 @0x84cbe0, 2.0 @0x83b9a8, 1.5 @0x842f28 y 1.0.
- Tabla completa (icono 71035+tipo−1; nombres EN según msg 6186-6188 cuando existen):

| tipo | 符石名稱 | EN | habilidad 1 | habilidad 2 |
|---|---|---|---|---|
|1|力量|Strength|物攻|–|
|2|誕生|Birth|MP最大值|–|
|3|豐收|Harvest|HP最大值|–|
|4|自我|Self|體質|–|
|5|旅途|Journey|心靈|–|
|6|捍衛|Defense|物防|–|
|7|征服|(Conquest)|物攻|火焰抗性|
|8|傳承|(Inheritance)|格擋|MP最大值|
|9|轉變|(Change)|爆擊|HP最大值|
|10|佔有|Possession|暗影抗性|–|
|11|智慧|Wisdom|魔攻|–|
|12|行動|(Action)|物防|雷電抗性|
|13|命運|(Destiny)|直接傷害|–|
|14|實現|(Fulfilment)|靈敏|體質|
|15|停滯|Stasis|寒冰抗性|–|
|16|保護|Protection|魔防|–|
|17|戰勝|(Triumph)|魔攻|寒冰抗性|
|18|靈祕|(Mystery)|魔防|暗影抗性|
|19|禮物|(Gift)|精準|心靈|
|20|歡樂|Joy|雷電抗性|–|
|21|直覺|Intuition|精準|–|
|22|運氣|Luck|靈敏|–|
|23|崩解|Disintegrate|爆擊|–|
|24|壓制|Suppression|格擋|–|
|25|開啟|Open|火焰抗性|–|

- Todas las ability_value = 100.
- Las de dos habilidades (7, 8, 9, 12, 14, 17, 18, 19) son las "raras".
- El tipo 13 命運 no sale en `runedrop`. Su tooltip, cuando no se tiene, muestra 3568 "will automatically open after opening the other 24 runestones on the same page". [INF] El servidor la concede sola al completar los otros 24 tipos de la página.

#### Fórmula de estadísticas (FUN_00613970 y llamadores; lo calcula el cliente para tooltips y estadísticas)
`valor = trunc( trunc(BASE[calidad][pág-1] × MULT[tipo]) × ability_value/100 )`. `trunc` = `_ftol` (FUN_007b6460).

| pág (Lv) | 1 (20) | 2 (40) | 3 (60) | 4 (80) | 5 (100) | 6 (120) | 7 (140) | 8 (160) | 9 (180) | 10 (200) | 11 (220) | 12 (240) | 13 (260) | 14 | 15 | 16 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Normal (1) | 11 | 15 | 23 | 27 | 30 | 33 | 35 | 38 | 40 | 42 | 44 | 46 | 49 | 52 | 55 | 58 |
| Refinada (2) | 54 | 76 | 116 | 134 | 150 | 164 | 177 | 190 | 201 | 212 | 222 | 232 | 244 | 256 | 268 | 280 |
| Perfecta (3) | 107 | 152 | 232 | 268 | 300 | 329 | 355 | 379 | 402 | 424 | 445 | 465 | 489 | 513 | 537 | 561 |

Ejemplos:
- Lv20 Normal Fuerza = 11 物攻.
- Lv260 Perfecta Cosecha = 489×20 = 9780 HP.
- Lv260 Perfecta Defensa = trunc(489×0,8) = 391 物防.

[INF] El cliente **no aplica** estas estadísticas al personaje: jugador+0x5b54 solo se pinta en la ventana. Los atributos reales llegan del servidor por los paquetes normales de atributos, así que el servidor debe aplicar la misma fórmula.

#### `runedrop` (64 filas; cargador FUN_006a8270, registro de 0x2c B)
- Campos: +0 id, +4/+8 rule_type/probability, +0xc/+0x10 rule2, ... hasta rule5.
- Fila = `sacrifice` (符石對應) del objeto (1..199). En MAO solo se usan rule y rule2.
- Probabilidad de fallo mostrada = `100 − Σ prob` (rule1..rule5).
- Grupos (según el color 顏色 de los objetos que apuntan a cada fila):

| filas | equipo | regla |
|---|---|---|
| 1-16 | blanco (1362 obj.) | tipo común 10 % (fallo 90 %) |
| 17-32 | azul (1483) + algún amarillo | común 40 % (fallo 60 %) |
| 33-48 | amarillo (2208) | común 80 % + rara 20 % (fallo 0) |
| 49-64 | amarillo (663, otro subconjunto) | común 20 % + rara 80 % (fallo 0) |

- Posición dentro del grupo r = (fila−1)%16+1 → tipo común / tipo raro (rare solo en los grupos 33-64). Categorías según los objetos de item.xml:

| r | categoría de equipo | común | rara |
|---|---|---|---|
|1|劍/斧/錘/槍/大劍/大斧/大鎚|1 力量|7 征服|
|2|飾品|2 誕生|8 傳承|
|3|座騎, 徽章|3 豐收|9 轉變|
|4|頭飾 (guerrero/cazador)|4 自我|14 實現|
|5|頭飾 (mago/...)|5 旅途|19 禮物|
|6|衣服 (guerrero/cazador)|6 捍衛|12 行動|
|7|鞋子 (mago/sacerdote)|10 佔有|18 靈祕|
|8|杖, 法器|11 智慧|17 戰勝|
|9|手套 (mago)|15 停滯|17 戰勝|
|10|衣服 (mago)|16 保護|18 靈祕|
|11|鞋子 (guerrero)|20 歡樂|12 行動|
|12|弓箭, 彈弓|21 直覺|19 禮物|
|13|披風|22 運氣|14 實現|
|14|匕首, 拳套|23 崩解|9 轉變|
|15|盾|24 壓制|8 傳承|
|16|手套 (guerrero)|25 開啟|7 征服|

- Coincide con msg 6184 y 6186-6188.
- `sacrifice = -1`: 191 objetos (173 son disfraces).
- **Ausente (0)**: valor por defecto de la plantilla (memset 0 en FUN_006a4d10). Lo tienen casi todos los disfraces.

#### Campos de item.xml implicados (plantilla en FUN_006a4d10)
- **+0x198 `sacrifice` (符石對應)**, entero:
  - Equipo: fila de runedrop. 0 = no sirve (3535).
  - Disfraz: −1 = no sirve. Cualquier otro valor (normalmente 0) = sirve.
- **+0x1ac `clothespower` (晶能上限)** = "límite de energía cristalina" del disfraz: 250/350/450/550/650/1100 (y 300-740 en algunos). [INF] Es el tope de puntos que se pueden incrustar (ver §2). El cliente no lo lee en ningún sitio.
- Registro de objeto: +0x6b u8 = refuerzo +N; u32 en +0x32 (≠0 → objeto con caducidad [INF]).
- Tooltip de objeto (FUN_0060ca20, 0x60def3):
  - Disfraz (cat. 46): si +0x32==0 y sacrifice≠−1 → 3631 "Can be exchanged for runic experience (non time sensitive)"; si no → 3634.
  - Resto: si +0x32==0 y sacrifice>0 → 3630 "Can turn to runestone after 3x"; si no → 3633 "Cannot be made into runestones".
- Experiencia rúnica por disfraz (FUN_006124b0, flags de la plantilla +0x18), igual que msg 6191:

| flag | parte | exp |
|---|---|---|
| 0x20 | pies | 1 |
| 0x02 | cuerpo | 3 |
| 0x04/0x08 | arma | 7 |
| 0x40 | espalda | 10 |
| resto | — | 2 |

#### Tabla de experiencia de poder rúnico (FUN_005b1e20; máximo de la barra según el nivel actual)
Nivel 0..25 → 0, 5, 8, 13, 20, 29, 40, 53, 68, 85, 104, 125, 148, 173, 200, 229, 312, 396, 487, 587, 694, 810, 935, 1068, 1211, 1363. Nivel ≥26 → 0.
- [INF] El nivel máximo es 25 (3583 "The level of Fu energy has reached the upper limit.", que envía el servidor).
- La relación nivel → casillas equipables **no está en el cliente**. La envía el servidor (u8 jugador+0x5b4c).

### 1.4 Ventana 62000 "Runestone system" (515×535; `CreateRuneMainWnd`)

Al crearla:
- La centra con desplazamiento −100.
- `setcheck(62001/62002,false)` y `setdrop(62013, DROP_TYPE_ITEM)`.
- `game.setui_update(43)`: el caso 43 del despachador de ui_update FUN_00549c50 llama a FUN_006124b0(0x206), que refresca la casilla y el panel de información.
- WND_RUNE_PAGE=1, `game.updaterune(1)`, `game.updateequiprunewnd()`.

| id | qué es | comportamiento |
|---|---|---|
| 62008 | MSTATIC 205×180 (arriba a la izq.) | Panel dinámico (FUN_006124b0). Sin objeto: 3536 (reglas). Con disfraz: 3537 "%d points of experience" con la exp de la tabla de flags. Con equipo: vista previa (abajo). |
| 62013 | casilla de sacrificio | `OnDrop=OnDropSacrificeItem`, `OnDrag=OnDragCharItem`. Muestra el objeto del **slot virtual 0x206** (FUN_00610650; mapeo control 62013 ↔ slot 0x206 en FUN_00508a20). Tooltip de objeto normal (FUN_005f60b0). |
| 62001 | botón "Runestone production" (icono 57704) | `OnClickSacrificeStart`. Activado solo si hay objeto y **no** es disfraz. |
| 62002 | botón "Improve talisman power" (57702) | `OnClickSacrificeStart`. Activado solo si el objeto es disfraz (cat. 46). |
| 62009 | "Runestone level" | etiqueta |
| 62003 | número | página×20 |
| 62004/62005/62006/62007 | ⏮ ◀ ▶ ⏭ | `ChangeRuneMainPage`: 1 / −1 / +1 / MAX(13), con tope 1..13. Llama a `updateequiprunewnd` y `updaterune(pág)`. |
| 62014..62038 | rejilla 5×5 (plantilla 62101: botón, `OnCommandEx=OnClickRune`, wsDrag) | Tipo 1..25 de la página actual. appdata (+0xd0) = runeId. Icono = `icon` de runerule (igual en todas las páginas). Sin la runa: desactivado (FUN_0065e750(0)). Calidad 2 → icono superpuesto 0x11193 (70035); calidad 3 → 0x11195 (70037). |
| 62058..62082 | marcas (plantilla 62102, icono 60091, transparentes) | Visibles si esa runa de la página está equipada (FUN_005b2b50). |
| 62039 / 62040 | "Rune energy level" / número | nivel (jugador+0x5b48) |
| 62046 | barra de progreso | exp (jugador+0x5b50) / tabla[nivel] |
| 62041 / 62042 | "Runestones in equipment" / "n/m" | equipadas / máximo (+0x5b4d / +0x5b4c) |
| 62052..62056 | 5 filas de runas equipadas (`OnCommandEx=OnClickRune`) | Texto 3548+calidad, es decir 3549-3551 "Lv%d <calidad> Runestone-%s" con pág×20 y nombre. appdata = runeId. |
| 62057 | scrollbar (`OnScroll=OnScrollEquipRuneInfo`) | Visible si hay ≥6 equipadas, rango 0..n−5. |
| 62083 | "Ability statistics" | etiqueta |
| 62043 / 62084 | dos columnas MSTATIC | `"%s:%d"` por cada atributo con suma >0, alternando izquierda/derecha. Página 1: los 10 primeros. Página 2: desde el 11.º. |
| 62047 | botón "Switch statistics pagination" | Solo si hay ≥11 atributos no nulos. Alterna WND_RUNE_STATIC_PAGE 1↔2 (icono 33511/105) y llama a `updaterunestatic`. |
| 62048 | popup de confirmación (creado por el exe en ratón−(75,100)) | 62049 "Are you sure you want to sacrifice this item?" (wndtext; ui_v4 dice "consume"). 62050 OK → `OnClickSacrifice_Ok`. 62051 → `OnClickSacrifice_Cancel`. |

**Tooltips de las runas** (FUN_005f5490 → FUN_00612d20), registrados para 62014..62038 y 62052..62057:
- Tres bloques, uno por calidad (Normal/Refinada/Perfecta). Cada uno lleva `"Lv%d <calidad> Runestone-%s"` + `"Add %s"` (3534) con `"Atributo valor[,Atributo valor]"`.
- El bloque de la calidad que se tiene va en 3565 (`/c$8`, resaltado). Los demás van en 3566 (gris).
- Al final:
  - Sin la runa y tipo 13 → 3568.
  - Con la runa en la rejilla → 3567 "right click to equip or remove".
  - Con la runa en las filas de equipadas → 3533 "Right click to remove".

**Vista previa de producción** (FUN_006124b0, equipo en 0x206):
1. 3571 "may produce:".
2. Si fallo>0: 3531 `"%d%% failed to create"`.
3. Por cada regla 1 y 2 con prob>0: 3532 `"%d%% Lv%d <calidad> Runestone-%s"`.
   - Nivel = nivel del objeto redondeado al múltiplo de 20; calidad según +N.
   - Si ya tiene esa runa en calidad 3, o `+N/3 ≤ calidad actual`, añade 3584 "(can still be crafted but the strength cannot be increased)".
   - Después 3534 "Add …" con las estadísticas.

**Código muerto.** Funciones Lua y bindings que nada usa:
- `OnDragRune`/`game.dragrune` (FUN_00521ec0): la plantilla 62101 tiene wsDrag pero no OnDrag.
- `OnDropRune`/`game.droprune` (FUN_005222b0) y `OnClearEqRune`/`game.cleareqrune` (FUN_005221f0): apuntan a una ventana "WND_RUNE_EQIP_WND" con controles 62301+n, que no existe.
- `OnChangeRunePage` y `OnRemoveEquipRune` (vacía).

### 1.5 Flujo del jugador

1. Abre la ventana (en MAO: GM `/rune` u op 378 del servidor).
2. Arrastra un objeto de la **bolsa** (slots 0x16..0xdd) a 62013. `game.dropsacrificeitem` (FUN_00521c40):
   - Disfraz (cat. 46) con sacrifice≠−1 → **C→S 0x2F `[0x31][u32 slotBolsa][u32 0x206]`** (mover al slot virtual).
   - Si no, sacrifice==0 → mensaje 3535 (canal 7).
   - Si no, +N<3 → 3529.
   - Si no → 0x2F `[0x31][slot][0x206]`.
   - [INF] El servidor responde con op 28 (alta o cambio del objeto en el slot 0x206). El caso 43 de ui_update refresca la ventana.
3. Pulsa 62001 o 62002 → `clicksacrificeStart` abre el popup 62048 (si no existe ya).
4. OK → `game.startsacrifice()` (FUN_005182d0):
   - Si no hay objeto en 0x206 → mensaje 3538 (literal en el cliente, aunque la cadena hable del nivel).
   - Si lo hay → **C→S 0x16 `[0x57][u32 0]`**.
5. El servidor decide el resultado. [INF] Destruye el objeto (op 28) y actualiza el bitfield (op 30 idx 100) o la exp/nivel (op 30 idx 101), con mensajes 3574-3577 / 3530.
6. Equipar o quitar: clic (OnCommandEx = clic derecho [INF por 3567]) en una runa de la rejilla o en una fila de equipadas → `game.clickrune(appdata)` (FUN_00518270) → **C→S 0x2F `[0x58][u32 runeId][u32 0]`**.
   - [INF] Es un conmutador. El servidor contesta con op 30 idx 99, o con 3552 / 3553 / 3539 / 3540.
7. Para quitar el objeto de la casilla: arrastrar fuera (OnDragCharItem genérico). [INF] Es el movimiento normal de objetos desde el slot 0x206.

### 1.6 Protocolo

**C→S**

| paquete | origen | significado |
|---|---|---|
| 0x2F `[u8 0x31][u32 slotBolsa][u32 0x206]` | dropsacrificeitem | colocar objeto en la casilla de sacrificio |
| 0x16 `[u8 0x57][u32 0]` | startsacrifice | sacrificar el objeto de 0x206 (equipo → runa; disfraz → exp rúnica) |
| 0x2F `[u8 0x58][u32 runeId][u32 0]` | clickrune | equipar/quitar runa [INF conmutador] |
| (muerto) 0x2F `[0x58][ctrl−62301][runeId o 0]` | droprune/cleareqrune | no alcanzable |

**S→C**
- **op 378 (0x17a)**, FUN_00589cd0, 231 B. Estado rúnico completo y apertura:
  - Layout: `[u16][u8 bits[100]@2][u32 equipadas[30]@0x66 (terminadas en 0)][u8 maxCasillas@0xde][u32 exp@0xdf][u32 nivel@0xe3]`.
  - Copia los bits a jugador+0x5acc y rellena el vector y la cuenta (FUN_00589ef0, hasta 30).
  - Crea `CreateItemWnd` y `CreateRuneMainWnd` si no existen, y refresca la cabecera (FUN_005b1c20).
- **op 30 (0x1e) "OnUpdateData2"**, FUN_0058c0d0:
  - Layout: `[u16][u32 objId@2][u8 n@6]` + n×`[u8 idx][u32 a][u32 b]`. Despacha a la tabla cliente+0x188c8 + idx×8 (idx<0x74). Solo actúa si objId es mi personaje.
  - **idx 99** (FUN_0059d980): lista de equipadas. b=1 → añade runeId a; b=0 → quita a; b=2 → vacía. Refresca las filas, las marcas, las estadísticas y "n/m".
  - **idx 100** (FUN_0059d8a0): `bits[a] = (u8)b` (a = índice de byte 0..99, 4 runas por byte). Refresca la rejilla si la página visible contiene ese byte.
  - **idx 101** (FUN_0059dc70): a=0 → exp=b. a=1 → nivel=b/100 y maxCasillas=b%100. Refresca la cabecera.
- **op 28**: objetos en el slot virtual 0x206 (estándar).
- **op 16 (0x10)**: mensajes de sistema por id de cadena (FUN_00589a10).
  - Layout: `[u16][u16 strId@2][u8 canal@4][args@5]`. Los args son cadenas separadas por NUL y terminadas en doble NUL, pasadas como `char*` a sprintf (FUN_00589780).
  - [INF] Es la vía de las cadenas que solo envía el servidor. Las que llevan `%d` (3539, 3574-3577) no encajan con esa vía (se pasarían punteros), así que **no se sabe con qué paquete exacto las mandaba el servidor**.

### 1.7 Cadenas (string)

- **Las usa el cliente:**
  - Errores: 3529, 3535, 3538.
  - Panel: 3531-3534, 3536, 3537, 3571, 3584.
  - Tooltips: 3549-3551, 3565-3568, 3533.
  - Objeto: 3630, 3631, 3633, 3634.
  - Atributos: 561, 562, 2114-2126, 2129, 2266.
  - Textos de ventana de wndtext08: 62000 "Runestone system", 62001, 62002, 62008, 62009, 62039, 62041, 62047, 62049, 62083.
- **Existen, pero solo puede enviarlas el servidor:**
  - 3530 "Runestone production failed."
  - 3539 "Runestone number %d on page %d has been removed."
  - 3540 "All runestones have been removed."
  - 3552 "You do not own this runestone."
  - 3553 "The number of equipable rune cells has been exceeded."
  - 3574/3575/3576 "Obtained Lv%d general/Refined/Perfect runestone-%s"
  - 3577 "Increase %d points of experience."
  - 3583 "The level of Fu energy has reached the upper limit."
  - 3632 "The runestone system cannot be used for time-sensitive equipment or costumes."
- **Diálogos de NPC sin guion:** msg 6169-6191, 6201, 6202.

### 1.8 Qué decide el cliente y qué el servidor

**Cliente:**
- Filtro previo al soltar:
  - Solo desde la bolsa.
  - Disfraz: sacrifice≠−1.
  - Equipo: sacrifice≠0 y +N≥3.
  - **No** comprueba caducidad, nivel del personaje ni color.
- Qué botón se activa.
- Vista previa: probabilidades de `runedrop` (solo reglas 1-2), fallo = 100−Σ, nivel/calidad prevista, aviso de "no mejora".
- Fórmula de estadísticas (tooltips y panel), tabla de exp por nivel, exp por disfraz (1/3/7/10/2) en el panel.

**Servidor (nada de esto está en el cliente):**
- Validación real del objeto. Lo que sigue lo sugieren cadenas que solo envía el servidor:
  - caducidad (3632);
  - nivel del personaje ≥ nivel del objeto (3538);
  - +N≥3 y sacrifice válido.
- La tirada de producción con `runedrop` (cómo se sortean las reglas 1-5: [INF] una tirada 0-99 contra probabilidades acumuladas). Si se destruye el objeto al fallar: [INF] sí (msg 6183 "not 100% successful").
- Cálculo de id y calidad de la runa: [INF] con las mismas fórmulas que la vista previa (calidad = min(3, nivel por +N)) y sustitución solo si mejora.
- Concesión automática del tipo 13.
- **Desconocido, no está en ningún archivo del cliente:**
  - exp que da cada disfraz: [INF] la tabla 1/3/7/10/2;
  - la curva nivel ↔ exp (el cliente solo tiene el máximo de la barra; [INF] la misma);
  - **casillas equipables por nivel**;
  - si el nivel tiene tope 25.
- Equipar/quitar: propiedad, máximo de casillas, persistencia del vector de equipadas (hasta 30).
- Aplicación de las estadísticas al personaje. [INF] Usa la misma fórmula y suma solo las runas **equipadas**: el panel suma solo las equipadas, FUN_005b2120 recorre el vector.

---

## 2. Esencia de disfraces / "lucky wheel" (裝扮晶焠) — ventana 66500

### 2.1 Concepto (msg 6206-6214)
1. **Disociar** un disfraz (pestaña "Break down") da **energía** (晶能). El jugador ve un número; [INF] la misma tabla 1/3/7/10/2 por parte del cuerpo, según msg 6210.
2. Cada **cristalización** gasta energía y gira una ruleta de 24 casillas con 23 resultados: 22 atributos + "None" (msg 6212).
3. El resultado se puede **cobrar** o **apostar a doble** en una segunda ruleta de 4 casillas.
4. Lo cobrado se acumula como puntos de "energía cristalina" por atributo (columna derecha).
5. En la pestaña "Fusion" se eligen hasta 5 atributos y se reparten puntos sobre un disfraz, hasta su tope (晶能上限). Luego se "incrusta" (Crystal Energy Mosaic).
6. Un disfraz que ya tiene habilidades no se puede volver a cargar (66639, msg 6214).

### 2.2 Datos

#### `clothesrule` (22 filas; cargador FUN_006a87a0, registro de 0x14 B: id, name, basepowervalue, power, attrvalue)
**El cliente la carga pero no la usa en ningún sitio**: el getter FUN_006a8c00 no tiene llamadores y DAT_013b48f4 solo se lee al cargar y liberar. Todo lo que se ve (costes, valores) lo envía el servidor.

| id | 屬性名稱 | 基本消耗晶能 (basepowervalue) | 額外消耗晶能 (power) | 增加能力值 (attrvalue) |
|---|---|---|---|---|
|1|HP最大值|2|12|30|
|2|MP最大值|2|15|2|
|3|物理攻擊|3|25|3|
|4|魔法攻擊|3|25|3|
|5|直接傷害|4|40|1|
|6|物理防禦|2|20|3|
|7|魔法防禦|2|20|4|
|8|黑暗攻擊|3|20|5|
|9|黑暗防禦|2|12|8|
|10|雷電攻擊|3|20|5|
|11|雷電防禦|2|12|8|
|12|火焰攻擊|3|20|5|
|13|火焰防禦|2|12|8|
|14|寒冰攻擊|3|20|5|
|15|寒冰防禦|2|12|8|
|16|精準|2|10|8|
|17|暴擊|3|25|6|
|18|格檔|2|20|6|
|19|靈敏|3|25|6|
|20|體質|2|15|8|
|21|心靈|2|15|8|
|22|最大負重|2|15|20|

Interpretación por nombre, sin uso en el cliente:
- [INF] 增加能力值 = estadística que da cada punto incrustado.
- [INF] 基本/額外消耗晶能 = coste en puntos de energía cristalina (base / por incremento).
- **La fórmula exacta de coste no está en el cliente.**

El id de atributo (0..22, 0 = None) es el mismo en todas partes:
- appdata de los botones 66533..66554;
- índice del vector de puntos acumulados;
- nombres 3785+id ("None", "HP", "Magic", "Attack", "Spell", "Direct injury", "Defense", "Ward", "Secret attack", "Hidden defense", "Thunder attack", "Lightning protection", "Fire ATK", "Fire prevention", "Ice ATK", "Cold protection", "Accuracy", "Critical", "Block", "Agility", "Stamina", "Soul", "Bear weight").

#### Ruleta de atributos (CClothesAttrSeat, constructor FUN_00455080)
- Parámetros: 24 casillas = controles 66504..66527 (plantilla 66504: STATIC bsCheck, check 50162), 1 vuelta extra, retardo 30. Iconos: resaltado 66504+i, apagado 0.
- Posición → id de atributo:

| pos | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| id | 0 | 13 | 6 | 8 | 19 | 5 | 11 | 22 | 4 | 17 | 7 | 10 | 0 | 2 | 9 | 14 | 18 | 3 | 21 | 15 | 20 | 1 | 12 | 16 |

  Coincide con los títulos de 66504..66527.
- Para un resultado, FUN_00454ea0 elige al azar una de sus posiciones. Solo el 0 tiene dos (0 y 12).
- La animación (FUN_004b1080/FUN_004b0ed0) avanza `24×1 + pos` pasos.

#### Ruleta "doble" (CClothesDoubleSeat, FUN_00455cd0)
- 4 casillas = botones 66528..66531 (appdata 0..3, iconos 66528..66531, plantilla `OnCommand=OnClickStartDouble`).
- Posición i → resultado i. Retardo 10.

### 2.3 Estado en el cliente (objeto en `[DAT_00927030]+0x98ed40`)

| off | contenido |
|---|---|
| +0x40 / +0x84 | animadores de la ruleta de atributos / doble |
| +0xc8 | estado: 0 libre · 1 girando atributo · 2 girando doble · 3 resultado pendiente (cobrar o doblar) · 4 auto en espera · 5 auto girando |
| +0xcc | energía (晶能). −1 = sin datos |
| +0xd0 | último valor de la doble (0 → vuelve al estado 0) |
| +0xd4 | atributo actual |
| +0xd8 | bandera de parar el modo auto |
| +0xe8 | máximo de la fusión (lo envía el servidor) |
| +0xf8 | vector<i32>[23] de puntos acumulados por atributo |

Tick (FUN_00459a10):
- 1 → 3 al terminar la animación.
- 2 → 0 si +0xd0==0, si no → 3.
- 5 → 4 al terminar; arma un temporizador de 60 y pinta el valor.
- 4: si la bandera de parar está puesta o energía<1 → 0. Si no, cuando vence el temporizador → **C→S 0x16 `[0x5e][4]`**.

### 2.4 Ventana 66500 (462×538; `CreateClothesResolveMainWnd`, OnClose=`OnExitClothesUI`)

Al crearla:
- `setdrop(66501/66626)`.
- Muestra 66630 (pestaña) y 66634 (panel derecho) y **oculta 66632**. Por tanto, al abrir se ve la página de Fusión 66633.
- `game.initclotheswnd()` (FUN_005bd800): escribe los acumulados 1..22 en 66555..66576 y la energía en 66628, y llama a `ui_update(0x2f)` → FUN_00614100, que pinta los objetos de los slots 0x207 y 0x209.

**Pestañas** 66630 "Break down" (appdata 66632) / 66631 "Fusion" (appdata 66633), radio.
- `OnClickClothesPowerTab` muestra una página y oculta la otra.
- Además llama a `game.exitclothesui()`: cobra lo pendiente y envía 0x63.

**Panel derecho 66634** (siempre visible):
- 66533..66554: botones de atributo (plantilla `OnCommand=OnClickPushAttrID`, appdata 1..22).
- 66555..66576 (x=80): puntos acumulados por atributo (control 66554+id).
- 66604..66625 (x=107): "/c$7- N/c*", lo que costará la fusión en curso (control 66603+id).

**Página "Break down" 66632** (fondo 66500):

| id | qué |
|---|---|
| 66501 | casilla del disfraz que se va a disociar → **slot virtual 0x207** |
| 66502 | "Energy dissociation" → `OnClickClothToToken` |
| 66628 | energía actual (+0xcc) |
| 66504..66527 | ruleta de atributos (24) |
| 66532 | centro "Obtain crystal energy" → `OnClickGetAttr` |
| 66528..66531 | ruleta doble (4) → `OnClickStartDouble(appdata)` |
| 66503 | "Energy crystallization" → `OnClickStartLuckyWheel` |
| 66577 | "Automatic crystallization" → `OnClickAutoStartLuckyWheel` |
| 66578 | "Stop crystallization" → `OnClickStopLuckyWheel` |

**Página "Fusion" 66633** (fondo 66533):

| id | qué |
|---|---|
| 66626 | casilla del disfraz que se va a cargar → **slot virtual 0x209** |
| 66579..66583 | 5 huecos elegidos (plantilla `OnCommand=OnClickPopAttrID`, appdata 0..4). El título es el nombre del atributo. |
| 66584..66588 | valor asignado de cada hueco (entre las flechas) |
| 66589..66598 | flechas ◀ (icono 30029, appdata par) / ▶ (30030, impar) por hueco (plantilla `OnCommand=OnClickAddAttrValue`) |
| 66599..66603 | valor auxiliar del hueco (op 388 tipos 1/3; semántica no deducible del cliente) |
| 66629 | "/c$7    cur/c*/máx" |
| 66627 | "Crystal Energy Mosaic" → `OnClickAddAttrValueToClothes` |
| 66635..66639 | textos de ayuda ("Crystal fit:", "Place the outfit…", "…up to 5 types.", "…up to the upper limit.", "Costumes that already have abilities cannot be adjusted…") |

### 2.5 Flujo del jugador y paquetes C→S (bindings FUN_0052e110..FUN_0052e750)

1. **Soltar disfraz** (`dropclothes`, FUN_0052e110; el objeto debe existir en el slot origen):
   - En 66501, si cat.==46 y sacrifice≠−1 → **0x2F `[0x31][u32 slot][u32 0x207]`**.
   - En 66626, si cat.==46 → **0x2F `[0x31][u32 slot][u32 0x209]`**.
   - Cualquier otra cosa se ignora en silencio.
2. **Disociar** (`startclothresolvesy`): si hay objeto en 0x207 → **0x16 `[0x5c][0]`**. No hay confirmación: la cadena 3809 "Are you sure you want to disassemble the outfit?" no se usa.
3. **Cristalizar** (`startluckywheel`): si energía≥0 (−1 < +0xcc) y estado 0 → **0x16 `[0x5e][1]`**. El cliente no exige energía ≥1.
4. **Cobrar** (`getattrofluckywheel`): en estado 3 → **0x16 `[0x5e][3]`**.
5. **Doblar** (`startdoubleluckywheel(i)`): en estado 3 → **0x16 `[0x5f][i]`**, i = 0..3 (la casilla pulsada).
6. **Auto** (`autostartluckywheel`): en estado 0 → **0x16 `[0x5e][4]`**. El tick lo repite (ver §2.3).
7. **Parar** (`stopluckywheel`): en estado 4 o 5 → pone la bandera local de parar. No envía nada.
8. **Fusión:**
   - `pushattrid(id)` → **0x16 `[0x60][id 1..22]`**.
   - `popattrid(hueco)` → **0x16 `[0x61][0..4]`**.
   - `clothesaddattr(n)` → **0x16 `[0x62][n 0..9]`**. [INF] n par = −, impar = +, sobre el hueco n/2.
   - `Clickaddattrvaluetoclothes` → si hay objeto en 0x209 → **0x16 `[0x64][0]`**.
9. **Salir o cambiar de pestaña** (`exitclothesui`, FUN_0045a400):
   - Estado 3 → envía **`[0x5e][3]`** (cobra automáticamente) y pasa a estado 0.
   - Estado 5 → pasa a estado 0 y repinta.
   - Siempre envía **0x16 `[0x63][0]`**. [INF] Indica al servidor que cierre la sesión y devuelva los objetos de 0x207/0x209.
   - `dragclothes` también envía `[0x63][0]`, pero `OnDragClothesItem` no está enlazado en las ventanas: las casillas usan OnDragCharItem.

### 2.6 S→C

- **op 386 (0x182)**, FUN_005bd6d0 → FUN_00459d40. Abre la ventana:
  - Layout: `[u16][i32 energía@2][u32 puntos[23]@6]` (98 B).
  - Guarda la energía y los acumulados (índice 0..22) y crea la ventana si no existe.
- **op 387 (0x183)**, FUN_00459850. Ruleta: `[u16][u32 tipo@2][u32 a@6][u32 b@10]`.

| tipo | significado |
|---|---|
| 1 | Resultado de cristalizar. Estado 1, la ruleta gira hasta el atributo `a`, energía = `b`. Al acabar, estado 3. |
| 2 | Resultado de la doble. Estado 2, la ruleta doble gira hasta la casilla `a` (0..3), +0xd0 = `b`. Al acabar: b==0 → estado 0; si no → estado 3 (se puede volver a cobrar o doblar). |
| 3 | Cobro. Estado 0, `puntos[a] += b`, repinta la celda. |
| 4 | Resultado en auto. Solo si energía≥0. Estado 5, gira hasta `a`, **el cliente suma +10 a puntos[a]**, energía = `b`. Al acabar, estado 4 y espera 60 antes de pedir el siguiente. |

  [INF] El +10 local del modo auto sugiere que un cobro normal vale 10 puntos y que la doble multiplica. **La cantidad real la decide el servidor (`b` del tipo 3)**.
- **op 388 (0x184)**, FUN_00459fc0. Fusión: `[u16][u32 tipo@2][u32 c@6][u32 d@10][u32 e@14][u32 f@18][u32 g@22][u32 h@26]` (hasta 30 B).

| tipo | efecto |
|---|---|
| 1 | Hueco `c` ← atributo `d`: título de 66579+c = cadena 3785+d; 66599+c = `e`. |
| 2 | Vacía el hueco `c`: título "", 66584+c = "0", 66599+c = "", y la columna de coste del atributo `d` (66603+d) = "". |
| 3 | Hueco `c`, atributo `d`: 66584+c = `e`, 66599+c = `f`, coste "- `g`" en 66603+d (vacío si g==0), total "`h`/máx" en 66629. |
| 4 | Reinicia toda la fusión (FUN_0045a340). |
| 5 | Punto acumulado del atributo `d` = `e` (control 66554+d). |
| 6 | máx (+0xe8) = `e`; 66629 = "0/máx". [INF] máx = 晶能上限 del disfraz en 0x209. |
| 7 | energía = `e`. |

- **op 28**: objetos en los slots virtuales 0x207 / 0x209. El caso 47 de ui_update (FUN_00614100) los pinta.

### 2.7 Cadenas

- **Las usa el cliente:**
  - 3785-3807 (nombres de atributo, op 388 tipo 1).
  - Textos de ventana: 66630 "Break down", 66631 "Fusion", tooltips "Energy dissociation", "Energy crystallization", "Automatic crystallization", "Stop crystallization", "Obtain crystal energy", "Crystal Energy Mosaic", y 66635-66639.
  - **No hay mensajes de error en el cliente.**
- **Existen y no las usa el cliente:** 3809 "Are you sure you want to disassemble the outfit?".
- **Diálogos de NPC sin guion:** msg 6206-6215.
- **No hay en `string` mensajes de error propios** de este sistema (sin energía, disfraz ya cargado, etc.). [INF] El servidor usaría cadenas genéricas, o la ventana simplemente no reaccionaba.

### 2.8 Qué decide el cliente y qué el servidor

**Cliente:**
- Filtros de soltar: cat. 46; en disociar, además sacrifice≠−1.
- Máquina de estados de las ruletas y su animación. Elige la posición visual entre las casillas del resultado.
- Bucle del modo auto: cada 60 y mientras energía≥1.
- +10 local en auto.
- Cobro automático al salir.
- Nada más: no conoce costes, valores, máximos ni probabilidades.

**Servidor (todo lo que sigue, salvo lo marcado):**
- Energía por disociar: [INF] 1/3/7/10/2 según msg 6210. Destruye el disfraz.
- Coste en energía de cada cristalización: [INF] 1, porque el auto se detiene con energía<1.
- **Probabilidades de los 23 resultados de la ruleta y de las 4 casillas de la doble, y lo que vale cada resultado: desconocido, no está en ningún archivo del cliente.**
- Puntos cobrados por resultado (tipo 3 `b`).
- Reglas de la fusión:
  - máximo 5 atributos;
  - coste por punto: [INF] a partir de basepowervalue/power de `clothesrule`;
  - estadística resultante: [INF] attrvalue por punto;
  - tope total: [INF] 晶能上限;
  - rechazo de disfraces ya cargados;
  - dónde se guardan las habilidades del disfraz ([INF] probablemente en los atributos verdes del registro de objeto; no comprobado).

---

## 3. Resumen de protocolo

| sistema | C→S | S→C |
|---|---|---|
| Runas | 0x2F[0x31,slot,0x206] colocar · 0x16[0x57,0] sacrificar · 0x2F[0x58,runeId,0] equipar/quitar | 378 estado completo y apertura · 30 idx 99/100/101 · 28 objetos · 16 mensajes |
| Disfraces | 0x2F[0x31,slot,0x207] / [0x31,slot,0x209] · 0x16[0x5c,0] disociar · [0x5e,1] girar · [0x5e,3] cobrar · [0x5e,4] auto · [0x5f,i] doblar · [0x60,id] / [0x61,hueco] / [0x62,n] fusión · [0x64,0] incrustar · [0x63,0] cerrar | 386 apertura · 387 ruleta · 388 fusión · 28 objetos |

**Pendiente o desconocido** (decidido solo por el servidor original):
- casillas de runa por nivel rúnico, y la curva exp ↔ nivel de forma explícita;
- cómo se sortean las reglas de `runedrop` y si el objeto se pierde al fallar;
- probabilidades y premios de las dos ruletas;
- energía por disfraz y coste por giro (solo [INF]);
- fórmula de coste de la fusión y almacenamiento de las habilidades en el disfraz;
- paquete exacto de los mensajes con `%d`;
- qué NPC abría cada sistema (ninguno en los datos de MAO).
