# MAO: Misterios de gremio (公會奧義 / "Guild Secret Skills")

Binario: `bao.dat` (7.7.8.4, desempaquetado). Las direcciones de `notas_gremio.md` corresponden a este mismo binario (p. ej. `0x5a71e0`).
Desensamblado con las herramientas propias de `tools/` (sin herramientas descargadas).
Datos cruzados con `game/content/content.db` (tablas `hechizos`, `items` y `textos`).
Convenciones: `G` = `*0x927030`; `B` = bloque de gremio en `G+0x19345` (S→C 86). **(h)** marca una hipótesis. Lo que no lleva marca está leído en el código o en los datos.

## 0. Resumen

- **Vocabulario del juego** (sale de las descripciones de los items):
  - Los puntos de habilidad del gremio son "puntos de I+D" (*research and development points*).
  - Los orbes son "Research And Development Orb".
  - Los Misterios son las ranuras de "Guild Research and Development Secrets".
- **Lo que hace el cliente:** muestra datos que manda el servidor y envía comandos **sin validar nada**. No calcula ningún efecto de los misterios. Ni la lista de misterios disponibles ni su efecto existen en el cliente: son datos del servidor.
- **Qué guarda el bloque B:**
  - `skills[30..37]` (`B+0x116..+0x135`): los 8 misterios equipados, un id de magia por ranura.
  - `skills[40..79]` (`B+0x13e..+0x1dd`): la lista de hasta 40 "misterios conocidos" que enseña la ventana 57900.
  - `u8 B+0x96[8]`: si cada ranura está abierta.
  - `u32 B+0x92`: número de orbes de I+D insertados.
- **Fuentes de datos (content.db):**
  - Items 6831-6838 "Guild secrets: Level N Slot" (`use_formula` 24, `param1` 3, `param2` = ranura 0-7, `level_limit` 1/10/20/…/70) abren las ranuras.
  - Item 6830 "Remove Crystal" (`use_formula` 25, `param1` 2) quita un misterio equipado.
  - Items 5421/6555 "Research And Development Orb" (`use_formula` 19, `param1` 0) suman 1 punto de I+D, uno cada 2 niveles de gremio.
  - Ninguna magia ni ningún item de content.db identifica qué magias son misterios de gremio: **no hay datos para inventar la lista (h)**.

## 1. Bindings Lua → C

La tabla de registro es `{char* nombre, fn}` en .rdata. Las entradas de este tema:

| Binding | Entrada en la tabla | Función C | Implementación |
|---|---|---|---|
| `game.guildspupdate` | `0x846c48` | `0x52c5c0` | `0x63d190` (`this` = G) |
| `game.dropskillspmagic` | `0x846c20` | `0x523b90` | |
| `game.undoguildskill` | `0x846780` | `0x519770` | |
| `game.levelupguildskill` | `0x846778` | `0x5196d0` | |
| `game.skillsp1update` / `clickskillspmagic` / `sendEquipPassiveSkill` | | | Análogos del jugador, en la misma zona |

### 1.1 `guildspupdate` → `0x63d190`

1. Busca la ventana `"WND_GUILD_SKILL"` (variable Lua con el id de la 57900). Si no existe, sale.
2. Bucle `i = 0..39`: limpia el icono `58000+i` (icono 0, appdata `+0xd0` = 0) y deja vacío y oculto el estático `58100+i`.
3. Bucle `i = 40..79`:
   - `id = skills[i]` (`G+0x193e3+4i`). Si `0 < id < 0x84d1` y existe `magic[id]` (tabla `*0x13b48fc`):
     - el icono `58000+i` recibe el icono `magic.icon` (`+0x0`) y appdata = id;
     - el estático `58100+i` muestra un número = **`magic_level`** (`magic+0x2cc`, columna 法術等級) y se hace visible.
   - **No filtra por ningún campo de magic.xml.** Lista tal cual los ids que manda el servidor en `skills[40..79]`.
   - **¡Ojo! Posible bug.** El segundo bucle usa `i` sin restar 40 (`add ecx,0xe290` en `0x63d397` y `add ecx,0xe2f4` en `0x63d3b3`), así que pide los controles **58040-58079 / 58140-58179**. Si la Lua solo crea 58000-58039 y 58100-58139, `0x67b1e0` (búsqueda recursiva por id) devuelve NULL y la ventana queda vacía. (h) O la ventana nunca funcionó en esta versión, o la Lua real crea 80 controles. En el remake conviene mapear `skills[40+k]` → icono `58000+k`.
   - No usa el scroll 57901. El análogo del jugador (`0x630780`, SP1) sí lo usa: offset = `scroll(0x908c)+0x1ac`×4.
