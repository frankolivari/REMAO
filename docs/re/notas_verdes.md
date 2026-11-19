# MAO: atributos verdes (綠字 / adv) y brillo del equipo reforzado, lado cliente

Fuentes: `decomp.c` (FUN_xxxxxxxx), desensamblado (`fn.py`), `bao.dat` (constantes), `script/partical.so` (`mao_luas/luas/script__partical.so`, bytecode "Smart Script"), `corpus/content.db` (adv, serv_drop, item, magic, setting__effectpoint2), `mao_test/content.db` (textos) y `fuentes/.../fx/info/*.json`. [INF] marca una inferencia. Complementa `notas_reforzar.md` (registro de objeto, plantilla item.xml, recast/57600, quitar verde).

## A. Atributos verdes

### A.1 Almacenamiento y lectura
- Registro de objeto +0x04..+0x17: 5 × u32 `tipo<<16 | valor` (u16 cada uno). Un hueco vale 0.
- **FUN_00497940(item, tipo)**: suma los valores de los huecos de ese tipo (pueden repetirse tipos).
- Pueden tener verdes las categorías 2-17, 24, 25 y 52-56 con `flag & 0x2000 == 0` (FUN_00497b80).
- El cliente **solo usa los verdes en la interfaz**, con dos excepciones:
  - **Tipo 43 (dur)**: FUN_004978d0, al copiar el registro, suma el valor a la durabilidad base u16 +0x74. La durabilidad máxima pasa a ser `dur + verde43 + delta(+0x2e)`.
  - **Tipo 48 (param1)** de la bolsa (slot 7): FUN_0055bcd0 calcula la capacidad del inventario como `動態資料1 + verde48`.
- Ninguna otra función suma verdes a las estadísticas del personaje. [INF] Las estadísticas reales (HP, ataque…) las calcula el servidor y las envía.

### A.2 Tabla de tipos
- El cargador de adv.xml (FUN_006ad2d0) asigna el tipo a cada columna `X_from/X_to`.
- FUN_006bde40 da el nombre corto (string id).
- El tooltip (FUN_0060ca20) primero suma los 5 verdes en `client+0x26f6c[tipo]` (83 ints). Después, FUN_00602db0, FUN_00604760, FUN_00606030, FUN_006064d0 y FUN_00607730 imprimen cada estadística base de la plantilla junto con ese extra.

| tipo | columna adv (zh) | nombre (string) | campo plantilla / línea del tooltip |
|---|---|---|---|
|1|hp (HP)|571 HP|+0x70 "Maximum HP" (561)|
|3|mp|572 MP|+0x78 (562)|
|5|sp|710 SP|+0x80 ÷1000 (2042)|
|7|max_weight 最大負重|586|+0x140 (586)|
|8|attack 平均攻擊|520 Attack|se suma al mínimo y al máximo (+0x8c/+0x90): 587 `/c$b%d-%d/c*(%d-%d /c$b%s%d/c*) Attack`|
|10|defend 防禦|521|+0x98|
|11|magic_attack 魔攻|522 Spell|+0x9c|
|12|magic_defend 魔防|523 Ward|+0xa0|
|13|hit 精準|524 Accuracy|+0xa4|
|14|dodge 靈敏|525 Agility|+0xa8|
|15|move_speed 移動速度|529|+0x100, en % (FUN_00605140, 724/725)|
|16|attack_speed 攻擊速度|594|+0x104, en %|
|17|attack_range 攻擊範圍 (y attack_distance)|2365 Attack range|no tiene línea en el tooltip|
|18-21|lightning/fire/ice/acid_attack|532-535|+0xc4/+0xd0/+0xdc/+0xe8|
|22-25|lightning/fire/ice/acid_resist|536-539|+0xc8/+0xd4/+0xe0/+0xec|
|26|con_resist 體質抵抗|526 Stamina|+0xf4|
|27|spr_resist 心靈抵抗|527 Soul|+0xf8|
|40|critical 重擊機率|528|+0xfc|
|41|slayer_param 專剋數值|—|no tiene nombre ni línea|
|42|break 耐久破壞|2364 Durable damage|—|
|43|dur 耐久|2361 Durability|durabilidad (ver A.1)|
|44|add_skilllevel|—|FUN_00606030: bits 4-9 = rama (DAT_013b48a8, 1..34), bits 0-3 = niveles → 591 "/c$b+%d/c* %s skill"|
|45|skilllevel_limit|—|—|
|46|magic 常駐法術|—|lista de ids de hechizo → FUN_006064d0, 592 "/c$bEquipment:" + hechizo|
|48|param1 動態資料1|—|bolsas: 577/589 "Equipment: There is … space"|
|57|gather_speed 採集速度|2362|+0x124 (700)|
|58|make_speed 製作速度|2363|+0x19c (975)|
|63|attack_dir 直接傷害|2370 Direct Damage|+0x94 (2266)|
|64|block 格擋|2371 Block|+0xac (2071)|
|69|double_drop 掉寶率|2368 Drop Rate|+0xbc (2261), formato 977/978 `%s /c$b%d%%/c*`|
|70|double_green 綠字率|2369 Green Rate|+0xc0 (2262)|
|71|double_exp 經驗加倍|2366 +% EXP|+0xb4 (2263)|
|72|double_skillexp 技能經驗加倍|2367|+0xb8 (2264)|

