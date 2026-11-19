# MAO: Territorios de gremio (領地 / "Terras" / "Domain")

- **Binario:** `bao.dat` (7.7.8.4, desempaquetado).
- **Lua:** los `script/*.l` del cliente, leidos con `tools/lua51.py`.
- **XML de ventanas:** `setting/big5/wnd0N.xml` (hacia falta el original: `ui.json` no conserva `OnMoveIn` / `OnMoveOut`).
- **Desensamblado:** con las herramientas propias de `tools/`.
- **Convenciones:**
  - `G` = `*0x927030`.
  - `B` = bloque de gremio en `G+0x19345`. Así, `B+0xc` nombre = `G+0x19351`, `B+0x86` logo = `G+0x193cb` y `B+0x8a` nivel = `G+0x193cf`.
  - `W` = objeto mapa de escena / mundo en `*(G+0x192e8)` (clase `CStageMap`).
  - `MI[id]` = registro mapinfo, puntero en `*0x13b4880 + 4*id` (id < 1001).
  - **(h)** marca una hipótesis. Lo demás está leído en el código o en los datos.
- **Numeración de opcodes:** se usa la de `macrepo/docs/opcodes_s2c.tsv`. **¡Ojo!** `re_exe/tools/out/s2c_handlers.txt` va desplazado −2: allí 317 = `0x5aa4a0`, pero el opcode real es 0x13F = 319. Lo confirma el evento de gremio, que es 0x54 = 84 en `0x5a71e0` (el .txt pone 82).

---

## 0. Resumen

1. **Qué es un territorio.** Es uno de los **160 mapas de mazmorra/instancia** ("關卡", "BOSS關卡") que tienen `minscore` (領地最低積分) ≠ 0. Cada uno pertenece a una ciudad por `belongto` (所屬主城). En el cliente:
   - un gremio **posee** el mapa (lista S→C 0x140);
   - existe un **ranking top-3 de puntos de territorio por mapa** (S→C 0x13F);
   - el cliente conoce **los puntos de mi gremio en cada mapa** (S→C 0x141).
2. **Qué enseña el cliente** (todo en el mapa de mundo, ventana 556, y en el gremio 572):
   - sobre el mapa, el nombre del gremio dueño (o `---`) y su logo;
   - al pasar el ratón, el popup **56504** "[mapa] ranking": dueño, top-3 con puntos, mis puntos, **"To Capture: minscore"** y **"To Maintain: keepbonus"**;
   - en la pestaña del gremio, "Terras: n / 3";
   - un botón para **renunciar** (629 → ventana 57800 → C→S 0x43, evento 33).
3. **`維持獎勵` (keepbonus)** el cliente lo enseña literalmente como **"To Maintain:%d"** (string 2545). **`領地最低積分` (minscore)**, como **"To Capture: %d"** (2543).
4. **El cliente no calcula nada.** No hay fórmula de puntos, ni regla de ocupación, ni reset semanal, ni bono de EXP o de botín. Solo hace cuatro cosas con lógica propia:
   - el máximo "3" de "Terras", que es solo texto;
   - el filtro de mapas que se pueden abandonar;
   - un **descuento de tienda NPC** si estás en un mapa de tu gremio: ×0,90 el presidente y ×0,95 el resto;
   - dibujar los logos (icono 800+logo o PNG).
5. **Ciudades.** Su dueño es otro sistema: guerra de castillo / BF4, campos de batalla 66-69. Va por S→C 0x154 y el popup **56530** "Guild Territory".
6. **Guiones.** Las condiciones y acciones específicas de territorio existen en `eventdef.xml` pero **no se usan en ningún guion**: COND 27 MAP_OWN_GUILD, COND 28 HAVE_GUILD_REGION y ACT 50 GOTO_GUILD_REGION.

---

## 1. Cadenas (textos) y quién las usa

### 1.1 Cadenas de `string`

