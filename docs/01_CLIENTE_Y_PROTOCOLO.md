# MAO: el cliente y su protocolo

Ingeniería inversa del cliente de **Myth Angels Online** (aomyth.com), que es
**天使之戀2 Online** (Angel Love 2, la versión taiwanesa) versión 7.7.8.4.
Comparado contra el Angel.exe 8.5.1.0 de Angels Online, que está en el almacén
de AngelsOnlinePreservation.

Todo lo de acá salió de leer los binarios con Ghidra 11.1.2 (descompilado
completo de las 16.091 funciones de `bao.dat` y de las de `angel.exe`) y de los
datos del cliente. **No hay capturas de tráfico de MAO todavía**: lo del
protocolo es estático (cómo arma y lee los mensajes el cliente), no medido en
la red.

## Los archivos del cliente

| archivo | qué es |
|---|---|
| `AOMYTH-ANGELS2.EXE` | El launcher/actualizador (MFC, 2017). Lee `UPDATER.INI`/`update.ini`, abre las páginas de aomyth.com y lanza el juego (`angel2.exe`, con `-vslogin usuario clave`). **No es el juego.** |
| `bao.dat` | **El juego**: PE32 del 29/03/2023, sin empaquetar ni cifrar (WS2_32, DirectDraw, DirectInput8). |
| `server.xml` | `<伺服器 名稱="AOMYTH-ANGELS2" 編號="12" ip="154.39.79.155" port="17311" 分流="4" fip="154.39.79.155" fport="1239"/>` |
| `data1.pak`, `update.pak`, `update2.pak`, `update19..22.pak`, `music.pak` | Los datos, en ese orden (cada uno pisa al anterior). Mismo formato que los de AO (`tools/extract_paks.py`). Faltan `update3..18`: el cliente los busca (lista `update25.pak`...`update.pak` en bao.dat) pero esta instalación no los trae. |
| `shop.xml`, `star_client.xml`, `wnddef.xml` sueltos | Más nuevos que los paks (mayo de 2024): el cliente los lee encima. |
| `save/`, `cap/` | Configuración, chat guardado y capturas de pantalla del jugador. No se usan. |

Inventario completo de los paks: `inventario_paks.tsv` (166.208 entradas, 9 GB
sin comprimir). Script: `tools/inventario.py`.

### Lo que hay adentro

- `setting/big5/*.xml`: las tablas del juego **traducidas al inglés** (el nombre
  `big5` es histórico: están en UTF-8). 120 tablas en total con las de
  `setting/` y `server/`. Pasadas a SQLite en `corpus/content.db` con
  `tools/build_content.py` (cada fila completa en la columna `datos`).
- **Datos del lado del servidor dentro del cliente**: `serv_monster.xml`,
  `serv_drop.xml`, `serv_choice.xml`, `server/battlefield5.xml`,
  `server/main_maps.xml`... AO no los traía.
- `script/*.l`: Lua 5.1 compilado (la interfaz). Descompilado con unluac a
  `extracted_luas/` (`tools/decompilar_luas.py`, 94 archivos, 0 fallos).
- `script/*.so`, `mscript/*.so`: "Smart Script" (los efectos de magia, la IA de
  los NPC), el mismo formato que AO.
- `map/*.mpc`: los mapas, mismo formato que AO (suelo, objetos, colisiones,
  NPC, generadores, puntos, rutas, el guion de diálogos y los eventos).

## MAO no es AO

Comparten el motor; el contenido es otro juego:

- **Los ids no coinciden.** El item 2 es *Knife* en MAO y *Biscuits* en AO; el
  monstruo 2 es *Grass Slime* contra *Fire Elf*; el mapa 2 es *Celestial Yard*
  contra *Riprap Coast*. 31.727 items (hasta el 40112), 2.545 monstruos, 3.467
  NPC, 393 mapas, 29.818 hechizos, 2.317 misiones.