Notas sobre la tabla:
- La cabecera de adv.xml (`_data1_1450..1489`) no trae `add_skilllevel` ni `attack_distance`, y llama `level_limit` (等級限制) a lo que el cliente busca como `skilllevel_limit`. [INF] Los tipos 44 y 45 nunca salen de adv.xml; el 17 sale de 攻擊範圍, que está vacío en update22.
- Los tipos sin nombre (41, 44, 45, 46, 48) no aparecen en la ventana de quitar verde: 57650 (FUN_005097b0 modo 32) filtra por nombre ≠ "".

### A.3 Cómo se imprime
- No hay una sección "verde" aparte. Cada línea de estadística base pasa por FUN_00603f20(base, extra, nombre):
  - base y extra: 601 `/c$b%s%d/c*(%d/c$b%s%d/c*) %s`, es decir total(base +extra).
  - solo extra: 603 `/c$b%s%d/c* %s`.
  - solo base: 602 `%s%d %s`.
- `extra` = verdes del tipo + bonos de gemas (jeweleffect) + refuerzo +N, todos acumulados en el búfer `local_1cc` de FUN_0060ca20.
- [INF] `/c$b` es el color "verde" de la paleta de texto.
- Ventana de quitar verde: `"%s /c#00FF00+%d/c*"`.
- Recast 57600 (FUN_00583960): nombre, valor actual (`/c#00FF00%d` si lo tiene) y rango `"/c#00FF00%d - %d/c*"`.

### A.4 adv.xml (tabla `adv`, 1798 filas + cabecera)
- Cabecera: `adv`=組合判斷, `id`=編號, `adv_type`=原型對應部位, `level`=怪物等級 (nivel de monstruo), `value`=價格 (vacío). Cada estadística tiene `X下限/X上限` = `X_from/X_to`.
- 原型對應部位 → índice 0-28: 頭輕0 頭重1 頭袍2 衣輕3 衣重4 衣袍5 手輕6 手重7 手袍8 鞋輕9 鞋重10 鞋袍11 飾12 包13 披14 劍15 斧鎚16 槍17 弓彈18 杖19 盾20 機甲21 座22 拳23 法器24 大劍25 大斧26 大鎚27 匕首28.
- Cada índice tiene 62 filas de 怪物等級 5, 10, …, 310. **id = tipo·62 + 1 + nivel/5**.
- En memoria (DAT_013b4924[1..0x706]) cada fila guarda: {adv_type, level, value, n} y hasta 42 entradas {tipo, from, to}.
- **FUN_00583eb0(categoría, 物品等級, skill1)**:
  - base = tabla @0x849dd0 por categoría: 2→0, 3→3, 4→6, 5→9, 6→12, 7→13, 8→14, 9→15, 10→28, 11/12→16, 13→17, 14→19, 15/16→18, 17→20, 24→21, 25→22, 52→23, 53→24, 54→25, 55→26, 56→27.
  - Solo para 2-5 se suma la clase de armadura, `skill1` (plantilla +0x44 = 技能限制1): 1→+0, 2→+1, 3→+2.
  - En update22 ninguna armadura tiene 技能限制1, así que el cliente usa siempre la fila 輕. [INF] Para el servidor esto queda abierto: no se sabe si usa la misma regla.
- Significado de las columnas: el **rango del valor de cada atributo** según la parte y el nivel. El cliente muestra solo `0 - 上限`.
  - Si la plantilla tiene `動態資料2` (+0x150) = 1, el máximo mostrado es `trunc(上限·1.2)` (double @0x849db8). Lo tienen 30 armas amarillas (5706-5760…).
  - 下限 suele ser 1. En 平均攻擊 de armas sube (劍 nv100: 69-310).
