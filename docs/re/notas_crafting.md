# MAO: fabricación (製作) y recolección (採集/物產), lado cliente

Fuentes: `decomp.c` (direcciones FUN_xxxxxxxx), `make.txt`, `gather.txt`, ventanas 57000/2800/2836/387, `content.db` (paquete update22). [INF] marca una inferencia.

## 1. Fabricación

### Cómo se abre
- Lua `CreateMakeWindow()` (make.txt) crea la ventana 57000 "Crafting - List of Recipes" y la 2800 "Production - Recipe Information", lado a lado. La llaman el menú de comandos (`OnCommandCommand0`, command.txt) y el gestor de teclado FUN_00550ae0 (contiene una referencia al string "CreateMakeWindow"). Los objetos 配方 dicen "press Alt+O to open the production window".
- No interviene ningún NPC: EVENT_ACT_OPEN_MAKE (18), EVENT_ACT_MAKE_TREASURE (36) y EVENT_ACT_MAKE_MAT (125) aparecen 0 veces en `eventos` y `guiones`. EVENT_COND_IS_MAKER (51, "tiene skill de producción") es un resto de AO.
- No se fabrica sentado: makestart compara la animación con "Sit" y muestra el string 0xb5d (2909) "Cannot be crafted while sitting down."

### Datos de make.xml (cargador FUN_006ac660, struct de 0x68 bytes, tabla DAT_013b4914[1..1024])
| idx | campo xml | uso |
|---|---|---|
|0|item 物品編號|id del objeto, o id de drop.xml si flag&1|
|1|type 分類|string = carpeta del árbol|
|2|flag 旗標 (參考掉寶 = 0x1)|1 → `item` es un id de drop.xml|
|3|stack 製作數量|cantidad producida por unidad|
|4-6/7-9|skill1-3 / level1-3 (技能n/等級n)|en los datos nunca hay 技能n; level1 = 等級1|
|10|adv 一階機率|sin datos|
|11|prob 成功機率|se muestra "Chance: %2d%" (0x17e)|
|0xc-0x10 / 0x11-0x15|mat1-5 / num1-5|materiales|
|0x16|nº de materiales válidos||
|0x17|time 製作時間 (segundos)||
|0x18|effect 製作特效 (920-925)|[INF] efecto visual|
|0x19|extramake 額外製作 (5395, 4084, 7326)|el cliente no lo usa; [INF] objeto extra que da el servidor|
- 696 recetas en update22. Hay 41 valores de 分類, todos strings libres (Gem 103, Cooking 96, Accessories 75, Scroll 44, Potion 41, Alchemy 39, Cloak 36, Mount 28, ...). 成功機率 vale 100 en 617 recetas (las demás 90/70/50/.../18). 製作時間 vale 1 s en todas menos una (5 s).
- **等級1 es el nivel del personaje** (player+0x318, que es el nivel: lo escribe el atributo 29 de UpdateData y lo usa la tabla de EXP). Si el nivel no llega, el botón Add queda deshabilitado (FUN_00632000, makemax). No existe skill de producción ni experiencia de producción.
- Las "skill lists" (strings 1937-1941) y `initmakeclassskillwnd`/`makeskillselectclass` (ventanas 2802/2829/2854) son restos de AO: la ventana 2802 no es hija de la 2800, skill1 está vacío en los datos y `game.makeselectclass` ni siquiera está registrado en bao.dat.
- 參考掉寶 (flag 1): el producto sale al azar de drop.xml. Ejemplo: make 1 → item=1711 → drop 1711 "Level 15 Refined Cloak" → objeto 228 Cloak, con adv_prob1..5 (calidades) [INF]. El cliente muestra hasta 5 resultados posibles (item1.. con su cantidad count).

