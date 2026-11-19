# MAO: 顯示效果類型 / 顯示效果 (efectos visuales de los buffs) y los cojines de pareja

Binario: `bao.dat` (7.7.8.4, desempaquetado), desensamblado con las herramientas propias de `tools/`.
Scripts: `magic.so` y `effect.so` del cliente (Smart Script), con un volcador propio que usa los mismos opcodes que `game/web/js/script_fx.js`.
Datos: `content.db` (`hechizos`) y el `magic.xml` original con sus `ALIAS` / `DEFINE`.

Convenciones:
- Los opcodes S→C siguen la numeración de `docs/opcodes_s2c.tsv`: índice de la tabla `0x14a38` + 2. Así, `OnUpdateData2` = op 30.
- `G` = `*0x927030`. `char` = el objeto personaje (`this` de `0x43c750`).
- `Nxxx` = nativa de script con id `xxx`. La tabla de registro es `0x71a200(id, fn)` dentro de `0x4dc???`; la lista completa está en `scratchpad/natives.txt`.
- Lo que no lleva **(h)** está leído en el código. **(h)** marca una hipótesis.

## 0. Resumen

1. **Dónde se guardan.** El cargador de magias es `0x6a8c10`, con los nombres en inglés que da el `ALIAS` de magic.xml. Guarda:
   - `magic_status_show_type` (顯示效果類型) en **`magic+0xa4`**;
   - `magic_status_show` (顯示效果) en **`magic+0xa8`**.

   Los valores del enum salen del `DEFINE` de magic.xml:

   | Valor | Tipo |
   |---|---|
   | 1 | `script特效` |
   | 2 | `頭上顯示OBD` |
   | 3 | `自體閃爍` |
   | 4 | `自體變色` |

2. **No es `effect%03d`: es `status%03d` de `magic.so`.** No hay ningún desplazamiento ni tabla: 102 → `status102`, 4 → `status004`, 233 → `status233`. La función que lo hace es `UpdateCharMagic` (`0x43c750`):
   - corre una vez por cada buff nuevo, con los argumentos `(char, 0, 0, 0)`;
   - el hilo vive mientras el buff está en la lista del personaje;
   - lo mata cuando el buff se va.

   **El "solo al sentarse" no está en el C++.** Lo decide cada script `statusNNN` en su propio bucle: pregunta la acción `'Sit'` con la nativa N199.
3. **Los cojines de pareja son 100 % cliente, dentro de `status102..113`.** Cada script, cada 60 cuadros:
   - mira si hay un jugador en la casilla de la izquierda o de la derecha (misma fila);
   - comprueba que tenga el buff complementario (6091↔6092, etc.);
   - comprueba que los dos estén en `'Sit'`.

   Si se cumple, dibuja el cojín doble con corazones y acerca los dos personajes. Si no, dibuja el cojín simple.

   **Lo que queda del lado del servidor:**
   - dar los buffs: el item lanza la magia 6091, de `公式 20`;
   - mandarlos al cliente (S→C 30, tipo 4);
   - quitarlos (S→C 30 tipo 4 con tiempo 0, o S→C 22 tipo 82).

   `effect217..222` (`effect.so`) es otra variante del mismo dibujo, para dos personajes `(A, B)`. Solo se lanza desde el servidor con **S→C 33** `[u32 A][u16 efecto][u32 B]`. **(h)** Probablemente no la usaba nadie en esta versión.

## 1. Dónde guarda el cargador los campos (`0x6a8c10`)

El cargador lee una fila `<magic ...>` del XML del cliente con nombres en inglés. El enum ya viene traducido a número por el `DEFINE`. Lo llama `0x6aa930`, y a este lo llama `0x6aaa80`. Los registros quedan en la tabla `*0x13b48fc`, indexada por id; el id tiene que ser menor que `0x84d1`.