- Qué estadísticas tiene cada parte: ver la tabla en el corpus.
  - Todas tienen 耐久, 經驗加倍, 技能經驗加倍, 掉寶率 y 綠字率.
  - Las armas tienen 平均攻擊, 直接傷害, 魔攻, 精準, los 4 elementos y 重擊.
  - 重 (pesada) cambia 魔防 por 格擋. 袍 (túnica) añade resistencias elementales.
  - Ejemplo 頭輕 nv100: 防禦 1-127, 體質抵抗 1-167, 重擊 1-63, 耐久 1-105, 綠字率 1-5.

### A.5 Calidad y color del nombre
- FUN_006029f0: el color depende **solo** de la plantilla `顏色` (quality_color +0x188):
  - 1 → `/c#888888` (gris)
  - 2 (黃) → `/c$3`
  - 3 (藍) → `/c#00F7FF` (celeste)
  - otro → sin color.
- El nombre es `原型名稱 + 基本名稱` (FUN_006bb430). Los verdes no cambian ni el nombre ni el color.
- Según la calidad, otras funciones exigen:
  - Fusión y descomposición: quality_color 2 o 3.
  - Huecos de gema: 2 → 10, 3 → 6, otro → 3.
- Vista previa de la fusión (FUN_0055bd90): cuenta cuántos verdes del secundario superan a los del principal, más los tipos nuevos si el principal tiene menos de 5. Con 0 muestra 0x9dc.

### A.6 Quién decide qué (drops y recast)
El cliente no genera verdes. Todo sale del servidor dentro del registro (op 27/28). Datos del servidor:
- **serv_drop.xml** (no lo carga el cliente; drop.xml no tiene estas columnas): `adv_factor` y `adv_prob1..5`.
  - Por la suma, `adv_probk/adv_factor` = probabilidad de **exactamente k** verdes; el resto es 0 verdes.
  - Monstruos: 100000 con 18000/1800/180/18/2, o sea 18 % uno, 1,8 % dos, … y 80 % sin verdes. Otras variantes: 27000…, 36000…, 45000…, 90000…; jefes con factor 10⁷.
  - 3647 filas tienen `adv_factor` 100 sin probabilidades, es decir sin verdes.
  - [INF] La tirada vale para cada objeto soltado que cumpla FUN_00497b80.
- **Martillos de recast** (動態資料1 = id de serv_drop 1300-1307, 5977): las cinco probabilidades suman exactamente `adv_factor`. Ejemplos:
  - 3★: 8500/450/404/346/300 sobre 10000.
  - 10★: 5000/1500/1335/1165/1000.
  - Super Reforged Hammer 5977: 0/40/25/22/13 sobre 100, siempre ≥2.
- [INF] Para cada verde, el servidor elige un tipo entre las columnas no vacías de la fila adv (parte, nivel) y un valor en [下限, 上限] (×1.2 si 動態資料2=1).
  - En el drop, [INF] la fila sale de 怪物等級 (nivel del monstruo).
  - En el recast, de 物品等級, porque es lo que muestra el cliente.
  - El logro "搖到N個最高綠字" (setting__achievement) indica que el servidor detecta tiradas que llegan a 上限.
- **綠字率 (tipo 70 / campo double_green)**:
  - Está como estadística de objeto (item.xml 綠字率加倍 +0xc0, 38 objetos: Lucky Dagger…) y de hechizo (magic.xml 綠字率加倍: 73 buffs, p. ej. Leadership Style I-VI, 1800 s).
  - El tooltip del buff (FUN_005fe6f0, +0x2dc) usa 2383: "the probability of the dropped … equipment showing random green attributes increases by %d%%". Hay también un bono de amigos (3474, "+5% random equipment with green characters").
  - [INF] El servidor multiplica las `adv_probk` por (1 + Σ綠字率/100) del que mata. "綠字率加倍" = este porcentaje.
- Lado servidor también: quitar un verde (C→S 0x2F [58][tipo·1000+slot]), recast (0x2E) y fusión (notas_reforzar §3).

## B. Brillo del equipo reforzado