- **19 clases** (`class.xml`): Trainee → Warrior / Hunter / Mage / Priest →
  dos avanzadas por clase (Berserker, Holy Knight, Windrunner, Xunying,
  Daiboshi, Dark lord, Exorcist, Priest), y dos ramas aparte: Spellsword
  (Magic warrior, Plain/賢者) y Fighter (Holy Fist Fighter, Magic spearman).
  AO tenía carreras armadas con 6 habilidades de 36.
- **Mundo de mitología griega por "stages"**: ciudades (主城), pasillos
  (通道), etapas (關卡) y etapas de jefe (BOSS關卡). Las etapas tienen
  `平行空間` (espacios paralelos), `副本基本時間` (tiempo), `副本經驗`/`副本金錢`
  (premio al terminar) y `下一關` (la siguiente). Se viaja con el **mapa del
  mundo** (`mapselect.xml`, 50 páginas) que abre el evento
  `EVENT_ACT_OPEN_PARAMAP_SELECT` (66) de un piso de la ciudad o el NPC Portal.
- **Muñeco de 14 capas** (ver `game/server/doll.py`).
- `level.xml` llega al nivel 301.

## Transporte: idéntico a AO

Medido en `FUN_007aaf20` (lector), `FUN_007ab5a0` (emisor) y `FUN_007aa210`
(checksum) de bao.dat:

- Cabecera de 6 bytes: largo `^ 0x1357`, secuencia `^ largo`, flags `^ (largo & 0xFF)`
  (bit 0 cifrado, bit 7 comprimido), checksum del payload en claro.
- Checksum: arranca en `0xD31F`, XOR de u16, rotación por los 4 bits bajos.
- Cifrado con padding a 16. La secuencia del emisor vuelve a 1 al llegar a `0x7FFF`.
- Sub-mensajes `[u16 largo][u16 opcode][...]`.
- **Hasta los offsets del objeto socket son los de AO**: `+0x2FC20` función de
  descifrado cruda, `+0x2FC24` su contexto, `+0x2FC28` cripto de recepción,
  `+0x2FC2C` de envío.
- Hello (`FUN_007ab4f0`, secuencia `0xFFFF`): `[u32 largo][clave]` y, si no hay
  objeto cripto, `[u32][código x86][u32][contexto]` (el cifrador embebido de
  AO, con la misma advertencia de ejecución remota).
- Clases RTTI: `CCrypt_XOR`, `CCrypt_XOR2`, `CCrypt_BLOWFISH`, `CCrypt_MARS`,
  `CCrypt_RC62`, `CCrypt_RIJNDAEL`, `CMySocket`, `CMyPacket`.

Por lo tanto `proto/framing.py` y `proto/handshake.py` de AO sirven tal cual.

## El login (0x0002): la contraseña viaja en claro