| id | Texto | Uso en el cliente |
|---|---|---|
| 646 | "Are you sure you want to give up %s's territory?" | Lua `OnGiveupRegion` (guild.l), ventana 644. **Código muerto**: ninguna ventana del XML llama a `OnGiveupRegion` y el `%s` lo rellena `getcurmembername()` |
| 1756 | "Territory-%s has been abandoned." | S→C 0x54 evento 14, `0x5a7907` → `0x5a796e`. `%s` = `MI[a].name` (a = u32@2 = mapa) |
| 2531 | "%s in [%s]: Added %d territory points!" | S→C 0x54 evento 32, `0x5a79a6` → `0x5a7a4b`. `%s` = nombre@0xb (miembro), `[%s]` = `MI[b@0x1c].name`, `%d` = c@0x20. Exige que a@2 sea un miembro conocido (`0x519be0`) |
| 2499 | "Abandoned territory [%s]." | S→C 0x54 evento 33, `0x5a7d2b` → `0x5a7d86`. `[%s]` = `MI[b@0x1c].name` |
| 2543 | "To Capture: %d" | `showdomaininfo` `0x610f60` → control 56523, con `MI.minscore` (+0x84) |
| 2544 | "[%s] ranking" | `0x610eaa` → 56520 (título del popup), con `MI.name` |
| 2545 | "To Maintain:%d" | `0x610f05` → 56518, con `MI.keepbonus` (+0x88) |
| 1788 | "No guild" | 56519 / 56534 sin dueño (`0x610e50`, `0x610a3b`); filas vacías del top-3 (`0x6110ad`); sin gremio propio (`0x61121d`) |
| 1780 | "There is no guild territory!" | Sin referencias en el cliente → la manda el servidor por id (h: ACT 50 GOTO_GUILD_REGION sin territorio) |
| 1785 | "%s has been occupied by %s guild and has become %s's territory." | Ídem, servidor (h: anuncio de ocupación) |
| 1786 | "%s has been occupied and has become %s's territory." | Ídem |
| 1787 | "No territory" | Ídem |
| 1790 | "It will be transferred back to the guild territory in %s seconds." | Ídem (h: cuenta atrás de ACT 50) |
| 1791 | "…back to the main city in %s seconds." | Ídem |
| 1792 | "Marker point %s is currently %s's territory and cannot be teleported." | Ídem (marcador de mapa 1774-1779 contra territorio ajeno) |
| 1793 | "The totem war has begun and territory cannot be given up." | Ídem (h: respuesta a C→S 0x43 evento 33 durante la guerra de tótems) |
| 2456 | "☆[%s] occupied the territory [%s]." | Ídem (h: difusión global) |
| 2498 | "★[%s] gave up territory [%s]." | Ídem. **Ojo:** `0x645162 push 0x9c2` es un id de ventana, no esta cadena |
| 2766 | "Entering %s' territory." | Sin referencias → servidor. **Ojo:** `0x450486 add eax,0xace` es aritmética, no esta cadena |
| 2767 | "Entering controlled territory, you will be forced to exit the map after %s seconds." | Servidor |
| 2780 | "Non-territorial members cannot enter the city." | Servidor (h: ciudad / BF4) |
| 2676, 2763-2765, 2781, 2782 | Asedio de ciudad | Servidor (guerra de ciudad, fuera del tema) |
| 2470 | "In in %s , I added %d guild points!" | Sin referencias en el cliente (h: servidor) |

### 1.2 Mensajes (`msg`) relevantes

Ninguno lo usa el código C. Salen en guiones o tutoriales.

- **5449:** "…when the guild grows to level 5, you can start occupying the guild territory!!". Es el requisito de nivel 5, que valida el servidor (h).
- **10240** y **15474-15481** (tutorial "Guild Territory"):
  - mapa de mundo (Alt+M) → "World Map" → casilla "display guild": cambia el nombre del lugar por el del gremio dueño o "not occupied" (el cliente pinta `---`);
  - al pasar o pulsar sobre el nombre se ve el estado del territorio y el ranking de gremios;
  - beneficio: "la reputación del gremio sube mucho y los miembros que luchan en la mazmorra ganan **más EXP y más drop**";
  - "con varios territorios el ratio de recompensa sube en cadena".
  - Nada de esto se calcula en el cliente.
- **40863 / 40912 / 80707:** el cónsul paga "salario" al gremio que ocupa la **ciudad**. Es la guerra de ciudad: COND 66 BF4_ISMAPOWNER, guion del mapa 1. No es el sistema de territorios.

### 1.3 Textos de UI

- 593 "Terras:".
- 629 tooltip "Give up guild territory".
- 57805 "Please select the territory you want to give up:".
- 57803 "Please select territory".
- 57801 "Give up", 57802 "Cancel".
- 56520 "Territory points ranking" (título por defecto; se sobrescribe con 2544).
- 56531 "Guild Territory".
- 12247 "Show guild", 12248 "Area name".

---

## 2. Datos: mapinfo (parser `0x6a1550`, registro de 0x94 bytes)

Nombre de campo del XML → offset en el registro:

