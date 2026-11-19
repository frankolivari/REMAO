# MAO: Núcleo estelar / "Star core system" (星牌, ventana 70010): adivinación, astrolabio, bingo y canje

Fuentes: `decomp.c` y desensamblado de `bao.dat` (bindings 0x847018..0x847078, módulo `CModuleStarcardHandler` en 0x6d11e0..0x6d6000), `mao_luas/txt/starcard.txt` y `command.txt` (y cadenas de `luas/script__starcard.l`), `ui.json`, corpus `wnd06`/`wndtext06` (plantillas `derive` que faltan en ui.json), corpus `setting__star_client`, `star_client` y `setting__star_serv`, `mao_test/content.db` (textos).
Convenciones: los offsets de paquete cuentan desde el inicio del cuerpo, con el opcode u16 en +0. [INF] marca una inferencia.

## 0. Resumen

- **El sistema está activo.** No depende de ningún `game.isdef`: ni starcard.lua ni el exe lo condicionan. FUN_0052e7b0 no tiene ningún define de estrellas.
  - El exe siempre carga `setting\star_client.xml`, con FUN_006b75a0 (`cardInfo`) y FUN_006b7ce0 (`exchange`), junto a level.xml y chardef.xml.
  - El objeto de módulo nº 2 (`CModuleStarcardHandler`, 0x120 bytes) se crea en FUN_006ceca0 y vive en `[DAT_00927030]+0x98ee58`.
- **Es estado propio del personaje**, no un sistema de items. No hay objetos 星牌 en item.xml ni guiones de NPC que lo abran.
- **Cómo se abre:**
  - Botón 70001 "Star System [Alt+Y]" en WND_COMMAND (116). Es parte del submenú radial animado, junto a 117/118/45000/45001 (`command.txt`). `OnCommandStarCard` → `CreateStarCardWnd()`.
  - Tecla rápida: entrada 0x18 de la tabla de teclas → `CreateStarCardWnd` (código en 0x5517e3). Según el tooltip es Alt+Y.
  - Botón 70005: icono de aviso en WND_COMMAND, oculto por defecto. Parpadea (icono 100009) cuando cambia el número de casillas abiertas del astrolabio (FUN_006d5ba0: `+0xf0` cambió y el valor anterior ≠0).
  - Al abrir la ventana, `game.setcommandnotify(5,0)` oculta ese aviso.
- **Qué hace el jugador:**
  - Paga plata o AG para "adivinar" (sacar) núcleos estelares (cartas de tarot o dioses con stats). Salen a una zona temporal de 20 casillas.
  - Los que quiere los arrastra al almacén (10). Desde ahí los equipa en el astrolabio (8 casillas que se abren por nivel) para sumar stats.
  - Los que no quiere los convierte en "poder estelar". Con ese poder sube de nivel los núcleos (1..10).
  - En paralelo juega un **bingo 3×3**: según las líneas que tenga, cobra premios.
  - En la pestaña de canje cambia 20 fragmentos por un núcleo Perfecto, o 2 Perfectos Lv5 por un "Dios principal".

## 1. Codificación del id de núcleo

`id = rango*10000 + nombre*100 + nivel` (FUN_006b7570). El cliente lo usa en todo: iconos, tooltips, paquetes.

- **rango** (階級): 1 一般 "Normal", 3 精練 "Good" (Refined), 5 完美 "Rare" (Perfect), 7 主神 "Legend" (dios principal), 9 其他 "Other". Strings 3903..3907.
- **nombre** (牌名):