### B.1 De +N a efecto (FUN_00497d90)
```
glow(item) = 0          si item==0 o +N(+0x6b) < 5
           = +N + 0x24  si +N < 16     (+5→41 … +15→51)
           = 0x37 (55)  si +N ≥ 16
```
- El número es el de una función `Partical%03d` de `script/partical.so`. **El código empieza en +5**, aunque los martillos dicen "emit light when enhanced to 4 or higher". [INF] El original seguramente decía "más de 4".
- Solo afecta a las capas de arma: slot 3 (mano derecha) y slot 4 (mano izquierda). La armadura no brilla.
- Las gemas usan las mismas capas con otro emisor: FUN_00497c20 toma el `武器特效` (weapon_partical) de jeweleffect de la última gema engastada, solo en categorías de arma. Esos ids son 6-40 y 56-60, y no se cruzan con 41-55.

### B.2 Dónde se guarda y quién lo pone
- Objeto personaje:
  - +0x37fc partícula de gema derecha, +0x3800 gema izquierda.
  - **+0x3808 brillo derecho**, **+0x380c brillo izquierdo** (setters FUN_0042b2b0/2d0/310/330).
  - +0x3804 y +0x3810 sin identificar.
- **Jugador local**: FUN_00437770(slot), llamado desde op 28 (FUN_0058f5d0) cuando cambia el slot 3 o 4.
  - Slot 3 con arco o tirachinas (categorías 15/16): pone gema y brillo en **ambas** manos.
  - Si no, solo en la derecha. El slot 4 va a la izquierda.
  - Al borrar el objeto (entrada tipo 2) se ponen a 0.
- **Otros jugadores**:
  - **S→C op 4** (FUN_0057fd70), offsets en el paquet:
    - +0x44: 8×u16 apariencias de las partes (1,2,3,4,5,6,7,10) @0x849c60.
    - +0x54: u16 arma derecha (parte 13). +0x62: u16 izquierda (parte 14).
    - +0x56 u16 gema derecha, +0x58 gema izquierda.
    - **+0x5c u16 brillo derecho, +0x5e u16 brillo izquierdo**.
    - +0x5a y +0x60 van a +0x3804 y +0x3810.
    - El servidor manda los números ya calculados (`glow()` de arriba).
  - **S→C op 30 (UpdateData2)**, tabla client+0x188c8, entradas `[u8 attr][u32 a][u32 b]`:
    - attr **53** → FUN_00599c60: a = id del arma (parte 13), `b = brillo·1000 + gema`. Mano derecha; ambas manos si es arco o tirachinas.
    - attr **54** → FUN_00599e40: mano izquierda, mismo empaquetado.
    - Con la misma base, FUN_0059ab10 es attr 74 (notas_reforzar dice 148).
  - El op 68 no toca la apariencia (FUN_0058c250: nombre, chat…).
- **FUN_00591100** (UpdatePlayerOutlook) recompone las capas. Si hay arma derecha (`local_8c[2]`):
  - `FUN_0042dce0("Partical%03d" gema, 6)`
  - `FUN_0042dc50("Partical%03d" brillo, 6)`
  - Lo mismo con la capa 7 para la izquierda; con valor <1 la quita.
  - FUN_0071b400 arranca esa función del script como hilo con args (personaje, capa).
- Aparte, item.xml `shine` (發光外觀, plantilla +0xc) es una segunda capa de sprite estática por objeto (param_1[0xd9f..], +200000). No tiene relación con el +N.

### B.3 Qué dibuja Partical041-055 (desensamblado de partical.so)
Capas: 6 = arma derecha, 7 = izquierda.