| Columna (content.db) | Tag del parser | Offset | Uso en el código |
|---|---|---|---|
| 副本經驗 / 副本經驗2 / 副本金錢 | stageexp / stageexp2 / stagemoney | +0x6c / +0x70 / +0x74 | Ventanas de instancia, no territorio |
| 副本掉寶1/2/3 | stagedrop1..3 | +0x78 / +0x7c / +0x80 | |
| **領地最低積分** | **minscore** | **+0x84** | "To Capture: %d". Si ≠ 0, el mapa recibe etiqueta 56503 en el mapa de mundo (`0x53c565`). También filtra `changeinstance` |
| **維持獎勵** | **keepbonus** | **+0x88** | Solo "To Maintain:%d" (`0x610f05`) |
| **所屬主城** | **belongto** | **+0x8c** | Ver detalle debajo |
| 指定管理器 | assignbattlemanager | +0x90 | |
| 動態空間 / 平行空間 / 副本入口 / 副本入口tag | dynamictype / max_parallel / enter_map / enter_map_tag | +0x30 / +0x2c / +0x48 / +0x4c | Selección de instancia, no territorio |

Usos de `belongto` (+0x8c):
- solo cuentan, se listan y se pueden abandonar los mapas con `belongto > 0` (`0x624ee9`, `0x63c421`);
- esos mapas reciben el icono de logo 56521 en el mapa de mundo (`0x53c64a`);
- S→C 0x154 replica el registro bajo la clave `belongto` (`0x5ab32b`);
- `changeinstance` lo compara con la tabla de ciudades `0x8945e8` = [0, 1, 6, 17, 44, 91, 108, 141, 161, 175, 196, 212, 233, 259, 270, 281, 292, 323, 334, 345, 356].

### 2.1 Valores de content.db

- **160 mapas** tienen 領地最低積分 y **159** tienen 維持獎勵. El 188 "Hall of Valor" tiene minscore 20000 y no tiene keepbonus.
- **182 mapas** tienen 所屬主城. Incluye los campos de batalla 66-70 (→ ciudades 1/6/17/44) y las instancias de cada ciudad.

Rangos por ciudad (`belongto`):

| Ciudad | Mapas | minscore | keepbonus |
|---|---|---|---|
| 1 | 3 | 50..220 | 5..11 |
| 6 | 8 | 220..1740 | 11..29 |
| 17 | 15 | 1160..7800 | 29..65 |
| 44 | 15 | 2250..9600 | 45..80 |
| 91 | 6 | 4860..10800 | 81..90 |
| 108 | 6 | 5400..11880 | 90..99 |
| 141 | 7 | 3300..13680 | 55..114 |
| 161 / 175 | 6 + 6 | 6900..15000 | 115..125 |
| 184 | 4 | 5400..20000 | 0..114 |
| 196 | 6 | 7680..16200 | 126..135 |
| 212 | 12 | 8880..18600 | 137..155 |
| 233 | 12 | 11280..21000 | 156..175 |
| 259 / 270 / 281 / 292 | 6 cada una | 13680..22200 | 176..195 |
| 323 | 6 | 15708..26862 | 186..195 |
| 334 | 6 | 17278..29548 | 186..195 |
| 345 | 6 | 19005..32502 | 186..195 |
| 356 | 6 | 20905..35752 | 186..195 |
| 367 | 6 | 22995..39327 | 186..195 |

- `keepbonus` crece ≈ como el nivel del mapa. `minscore` ≈ 10..200 × `keepbonus`: mediana ×75; en las BOSS ≈ ×2 respecto a los mapas normales de la misma zona.
- Ejemplos de la ciudad 1:

| Mapa | minscore | keepbonus |
|---|---|---|
| 2 | 50 | 5 |
| 3 | 80 | 8 |
| 4 BOSS | 220 | 11 |

- **(h)** `keepbonus` = puntos que hay que seguir aportando (o que se descuentan) por periodo para conservar el territorio. Puede que el nombre de columna "獎勵" (recompensa) indique que el servidor además lo usaba como premio. **El cliente solo dice "To Maintain".**

---

## 3. Estado en el cliente (`G`)

Los contenedores son `std::map` de MSVC: cabecera de 0x20 bytes y tamaño en +0x1c.