| n | carta | n | carta |
|---|---|---|---|
| 1 | 魔術師 Magician | 9 | 隱者 Hermit |
| 2 | 女祭司 Priestess | 10 | 命運 Destiny |
| 3 | 女皇 Queen | 11 | 審判 Trial |
| 4 | 皇帝 Emperor | 12 | 世界 World |
| 5 | 教宗 Pope | 13 | 死神 Reaper |
| 6 | 毀滅 Destroy | 14 | 惡魔 Demon |
| 7 | 戰車 Chariot | 15 | 愚人 Fool |
| 8 | 力量 Strength | 98 | 水晶 Crystal |
| | | 99 | 碎片 Fragment |

  - 16..27 son los dioses: Zeus, Hera, Demeter, Poseidon, Athena, Apollo, Artemis, Aphrodite, Ares, Hephaestus, Hermes, Hestia.
  - Strings 3908..3936 (FUN_006d57b0). Para un n desconocido se usa 3948 "Unknown".
- **Ejemplos:** 10801 = 一般 力量 Lv1. **99901 (0x1863d) = fragmento**, que el cliente trata aparte (no se convierte; tooltip 3953).
- **Iconos:**
  - Núcleo: 100300+n (0x187cc+n).
  - Marco por rango: 3 → 100025, 5 → 100026 (FUN_006d46d0).
  - Nivel superpuesto: FUN_006d4710.

## 2. Datos

### 2.1 `star_client.xml` → corpus `setting__star_client` (590 filas, update y update22) y `star_client` (581, el xml suelto RAIZ de 2024, idéntico a update22)

**Sección `cardInfo`** (星牌資訊). Columnas: `id` 編號, `rank` 階級, `name` 牌名, `level` 等級, `prop1/value1` 主能力/主數值, `prop2/value2` 副能力, `prop3/value3` 第三能力, `turn` 轉化獲得 (poder estelar al convertir), `upgrade` 升級所需.

- **Enum de stats:**
  - 1 HP, 3 MP, 8 物理攻擊, 10 物理防禦, 11 魔法攻擊, 12 魔法防禦, 13 精準, 14 靈敏.
  - 18/22 雷電 ataque/resistencia, 19/23 火焰, 20/24 寒冰, 21/25 暗影.
  - 26 體質, 27 心靈, 40 暴擊, 63 直接傷害, 64 格檔, 99 無.
  - Nombres en pantalla: FUN_006d5600 → strings 561, 562, 2129, 2114, 522..539, 2266, 2071.
- **Contenido:** 15 cartas × 10 niveles en 一般, 精練 y 完美 (ids 1..450), 12 dioses × 10 (453..572), 碎片 451 y 水晶 452.
  - Las filas de rango 9 no tienen props.

| rango/carta | L1 | L10 | turn L1→L10 | upgrade L1→L10 |
|---|---|---|---|---|
| 一般 女祭司 | MDEF 15 | 150 | 150→2000 | 300→4000 |
| 精練 力量 | ATK 40 | 400 | 750→5650 | 1500→11300 |
| 完美 力量 | ATK 80 | 5000 | 4600→1 875 300 | 9200→3 750 600 |
| 主神 宙斯 | ATK 100 / DEF 80 | 10000 / 8000 | 247 500→2 112 950 | 495 000→4 225 900 |

- `upgrade` = 2×`turn` en todas las filas.
- **El cliente muestra como coste de subir de L a L+1 el `upgrade` de la fila L+1** ("Requires %d", 3940, en rojo si falta poder; FUN_006d3dc0 y FUN_006d2c30).
- **Defecto del corpus:** `build_content.py` fusiona por `id`. Las 27 filas de `exchange` (ids 1..27) **pisaron** las cartas 1..27: 一般 力量 L1-10, 一般 愚人 L1-10 y 一般 魔術師 L1-7. Hay que releerlas del xml original; la carpeta `extracted/` no está en disco.

**Sección `exchange`** (兌換資訊). Columnas: `id`, `group` 群組, `exchangeRank/exchangeName` (producto, nivel 1), `matRank1/matName1/matLevel1/matNum1`, y lo mismo con sufijo 2.

- **Grupo 1 "Perfect"** (ids 1..15): 完美 X ← 20× 碎片.
- **Grupo 2 "Godlike"** (ids 16..27):
  - Con dos materiales, ejemplos: 宙斯 ← 完美 愚人 Lv5 + 完美 力量 Lv5; 赫拉 ← 完美 魔術師 Lv5 + 完美 女祭司 Lv5.
  - Con un material ×2, ejemplos: 阿忒彌斯 ← 2× 完美 世界 Lv5; 荷絲提亞 ← 2× 完美 皇帝 Lv5.

