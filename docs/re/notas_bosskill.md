# MAO: Libro de BOSS / "Monster Manual" (44000) y ventana de botín (47000)

Fuentes: `decomp.c` + desensamblado de `bao.dat` (Ghidra pierde muchos argumentos en FUN_005b3490), `bosskill.txt`, `command.txt`, `ui.json`, `corpus/content.db` (monster, npc, drop, paquete update22), `mao_test/content.db` (textos, mapas, items).
Convenciones: los offsets de paquete cuentan desde el inicio del cuerpo, con el opcode u16 en +0. [INF] marca una inferencia.

## 1. Datos: tabla DAT_013b48b0 = npc/monstruos

- **Reserva:** FUN_006b8730 ("Load XML Define") hace `DAT_013b48b0 = calloc(0x14824)`, es decir 21001 punteros indexados por id.
- **Carga:** FUN_006a4ba0 lee la lista de ficheros del nodo `npc` (atributo `load`) del define. FUN_006a4a50 recorre cada fichero, y FUN_006a38b0 procesa cada nodo `<npc>`.
  - Los ficheros son `setting/big5/monster.xml` y `npc.xml` (tag `npc` en ambos, según `_origen` del corpus).
  - Se rechazan los ids ≥ 0x5209 (21001).
  - Cada registro mide 0x179 bytes. `DAT_013b48b4` guarda el id máximo cargado.
- **Campos relevantes del registro** (nombre del atributo xml → offset):
  - +0x00 `pic` (sprite; en el corpus es `sprite_id`).
  - +0x04 `name2`, +0x08 `name` (puntero a cadena).
  - **+0x0c `level`**: es el campo que se usa para ordenar.
  - +0x10 `job`, +0x14..0x1c script_attack/cast/dead, +0x20 `AI`, +0x30 `kind`, +0x34 `alignment`.
  - **+0x38 `flag`**: máscara de bits. FUN_006e8960 la construye a partir de las filas `__name__`/`__value__` del xml; cada atributo booleano (nombre en chino) con valor ≠0 hace OR de su bit.
  - **+0x50 `appear_stage1`** (出沒地點1, id de mapa).
  - +0xdc `exp`, +0xe0 `exp2`.
  - **+0xe8 `drop_normal`** (一般掉寶), **+0xec `drop_sp1`** (特殊掉寶1), **+0xf0 `drop_sp2`** (特殊掉寶2), +0xf4 `drop_sp3`.
  - La correspondencia de nombres en chino con los atributos ingleses es [INF], confirmada por los ids de ejemplo.
- **Qué es un BOSS:** un registro con `flag & 0x10000`. Es el bit `王` = `0x00010000` en las filas de definición del corpus (otros bits: 0x20000 不被怪物攻擊, 0x2000000/0x4000000 額外特殊掉寶1/2, etc.).
  - Por cada boss cargado, `DAT_0139fed0++` (tope 1000). Ese contador es el máximo de la barra "Pass %".
  - En update22 hay 641 bosses en monster.xml más 3 en npc.xml: 2653 Sunset temple stone, 2654 Sunrise Temple Stone y 2664 Maze mechanism, los tres de Lv60. Los niveles van de 1 a 265.
- **Ejemplos** (corpus `monster`, update22):

| id | name | level | pic | 一般掉寶 | 特殊掉寶1 | 特殊掉寶2 | 出沒地點1 |
|---|---|---|---|---|---|---|---|
| 10 | Flame Element | 7 | 43204 | 10 | 1184 | 1241 | 2 (Celestial Yard) |
| 15 | Wind Element | 9 | 42309 | 15 | 1185 | 1242 | – |
| 24 | Pandora | 12 | 42052 | 24 | 1189 | 1246 | 4 (Pandora Altar) |
| 25 | Fallen angel phantom | 15 | 43363 | 25 | 1189 | 1246 | 4 |

## 2. La lista (vector en client+0x1a678; begin +0x1a684, end +0x1a688)