4. Solo se llama desde Lua, al abrir la ventana. Ningún evento S→C la refresca.

### 1.2 `dropskillspmagic(dwID, pParam)` → `0x523b90`

- `dwID` es el control destino.
- `pParam` es el arrastre:
  - `+4` tipo, que debe ser 3 (magia);
  - `+0xc` id del control origen;
  - `+0x10` id de magia (lo confirma el printf `"drop magic sp1 %d 來源wnd:%d"`).

Despacho por rangos de origen y destino:

| Origen | Destino | Acción |
|---|---|---|
| 37100-37139 | 65620-65634 | SP1 (misterio activo del jugador): C→S 47 sub `0x29` (ranura vía `0x62d9b0(2, ..)`) |
| 38100-38139 | 65680-65694 | SP2 (misterio pasivo): sub `0x2a` |
| **58000-58039** | **51571-51578** | **`0x5c7700(0x3c, destino−51571, magia)`** (`0x523d97..0x523e00`) |
| 68200-68239 | 68160-68169 | Misterios de mascota (`0x5c8380`) |
| 71210-71249 | 36478-36485 | Equipar pasiva (`G+0x26f64/68`) |

- **Para el gremio no hay ninguna comprobación en el cliente**: ni rango, ni orbes, ni SP, ni ranura abierta, ni si la magia está en la lista.
- Paquete (`0x5c7700`): C→S **0x2F** de 11 bytes, `{u16 op=0x2f, u8 sub@2=0x3c, u32 a@3=ranura 0..7, u32 b@7=idMagia}`.
- **Todo lo valida el servidor (h):**
  - presidente;
  - ranura abierta (`B+0x96[a]`);
  - magia ∈ `skills[40..79]`;
  - que no esté equipada en otra ranura;
  - quizá el nivel de ranura frente a `magic_level` (como el jugador, cadenas 2408/2409/3863).
- Si la acepta, el servidor emite **84/evento 26 con b = 30+ranura y c = idMagia** (h: es el único camino del cliente para escribir `skills[]`, aparte del 86 completo).

### 1.3 `undoguildskill(ctrlId)` → `0x519770`

**No quita misterios.** Es el "aplicar item de cursor a una habilidad de gremio":

1. Requiere la ventana `WND_GUILD` y que el modo de cursor `G+0x15cdc` valga **0x1d**.
   - El modo 0x1d lo fija el uso de un item con `target` (`item+0x20`, columna 使用目標) = 9, en `0x559f90`, `0x55bba5`, con `G+0x19340` = posición del item.
   - (h) `target` 9 = "技能": son los items 5424/6558 "Wash Some Crystals" (gremio: baja 1 nivel y devuelve 1 punto de I+D) y 6830 "Remove Crystal".
2. Solo acepta los controles 51511-51518, 51531-51538 y 51551-51558 (columnas 1-3), con appdata ≠ 0. **51571-51578 (Misterios) no está en la lista.**
3. Envía `0x5cf760(G+0x19340, appdata, 0)` = C→S **0x2E** `{u8 posItem@2, u32 idHabilidad@3, u32 0@7}` (si la posición es > 0xff, va como 0x132 con u32). Después vuelve al cursor 0.
4. Consecuencia: el cliente **no tiene camino en C** para usar 6830 "Remove Crystal" sobre una ranura de misterio de gremio. El análogo del jugador sí existe (`0x514280`, ranuras 36478-36485, también 0x2E). (h) O lo hace la Lua con otro binding, o la función estaba sin terminar. Si el remake lo implementa, lo natural es 0x2E con a = ranura (o idMagia) desde 51571-51578.

### 1.4 `levelupguildskill(ctrl)` → `0x5196d0` (contexto)

Envía C→S 0x2F sub **0x30**, con a = appdata del botón = id **base** (nivel 1) del grupo, b = 0. El servidor decide el siguiente nivel.

## 2. Página Skills (51500): misterios, orbes y SP

La actualiza `0x628f60(col)` con col = 1..4. La llaman `0x549c50` (dispatcher de UI) y, tras cada evento S→C 84, `0x54a2c0(0x1b)` (h).

### Orbes 51800-51809 (`0xca58+i`)

`cap = (nivel+1)/2`, con nivel = `B+0x8a`.