| Campo (columna) | Offset | Lector |
|---|---|---|
| `icon` (介面圖號) | `+0x0` | |
| `effect` (特效編號) | `+0x8` | |
| `effect2` (命中特效) | `+0xc` | |
| `action` | `+0x10` | |
| `magic_status` (魔法狀態) | `+0x14` (texto) | Lista de bits en `+0x18[]`, con la cuenta en `+0xa0` |
| **`magic_status_show_type` (顯示效果類型)** | **`+0xa4`** | `0x6a8e1e` / `0x6a8e3a` |
| **`magic_status_show` (顯示效果)** | **`+0xa8`** | `0x6a8df6` / `0x6a8e12` |
| `name` | `+0xac` | |
| `flag` (類別) | `+0x10c` | El bit `0x200` cambia cómo se interpreta el tiempo del buff (§2.1) |
| `high_power` / `low_power` (高權位 / 低權位) | `+0x1ec` / `+0x1f0` | Los usa N1c1 (§3.2) |
| `rule` (公式) | `+0x238` | |
| `param1..3` (動態參數1..3) | `+0x23c` / `+0x240` / `+0x244` | |

- La tabla completa de offsets se puede sacar del volcado `r6a8c10.txt`.
- `magic_effect` (魔法特效) existe en el `ALIAS`, pero **el cliente no lo lee**.

`DEFINE` de magic.xml (línea 11564 de `setting_magic.xml`):

```
<DEFINE script特效="1" 頭上顯示OBD="2" 自體閃爍="3" 自體變色="4"/>
```

Recuento en content.db:

| Tipo | Hechizos |
|---|---|
| `script特效` | 2.229 |
| `自體閃爍` | 1.377 |
| `自體變色` | 474 |
| `頭上顯示OBD` | 323 |

## 2. Qué hace el cliente con el buff

### 2.1 La lista de buffs del personaje y los paquetes

`char+0x36f8` es un `map<int magicId, {u32 tiempo; u32 fuerza}>` **(h: los nombres de los campos)**. Lo llenan solo estos paquetes:

- **S→C 30 `OnUpdateData2`** (`0x58c0d0`): `[u32 objId@2][u8 n@6]` + n×`[u8 tipo][u32 a][u32 b]`. Vale para cualquier objeto visible, no solo para el personaje propio.
  - **Tipo 4** → `0x59a710` → `SetCharMagic(a = magia, b = tiempo)` (`0x42abb0`):
    - `b == 0`: borra la magia;
    - `b == -1`: valor = `time(0)` (permanente **(h)**);
    - si `magic.flag & 0x200`: valor = `b − *0x92704c`;
    - si no: valor = `time(0) + b/1000` (b en ms).
  - **Tipo 51** → `0x59a860` "OnUpdateMagicStrength": escribe la fuerza en `map[magia]+4` (`0x42ad60`). **No** refresca los efectos.
- **S→C 22 `OnUpdateData`** (`0x58bf80`): `[u32 objId][u8 n]` + n×`[u8 tipo][u32 v]`. El **tipo 82 (0x52)** → `0x596090` → `SetCharMagic(v, 0)` (quita la magia `v`).
- No encontré código del cliente que caduque los buffs por tiempo. **(h)** El servidor manda la baja.

Si el personaje es el propio, `SetCharMagic` refresca además la barra de buffs (`0x54a2c0(0xc/0xa/0x1a)`, `0x615330`, `0x60ff10`).

**Refresco diferido.** `SetCharMagic` termina en `0x43c720(0)`, que pone `char+0x3718 = 10`. El tick del personaje (`0x432dd0`, en `0x432ee8..0x432f1a`) lo descuenta y, al llegar a 0, llama a **`UpdateCharMagic` (`0x43c750`)**. Es decir, se agrupan los cambios y se aplican unos 10 cuadros después. Al resetear o destruir el personaje (`0x426fc0`), el mapa se vacía y se llama a `0x43c720(1)` (inmediato), lo que mata todos los hilos.

### 2.2 `UpdateCharMagic` (`0x43c750`)

**Permiso según la opción `SkillEffect`** (`0x43c78b..0x43c8cd`). La lee con `0x777be0(…, -10002, "SkillEffect")`:

| Valor | Quién muestra los efectos `script特效` |
|---|---|
| 0 | Todos |
| 1 | Solo el personaje propio (`IsKind(0x1102)`) o alguien cuyo nombre (`char+0x230`) esté en la lista de grupo `G+0x19104` (entradas de `0x57` bytes, nombre en `+0x1c`, cuenta en `+0x10`; la misma lista usa el minimapa: **(h)** es el grupo) |
| Otro valor | Nadie |