- Cada entrada mide 8 bytes: `u16 bossId, u16 a, u16 b, u16 c`. `a`, `b` y `c` son las muertes en modo Normal, Avanzado y Excelente (string 2443, ver §3). Kills = a+b+c.
- **La construye el cliente, no el servidor.** FUN_0054b040 (inicialización de stage/mapa, recibe el id de mapa) hace tres cosas:
  1. Vacía el vector.
  2. Pone `client+0x1a694 = -1`.
  3. Para `id = 1 .. DAT_013b48b4-1`, añade `{id,0,0,0}` por cada registro con `flag & 0x10000`, en orden de id. El bucle usa `<` y deja fuera el id máximo; no importa, porque no es un boss.
  - FUN_0054b040 se llama desde varias rutas de carga de mapa (FUN_005da1c0, FUN_005df740, FUN_005d9800). [INF] Por tanto los contadores vuelven a 0 en cada cambio de mapa y el servidor tiene que reenviarlos.
- **S→C 322 (0x142), estado "stage"** → FUN_005b5680, registrado en client+0x15438 = 0x14a28 + 322·8. Formato:
  - +0 u16 opcode.
  - +2 u16 n.
  - +4 n × {u16 bossId, u16 a, u16 b, u16 c}.
  - Para cada entrada busca el bossId en el vector (FUN_005b55f0, búsqueda lineal) y sobrescribe a, b y c. Ignora los ids que no están en el vector y no añade entradas.
  - Termina llamando a `updatebosskillwnd`.
  - El paquete no lleva campo de total: el total sale de los datos locales.
- **No hay C→S.** Ni Lua ni FUN_005b3360/FUN_005b3490 envían nada al abrir o refrescar la ventana. [INF] El servidor envía 322 por iniciativa propia, al entrar en un mapa y después de cada muerte de boss.

## 3. Ventana 44000 "BOSS illustrated book"

- **Cómo se abre:** botón 45003 "Monster Manual [Alt+L]" (`OnCommandCommand3` → `CreateBossKillWnd`). También la tecla rápida de la ranura 0x1f, con modificador, en FUN_00550ae0 @0x5520ca.
- **Al abrir:** `initbosskillwnd` (FUN_005b3360) gestiona el scrollbar 44011: se oculta si hay menos de 10 entradas, y si no, tiene rango n-10. También crea el `CMonsterRoom` (IWndCustom) del control 44002.
- **Filas:** son 44050..44059 (appdata 0..9, plantilla 44099). Hijos de cada fila:

| Ctrl | Columna | Contenido |
|---|---|---|
| 44100 | Level | `"%d"` de rec+0x0c (siempre visible) |
| 44101 | BOSS Name | rec+0x08, o `"????"` si kills==0. Tooltip FUN_005f41b0: 2505 "Dwells in: %s %s" con el nombre del mapa `appear_stage1` (tabla de mapas DAT_013b4880) |
| 44102 | Diff | `"%s%s%s"`: una `"X"` por modo con muertes (a, b, c, en ese orden), o `" "` si no tiene |
| 44103 | Kills | `"%d"` a+b+c. Tooltip FUN_005f44f0: 2443 "Normal mode: %d\nAdvanced mode: %d\nExcellent mode: %d" (a, b, c) |
| 44104/05/06 | Reward | Icono 42040 (w070_01) si kills ≥ 9 / 99 / 999; si no, 42041 (w070_02) |

- **Colores de fila:** blanco 30012 si kills > 0, gris 30024 si kills == 0.
- **Tooltip de los tres iconos de recompensa** (FUN_005f3c30): muestra las tres líneas de 2455 `"/c#%s Killed %s %d times. \n Take %d%% less damage from the boss. \n Deal %d%% more damage to the boss."` con los valores (9,5,5), (99,10,10) y (999,15,15).
  - Cada línea va en amarillo `FFFF00` si se alcanza el umbral y en gris `777777` si no.
- **Recompensa:** es pasiva (5/10/15 % menos daño recibido y más daño infligido contra ese boss). No hay botón ni paquete de reclamación. [INF] La aplica el servidor.
- **44003 "Pass %":** barra con rango 0..DAT_0139fed0 (bosses cargados) y posición = número de entradas con kills > 0 (con tope en el máximo). El estilo `psShowPosOverMax` sugiere que muestra "pos/máx". [INF]
- **44002 (CUSTOM, CMonsterRoom):**
  - Dibuja el sprite `rec+0x00` (pic) del boss seleccionado, escalado para que quepa (FUN_0046aff0).
  - Si el boss tiene kills == 0, activa el modo +0x2c: dibuja con el bit de estado 8 (FUN_004f23a0(8,0)) y no anima. [INF] Es una silueta o versión oscurecida.
  - Sin selección, el sprite queda en 0.