| Offset | Tipo | Lo llena | Contenido |
|---|---|---|---|
| `G+0x1953c` | map<mapId, Rank*> (Rank = 0x5b bytes) | S→C 0x13F | Ranking top-3 por mapa: `+0` mapId, `+4` guildId[3], `+0x10` logo[3], `+0x1c` puntos[3], `+0x28` nombre[3][17] |
| `G+0x1955c` | map<mapId, Owner*> (0x21 bytes) | S→C 0x140 | Dueño de cada territorio: `+0` mapId, `+4` guildId, `+8` u32 **?**, `+0xc` logo, `+0x10` nombreGremio[17] |
| `G+0x1957c` | map<mapId, City*> (0x21 bytes) | S→C 0x154 | Dueño de ciudad / campo de batalla: `+0` mapId, `+4` guildId, `+8` nombre[17], `+0x19` logo, `+0x1d` u32 **?** (h: nº de defensas, cf. 2676 / COND 64) |
| `G+0x1959c` | map<mapId, u32> | S→C 0x141 | **Mis puntos** (los de mi gremio) en cada mapa |
| `G+0x19538` | u32 | `0x63be90` | Nº de territorios propios (para "%d / 3"). S→C 0x140 lo pone a 0 y se recalcula al refrescar la ventana de gremio |
| `W+0xf2` / `W+0xf3` | u8 | `showguildname` (`0x5100c0`) / `showplacename` (`0x510100`) | Casillas 12247 / 12248. Por defecto 0 / 1 (`0x53ac23`) |
| `W+0x41c` | map<mapId, CWnd*> | `0x53c400` | Etiqueta del mapa en el mapa de mundo: plantilla 56503 (territorio) o 56540 (ciudad); appdata = mapId |
| `W+0x43c` | map<mapId, CWnd*> | `0x53c400` | Icono de logo (plantilla 56521); lo actualizan 0x140 y 0x154 |

- **Nada se borra de 0x1953c, 0x1955c ni 0x1959c**: solo se insertan o sobrescriben. Únicamente 0x154 hace sustitución completa (borra las ciudades que no vienen, `0x5aab69..0x5ab0a9`, y limpia su icono). Se vacían al destruir el objeto juego (`0x546770`).
- Por tanto, para "liberar" un territorio el servidor debe reenviar 0x140 con **guildId = 0** para ese mapa (h). El cliente trata guildId 0 como libre: `---`, "No guild", no cuenta, no se lista.

---

## 4. Protocolo

### 4.1 S→C (ningún mensaje se pide desde el cliente: el servidor los empuja; h: al entrar y en cada cambio)

**0x13F (319) Ranking de territorios** — `0x5aa4a0`

Formato: `{u16 op, u16 n@2, n × Rank(0x5b)@4}`. Rank:

| Offset | Campo |
|---|---|
| +0 | u32 mapId |
| +4 | u32 guildId[3] |
| +0x10 | u32 logo[3] |
| +0x1c | u32 puntos[3] |
| +0x28 | char nombre[3][17] |

Se copia en `G+0x1953c[mapId]`, recortando los nombres a 16 caracteres + NUL.

**0x140 (320) Dueños de territorio** — `0x5aa700`

Formato: `{u16 op, u16 n@2, n × Owner(0x21)@4}`. Owner:

| Offset | Campo |
|---|---|
| +0 | u32 mapId |
| +4 | u32 guildId |
| +8 | u32 ? (h) |
| +0xc | u32 logo |
| +0x10 | char nombre[17] |

Qué hace:
1. Pone `G+0x19538 = 0`.
2. Copia cada registro en `G+0x1955c[mapId]`.
3. Busca `W+0x43c[mapId]` (`0x53f220`). Si logo ≠ 0, pone el icono **0x320 + logo** (= 800 + logo). Si logo = 0, carga el PNG `save\pic\%02d_%s_logo.png` (servidor `*0x91cbe8`, nombre del gremio); si no existe, lo pide con `0x562960` / `0x464060` (descarga del logo).
4. Al final llama a `0x54a2c0(0x1b)`, el refresco de la ventana de gremio.

**0x141 (321) Mis puntos por mapa** — `0x5a82e0`

Formato: `{u16 op, ?@2..5, u8 n@6, n × {u32 mapId, u32 puntos}@7}`. Hace `G+0x1959c[mapId] = puntos`. Los bytes @2..5 no se leen (h: guildId).

**0x154 (340) Dueños de ciudad** — `0x5aab00`

Formato: `{u16 op, u16 n@2, n × City(0x21)@4}`. City:

| Offset | Campo |
|---|---|
| +0 | u32 mapId |
| +4 | u32 guildId |
| +8 | char nombre[17] |
| +0x19 | u32 logo |
| +0x1d | u32 ? |

Qué hace:
1. Si ya había datos, borra las claves que no vienen en el paquete (ni como mapId ni como su `belongto`) y quita su icono.
2. Inserta cada registro en `G+0x1957c[mapId]`.
3. Si `MI[mapId].belongto > 0`, **lo copia también bajo la clave `belongto`**. Así, el registro del campo de batalla 66/67/68/69 marca la ciudad 1/6/17/44.
4. Pone el logo en `W+0x43c`.