### 2.2 `star_serv.xml` (solo servidor) → corpus `setting__star_serv` (29 filas, update22)

- **`LevelOpen`** (等級開啟: 第幾格, 等級達). Casilla del astrolabio y nivel de personaje que la abre: 1:1, 2:20, 3:50, 4:80, 5:110, 6:140, 7:170, 8:200. Coincide con los títulos "Lv. N" de 70021..70028 y 70036..70043.
- **`Bingo`** (賓果獎勵: 連線數, 獎勵物品名稱, 數量):

| líneas | premio |
|---|---|
| 1 | 5 星力 |
| 2 | 20 星力 |
| 3 | 20 星力 |
| 4 | 20 星力 |
| 5 | 30 星力 |
| 6 | 3× 第四組抽獎 |
| 8 | 120 星力 |

  - No existe la fila de 7: en un 3×3 con 8 casillas abiertas se forman como mucho 6 líneas, y con 9 se forman 8.
  - Enum de premios: 星力=1, 免銀幣費用=2, 消耗金幣減半=3, 第四組抽獎=4.
- **`LotteryNeed`** (抽獎: id, 花費道具 [遊戲幣=1 plata, 商城幣=9 AG], 花費數量, 上升機率 /10000, y 25 grupos GetCardRank/ID/Lv/Prob, con las probabilidades sumando 10000):

| id | coste | 上升機率 | contenido |
|---|---|---|---|
| 1 (I) | 100 000 plata | 800 | 10 一般 L1, 1000 c/u |
| 2 (II) | 200 000 | 700 | 15 一般 + 10 精練, 400 c/u |
| 3 (III) | 300 000 | 600 | 5 一般 ×800 + 15 精練 ×400 |
| 4 (IV) | 400 000 | 500 | 5 一般 ×600, 5 精練 ×1300, 碎片 500 |
| 5 (V) | 500 000 | 400 | 5 精練 ×1200, 14 完美 ×214/215, 碎片 1000 |
| 101 (AG) | 25 AG | 600 | 10 精練 + 10 完美 ×475, 碎片 500 |
| 102 | 500 000 plata | 400 | 14 完美 ×671, 碎片 606 |

  - [INF] 上升機率 es la probabilidad de abrir el botón romano del nivel siguiente. 102 sería la tirada "V directa" de bonificación (tooltips 70515 y 70509).

## 3. Ventanas y controles (70010, DLG 764×492, `OnClose=CloseStarCardWnd`)

**Pestañas (radio):** 70002 "Astrolabe" → `OpenMainStarCard` (página 1), 70003 "Divination" → `OpenLottery` (2), 70004 "Exchange" → `OpenExchange` (3), 70006 "Illustrate" → `OpenStarExplain` (4).

70052 muestra el número de fragmentos (`+0xf8`).

**Página 1 "Astrolabe":** paneles 70012, 70013 y 70014.

- **70012 Astrolabio.** 8 casillas 70021..70028 (plantilla 70020: `OnDrag`/`OnDrop`, `OnCommandEx=StarcardUnEquip`).
  - Encima, candados 70036..70043 (plantilla 70035: "The level is not high enough and cannot be opened"), que se ocultan para i ≤ `+0xf0`.
  - Texto 70077: "Equip by dragging to an empty slot".
- **70013 "Star Core Storage".** 10 casillas 70101..70110 (plantilla 70100: solo drag/drop).
  - `StarcardSavedSlotEx` y el menú 70061 ("Put in equipment" → `Starcard2Equip`, "Put in upgrade" → `Starcard2LevelUp`) existen, pero 70100 no tiene `OnCommandEx`. [INF] Es código muerto.