**Paso 0, punto de anclaje**:
- Nativa 0x306 (FUN_0042dd70): mira si el cuadro actual de la capa tiene puntos en **setting/EffectPoint2.xml** (tag `effectpoint`, cargado por FUN_006bc6e0).
  - Cada fila es `dir` (p. ej. `\chr\axe1\`) + `shp` (cuadro, p. ej. fam1013.shp) + `num1` + tríos (válido, x, y).
  - Hasta 7 puntos; se precalculan el ángulo (grados) y la distancia entre cada par.
- Nativa 0x307(capa, i, j) devuelve la coordenada j del punto i.
- En las direcciones 0, 1 y 7 la x se invierte (espejo).
- Si el cuadro no tiene puntos, el script espera 30 cuadros y vuelve a probar.

**Partical041-046 (+5…+10)** en bucle:
- Cada intervalo, un destello de **Sequence 319** ("G03 碎冰結界 亮點", `SP_ATTRIB_WHITELIGHT` = mezcla aditiva).
- Intervalo = 60/30/20/15/12/10 cuadros (60 cuadros/s), o sea 1, 2, 3, 4, 5 y 6 destellos por segundo.
- Cada destello:
  - r = rand(1..100). Nativa 0x300 crea el emisor en `(p1−p0)·r/100` (y invertida), `life`(0x305) = 40 cuadros.
  - Escala (0x303) 0.15×0.15 fija.
  - Alfa (0x304) 25 con −0.5 por cuadro, sobre 32 (FUN_0042b370 lo limita a [1,32]).
  - 0x309 = pegado al personaje. 0x310 = seguir los puntos 0→1 del cuadro.
  - 0x311: ángulo extra rand(−90..90)°.
  - 0x313: avance inicial = r. 0x312: avance por cuadro rand(20..40)/100.
- Cada cuadro, FUN_0042c5b0 aplica `life−−`, pos += vel, alfa += dalfa y avance += vavance.
- Al dibujar (FUN_0042b370, desensamblado): `pos = anclaje + p0 + polar(avance/100 · |p0p1|, ángulo(p0→p1) + extra)`. El destello nace sobre la línea del arma, se desplaza abanicado ±90° y se apaga. [INF] Así sigue la hoja mientras el sprite se anima.

**Partical047-054** en bucle:
- `n` destellos 319 (n = 2) separados por 15 cuadros (054: 7 cuadros y r = rand(50..100), solo la mitad de la punta).
- Después **un halo** de Sequence **20187-20193**: alfa 25 con −1 por cuadro, life 25, misma escala y movimiento.
  - 047→20187 (+11), 048→20188 (+12), 049→20189 (+13), 050→20190 (+14), 051→20191 (+15).
  - 052→20193, 053/054→20192: el refuerzo no las usa.
- **Partical055 (≥+16)**: 5 parejas destello + halo 20192, cada 4 cuadros.
- [INF] 20187-20193 son siete colores o intensidades de halo. Están en un .obd que no hay localmente (fx/info no los tiene): falta mirar su `Name` y sus sprites.

### B.4 Para el renderer web
1. Servidor: `glow = +N<5 ? 0 : +N<16 ? +N+36 : 55` para el slot 3 (y el 4); va en op 4 (+0x5c/+0x5e) y en op 30 attr 53/54 (`b/1000`).
2. Cliente: por cada arma visible con glow>0, en la capa 6 o 7, correr la máquina "Smart Script" (`script_fx.js` ya la tiene) con `Partical0NN` y las nativas 0x300-0x314. Si no, imitar:
   - +5-+10: destellos aditivos de seq 319 a 1-6 por segundo.
   - +11-+15: 4 destellos por segundo más un halo de color 20187-20191 cada 30 cuadros.
   - ≥+16: ráfaga de 5 destellos y halos cada 20 cuadros, más una espera de 30 cuadros.
   - Todo anclado a los puntos 0/1 de effectpoint2 del cuadro del arma.

### B.5 En MAO el brillo no se ve (verificado con los datos)
- setting/effectpoint2.xml (update22, 4960 filas) solo trae las 18 carpetas de armas de AO: `\chr\axe1\`, `axe1l`, `axe2`,
  `sword1/1l/2`, `mace1/1l/2`, `dagger1/1l`, `boxing1/1l`, `staff2`, `spear2`, `bow1`, `sling1` y `shield`.
- Ningun sprite de MAO esta en esas carpetas: las armas son `shape/chr/iNNNN/2000NN_*.spr` con cuadros `fwaNNNN.SHP` (el Ax 53
  es el sprite 302026 en `chr/i0076`). Recorrido de todo el indice de sprites: 0 rutas en las 18 carpetas.
- FUN_0042dd70 busca los puntos con el grupo de la capa (+0xc, sale si es < 0) y el cuadro (FUN_006bc5c0 en la tabla
  @0xa8eb4c, 500 entradas de 0x38e por grupo); sin puntos el script Partical0NN espera 30 cuadros y vuelve a probar. [INF]
  Con las armas de MAO nunca hay puntos: el +N no dibuja nada. Por eso REMAO no lo implementa.

## Resumen cliente / servidor
- **Cliente**:
  - Muestra verdes (tooltip, recast, quitar, fusión) y los suma solo a durabilidad (tipo 43) y capacidad de bolsa (tipo 48).
  - Color del nombre por quality_color.
  - Calcula el brillo propio con FUN_00497d90 y dibuja los emisores.
- **Servidor**:
  - Tira la cantidad (serv_drop adv_prob), los tipos y los valores (adv.xml), con el bono de 綠字率.
  - Recast, quitar y fusión.
  - Estadísticas reales con verdes, gemas y +N.
  - Números de brillo y gema de los demás jugadores (op 4 / op 30 attr 53-54).