**0x54 (84) Eventos de gremio** — `0x5a71e0`, 0x24 bytes

Formato: `{u32 a@2, u32 ?@6, u8 ev@0xa, char nombre[17]@0xb, u32 b@0x1c, u32 c@0x20}`. Todos salen por el canal de gremio (4).

| Evento | Nombre Lua | Campos | Texto | Toca el estado |
|---|---|---|---|---|
| 14 | GLD_EVENT_GIVEUP_REGION | a = mapId (si a ≠ 0) | 1756 | No |
| 32 | **GLD_EVENT_STAGE_SCORE** | a = charId del miembro (debe existir en la lista), nombre = miembro, b = mapId, c = puntos | 2531 | No (no suma en `G+0x1959c`) |
| 33 | GLD_EVENT_GIVEUP_OCCUPY | b = mapId | 2499 | No |

**0x10 (16) Mensaje del sistema por id** — `0x589a10`

Formato: `{u16 idCadena@2, u8 canal@4, u8 conArgs@5, args…}` (no se verificó el formato exacto de los args). También existe **0x3** `{u16 id@2}` (`0x57fd40`). (h) Por aquí llegan 1780, 1785-1793, 2456, 2498, 2766, 2767 y 2780.

**Contexto: 0x13C (316) "Instance Run Results"** — `0x5ad1c0`, ventana 32000

- Por jugador (hasta 5):

| Campo | Offset | Control |
|---|---|---|
| nombre | @0xa+0x11·i | |
| muertes de monstruos | @0x5f | |
| | @0x73 | |
| | @0x87 | |
| | @0x9b | |
| nota S/A/B/C/D | @0xaf (0..4) | 32051 "Score" |
| número | @0xc3 | 32061 "Rank" |

  (h) Las etiquetas inglesas parecen intercambiadas.
- Tiempo en @0x15f.
- No toca los datos de territorio.
- (h) La "puntuación de etapa" del servidor es lo que se convierte en puntos de territorio (evento 32 STAGE_SCORE). La acción de guion 68 SHOW_SCORE_BOARD aparece en 163 mapas, tras matar al jefe (trigger 4 + COND 14).

### 4.2 C→S

**0x43 Comando de gremio** (`0x5d3840`)

Formato: `{u16 op=0x43, u8 ev@6, u32 a@0xb, u32 b@0xf, texto@0x17}`.

| Evento | Uso |
|---|---|
| **33 GIVEUP_OCCUPY** | a = 0, b = mapId. Desde `OnGiveUpOccupy_OK` (57801) → `game.guildcommand(33, 0, GUILD_GIVEUP_OCCUPYID)` |
| 14 GIVEUP_REGION | a = 0, b = 0. Solo desde `OnGiveupRegion_OK` (ventana 644), que no es alcanzable porque ningún botón abre 644. Considerarlo obsoleto |

- **Sin validación en el cliente.** Si no se eligió territorio, se envía b = 0 (`GUILD_GIVEUP_OCCUPYID` vale 0 por defecto). No hay confirmación con 646.
- No hay ningún otro C→S de territorio: ni pedir ranking, ni capturar, ni teletransportarse.

---

## 5. Ventanas y controles

### 5.1 Gremio 572 → pestaña 579 "Bulletin"

- 593 "Terras:" + **659** (estático 188,276,75,12).
- `0x63be90` (refresco):
  - cuenta las entradas de `G+0x1955c` con `owner.guildId == B.id` y `MI[mapId].belongto > 0`;
  - escribe `"%d / %d"` (n, **3**) (`0x63c487`).
- El 3 es una constante del cliente (h: tope de territorios por gremio que aplica el servidor).

### 5.2 Gremio 572 → pestaña 581 "Members"

- Botón **629** (172,451,42,25, tooltip "Give up guild territory"), `OnCommand=ShowGiveupOccupyWnd`.
- Se habilita solo con `isallowguild(GUILD_PERM_DISMISS)` (guild.l L348), es decir, en la práctica el presidente.

### 5.3 57800 "Abandonar territorio" (WND_BASE puzzle 1081-1089, 200×100)

`ShowGiveupOccupyWnd` crea o destruye la ventana, la centra sobre `WND_GUILD` y pone `GUILD_GIVEUP_OCCUPYID = 0`.