| Condición | Efecto |
|---|---|
| `i ≥ cap` | visible con el flag 0x200 activado en la imagen (h: bloqueado/gris) |
| `i < cap` y `i < B+0x92` | visible sin 0x200 (orbe insertado) |
| `i < cap` y `i ≥ B+0x92` | oculto (h: se ve el hueco vacío del fondo) |

- `B+0x92` es el **número de "Research And Development Orb" usados**. Lo fija el evento 29.
- El item dice "cada 2 niveles el gremio puede usar un orbe, +1 punto de I+D". Coincide con `cap = (nivel+1)/2`, que llega a 8 en el nivel 16 aunque hay 10 orbes en la UI.
- El cliente no tiene drop ni tooltip en C para los orbes. Se usan como item normal (h: C→S 0x2E directo, porque `target` ≠ 9).

### Consumo de los puntos

La habilitación del botón de subir nivel (columnas 1-3) compara el **coste en puntos** con **(SP + orbes)**:

`(int64)(B+0x8e + B+0x92) ≥ magic[id+1].learn_value` (u64 en `+0x2ec`).

Además exige:
- `learn_type` (`+0x2e8`, 學習方式) = 3;
- ser presidente (byte de rango del miembro `+0x1a` = 0);
- que no se tenga ya el nivel 2;
- el prerrequisito `learn_next_magic` (`+0x2f4`, 下一階法術) poseído en nivel 1 o 2.

El SP (`B+0x8e`) se muestra en el control 51506 (`0xc932`, puntero vivo, `0x639960`).

**(h) Para el servidor:** puntos disponibles = SP + orbes. Así lo suma el cliente. El "Reset Crystal" de gremio (evento 30) borra `skills[0..29]` y fija SP, pero no toca orbes ni misterios.

### Columna 4 "Mysteries" (col = 4)

Para la ranura k = 0..7, con `id = skills[30+k]` (`G+0x1945b+4k`):

| Caso | Icono 51571+k | Estático 51661+k | Botón 51761+k |
|---|---|---|---|
| `id > 0`, existen `magic[id]` **y** `magic[id+1]` | `magic[id].icon`, appdata = id | `magic[id].magic_level` | oculto y deshabilitado |
| `id > 0`, pero falta `magic[id]` o `magic[id+1]` | **no se toca** (queda lo anterior) | no se toca | no se toca |
| `id = 0`, `B+0x96[k] ≠ 0` | icono 0 (ranura abierta y vacía) | | |
| `id = 0`, `B+0x96[k] = 0` | icono `0xc357` (candado) | | |

- La comprobación de que exista `magic[id+1]` es una peculiaridad del código: los misterios equipados deberían tener registro id+1.
- **Tooltip** de 51511..51578 (columnas 1-4): handler `0x5f93c0`, registrado en `0x5e72de`. Muestra el tooltip genérico de magia `0x5fdc30(ctrl, appdata)`. No hay un texto propio de "misterio de gremio".
- **No hay efecto calculado en cliente.** Ninguna función lee `skills[30..37]` ni `skills[40..79]` aparte de `0x628f60` y `0x63d190`. Los únicos usos de `skills[]` con efecto son:
  - `0x561000`: 6033/6034, precio NPC, a partir de `0x1791`/`0x1792`;
  - `0x633bc0`: 6013/6014, almacén.
- El efecto de un misterio (buff a miembros, etc.) es **del servidor** (h: la magia se aplicaría o lanzaría sobre los miembros, igual que la acción 100 CAST_TO_GUILDMEMBER).

## 3. Eventos S→C 84 (`0x5a71e0`)

El switch está indexado por `evento−1`, con una tabla de bytes en `0x5a7e90` y saltos en `0x5a7e24`. Campos del paquete: b = u32@0x1c, c = u32@0x20.

| Evento | Handler | Efecto |
|---|---|---|
| 20 | `0x5a7bde` | nivel `B+0x8a` = b; `0x6337e0` (almacén) |
| 25 | `0x5a7c00` | SP `B+0x8e` = b |
| **26** | `0x5a7c47` | `skills[b] = c` si b < 80. **Único evento que escribe misterios** (b 30..37 = equipados) y la lista de conocidos (b 40..79). Con c = 0 vacía la ranura |
| **29** | `0x5a7c30` | `B+0x92` (**orbes de I+D**) = b |
| 30 | `0x5a7c77` | `skills[0..29]` = 0 y SP = b (Reset Crystal). No toca 30..79 |
| **31** | `0x5a7c17` | `B+0x96[b] = 1`, abre la ranura de misterio b (0..7). **Sin control de rango.** Ningún evento la vuelve a cerrar |