- Los textos de la opción no los busqué: **(h)** "todos / yo y grupo / ninguno".
- El permiso solo afecta al tipo 1. Los tipos 2, 3 y 4 se muestran siempre.
- `OnMagicEffect` (S→C 315, `0x58cea0`) usa la misma opción, pero en el valor 1 solo admite al personaje propio.

**Recorrido.** Pone `char+0x3738 = 0` (color) y vacía los contadores de estado `char+0x324[0..0x21]`. Después recorre el mapa en orden de id ascendente. Para cada magia `m`:

- **Tipo 1 `script特效`** (`0x43cadd`):
  - Se salta si `show == 0` o si no hay permiso.
  - Lista `char+0x3750[]` (números `show`) / `char+0x3778[]` (hilos), cuenta en `char+0x374c`, **máximo 10**.
  - Si `show` ya está en la lista, solo se marca como vivo: **no se reinicia** y no se duplica (dos buffs con el mismo 顯示效果 → un solo hilo).
  - Si no está, se agrega y se ejecuta (`0x43cbb8..0x43cc0b`):

    ```c
    sprintf(buf, "status%03d", show);            // 0x83e020
    hilo = RunScript(char.h, buf, char.h, 0, 0, 0);   // 0x71b400 (owner, nombre, args...)
    ```

  - `0x71b400` busca el nombre en los hasta 32 scripts cargados (`0x14a63a8[]`). En la práctica los `statusNNN` están en `magic.so`. Crea el hilo con los argumentos y guarda el dueño en `hilo+0x2c`. Los argumentos del script son `(self, target = 0, x = 0, y = 0)`.
- **Tipo 2 `頭上顯示OBD`** (`0x43cc6a`):
  - Lista `char+0x37a4[]` (seq) / `char+0x37b8[]` (objetos), cuenta `char+0x37a0`.
  - Este tipo **no comprueba ningún máximo**: el arreglo podría desbordarse. **(h)** Bug latente.
  - Si la seq es nueva: `obj = 0x4f5a00(seq = show, char.h, 0, 0x10000, (8 − 0x6ee8f0(sprite, 3)) << 16)` crea el sprite `show` atado al personaje, encima de la cabeza (**(h)**: el último argumento es la altura).
  - Después `0x4efb80(obj, 0x20, 0, 8, 60000)` = fundido de entrada a alfa 32 en 8 cuadros.
- **Tipo 3 `自體閃爍` (parpadeo)** (`0x43ce3a`):
  - Solo si todavía no hay color (`char+0x3738 == 0`): **gana el primero del mapa**.
  - `char+0x3738 = 2`, `char+0x373c = 2`.
  - R, G y B (`char+0x3740/44/48`) = `(show/10000 % 100)`, `(show/100 % 100)` y `(show % 100)`, cada uno × 2,55 (`0x83e528`). El número es "RRGGBB" en porcentaje decimal: 990000 = rojo.
- **Tipo 4 `自體變色` (tinte fijo)** (`0x43cf2e`): igual, con `char+0x3738 = 1`.
- **Siempre**: por cada bit de `m.magic_status` (`m+0x18[i]`, `i < m+0xa0`), con `0 < bit < 0x22`, suma uno en `char+0x324[bit]` (tope `0xf0`).

**Limpieza** (`0x43d08b..0x43d27d`):

- Los hilos de tipo 1 que no quedaron marcados se matan con **`0x71c170(hilo)`**, y la lista se compacta (el último pasa al hueco).
  - `0x71c170` solo mata **ese** hilo. Los subhilos que creó (por ejemplo `Status004_Wave1`) terminan solos **(h)**: son cortos y casi todos están atados a objetos con vida limitada.
- Los objetos de tipo 2 que sobran se funden y salen con `0x4efb80(obj, 0x20, 0, 8, 0xf)`.

**Dibujo del color** (`0x42a340`, al final del dibujo del sprite):

- **Modo 1** (tinte fijo): cada cuadro dibuja una segunda pasada con `0x6ec000(…, color RGB565)`.
- **Modo 2** (parpadeo): el tick `0x432e83..0x432ed1` descuenta `char+0x373c` cada cuadro y, al llegar a 0, lo vuelve a poner en 100. La pasada solo se dibuja cuando el contador está en 26..50 o en 76..100: dos destellos de 25 cuadros por cada ciclo de 100.
- **(h)** No miré el tipo de mezcla exacto de `0x6ec000`.

### 2.3 Valores de `script特效` y funciones de `magic.so`