| Control | Descripción | Acción |
|---|---|---|
| 57805 | Estático "Please select the territory you want to give up:" | |
| 57803 | Botón desplegable "Please select territory" | `PopOccupyListDown` → crea **57804** y llama a `game.initoccupylist(57804)` |
| 57804 | `WND_CLASS_LIST` (10,45,90,150), 1 columna × 10 filas, `lsReport` / `wsPopup` / `wsAutoClose` | `OnCommand=ChangeOccupy`: toma appdata = mapId, pone el título de la fila en 57803 y cierra la lista |
| 57801 | "Give up" | `OnGiveUpOccupy_OK` → C→S 0x43 evento 33 |
| 57802 | "Cancel" | `ShowGiveupOccupyWnd` (cierra) |

`initoccupylist` → `0x51a6d0` → **`0x624d40`**:
- requiere tener gremio;
- recorre `G+0x1955c`; para cada entrada con `guildId == B.id`, `MI[mapId]` existente y `MI.belongto > 0`, añade una fila con título = `MI.name` y appdata = mapId (`0x624efa` / `0x624f24`).

### 5.4 Mapa 556 "Scene map" (DLG 808×660)

- Lienzo 557 `WND_CLASS_CUSTOM`.
- Pestañas 12245 "Scene map", 12246 "World map" y las de regiones (12898/12899/56525-56527/69000-69021).
- Casillas:
  - **12247 "Show guild"** (`OnCheckGuildName`: `showguildname(1)` + `showplacename(0)`, o `showguildname(0)`);
  - **12248 "Area name"** (`OnCheckPlaceName`, el inverso).
  - En update22 se ocultan en la página de escena y se muestran en las del mundo (`OnStageMapPage`, main.l).

**Creación** (`0x53c400`, al montar el mapa): para cada `mapId` 1..1000 con `MI` existente:

| Condición | Se crea | Guardado en |
|---|---|---|
| `minscore ≠ 0` | etiqueta **56503** (botón 90×20, `OnMoveIn=OnMoveInDomain`, `OnMoveOut=OnMoveOutDomain`) | `W+0x41c` |
| mapa ∈ {1, 6, 17, 44, 91} | etiqueta **56540** (`OnMoveIn=OnMoveInDomain2`) | `W+0x41c` |
| `belongto ≠ 0` o ciudad | icono **56521** (24×24, transparente) | `W+0x43c` |

**Dibujo** (`0x53f300`): para cada punto de la página (registros de 0x4a bytes, mapId en +0x16):

| Estado | Texto |
|---|---|
| `W+0xf3` (Area name) | nombre del mapa |
| si no, `W+0xf2` (Show guild) y hay dueño de territorio (`G+0x1955c`, guildId ≠ 0) | nombre del gremio dueño |
| si no, hay dueño de ciudad (`G+0x1957c`) | nombre del gremio dueño de la ciudad |
| si no | `"---"` (`0x848e98`) |

- Coloca la etiqueta en (x−0x2d, y) con appdata = mapId.
- Coloca el logo en (x−0xc, y−0x18).

### 5.5 Popup 56504 "Territory points ranking"

Se abre al pasar sobre 56503: `OnMoveInDomain` → `window.create(56504)` → `game.showdomaininfo(ctrl, wnd)` → `0x51f780` → **`0x610a80`**. El popup se mueve a (etiqueta.x + 0x64, etiqueta.y − 0x28). mapId = appdata de la etiqueta.

| Control | Contenido | Fuente |
|---|---|---|
| 56520 (estático, título) | "[%s] ranking" (2544) con el nombre del mapa | `MI` |
| 56517 (icono 36×36) | Logo del gremio dueño (800 + logo o PNG); appdata = guildId | `G+0x1955c` |
| 56519 | Nombre del gremio dueño, o 1788 "No guild" | `G+0x1955c` |
| 56523 | "To Capture: %d" (2543) | `MI.minscore` |
| 56518 | "To Maintain:%d" (2545) | `MI.keepbonus` |
| 56513 / 56514 / 56515 | Logos de los puestos 1, 2 y 3 | Ranking +4 / +0x10 |
| 56505 / 56507 / 56509 | Nombres de los puestos 1, 2 y 3 (o "No guild") | Ranking +0x28 |
| 56506 / 56508 / 56510 | Puntos de los puestos 1, 2 y 3 (estático numérico, `+0x134` / `+0x14c`) | Ranking +0x1c |
| 56516 | Mi logo (`B+0x86`) | Bloque de gremio |
| 56511 | Mi gremio (`B+0xc`) o "No guild" | Bloque de gremio |
| 56512 | Mis puntos en este mapa, o "0" | `G+0x1959c[mapId]` |