Esto destraba algo que AO daba por imposible ("el bloque de autenticación sigue
sin descifrar"). `FUN_0049f4c0` de bao.dat, **idéntico byte a byte a
`FUN_0051af80` del Angel.exe de AO**:

```
+0x00 u16   0x0002
+0x02 char  usuario
+0x17 32 B  contraseña EN CLARO cifrada con Blowfish, clave fija "d593b7880791f844"
+0x38 16 B  huella: MD5("WINDOWS" + versión)
+0x49 u16   N
+0x4b N B   adaptadores de red (MAC + IPv4), Blowfish con "8#49-!)032$2+5$mv8932uyeA@+_0A1="
```

El cliente calcula el MD5 de la contraseña, lo escribe en `+0x17` y en la línea
siguiente lo pisa con un `strcpy` de la contraseña. El Blowfish es el estándar
(tablas de pi en `0x0083BD40`), pero cada mitad de 32 bits del bloque se lee
little-endian. `tools/login_0002.py` lo implementa sin librerías y pasa el
vector de Schneier; **falta probarlo contra un 0x0002 capturado**. El corpus de
AO tiene capturas de login: con esto se puede validar la contraseña en su
servidor.

La respuesta del servidor de login también es la de AO: el handler del `0x0002`
(`FUN_0049f930`) lee la lista de personajes y el del `0x0006` (`FUN_004cfa60`)
recibe el redirect al mundo (IP en `+9`, puerto en `+0x19`).

## Los mensajes del servidor (s2c)

MAO no usa un `switch`: cada "Proc" (CLoginProc, CReloginProc, CCharProc,
CStageProc, CSubsetProc...) tiene una tabla de punteros indexada por opcode y
un despachador de 8 líneas (`(this + base + op * 8)(msg)`). Las tablas se llenan
en los constructores:

| Proc | base | constructor | opcodes |
|---|---|---|---|
| CStageProc (el mundo) | `+0x14A28` | `FUN_0057d780` | 196, del `0x0002` al `0x0191` |
| CCharProc (personajes) | `+0x48` | `FUN_00448150` | 10 (`0x0003`..`0x000D`) |
| CLoginProc | `+0x20` | `FUN_0049e740` | `0x0002` |
| CReloginProc | `+0x20` | `FUN_004ceab0`, `FUN_004cf750` | `0x0002`, `0x0006` |

Lista completa con el handler de cada uno: `docs/opcodes_s2c.tsv`. Un ejemplo
leído entero: el `0x0016` (`FUN_0058bf80`) es la lista de atributos de una
entidad, `[u32 entidad][u8 n][n × (u8 atributo, u32 valor)]`, con una segunda
tabla de 83 handlers por atributo en `+0x18630` (`FUN_00592d90`).

**Pendiente:** cruzar opcode por opcode contra el de AO. El de AO se despacha
con una tabla de saltos en `0x5e5887` (`(off − 0x7b0) / 16`); los handlers ya
identificados en AO (`0x0005` moverse en `0x5ec88a`, `0x000A` golpe en
`0x5ecbd0`, `0x0011` casteo en `0x5f0420`) permiten emparejar por forma.

## Los mensajes del cliente (c2s)

Todo envío pasa por `FUN_007a97b0` (191 llamadas). Leyendo el armado de cada
una (`FUN_00406940(largo)` + `*buffer = opcode`) salen **118 opcodes**:
`docs/opcodes_c2s.tsv`. Es una lectura heurística del descompilado: sirve como
mapa, no como especificación.

## Cómo se repite el análisis

```
# en la nube o en cualquier Linux con Java 17+
analyzeHeadless <proyecto> bao -import bao.dat -postScript DecompAll.java decomp.c
```

`DecompAll.java` y `Vtables.java` (vtables por RTTI) están en `tools/ghidra/`.

## Crear personaje (c2s 0x0003): la clase va en el mensaje

`FUN_00448ea0` arma un mensaje de 0x3C bytes:

```
+0x00 u16  0x0003
+0x02 u8   ranura (this+0x105c)
+0x03..07  5 bytes de la ranura (tabla de personajes en 0x0091c9dc, 0x85 bytes por ranura): genero, peinado, colores
+0x08 u8   CLASE (this+0x34)
+0x09 16 B nombre
+0x33 u16  0
+0x35..3b  7 datos de perfil (this+0x38..0x50): mes y dia de nacimiento, y cinco listas
           de string.xml (personalidad 1371.., contextura 1411.. / 1431..)
```

`FUN_0044bc80` es el que cambia la clase en la pantalla: solo acepta 1, 2, 3, 4,
13 y 16 (Warrior, Hunter, Mage, Priest, Spellsword, Fighter), elige uno de seis
modelos de muestra y muestra el texto `help` de esa clase. O sea: en MAO la
clase se elige al crear. Trainee (0) no se usa; las avanzadas se toman despues
en Eye of the Sky (mapa 121, `EVENT_ACT_SETJOB` 110 con las clases 5..18).

## Habilidades

Todo de los datos (ver `game/server/habilidades.py`):

- Cada habilidad es una linea de `magic.xml`: misma pestana (`技能限制1`) y
  mismo nombre con el numero romano (Mighty Slash I..X = 1001..1010).
  `群組編號` es el grupo de exclusion, no la identidad (el 201 tiene Basic Shot
  y Wild Hunt).
- `學習方式`: 0 = pergamino (`卷軸`, `動態資料1` = el hechizo) o inicial; 1 =
  se sube con experiencia de habilidad (`學習需求` = cuanta); 2 = con puntos
  de habilidad. Lo dice el Skill Vendor de Celestial Athens (msg 10124,
  10125, 10128) y la ventana (string 2512 "Upgrade cost: %I64u Skill EXP",
  2513 "Upgrade cost: %d Skill Point").
- Experiencia de habilidad por monstruo: `monster.xml` `技能經驗` (string 503).
  `level.xml` `技能` crece con el nivel (393.620 al 46, cuando Mighty Slash X
  cuesta 340.952): lo usamos como tope (hipotesis; string 3376 habla de un
  "upper limit").
- Las pestanas: `skill.xml` (ids 4..27 en el orden de los `技能限制1`).
- Iconos: `setting/skillicon.xml`; efectos: `shape/magic/NNN/` (`特效編號`).

### La ventana de habilidades (medido en bao.dat)

- `wnd06.xml` ventana 36000 "Skill": pestañas 36001 *Active* / 36002 *Passive*
  (+ 65001 *2nd Job*, 65600 *Secrets* en la interfaz nueva). Active (36003):
  columnas *Universal* (36030..), la clase (36050..36066: 8 + 1 + 8) y
  *Mysteries* (36090..36097). Passive (36004): *Universal*, las dos ramas
  (cabeceras = string `2100 + clase` y `2104 + clase`, o sea class.xml
  `skillStr1/2`) y *Mysteries* (71401..71408, "Open when character level is
  100 / 112 / … / 184"). Cada casilla: icono, nivel y botón + (36300..).
- `FUN_0062a180(columna, clase)`: la lista fija de hechizos de cada columna
  (0 universal activa 101..171, 1 la clase, 3 universal pasiva 301..371, 4/5
  las ramas, 7 la 2nd Job: 3611 + 38 líneas de a 10, 9 las Second Job
  Passives: 16). Copiada en `habilidades.py`.
- `FUN_0062c0d0`: el nivel aprendido de una línea = el mayor `base+k`
  aprendido con el mismo `群組編號`. `FUN_00511680` (botón +): c2s `0x28` con el
  hechizo.
- `FUN_00630780`: las listas de secretos (ventanas 37000 / 38000) agrupan los
  hechizos aprendidos por `群組編號` y muestran el de mayor nivel; el + usa las
  mismas reglas (`學習方式` 1 = experiencia, 2 = puntos).
- Ventana 66002 (estación de experiencia): "Every 5 silver can increase 1
  skill experience point, up to a maximum of 70%".

### Mecánicas de `magic.xml` que usa el servidor

Lo que sale de los campos (y lo que es regla nuestra, marcado (h)):

- **Estados** (`魔法狀態`): lista de bits (`magic.xml` ALIAS/DEFINE: 暈眩 =
  1,2,3; 沉默 2; 封招 3; 捆綁 4; 恐懼 1,2,3,12; 媚惑 13; 隱身 9; 隱遁 21;
  29/30 inmune a lo físico / mágico). Aturdido no se mueve ni pega ni lanza;
  atado no camina; miedo corre al azar. Las inmunidades del monstruo
  (`免疫暈`, `免疫無法動作`, `免疫無法移動`, `免疫移動緩慢`, `免疫媚惑`,
  `免疫無法施法`, `免疫無法施招`) sacan los bits; si no queda ninguno el estado
  no se pone (los jefes: Jackson the Great Stone).
- **Elementos**: `火焰攻擊`/`火焰機率` (y rayo, hielo, sombra) del hechizo y de
  los buffs del atacante, contra `res_fire`… del monstruo (9999 = inmune) o
  las resistencias del equipo del jugador; resta plana (h).
- **Lámparas de SP**: `消耗SP燈` va en centésimos de lámpara (Fury Attack I:
  100; los secretos de 6★: 200; los pergaminos de SP 4742..4746: 100..500;
  Ghost Tactics "Recover 2sp every 2 seconds"). Por dentro, como lo medido
  en AO: 1000 por lámpara, +100 por golpe dado, +70 por golpe recibido, 2
  lámparas (h para MAO).
- **BP**: `BP` lo suma al usarla (Change Stance +10), `消耗BP` lo gasta,
  `BP最大值` sube el tope; lo tienen el Berserker y la línea del Fighter (tope
  base 10, h).
- **Invocar** (`召喚型`): `動態參數1` = el monstruo de `monster.xml` (Call to
  Valor I → Loire 1415), `動態參數2` = segundos. Pelea del lado del dueño con
  su `攻擊法術1` cada `後置時間` (Lava storm, 4 s); `不被怪物攻擊` = los
  monstruos se lo pasan al dueño. Lo que mata cuenta para el dueño.
- **Transformarse** (`變身型`): `動態參數1` = el sprite (Killing Wolf I →
  43703); mientras dura, `常態觸發` lanza su `觸發法術` (Deadly Claw I, cada 1 s
  alrededor).
- **Posturas** (`公式 43`, Change Stance): alterna entre los buffs de
  `動態參數1` / `動態參數2` (Tiger 29906 / Crane 29907, `死亡不消失`); los
  derivados que piden la postura (`消耗法術` con cantidad 0) solo salen con ella.
- **Empujar** (`公式 8`, `動態參數1` casillas) y **cargar** (`公式 14`, Charge:
  hasta el blanco, h). `直接傷害` suma fijo después de la defensa (h).
- Los ataques con `對象 自己` y `範圍` pegan alrededor del lanzador (Fury
  Attack 3961, Deadly Claw 11261).

### Etapas (關卡)

- `stage.xml`: `動態空間 是` (copia al entrar), `平行空間`, `分配類型 隊伍或個人`,
  `副本基本時間` (s), `副本經驗` / `副本經驗2` (habilidad) / `副本金錢`,
  `副本掉寶1..N` (**tablas de `serv_drop`**, no objetos: 7035 es "Customs
  clearance bag"), `下一關1`, `副本入口` + `副本入口tag` (la vuelta).
- **Los códigos de acción de los eventos** son los de `eventdef.xml` en orden,
  corridos en **3 desde el 12** (los de antes del 12 van corridos en 0-2): 52
  `CHANGE_STATICOBJ`, 67 `SHOW_PIC_SP`, 68 `SHOW_SCORE_BOARD`, 70
  `SHOW_PIC_SP2`, 41/42 caídas de objetos de misión, 44 `SET_TARGET_LIFE`, 21
  `MAKE_NPC`. Comprobado con los parámetros (771 = `新GO` y 803 =
  `任務完成name` en `common.obd`). Las condiciones van sin corrimiento (14 =
  `GENERATOR_ALIVE`). Disparadores (`觸發方式`): 3 碰撞, 4 死亡(隊伍), 10
  物件建立後, 11 死亡(個人), 14 進入地圖, 15 時限歸零.
- El TAG de un objeto o generador del `.mpc` es `u16[4] >> 8` (las columnas de
  luz 101, 102…; los generadores, su grupo 51, 52…).
- Ventanas: 58700 (el reloj, cifras `shape/font/i048..i058`), 32000 "Instance
  Run Results" y 32150 "Do you want to go to the next level?"
  (`mapselect.lua`: `CloseMapPlayerScoreWnd` → netcommand 54, `GoNextStage`).
- Cifras: `common.obd` 數字6..12 = `a00`, `a10`, `a20`, `a30`, `a40`, `a80`
  (diez de cada color); `combo/dead_0..9` + `死亡骷髏` (`w058`) el contador;
  `CriticalBao` = `w043`.
- **Tinte de Angel.exe**: `tools/sprites.py` tenía dos `tenir()`; la segunda (la
  aproximación vieja por distancia RGB) pisaba a la exacta y los RGB565 directos
  casi no se teñían (las columnas de luz salían arcoíris). Quedó la exacta.
- El portal de MAO es el objeto `地板點(一般)` (60037); el 60001 que AO dibuja
  como tornado en MAO es `TAG-黑`, una marca oculta. El cartel con el nombre de
  cada salida es el NPC `場景名稱指示` (40099), una bola de luz `WHITELIGHT`.

## Etapas, IA y mapa del mundo (r: aggro / mapas)

- **`setting/eventdef.xml` trae `<DEFINE EVENT_ACT_*="n">` y `<DEFINE EVENT_COND_*>`**:
  son los números de verdad (21 MAKE_NPC, 33 ENABLE_GENERATOR, 38 SET_LIFE, 44
  SET_TARGET_LIFE, 52 CHANGE_STATICOBJ, 53 GOTO_TAG, 54 CAST, 60 ENABLE_TIMER,
  67 SHOW_PIC_SP, 68 SHOW_SCORE_BOARD, 76 SET_INSTANCE_ENTER, 78
  SET_MAP_PARMANENT_BUFF, 81 SET_TRIGGERTIME, 85 CHANGE_EVENT, 101
  FORCE_ALLPLAYER_TO_MAP, 102 REMOVE_NPC_AT_MAP_BY_TAG). Disparadores: 0 無 (los
  relojes), 1 踏入, 2 按下, 3 碰撞, 4 死亡(隊伍), 5 定時, 10 物件建立後, 11
  死亡(個人), 14 進入地圖, 15 時限歸零.
- **`SP_ATTRIB_HITTEST`** (server.obd) es "se choca": las columnas `光柱閘門`, las
  marcas ocultas `TAG-黃2(4格)` / `TEST黃(1格)`, el fuego `大藍火`, el piso `地板點`.
  Si el objeto tiene evento, chocarlo lo corre (碰撞: los pisos que teletransportan
  con 53 GOTO_TAG); si no, tapa el paso. Una CHANGE_STATICOBJ a NULLSHP lo saca y
  a otro con HITTEST lo vuelve a poner (las columnas se cierran detrás).
- Las **marcas** (`TAG-*`, clase `marca`) también llevan evento en u16[6].
- **`.mpc`**: 0x18 objetos (74 bytes), 0x3c el guion (xml), 0x44 las rutas de
  patrulla (id, ?, ?, n puntos, puntos en píxeles). Los relojes `計時器`: u16[4]>>8
  TAG, u16[6] evento, u16[13] segundos, u16[15] prendido. Hay generadores fuera
  del mapa (bit 2 de la grilla) o fuera de los bordes (Albert de Emerald Lake en
  el lago, Emperor Bao de Liangshan en x 526).
- **`simpleai.xml`** (corpus `simpleai`, 826 reglas): `cond_type` 判斷類型
  (進入戰鬥, 自身血量介於, 目標血量介於, 距離目標介於, 自己死亡, 目標死亡,
  使用攻擊法術觸發, 位於TAG座標, 位於座標, 玩家位於TAG座標, npc周圍觸發…),
  `cond_v1/2`, `trigger_interval` (s) y hasta tres `動作N` con `機率` (%),
  `值1..3` y `喊話` (un msg). 變換AI encadena reglas; los monstruos traen hasta
  tres guiones (SimAI, SimAI2, SimAI3). Los "trigger" (Pandora trigger, AI 2,
  99999 de vida) llaman al jefe con 強迫產生器產生一隻怪.
- **Ventana 30000 "Instance"** (wnd06.xml, `mapselect.lua`): el dibujo del mapa en
  el recuadro 30007 (18,28, 512x381; icono 30100 = `\smap\080`; el 圖片 8000N de
  `mapselect.xml` es `shape/smap/areaNN.shp`, 511x381, h por el tamaño), los
  botones "★" 30008.. con el icono `w050` (dos cuadros que titilan), Quick entry,
  New Instance (31500: Public Yes/No, **Mode Easy / Medium / Hard** =
  `PARA_MAP_CREATE_MODE` 0..2, reparto del botín) y Reset Instance. Strings 2254
  "Enter Instance", 2257-2259 Easy/Medium/Hard, 3478 "The higher the difficulty of
  the dungeon, the richer the experience…". Cuánto cambia cada dificultad no está.
- `stage.xml`: 名稱備註 `關卡` / `BOSS關卡` (las de jefe piden 進入需求物品 y gastan
  刪除數量), 開啟副本開關 (la etapa que abre), 文字檔 (nivel sugerido, gente).
  座標x/yN de `mapselect.xml` son píxeles del dibujo, no casillas.