- Después de cualquier evento se llama a `0x54a2c0(0x1b)` (refresco).
- El 86 completo (0x1e2 bytes) trae todo esto de golpe: `+0x8a` nivel, `+0x8e` SP, `+0x92` orbes, `+0x96` u8[8] ranuras abiertas, `+0x9e` u32[80] skills. (h) Queda un u32 sin identificar en `+0x1de`.
- **Mensajes del servidor por id** (no se referencian en el cliente):
  - 2400 "The guild mystery slot has been opened." (tras el evento 31 / item 683x);
  - 2403 "You do not belong to a guild and cannot be opened.";
  - 2391/2392 "…not belong to a guild / not the guild leader and cannot use this item.";
  - 490 "Insufficient SP.";
  - 2526 "The next level of spells must be cleared before…" (Wash Crystal).

## 4. Datos útiles (content.db)

### Campos de magia

Los nombres en inglés vienen del parser del cliente `0x6a8c10`; las columnas chinas, de content.db.

| Campo (columna) | Offset | Notas |
|---|---|---|
| `group` (群組編號) | `+0x2c8` | |
| `magic_level` (法術等級) | `+0x2cc` | |
| `learn_type` (學習方式) | `+0x2e8` | 0/1/2/3. El 3 lo tienen solo 6011-6058, las habilidades de gremio |
| `learn_value` (學習需求) | `+0x2ec`, u64 | Coste en puntos. Todas las de gremio = 1 |
| `learn_next_magic` (下一階法術) | `+0x2f4` | Funciona como **prerrequisito** |
| `skill_rank` (h: 所屬階層) | `+0x2f8` | |

### Items

| Uso | Ids | `use_formula` | Parámetros |
|---|---|---|---|
| Abrir ranura de misterio de gremio | 6831-6838 | 24 | `param1` 3, `param2` = ranura 0..7. El jugador usa los mismos con `param1` 1 = activo, 2 = pasivo |
| Orbe de I+D (gremio) | 5421 (privilegio), 6555 | 19 | `param1` 0. Con `param1` 1 = orbe del jugador (5420/6554) |
| Bajar un nivel de habilidad de gremio / reset total | 5424/6558 (bajar), 5425/6559 (reset) | 20 | `param1` 0 = bajar, 1 = reset. Bajar requiere apuntar (cursor 0x1d → undoguildskill) |
| Quitar misterio de gremio | 6830 | 25 | `param1` 2. El 6829 es el del jugador (`param1` 1) |

### Qué magias son "misterios de gremio"

**Desconocido.**
- Ninguna magia tiene un `技能限制1` de gremio. Las etiquetas 奧義 existentes son del jugador o de mascota: 通用奧義主動/被動, <clase>主動奧義, <clase>被動奧義, 寵物通用奧義.
- No hay `learn_type` propio, ni item, ni texto que las enumere.
- El cliente se limita a mostrar los ids que el servidor pone en `skills[40..79]` (máx. 40).
- (h) Opciones honestas para el servidor:
  1. dejar la lista vacía (es lo fiel con los datos disponibles);
  2. si se decide poblarla, tomarla de un fichero de servidor explícito, marcándolo como invención.

## 5. Checklist para el servidor (derivado)

1. **Item 683x** (`use_formula` 24, `param1` 3):
   - exigir gremio (2403) y, (h), presidente (2392);
   - `B+0x96[param2] = 1` → evento 31 b = param2 → mensaje 2400.
2. **Orbe 5421/6555** (`use_formula` 19, `param1` 0):
   - si `orbes < (nivel+1)/2`: `orbes++` → evento 29 b = orbes;
   - (h) el error de tope sería análogo al 2577.
3. **C→S 0x2F sub 0x3c** (a = ranura, b = magia):
   - validar en el servidor: presidente, ranura abierta, magia ∈ `skills[40..79]`, a < 8;
   - si es válido: `skills[30+a] = b` → evento 26 (b = 30+a, c = magia).
4. **Remove Crystal 6830**:
   - en el cliente no hay camino en C (ver 1.3);
   - si llega 0x2E con este item: `skills[30+k] = 0` → evento 26 c = 0.
5. **Puntos de I+D**:
   - coste = `learn_value` del nivel destino;
   - disponibles = SP + orbes (así lo hace el cliente);
   - reset (5425/6559) → evento 30.