### Recetas aprendidas
- Bitfield de 1024 bits en player+0x5ba8 (bit n = receta n de make.xml). Llega completo en S→C op 2 (offset +0xc1d, 0x80 bytes).
- Un objeto de categoría 19 (配方) tiene 動態資料1 (item+0x14c) = id en make.xml. Ejemplo: 1530 "Level 15 Refined Cloak" → make 1, 等級限制 10. El tooltip muestra "/c#ff0000Has learned/c*" (0x2db) o "(right click to learn)" (0xc3a).
- Al usar el objeto (uso normal de objeto) el servidor marca el bit con **S→C op 30 (UpdateData2), atributo tipo 11**, cuyos valores son a = id de receta y b ≠ 0. El handler es FUN_0059cd20 (tabla client+0x188c8, índice 11): pone el bit y refresca el árbol. [INF] El servidor también consume el objeto.

### Ventana y cola (FUN_006329a0, FUN_00632000, makeadd 0x515a40, makemax 0x516740)
- Árbol 2814: una carpeta por 分類 y una hoja por receta aprendida. La hoja usa el nombre del objeto; con 參考掉寶, el del primer objeto del drop con prob>0. No se filtra por nivel.
- Al seleccionar una receta se muestran el resultado (57001-57005, con la cantidad stack), los materiales (2824-2828, en rojo si faltan), "Chance" y la cantidad (edit 2819, rango 0-10000).
- Max = min(floor(tengo/necesito)) entre los materiales, con tope de 10000. "Tengo" sale de los slots 0x16-0xdd de la bolsa, menos lo que ya reservan las recetas en cola (FUN_0055cec0).
- Cola 2831: cada fila guarda `(recipeId<<16)|qty`. No se puede repetir una receta: "This item is already in the production list." (0x17d). La etiqueta 2835 muestra el tiempo total restante (0x17f-0x181) y lo descuenta cada segundo con un timer.
- Tiempo por unidad = `time * (100 - player+0x5c50) / 100` (FUN_00632f50). player+0x5c50 es el % de make_speed (製作速度): llega en op 2 (+0xcaa) y op 67 (+0xe7). Ejemplo: el buff 4635 tiene 製作速度 10.

### Flujo y paquetes
- **makestart** → C→S **0x36** `[u16 op][u32 recipeId]` (6 bytes), solo la cabeza de la cola. Pone client+0x192fc=1 (fabricando) y llama a Lua `ShowMakeWnd(segundos)`: barra 57010 con MAKE_TIME = s*1000-500 ms y barra total 57011.
- **S→C op 77 (0x4d)**, FUN_005a5a40, `[u16][u8 éxito @2][u32 recipeId @3]`. Si coincide con la cabeza, qty−1 (la fila se quita si qty llega a 0). Luego HideMakeWnd. Si quedan filas, **reenvía 0x36**: la fabricación consecutiva es un 0x36 por unidad. Si éxito=0 muestra "Failed to create item." (0x182). El cliente nunca muestra 0x183 "The item was successfully crafted.": [INF] lo manda el servidor, y el objeto llega por los paquetes normales de inventario.
- **makestop** → ventana de confirmación 2836 "Are you sure you want to stop making items?". Al aceptar, C→S **0x37** `[u16]` (2 bytes).
- **S→C op 78 (0x4e)**, FUN_005a5ff0, sin payload: "Crafting items interrupted." (0x184) y corrige MAKE_TOTALNUM. Si la ventana no existe muestra "Stop making items." (0x18b).
- [INF] Lógica del servidor: al recibir 0x36, comprobar receta aprendida, nivel ≥ 等級1 y materiales. Esperar time*(100−make_speed)/100 s. Consumir materiales, tirar 成功機率. Si sale bien, dar stack × item (o tirar el drop si flag&1) y enviar op77. Cancelar con op78 si el jugador se mueve o le atacan.

## 2. Recolección

### Nodos
- Son objetos estáticos del .mpc: 3230 filas `recurso` en `mpc_objetos`/`spawns`, en 127 mapas y 75 materiales distintos. Tienen f[4]=192 y f[5]=id de material.xml (ejemplo: '物產-01中型礦(銅礦)' → mat 2). 24 nodos llevan evento 99.
- El cliente **no los instancia**. Al cargar el mapa (FUN_0054bf60) solo guarda sus posiciones, agrupadas por tipo (skill−20), para el auto-recolectar y el minimapa.
- El objeto visible lo **crea el servidor** con **S→C op 18 (0x12) "OnMatObj"**, FUN_0058b570, 45 bytes: `[u16][u32 netID @2][u32 flags @6][u32 x @10][u32 y @14][char nombre[17] @0x12][u8 dir @0x23][u32 pic(圖號) @0x24][u16 @0x28][u16 @0x2a][u8 @0x2c][u8 tipoRecol @0x2d]`. El objeto es de clase 0x80000104. [INF] +0x28/+0x2a son evento y cursor. [INF] El servidor lo quita al agotarse y lo reenvía al reaparecer.