- **70014 Mejora.**
  - 70050: poder estelar.
  - 70071: casilla de mejora (drag/drop, `OnCommandEx=StarcardLevelup2Saved`).
  - 70072 "Upgrade" → `StarcardLevelUp`.
  - 70075: nombre del núcleo. 70073: efecto, nivel y coste ("MAX" en L10).

**Página 2 "Divination":** paneles 70016, 70013 y 70017.

- **70016, botones romanos** 70501..70505 (appdata 1..5) → `StarCardNormalGet`. Tooltips: 100 000 a 500 000 de plata.
  - Solo está activo el botón del nivel actual (`+0xc`) o uno con tiradas extra (`+0xd8+i*4 > 0`).
  - Con el auto activado se desactivan los demás.
  - Indicadores 70531..70534: icono 100023 si es el nivel actual, 100022 si no.
  - Contadores de extras: 70514 "…remaining number of draws that can directly draw IVs" y 70515 (lo mismo para V).
- **70016, otros botones:**
  - 70509 "AG Draw" → `StarCardGoldenGet`: "Spend 25 AG to draw a star core, with a chance to directly draw V". Se desactiva con el auto.
  - 70520 "AutoHoroscope" → `AutoGetCard`: "Star cores are automatically extracted until the amount is insufficient or there is no temporary storage space".
  - 70510 "AutoConvert" → `TurnAllToPower`: "Convert all non-fragmented star cores within divination results into star power".
- **70016, zona temporal** "Divination Results": 70601..70620 "Square 1..20" (plantilla 70600: drag/drop, `OnCommandEx=StarcardTempSlotEx`).
  - 70055/70057: AG y plata del jugador (FUN_0060ef60).
- **70017 "Star Core Bingo".**
  - 70051: poder estelar.
  - Casillas 70201..70209 (3×3). Icono 100200+v cerrada o 100300+v abierta; tooltip con el nombre de la carta v.
  - 70213: lista de premios por líneas, en gris las que ya alcanzó (strings 3943/3944).
  - Botones: 70210 "Reset" ("Reset bingo pattern") → `ResetBingo`; 70211 "AG Bingo" ("Spend 3 AG to randomly fill a Star Core Bingo location") → `GetABingo`; 70212 "Receive" ("Receive rewards for number of connections") → `GetBingoReward`.

**Página 3 "Exchange" (70230):**

- 70232 "Perfect" (grupo 1) y 70233 "Godlike" (grupo 2).
- 10 filas por página. Cada fila tiene 5 iconos 70401+fila*5 (el primero es el producto y el resto los materiales, con la cantidad) y el botón 70301..70310 "Get" (plantilla 70300, `StarCardPushExchangeBtn`).
- Encima está 70321..70330 (plantilla 70320, decorativo). Se oculta cuando el cliente calcula que hay materiales suficientes: fragmentos ≤ `+0xf8`, o núcleos del almacén con el mismo rango y nombre y nivel ≥ requerido.
- Paginación: 70234..70237 → `StarCardExchangeSubChange`; 70074 muestra "%d / %d".

**Página 4 (70018):** 70082 texto largo de ayuda (wndtext06).

**Confirmación de canje 70066 (popup):** 70067 texto ("Are you sure you want to convert %s to %s?", 3952), 70068 OK → `StarCardConfirmExchange`, 70069 Cancelar → `StarCardCancelExchange`.

## 4. Protocolo

### 4.1 C→S

- **`netcommand(a,b)` = 0x16, tamaño 7:** `[u16 0x16][u8 a][u32 b]` (FUN_005c7680, confirmado). Todo con a = **109 (0x6d)**:

| b | origen (Lua) | significado |
|---|---|---|
| 1..5 | StarCardNormalGet (appdata) | adivinar en el nivel romano I..V (lotería id 1..5) |
| 101 | StarCardGoldenGet | tirada AG (lotería 101) |
| 12 | StarcardLevelUp | subir de nivel el núcleo de la casilla de mejora |
| 13 | AutoGetCard (y el binding `autoGetStarCard`, que además invierte `+0xfc`) | activar o desactivar la auto-adivinación |
| 15 | TurnAllToPower | convertir la zona temporal en poder (salvo fragmentos) |
| 16 | GetBingoReward | cobrar el premio de bingo |
| 17 | GetABingo | abrir una casilla al azar (3 AG) |
| 18 | ResetBingo | nuevo tablero |
| 20 / 21 | StarCardConfirmExchange / Cancel | confirmar o cancelar el canje pendiente |

  - El binding `starcardsendPickACard(n)` (envía b=1 o 4) no se usa desde Lua.
  - Aparte, `UpdateStarCardUI` → `showTempSlot` envía **netcommand(21,0)** en cada refresco (FUN_0060ef60). [INF] Pide el saldo de plata/AG; también se usa en otras ventanas.
- **0x14D `sendStarSlotChange`, tamaño 14:** `[u16 0x14d][u32 acción][u32 a][u32 b]`. Lo envían FUN_0051f080 (Lua) y FUN_0051eb90 (drag & drop).
  - Tipos de casilla: 1 temp (70601+i), 2 almacén (70101+i), 3 astrolabio (70021+i), 4 mejora (70071, índice 1).

| acción | movimiento | a | b |
|---|---|---|---|
| 1 | temp → almacén | i temp | j almacén (−1 = el primero libre, Lua clic derecho) |
| 2 | almacén → temp | i | j |
| 3 | almacén → astrolabio | i | j (−1 en Starcard2Equip) |
| 4 | almacén → mejora | i | 1 |
| 5 | astrolabio → mejora | i | 1 |
| 6 | astrolabio → almacén | i | j (−1: StarcardUnEquip, clic derecho) |
| 7 | mejora → astrolabio | 1 | j |
| 8 | mejora → almacén | 1 | j (−1: StarcardLevelup2Saved) |
| 9 / 10 / 11 | intercambio dentro de temp / almacén / astrolabio | i | j |

  - Los índices empiezan en 1. Otras combinaciones de drag (por ejemplo temp → astrolabio) no envían nada.
- **0x14E `sendExchange`, tamaño 10:** `[u16 0x14e][u32 grupo 1|2][u32 índice]`.
  - índice = (subpágina−1)*10 + fila(1..10), es decir, la posición dentro del grupo. [INF] Corresponde al id de exchange: grupo1 i → i, grupo2 i → 15+i.
  - Solo se envía si no hay ya un 70066 abierto.
- 0x14C (`[u16][u32 contador]`) pertenece al módulo de prueba (`CModuleTestHandler`) y no tiene que ver con este sistema.

### 4.2 S→C: opcode **395 (0x18b)** → `CModuleStarcardHandler::vtable[0]` = FUN_006d15a0

(394 va al módulo de prueba.)

- **Cabecera:** `+2 u32 L` (bytes de datos = L−4, desde +6).
- Si hay datos: `u32 nivelLotería → +0xc`, `u32 casillasAbiertas → +0xf0` (el cliente lo limita a 8).
- Después `u32 nBloques`, y cada bloque es `u32 tipo, u8 (ignorado)` + carga:

| tipo | carga | destino |
|---|---|---|
| 1 | u32 n, n×u32 id | astrolabio (`+0x1c` n, mapa +0x60) |
| 2 | u32 n, n×u32 id | zona temporal (`+0x14`, mapa +0x40) |
| 3 | u32 n, n×u32 id | almacén (`+0x18`, mapa +0x20) |
| 4 | u32 id | casilla de mejora `+0x80` |
| 5 | u32 fragmentos, u32 poder | `+0xf8`, `+0x08` (`game.getStarPower`) |
| 6 | u32 nivel, u32 i, u32 id, u32 fragmentos | resultado de una tirada: `+0xc`, temp[i]=id, `+0xf8` |
| 7 | 5×u32 extras[1..5]; 9×(u32 carta, u8 abierta); u32 líneas | `+0xdc..`, bingo `+0x84`/`+0xa8`, líneas `+0xd8` |
| 8 | u32 n, n×(u8 líneas, u8 tipoPremio, u32 cantidad) | tabla de premios del bingo (`+0xb4`). El cliente solo nombra los tipos 1 "Star power" (3945) y 4 "IV extra" (3946) |
| 9 | u8 | flag de auto-adivinación `+0xfc` |
| 10 | u32 n, n×(u32 casilla, u32 cantidad, u32 id); u32 idProducto | lista de lo que se consumirá en el canje; llama a Lua `CreateStarCardExchangeInfo` (abre 70066) |