- `magic.so` tiene `status001..235`, `240..242`, `244..255` y `260..270`.
- content.db usa 210 valores distintos. Solo dos no tienen función:
  - **496**: 12619-12621, 17328, 22441, 24545, 33025;
  - **790**: 10933.

  Con esos dos, `RunScript` no encuentra nada y no se ve nada **(h)**: el número igual queda anotado en la lista.
- Nueve magias con `script特效` no traen número (13007, 13232, 13483, 14586, 14871, 15439, 16137, 16142, 16143). Como `show == 0`, se ignoran.
- **Los números de `statusNNN` y de `effectNNN` no tienen relación.** Por ejemplo, 顯示效果 217 (Breaking Army Formation 10671..10680) es `status217`, no `effect217`.

Ejemplos:

| Magia | 顯示效果 | Script | Qué hace |
|---|---|---|---|
| Light Shield 2561.., Full Light Shield | 4 | `status004` | Bucle infinito (comprueba cada 3.600 cuadros que el dueño exista): `Magic000_Light`, `Status004_Wave1`, `Magic133_Circle` cada 8 cuadros… Se corta cuando el buff se va |
| Mana Shield 2071.. | 5 | `status005` | Igual de persistente |
| Cojines 6091..6102 | 102..113 | `status102..113` | §3 |
| Halloween 11569 / 11556 / 11557 | 233 / 234 / 235 | `status233..235` | Cada 60 cuadros mira N199 (la acción). Si **acaba de sentarse**, guarda x/y y lanza `Status233_Hallowmas(x, y, 1)` (inicio); si **sigue sentado**, `(x, y, 0)`; si **se levantó**, `(x, y, 2)` (fin). `status234` / `235` hacen lo mismo con `N12('Status234_Pumpkin', x, y, modo, self, …, ángulo)`. **El servidor solo tiene que dar el buff** |

### 2.4 Otras vías que ejecutan `effect%03d` (`0x83e02c`)

| Vía | Dirección | Qué hace |
|---|---|---|
| **S→C 33 (0x21)** | `0x58d0a0` | `[u32 A@2][u16 efecto@6][u32 B@8]` → `effect%03d(A, B)` (`RunScript(A, nombre, A, B o 0)`). Si `efecto == 1` (subir de nivel) y A es el personaje propio, borra `G+0x190d0`. Si el personaje propio tiene `char+0x3e4` (`0x432c70`), el efecto 1 se cambia por `effect246` |
| **S→C 311 (0x137)** | `0x58d310` | `[u32 A@2][u16 efecto@6][u16 hi@8][u16 lo@0xa]` → `effect%03d(A, (hi << 16) \| lo)`. Es lo que desarma `effect025` |
| `SetAction` acción 14 | `0x4399c0`, case en `0x43a232` | → `effect%03d(self, 0, x, y)`. La acción 15 → `status%03d(self, 0, x, y)` y la 13 → `magic%03d` + `Cast`. Las acciones 13/14/15 con efecto libre solo las pide `0x5d9800`, que usa `G+0x26734` / `0x266b4`. **(h)** Es el visor de efectos de desarrollo |

## 3. Los cojines de pareja (items 3317-3322)

### 3.1 Datos

| Item | Magia "Waiting for" (公式 20, 對象 角色, 射程 12, p1 100) | Magia "Looking for" (公式 0, 對象 自己) | Scripts | Sprite del cojín | effect.so |
|---|---|---|---|---|---|
| 3317 Lover Khaki | 6091 (顯示 102, 高權位 415, p2 6092) | 6092 (顯示 103, 高權位 416) | `status102` / `status103` → `Status102_loop` | seq **25246** | `effect217` (25246) |
| 3318 | 6093 (104) | 6094 (105) | `status104/105` → `Status104_loop` | 25247 | `effect218` |
| 3319 | 6095 (106) | 6096 (107) | `Status106_loop` | 25248 | `effect219` |
| 3320 | 6097 (108) | 6098 (109) | `Status108_loop` | 25249 | `effect220` |
| 3321 | 6099 (110) | 6100 (111) | `Status110_loop` | 25250 | `effect221` |
| 3322 | 6101 (112) | 6102 (113) | `Status112_loop` | 25251 | `effect222` |