- Sale con `OnMoveOutDomain` (destruye).
- **Si no hay entrada en `G+0x1953c` para el mapa**, la función termina tras pintar el dueño. El título, el capturar / mantener y el ranking quedan con el texto de plantilla.

### 5.6 Popup 56530 "Guild Territory" (ciudad)

Se abre al pasar sobre 56540: `showdomaininfo2` → `0x51f7c0` → **`0x6106b0`**.

| Control | Contenido |
|---|---|
| 56532 | Logo del gremio (+0x19); appdata = guildId |
| 56534 | Nombre del gremio dueño de la ciudad (`G+0x1957c`) o "No guild" |
| 56533 / 56535 | No se rellenan (h: sin uso) |

### 5.7 Otros

- **Ventana de grupo** (group.l `OnGroupChangeInstance` → `changeinstance` `0x52c900`, 59690 / 59691): recorre las instancias (`belongto ==` ciudad elegida y `minscore > 0`) para elegir mazmorra de grupo. No muestra dueño ni puntos.
- **Ventana de selección de mapa / instancia** (`WND_MAP_SELECT` `0x5b5ed0` / `0x5b8bb0`, mapselect.l): **no muestra nada de territorio**. No lee 0x1953c-0x1959c ni minscore/keepbonus.

---

## 6. Otros efectos del territorio en el cliente

1. **Precio de tienda NPC** (`0x561000`, llamado por `0x626c70`, NPCSALE):
   - primero toma un factor por nivel VIP `G+0x26844` (≥3: 0,95; ≥7: 0,90; ≥10: 0,85; ≥13: 0,80);
   - después, si **el mapa actual** (`*(G+0x14578)+0x29d0`) está en `G+0x1955c` con `guildId == B.id`, el factor pasa a ser `min(factor, 0,90)` si mi rango es 0 (presidente, byte +0x1a del registro de miembro) o `min(factor, 0,95)` para el resto (`0x561202..0x56123b`; constantes `0x849b68` = 0,9 y `0x849b28` = 0,95);
   - luego vienen los multiplicadores de las habilidades de gremio 6033/6034.
2. **`0x560ed0`:** precio × 0,95 si el mapa actual es territorio de mi gremio. No tiene llamadas directas en el desensamblado (h: código muerto o llamada indirecta).
3. **Logos:** icono `800 + logo` (1..12). Si el logo es 0, PNG `save\pic\NN_<gremio>_logo.png`. La descarga se pide con `0x562960` / `0x464060` (ver notas_gremio §4).

---

## 7. Cómo se ganan puntos y cómo se ocupa (lo que se sabe)

- **El cliente no tiene fórmula.** Solo recibe tres cosas:
  1. avisos de "X in [mapa]: Added N territory points!" (evento 32, `GLD_EVENT_STAGE_SCORE`);
  2. los puntos de mi gremio por mapa (0x141);
  3. el top-3 por mapa (0x13F).
- **(h) Origen de los puntos:**
  - el nombre `STAGE_SCORE`, la ventana de resultados de instancia (0x13C, nota S..D y puntuación) y la acción 68 SHOW_SCORE_BOARD al matar al jefe sugieren que **al terminar una etapa de instancia, la puntuación de cada miembro se suma como puntos de territorio de su gremio en ese mapa**;
  - el valor exacto (¿puntuación? ¿EXP de etapa? ¿nota?) no aparece en el cliente.
- **(h) Ocupación:** "To Capture: minscore" indica que un gremio necesita al menos `minscore` puntos en el mapa para optar a él. El ranking top-3 sugiere que ocupa el que más puntos tiene por encima del mínimo.
  - Cuándo se resuelve (instantáneo, diario o semanal) **no está en el cliente**.
  - No hay ninguna cadena de reset semanal ni horario para territorios. Las únicas cadenas de tiempo (1790 / 1791 / 2767) son cuentas atrás de teletransporte o expulsión enviadas por el servidor.
- **(h) Mantenimiento:** "To Maintain: keepbonus". Los puntos que hay que mantener o aportar por periodo para no perderlo. El evento 14 ("Territory-%s has been abandoned") encaja con una pérdida automática; el 33 / 2499 con la renuncia voluntaria.
- **Tope de 3 territorios:** solo es texto en el cliente (`"%d / 3"`). 1793 indica que no se puede renunciar durante la guerra de tótems. msg 5449: hace falta gremio de nivel 5 para ocupar.
- **Beneficios** según los tutoriales: + reputación del gremio, + EXP y drop en la mazmorra para los miembros, y la recompensa crece "en cadena" con varios territorios. **Todo en el servidor.** Los campos stageexp / stagemoney / stagedrop de `MI` no se combinan con los datos de territorio en ninguna función.
- **Guiones** (`eventdef.xml` de update22 contra guiones y eventos de content.db):