- Al final siempre llama a Lua `UpdateStarCardUI`.
- No hay petición explícita de estado: [INF] el servidor debe mandar un 395 completo (tipos 1, 2, 3, 4, 5, 7, 8 y 9) al entrar al juego y después de cada acción.

## 5. Strings

- Las que usa el cliente:
  - 3937 "Level: %d\n", 3939 "Effect:\n", 3940 "Requires %d\n", 3954 "Can be converted into %d star power", 3955 "(Level %d)".
  - 3943 "%d+%s*%d\n", 3944 "/c$5-%d+%s*%d/c*\n", 3945 "Star power", 3946 "IV extra", 3952, 3953 "After conversion, the number of fragments … will be increased…".
- Las que **no** usa el cliente. [INF] Las manda el servidor:
  - 3941 "Insufficient temporary storage space", 3942 "Insufficient storage space".
  - 3949 / 3951 "There is insufficient space in the star card temporary storage / storage area".
  - 3950 "Star fragments cannot be moved", 3965 "Redemption successful".
  - 3967 "Insufficient star power and cannot be upgraded", 3968 "Already equipped with the same star core!".

## 6. Qué decide el cliente y qué el servidor

**Cliente:**

- Dibuja todo a partir del estado del 395.
- Calcula iconos y tooltips (stats, `turn`, coste de mejora) a partir de `star_client.xml`.
- Lista las recetas de canje y comprueba los materiales solo para mostrar el botón activo.
- Traduce el drag & drop a la acción 0x14D.
- Activa o desactiva los botones romanos según el nivel actual, los extras y el auto.

**Cliente, lo que no valida:** coste, saldo, espacio, duplicados, nivel de personaje ni máximo de nivel. La única excepción es que no envía drags fuera de las combinaciones de la tabla.

**Servidor (todo con `star_serv.xml` y constantes propias):**

- **Loterías:** cobra plata o AG, sortea según `LotteryNeed` y aplica la probabilidad de subir de nivel romano. [INF] Al fallar vuelve a I.
- **Extras:** lleva las tiradas extra IV/V (premio de bingo de 6 líneas, tirada AG).
- **Auto-adivinación:** el bucle de auto lo ejecuta el servidor, hasta quedarse sin dinero o sin espacio en temp.
- **Fragmentos:** el contador de fragmentos va aparte de las casillas.
- **Espacio:** capacidad de temp (20) y del almacén (10). Elige "el primero libre" cuando recibe −1.
- **Astrolabio:**
  - Abre casillas por nivel según `LevelOpen` y envía `+0xf0`.
  - Prohíbe equipar dos núcleos del mismo nombre.
  - **Aplica los stats** de los núcleos equipados al personaje.
- **Poder estelar:** conversión (`turn`) y mejora (`upgrade`, máximo L10, descuento de poder).
- **Bingo:**
  - Genera el tablero: 9 cartas.
  - [INF] Abre casillas cuando sale esa carta al adivinar, o al azar por 3 AG.
  - Cuenta las líneas (3 filas, 3 columnas y 2 diagonales).
  - Decide el premio (`Bingo`) y si es acumulable o de una sola vez.
  - Fija el coste y las condiciones del reset.
- **Canje:** valida el grupo y el índice, elige los materiales concretos (casillas) y los envía (tipo 10). Con el 20 consume los materiales y entrega el producto en el almacén; con el 21 descarta el canje pendiente.
- **Persistencia:** todo el estado se guarda por personaje.