- **44001 (título):** `"LV%03d %s"` (nivel, nombre) del boss seleccionado, `"????"` en gris si kills==0, y cadena vacía sin selección.
- **Ordenación:** botón 44005 → `OnSortBossKillListData` alterna `WND_BOSSKILL_SORTTYPE` entre 0 y 1.
  - El texto del botón muestra el modo actual: 2963 "Ranking" en el modo 0 y 2964 "Kill order" en el modo 1.
  - Solo se reordena cuando el tipo cambia respecto a la caché client+0x1a694. Esa caché vale -1 tras cada mapa, así que la primera apertura ordena en modo 0. Un paquete 322 no reordena.
  - Algoritmo: intercambio O(n²) con FUN_006bdda0.
    - **Modo 0:** clave = level si kills > 0, 0 si no; orden descendente. Primero los bosses matados de mayor a menor nivel, después los no matados de menor a mayor nivel (desempate por level ascendente).
    - **Modo 1:** clave = kills, descendente; desempate por level ascendente.
  - Las cabeceras 44006..44010 son STATIC sin OnCommand: no ordenan.
- **Selección:** `OnSelectBossKillListData` guarda `WND_BOSSKILL_SELECTINDEX = appdata` de la fila (0..9, índice visible), abre la ventana 47000 y refresca.
  - En C, el índice absoluto es `SELECTINDEX + scrollpos`, con tope n-1 (si se pasa, reescribe la global).
  - Efectos secundarios [INF]: al hacer scroll la selección se desplaza con la vista, y con SELECTINDEX=-1 y scroll>0 queda seleccionada la fila anterior a la primera visible.
  - El nivel de la fila seleccionada se resalta con FUN_0065f6d0(30012).

## 4. Ventana 47000 "BOSS drop information"

Solo se rellena si la ventana existe y está visible. 47001 = `"LV%03d %s"`, o `"????"` en gris si kills==0. Los bloques de botín se rellenan **aunque el boss no se haya matado**.

| Etiqueta | Slots | Fuente |
|---|---|---|
| 47002 "Easy" | 47050..47069 (20) | rec+0xe8 `drop_normal` |
| 47003 "Medium" (tooltip: botín [extra] en dificultad avanzada) | 47100..47114 (15) | rec+0xec `drop_sp1` |
| 47004 "Hard" (tooltip: botín [extra] en dificultad Excelente) | 47200..47209 (10) | rec+0xf0 `drop_sp2` |

- `drop_sp3` no se muestra.
- **Tabla de botín DAT_013b4994** (ids < 10001; cargador FUN_006b63b0, tag `drop` de `drop.xml`, 300 bytes por registro):
  - +0 ignore_drop, +4/+8 money ± money_range, +0xc numlow, +0x10 numup, +0x14 factor.
  - +0x1c item1..20, +0x6c count1..20, +0xbc prob1..20, +0x10c número de slots (=20).
  - +0x110 adv_factor, +0x114 adv_prob1..5 (acumulados por FUN_006b6790).
- Se muestran por orden los items con `prob ≠ 0`, como icono de item (FUN_0060ff30; slot+0xd0 = itemId).
- **GM** (`player+0x228 & 0x80000000`): ve además el porcentaje `"%0.3f"` = prob/factor·100.
  - Para i>0 el cliente usa prob[i]-prob[i-1], como si los valores fueran acumulados. En el cliente los prob1..20 no se acumulan, así que esos porcentajes salen mal. [INF] Es un bug.
- **Ejemplo:** drop 24 (Pandora, factor 10 000 000) = item 114 Giant Ax ×1 prob 360580, 115, 13495, … Drop 1189 = 106 Dagger … Drop 1246 = 138 …

## 5. Cadenas e ids

- **Strings:** 2963 "Ranking", 2964 "Kill order", 2443 (modos), 2455 (recompensa), 2505 "Dwells in: %s %s".
- **Literales:** "LV%03d %s", "????", "X", "%0.3f".
- **Colores:** 30012 blanco, 30024 gris, 30011 negro (fondo del texto % del GM).
- **Iconos:** 42040/42041 (recompensa conseguida / no conseguida), 44000 = w071_01, 47000 = w075_01.
- **Paquetes:** solo S→C 322. No hay reclamación ni petición.