| Id | Uso |
|---|---|
| COND 27 EVENT_COND_MAP_OWN_GUILD | 0 usos |
| COND 28 EVENT_COND_HAVE_GUILD_REGION | 0 usos |
| ACT 50 EVENT_ACT_GOTO_GUILD_REGION | 0 usos |
| COND 78 CHECKGUILDINST(mapa) | 0 usos (instancia de gremio, mapa 155 "分配類型=公會") |
| ACT 69 GIVE_SCORE_REWARD | 0 usos |
| ACT 68 SHOW_SCORE_BOARD | 177 usos en 163 mapas |
| COND 66 BF4_ISMAPOWNER | 52 usos (ciudad) |
| COND 64 GUILDWINNUM | 8 usos (ciudad) |
| ACT 103 BATTLEFIELD4_SIGN_GUILD | Ciudad (ver notas_gremio) |

  Es decir, **ningún guion ocupa ni consulta territorios de mazmorra**. Es todo lógica interna del servidor.

---

## 8. Cliente frente a servidor

### Fijado por el cliente (hay que replicarlo tal cual)

- Formatos de S→C 0x13F / 0x140 / 0x141 / 0x154 y de los eventos 0x54 14 / 32 / 33. Formato de C→S 0x43 evento 33 (b = mapId).
- Qué es un "territorio" para la UI: `MI.minscore ≠ 0` (etiqueta y popup) y `MI.belongto > 0` (logo, contarlo, abandonarlo).
- Textos y controles de 56504 / 56530 / 57800 / 659. El "/ 3" fijo.
- Logo = 800 + logo, o PNG.
- Descuento de NPC 0,90 / 0,95 en un mapa propio.
- El cliente no borra entradas: hay que mandar guildId 0 para liberar un mapa (h), o 0x154 completo para las ciudades.

### Solo en el servidor (no se puede saber; hay que diseñarlo y marcarlo como invención)

- Cómo se ganan puntos (cantidad por etapa, por quién, si en grupo se reparte).
- Regla y momento de ocupación, desempate, caducidad o "mantenimiento" (qué hace exactamente `keepbonus` y con qué periodo), y si hay reset de puntos (no hay ninguna cadena semanal).
- Requisitos: nivel de gremio 5 (msg 5449), tope de 3, solo presidente, que no haya guerra de tótems (1793).
- Efectos: reputación, bonus de EXP / drop en la instancia y su encadenado, salario.
- Entrada a territorio ajeno (2766 / 2767 con expulsión temporizada), teletransporte a territorio (1790, 1780, ACT 50) y marcadores (1792).
- Anuncios (1785 / 1786 / 2456 / 2498).
- Cuándo se envían 0x13F / 0x140 / 0x141 (h: al entrar y en cada cambio; el cliente nunca los pide).
- Campo `Owner+8` y `City+0x1d`.

---

## 9. Referencias rápidas

| Qué | Dirección |
|---|---|
| Parser mapinfo | `0x6a1550` |
| Tabla `MI` | `*0x13b4880` |
| Máximo id de mapa | `*0x13b4884` |
| S→C 0x13F / 0x140 / 0x141 / 0x154 | `0x5aa4a0` / `0x5aa700` / `0x5a82e0` / `0x5aab00` |
| Evento de gremio 0x54 | `0x5a71e0` (switch: bytes en `0x5a7e90`, saltos en `0x5a7e24`; evento 14 → `0x5a7907`, 32 → `0x5a79a6`, 33 → `0x5a7d2b`) |
| Lua `initoccupylist` | `0x51a6d0` → `0x624d40` |
| Lua `showdomaininfo` | `0x51f780` → `0x610a80` |
| Lua `showdomaininfo2` | `0x51f7c0` → `0x6106b0` |
| `showguildname` / `isshowguildname` / `showplacename` / `isshowplacename` | `0x5100c0` / `0x510190` / `0x510100` / `0x5101e0` |
| `setstagemappage` | `0x51f740` |
| `changeinstance` | `0x52c900` |
| Buscar dueño de territorio / de ciudad / ranking | `0x562200` / `0x5622a0` / `0x562160` |
| Mapa de mundo: construcción / dibujo / buscar control | `0x53c400` / `0x53f300` / `0x53f220` |
| Ventana de gremio (Terras) | `0x63be90` |
| Precio NPC | `0x561000` (y `0x560ed0`, sin llamadas) |
| C→S 0x43 | `0x5d3840` |