- Las dos magias duran 600 s (los "diez minutos" de la descripción) y tienen `同類無法使用`.
- **La relación "102 → 217"** no es una tabla del exe. Es solo que los dos scripts usan el mismo sprite: `status(102+2k)` y `effect(217+k)` dibujan el cojín `25246+k`.

**`公式 20` en el cliente.** El único sitio del exe que compara `rule == 0x14` es el tooltip (`0x5fee1e`, en `0x5fe6f0`). Ahí está en el grupo `{1, 3, 4, 5, 20, 39, 42}`, que solo afecta a cómo se escribe la línea de HP. **El cliente no implementa la fórmula 20.**

Patrón de los datos: los 558 hechizos con `公式 20` son "efecto sobre el blanco + buff propio con `動態參數1`% = 100 de probabilidad, la magia `動態參數2` (對象 自己)". Por ejemplo:
- Treatment I..X → el lanzador recibe 14339 "Therapeutic response";
- Heart to Heart 211 → el lanzador recibe 6361 "Take my love well!".

Por eso, **(h, bastante seguro)**:
- el **blanco** elegido (la pareja) recibe **6091 "Waiting for"**;
- quien **usa el cojín** recibe **6092 "Looking for"**.

### 3.2 Las nativas que usan (implementación en bao.dat)

| Nativa | Función | Qué hace |
|---|---|---|
| **N11b**(x, y, radio, modo, excluir) | `0x4dec30` | Busca un **jugador** (`IsKind(0x80000102)` o `0x1102`) cuya casilla esté a distancia de Chebyshev ≤ `radio` de la casilla de (x, y). No vale si `char+0x36ae == 7` (**(h)** muerto) ni si es `excluir`. Con `modo 0` devuelve el primero a distancia ≤ 1 (o el más cercano); con `modo ≠ 0`, uno al azar entre hasta 64. La casilla es `(pos >> 16) / *(*0x926f64 + 0x10)`, **(h)** 32 px |
| **N1ac**(a, b) | `0x4e5a10` | `casillaX(a) − casillaX(b)` |
| **N1ad**(a, b) | `0x4e5aa0` | `casillaY(a) − casillaY(b)` |
| **N1c1**(char, magia) | `0x4e8130` | 1 si `char+0x36f8` contiene `magia`, **o** otra magia con el mismo `high_power` (`+0x1ec`) y `low_power` (`+0x1f0`) ≥ el de `magia`. Solo funciona con `*(*0x926b24+0xc) == 1` y `*(*0x926b24+8) != 0` (**(h)** "dentro del juego") |
| **N199**(o) | `0x4e5e00` | Nombre de la acción actual (`'Sit'`, `'Wait'`…) |
| N25 / N31 / N32 | | Existe / x / y (píxeles) |
| N21 / N22 | | Crear objeto en un punto / atado a alguien |
| N7a | | Vida en cuadros |
| **N51**(o, x, y) | `0x4de110` → `0x447aa0` | Coloca un objeto **o un personaje** en (x, y). Solo es visual |

**Ojo con el remake.** En MAO, **N11b siempre lleva 5 argumentos** (51 llamadas en magic.so) y es "buscar jugador". `script_fx.js` lo trata como la "sombra" de N27 (2 argumentos), que viene de AO. Para MAO hay que cambiarlo.

### 3.3 `status102` (en quien tiene 6091 "Waiting"), parafraseado del bytecode

```c
status102(self):                       // magic.so @0x2dc350
  pareja = 6092; seq = 25246; t = 0
  loop {
    if (++t % 300 == 0 && !N25(self)) break;           // sale si el dueño ya no existe
    n = 0
    o = N11b(x(self) + 32, y(self), 1, 0, self)         // la casilla de la derecha
    if (N25(o) && N1c1(o, pareja) && N1ad(self, o) == 0 && N1ac(self, o) == -1
        && N199(o) == 'Sit' && N199(self) == 'Sit') { thread Status102_loop(self, o, seq, 1); n++ }
    o = N11b(x(self) - 32, y(self), 1, 0, self)         // la de la izquierda (N1ac == +1)
    if (… igual …) { thread Status102_loop(self, o, seq, 1); n++ }
    if (n == 0 && N199(self) == 'Sit') {
      if (N1c1(self, pareja)) {             // también tiene 6092 (usó y recibió el cojín)
        // busca a la derecha y a la izquierda a alguien con 6091 en las mismas condiciones: n++ (lo dibuja el otro)
        if (n == 0) thread Status102_loop(self, self, seq, 1)   // cojín simple con corazones
      } else thread Status102_loop(self, self, seq, 0)          // cojín simple sin corazones
    }
    wait 60
  }
```