### material.xml (cargador FUN_006aaef0, tabla DAT_013b4904[1..256])
`pic, name, limit 開採上限, respawn 重置時間, gather 採集時間, break 耐久破壞(dura_dmg), sound, skill 使用技能, skilllevel 等級限制, equip, mat01-16, prob01-16, probnone 不產機率`.
- Enum de skill: 採藥=20, 釣魚=21, 挖礦=22, 伐木=23. En los datos hay 挖礦 45, 採藥 32, 伐木 30 y 0 de pesca. **No hay objetos herramienta** (las categorías 鐵鍬/鐮刀/釣竿 están vacías) y `equip` no se usa nunca. 挖礦 no es una skill de magic.xml.
- **Probabilidades**: FUN_006ab670 compacta los materiales y convierte prob en acumulada. Total = Σprob + probnone. [INF] Tirada r∈[0,total): el primer i con r < acum[i] da mat_i; si no hay ninguno, no sale nada. Los totales son 999/9999/9999999, es decir, pesos.
- Ejemplo: Copper (S) 61001: limit 3, respawn 86400 s, gather 1, dura 1, nivel 1, 1041:700 / 1042:14 / 4992:1, none 283. Árboles: limit 1-3, respawn 1200/2400/3600. Niveles por tramos: 1, 21, 41, ..., 141.
- [INF] 等級限制 es el nivel del personaje (no existe una skill de recolección). 耐久破壞: como no hay herramientas, [INF] es la pérdida de durabilidad del arma/equipo, o simplemente no se usa. Ninguna de las dos cosas se comprueba en el cliente.

### Interacción
- Clic: el cursor depende de obj+0x194 (tipoRecol 1-4 → cursores 0xf-0x12) (FUN_0054d9b0). Se usa el mismo mecanismo genérico "ActionAt(id, type 2)" que para hablar/atacar (FUN_004363a0 → FUN_004354f0 → script de sistema `R011` con el netID): ir a 1 casilla e interactuar. No hay un opcode propio de recolección. [INF] El servidor decide qué hacer según la clase del objetivo.
- Respuesta: **S→C op 13 OnAction**, acción=9 (byte @10), subtipo @11 (1-3 → animación 6; 4 → "Sit", canalización), u16 @12 = duración en ms → Lua `ShowGatherWnd` (ventana 387 "In Progress", barra de r1-500 ms). Acción 0 (idle) oculta las barras de recolección y fabricación.
- También S→C op 30 atributo 5 → ShowGatherWnd(ms). [INF] Es la canalización al usar objetos: item.xml gather_speed (採集速度) en ms, p. ej. pergamino de teletransporte 500, mecha 15000. En magic.xml, gather_speed/make_speed son % (buff 4635: 10/10).
- Cancelar: ESC con la ventana 387 abierta envía C→S **0x16** `[u8 cmd=5][u32 0]` (cmd 4 = sentarse, 5 = levantarse/cancelar).
- [INF] Lógica del servidor: comprobar nivel, enviar op13 acción 9 con 採集時間×1000 ms (menos gather_speed). Al terminar, tirar la tabla y dar el objeto. Restar 1 a un contador por nodo; al llegar a 開採上限 quitar el nodo y reaparecerlo a los 重置時間 s.
- Auto-recolectar (autoassist.txt): bot del cliente con origen, rango (20 por defecto) y lista de recursos designados.

## 3. Otros
- 0x183/0x186-0x18a ("Make", "Experiment", ...) no los usa el cliente MAO.
- EVENT_ACT_MAKE_MAT 125 (params: 物產編號, posición ComboMakeloc, TAG) existe en eventdef pero no se usa en ningún script del cliente.