**`status103`** (en quien tiene 6092 "Looking"):
- Busca a izquierda y derecha a alguien con **6091** en las mismas condiciones. Si lo encuentra, `n++`, pero **no dibuja**: el dibujo doble lo hace el `status102` del otro.
- Si `n == 0`, está sentado y **no** tiene 6091 → `Status102_loop(self, self, seq, 0)`.

**`Status102_loop(a, b, seq, corazones)`** (`@0x2df080`):
- **Si `a == b`:** cojín `N22(seq, a, 0, 1, 0)` debajo de él, con vida 60, y si `corazones` está activo, `status102_Heart(cojín)`.
- **Si no:**
  - cojín en el punto medio, `N21(seq, (x(a) + x(b)) / 2, y(a) + 1, 0)`, con vida 60;
  - `status102_Heart`;
  - **pega a los dos**: `N51` pone a cada personaje a ±12 px del centro del cojín, del lado en que estaba.

El cojín se vuelve a crear cada segundo, así que se ve fijo mientras se cumplan las condiciones. **No se mira hacia dónde da la cara**: "in front of you" = la casilla contigua en horizontal, en la misma fila.

### 3.4 `effect217..222` (`effect.so`, `@0xc26c` para el 217)

`effect217(A, B)`, lanzado solo por **S→C 33** con `A` y `B`:

1. Si `B` no existe, crea un **muñeco** (seq 220 "虛擬人物") a 64 px de A, con vida 36.000 cuadros, acción `'Sit'` y ángulo al azar.
2. Bucle de hasta 600 vueltas × `wait 60` (10 min). Se corta si `|N1ac(A, B)| ≥ 16` o `|N1ad(A, B)| ≥ 12`, o si el personaje propio (N28) se aleja así de B.
3. Si los dos están en `'Sit'`, en la misma fila y a ≤ 1 casilla: cojín doble 25246 + `Effect217_Heart`, y los acerca con N51 (±12 px).
4. En cualquier otro caso: cojín simple debajo del que esté sentado (primero B, después A).

`effect218..222` son iguales, con los cojines 25247..25251 y `Effect218..222_Heart`. `effect016(A, …)` solo funde a A (`N76(A, 32, 0, 30, 0)`: alfa 32→0 en 30 cuadros).

**(h)** El cliente nunca pide estos efectos por su cuenta. Solo los lanza si el servidor manda S→C 33 con ese número. Como los `status102..113` ya resuelven el cojín sin el servidor, `effect217..222` es probablemente una versión anterior que ya no se usaba.

### 3.5 Qué debe hacer el servidor y qué el cliente del remake

**Servidor:**
- **Item 3317..3322:** pedir un blanco (personaje, 射程 12) y lanzar la magia 6091/6093/… con `公式 20`:
  - el blanco recibe la magia (600 s);
  - el que usa el item recibe `動態參數2` (6092/6094/…) con `動態參數1` = 100 %.
  - **(h)** Quién recibe cuál.
- Mandar los buffs a todos los que lo ven (S→C 30 tipo 4) y quitarlos al vencer.
- Nada más: ni el emparejamiento, ni el "sentados uno al lado del otro", ni los corazones pasan por el servidor.

**Cliente web:**
- Por cada buff con tipo 1 y `show ≠ 0`, ejecutar `magic.so: status%03d(ent, 0, 0, 0)`.
  - Sin duplicar el mismo `show`.
  - Máximo 10.
  - Con la regla de la opción SkillEffect.
  - Matar el hilo cuando el buff se va.
  - Aplicar los cambios unos 10 cuadros después del último.
- Implementar N11b (buscar jugador), N1ac, N1ad, N1c1 (tiene el buff), N199 (acción `'Sit'`) y N51 sobre personajes.
- Tipo 2: sprite `show` sobre la cabeza. Tipos 3 y 4: tinte RRGGBB (porcentajes × 2,55), fijo o parpadeando 25/25 cuadros; manda el primer buff en orden de id.
- `effect217..222` solo hace falta si el servidor decide mandar S→C 33.
