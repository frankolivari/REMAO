# MAO: reparación, refuerzo (+N), fusión/descomposición, gemas y herencia de refuerzo, lado cliente

Fuentes: `decomp.c` (direcciones FUN_xxxxxxxx), `repair.txt`, `item.txt`, `global.txt`, `rune.txt`, ventanas de `ui.json`, `content.db` (update22) y `corpus/content.db`. [INF] marca una inferencia. Paquetes: `[u16 op][payload]`; los offsets cuentan desde el inicio del paquete. Los "slots" son índices de inventario: 1-12 equipo, 0x16-0xdd bolsa, 0x1f7-0x200 casillas virtuales de fusión, 0x201-0x203 montura/espíritus.

## 0. Datos comunes

### Registro de objeto (0x6f bytes en el paquete; FUN_004978d0 hace memcpy)
En las entradas de S→C op 27 (lista completa) y op 28 (altas y cambios), cada entrada es `[u8 flag][registro 0x6f][parte variable]`, con la longitud de la parte variable en el u16 del registro +0x36. Así, offset en la entrada = offset en el registro + 1. Campos relevantes del registro:

| off | tipo | uso |
|---|---|---|
|0x00|u16|id en item.xml|
|0x04-0x17|5×u32|atributos verdes (adv): `tipo<<16 | valor` (FUN_00497940 suma por tipo)|
|0x18|u64|UID del objeto (lo envía la reparación individual)|
|0x25|u16|slot|
|0x27|u32|cantidad|
|0x2b|u8|color, copiado de item.xml `color` (+0x2c) [INF]; la fusión exige que coincida|
|0x2c|u16|durabilidad actual|
|0x2e|i32|delta de durabilidad máxima [INF: negativo = máximo perdido; los 修理鎚 (使用公式 21) lo restauran]|
|0x42-0x69|10×u32|ids de las gemas engastadas (0 = libre)|
|0x6a|u8|[INF] ≠0 si tiene gemas que quitar (con 0 sale 2965 "Cannot be used on [%s].")|
|**0x6b**|**u8**|**nivel de refuerzo +N**|

En memoria: +0x70 = puntero a la plantilla. +0x74 u16 = durabilidad base (`dur` de item.xml + atributo verde tipo 0x2b). **Durabilidad máxima = max(0, u16@+0x74 + i32@+0x2e)** (FUN_00497a30).

### Plantilla item.xml (cargador FUN_006a4d10, tabla DAT_013b48bc[1..50000])
+0x18 flag, +0x1c type (categoría), +0x2c color, +0x40 level (物品等級), +0x70 HP, +0x8c attack, +0x90 attack_range, +0x98 defend, +0x9c magic_attack, +0xa4 hit, +0xa8 dodge, +0x100 move_speed, +0x118 dur, **+0x144 price**, +0x14c/+0x150 param1/2 (動態資料1/2), +0x188 quality_color, **+0x190 use_formula**, +0x194 decompose (分解對應), +0x198 sacrifice.

Enum de categorías, en el orden de item2.xml: 2-8 頭飾…披風, 9-16 劍…彈弓, 17 盾, 23 寵物, 24 機甲, 25 座騎, 29 寶石, 34 附魔, 37 打孔道具, 38 強化道具, 52-56 拳套/法器/大劍/大斧/大鎚, 60 重鑄道具, 62 武器精靈, 63 防具精靈, 70 強化繼承書, 71 強化繼承輔助道具.
- **Reforzable / engastable** (FUN_00497b00 = FUN_00497a80): categoría 2-17, 25 o 52-56.
- **Con atributos verdes** (FUN_00497b80): las mismas más la 24, siempre que `flag & 0x2000 == 0`.

### Modos de cursor al usar un objeto (FUN_0055c690, rama "flag & 0x40000000 可使用")
Categoría 38 → modo 14 USEREINFORCE. 29 → 12 USEGEM. 37 → 13 USEPERFORATE. 34 → 11 USEENCHANT. 60 → 28 USEREGENERATEADV. use_formula 22 → 32 USECLEARADV. use_formula 39 → 35 USEREMOVEJEWEL. **Categoría 62 (武器精靈): no hay cursor**; se equipa directamente con C→S 0x2F `[u8 0x31][u32 slot][u32 0x202]`. El clic sobre el objeto destino lo procesa FUN_005097b0, y antes rechaza objetos en comercio (375) o en el puesto (376).

## 1. Reparación

### Apertura y cierre
- Acción NPC **28 EVENT_ACT_OPEN_REPAIR**, con un parámetro. En los guiones vale 0 en 32 usos y 1 en uno (mapa 445).
- El servidor responde con **S→C op 80 (0x50)**, FUN_005a6570: `[u16][u8 gratis@2]`. Crea la ventana 2900 "Repair", guarda el byte en ventana+0xd0 y llama a FUN_00635c90, que la rellena. [INF] El parámetro de la acción 28 es ese byte: con ≠0 la reparación es gratis y el coste mostrado es 0.
- **S→C op 111 (0x6f)**, FUN_005a67e0, sin payload: cierra la ventana. El cierre local llama a `OnRepairClose`, que reproduce voiceThank.
- [INF] El objeto 29427 "Equipment Repair Anywhere" (使用公式 13) abre la misma ventana desde el servidor.

### Lista y coste (FUN_00635c90, clase CWndRepairList 2901)
- Lista los objetos de los slots 0x16-0xdd, 1-12 y 0x2ab-0x2ac con durabilidad actual < máxima. Cada fila guarda {UID, coste}.
- **coste = max(1, trunc((máx − actual) / u16@+0x74 × price × 0.1))**, donde 0.1 es el double @0x843310. Es 0 si la reparación es gratis.
- 2904 muestra el total y 2903 el oro del jugador (client+0x26850). El tooltip de fila usa 398 "Repair fee: %d" (FUN_0069a960).
- Cupones: la casilla 59000 "Use renovation discount coupons" y la radio 59001/59002/59003 ("50%/7%/10% off", traducción literal de 5折/7折/9折) envían 50/30/10. Son los objetos 6844/6842/6841 (−50/−30/−10 % Repair Cost). El cliente **no aplica el descuento** en la lista: [INF] lo hace el servidor, que además consume el cupón.

### Paquetes C→S
- **0x3B** reparar uno (`repairone`, FUN_005d2d50), 11 bytes: `[u16 0x3b][u64 UID@2][u8 descuento%@10]`.
- **0x3C** reparar todo (`repairall`, FUN_005d2ee0, también lo usa el robot FUN_004e3660 con AS_INT_REPAIR_DISCOUNT 1→10, 2→30, 3→50), 3 bytes: `[u16 0x3c][u8 descuento%]`.
- Strings del servidor: 2355 "%s does not require repair.", 2356 "Unable to repair %s, insufficient level.", 916 (aviso de durabilidad < %s%%), 3326. [INF] Tras reparar, el servidor reenvía el objeto (op 28) y el oro, y vuelve a mandar op 80 o la lista para refrescarla.

## 2. Refuerzo +N (強化道具)

### Objetos
42 objetos de categoría 38: "N★ Pestle" y "LvN Strengthened Golden Hammer", con 物品等級 = 10·N, que refuerzan equipo de nivel ≤ 10·N+9. Hay además Luxe/Stellar/Celestial/Ethereal Pestle (nivel 300). Las descripciones dan los rangos: Stellar refuerza de +10 a +15, Celestial de +15 a +20, Ethereal de +20 a +25. Para pasar de +25 hace falta el "Planetary Burst Strengthening Hammer" (3960/3961), que no está en update22. Según la descripción de 3866, desde el 4.º refuerzo puede fallar y **el objeto desaparece**.
- Los objetos de categoría 38 con 使用公式 37 (7714/11613 Casting Hammer, 5898, 18566…) se envían directamente con 0x2E, sin confirmación. Son "abrir/forjar" piedras, no refuerzo.
- No hay piedras de suerte ni de protección para el +N en el cliente. `simple_factor.xml` tiene `強化率加成`/`強化費減成` (reinforce_factor, reinforcemoney_factor) como bonos de evento. [INF] Las tasas base están en el código del servidor: ningún xml del corpus las contiene. **strength_prob.xml no es del refuerzo** (ver §4).

### Flujo (modo 14, FUN_005097b0)
1. Se usa la piedra y se hace clic en el equipo. Si el equipo no es reforzable sale 823 "[%s] cannot be enhanced.".
2. Se crea la confirmación 23600 (también existe 24200, idéntica) con ctx `{14, slotPiedra, slotDestino}` en ventana+0xd0, y se envía **C→S 0x151** `[u16][u32 slotDestino]` (6 bytes, FUN_005d6ed0) para pedir la tasa.
3. **S→C op 401 (0x191)**, FUN_005d6e70 → FUN_00583530: `[u16][u32 mostrar@2][u32 nivel@6][u32 tasa@10][u32 coste@14]`. Con mostrar=0 se cierra la ventana. Con nivel <10 o =25 el texto es 736 "Enhance [%s]?\nIntensifies: %d\nRate:%d%%"; con otro nivel, 3814 "...Intensifies: %d, Rate: %d\nCost: %d".
4. OK (`OnReinForceOK` → `useitem2itemconfirm`, FUN_0051cac0) envía **C→S 0x2E** `[u16][u8 slotPiedra][u32 slotDestino][u32 0]` (11 bytes; 0x132 con u32 si slot > 255). La ventana solo se cierra si quedaba 1 piedra.
5. Resultado: [INF] mensajes de servidor 1613 "%s was strengthened successfully!", 1614 "Failed to enhance %s!", 2166/3833/3960/3961 (martillo inadecuado), 2519 "%s can no longer be intensified." y los anuncios globales 3431-3434 (+7…+10). El objeto vuelve en op 28 con el nuevo +0x6b, o se borra si se rompe.

### Efecto en estadísticas (calculado por el cliente solo en el tooltip, FUN_0060ca20)
Con L = +N (registro +0x6b) e ilv = 物品等級, `f = (L−1)²·ilv/100 + L`:
- **Armadura** (categorías 2-8, 17, 53): `HP += trunc(f)·3 + L²·ilv²/500`. Si L > 10, además `dodge += L·ilv/4`.
- **Arma** (9-16, 52, 54-56): `g = f·(ilv+100)/100·3`; `magic_attack += trunc(g)`; `attack += max(trunc(g), L)`; `attack_range += max(trunc(g), L)`.
- **Montura** (25): `attack += max(floor((attack+attack_range)/2·0.08)·L·3, L)`, lo mismo para attack_range, `magic_attack += max(floor(matk·0.08)·L·3, L)` y `move_speed += 2L`.
- No se lee ninguna tabla. El tooltip muestra 826 "Number of times strengthened (%d / %d)" o 2517 "Can intensify %d times". [INF] El servidor debe aplicar la misma fórmula a las estadísticas reales.

## 3. Fusión, descomposición, recast, gemas y espíritus

### Ventana 57700 "Decomposition and fusion" (`CreateEquipEvolve`, menú comandos `OnCommandCommand1`)
- Pestañas 57701 "Break down" (57750) y 57702 "Fusion" (57703). 57725 es el texto de fusión de mascotas (`__PET_FUSE`).
- Las casillas son slots virtuales. Al soltar un objeto (`setevolveitem`, FUN_00517e10) se envía **C→S 0x2F `[u8 0x31][u32 slotBolsa][u32 slotVirtual]`** (mover objeto):
  - **0x1f7** catalizador (57712): solo los ids 6839 "Fusion Catalyst" y 7098/9972 "Pet Juice".
  - **0x1f8** principal y **0x1f9** secundario: equipo con atributos verdes y quality_color 2 o 3 (amarillo/azul; si no, 2458) o una mascota (2788/3784/2457).
  - **0x1fa** producto.
  - **0x1fb** descomposición (57754): exige decompose≠0 (si no, 2459) y color 2/3.
  - **0x1fc-0x200** resultados de la descomposición.
- **Fusión**: `showfusecheck` (FUN_00518710) abre la confirmación 57720 con 2522, más 2523 o 2524 según los atributos verdes (máximo 5). `startfuse` (FUN_00518af0) comprueba que el producto esté vacío (2372), que haya principal y secundario (2373/2374) y que tengan la misma categoría y el mismo byte +0x2b (2375). Luego envía **C→S 0x16 `[u8 0x32][u32 0]`**. Reglas [INF por los textos]: el secundario se destruye y el principal se queda con los mejores atributos verdes. Con catalizador, el secundario recibe verdes aleatorios y "el número de refuerzo pasa al principal tomando el mayor".
- **Descomposición**: `OnClickDecompseStart` abre la confirmación 57730 ("Dismantle this item?", 3809). `startdecompose` (FUN_00518550) exige el objeto en 0x1fb (2376) y los slots 0x1fc-0x200 vacíos (2377). Luego envía **C→S 0x16 `[u8 0x33][u32 0]`**. "Get them all" envía `netcommand(52,0)` = **C→S 0x16 `[u8 0x34][u32 0]`**. [INF] item.xml `分解對應` es un id de drop.xml/serv_drop.xml (p. ej. 3871 "Lv190 Yellow Equipment-Armor") con `itemN/countN/probN`, y el servidor coloca los productos en 0x1fc-0x200 (3493 dice "guild magic crystals, badges and experience essence").

### Recast / re-roll de verdes (重鑄道具, modo 28)
- 32 objetos "N★ Hammer"/"Stellar Hammer". **動態資料1 = id de serv_drop** (1300-1307, 5977…), cuyas `adv_prob1..5` / `adv_factor` 10000 son [INF] la probabilidad de obtener 1-5 atributos verdes. Ejemplo: el 3★ da 8500/450/404/346/300.
- Comprobaciones del cliente: el objeto debe tener atributos verdes (si no, 2359), el nivel del martillo/10 debe ser ≥ el del objeto/10 (si no, 2358) y el objeto debe ser de nivel < 306 (si no, 2705).
- Ventana 57600 "Use hammer on this item?" con "Current bonus change range": FUN_00583960 muestra la fila de **adv.xml** `(base[categoría] + clase de armadura)·62 + 1 + 物品等級/5` (FUN_00583eb0) con cada atributo, su valor actual y el rango 0-máx.
- OK (`OnReAdvOK`) envía 0x2E `[slotMartillo][slotDestino][0]`. La ventana sigue abierta ("OK/Tap again").
- Quitar un verde (use_formula 22, modo 32): la ventana 57650 lista los verdes, y `OnClearAdv` envía `netcommand2(58, tipo*1000+slotDestino)` = **C→S 0x2F `[u8 58][u32 tipo*1000+slot][u32 0]`**. Si no hay verdes sale 2556.

### Gemas (寶石, modo 12) y jeweleffect.xml
- 337 gemas. **動態資料1 = id de jeweleffect.xml** (cargador FUN_006b1600/FUN_006b0ff0, tabla DAT_013b4948).
- jeweleffect.xml: `name`, `武器特效`/`weapon_partical` (efecto visual), para cada parte (`影響武器`, `影響裝備2..9`, `影響盾`, ×3 variantes) **qué estadística de la propia gema se aplica**, y `最低等級` (levellow) / `等級上限` (levelup). Ejemplo: Ruby Shard aplica 火傷 en el arma (火焰攻擊 40 del objeto), 體質 en la armadura y 火抗 en el escudo. [INF] El valor sale de los campos de estadística del objeto gema, y levellow es el nivel mínimo del equipo (1610 "cannot withstand the power of this gem").
- Huecos máximos (FUN_00608430): quality_color 2 → 10, 3 → 6, otro → 3. El tooltip muestra 699 "Inlaid gem (%d / %d)" o 2518.
- Flujo: confirmación 23600 (WND_ENCHASE) con 735 "Are you sure you want to mount [%s] on [%s]?\nCurrent number of mountings:%d\nSuccess probability:%d%%". La probabilidad sale de una **tabla fija del cliente @0x849c24, indexada por las gemas ya puestas: 100,100,100,90,80,70,60,50,40,30,20**. OK envía 0x2E `[slotGema][slotDestino][0]`. S→C op 30 (UpdateData2) atributo **148** (FUN_0059ab10) refresca o cierra esa confirmación con (a = mostrar, b = índice).
- No hay objetos de 打孔道具: los strings 824/1603-1616 son restos.
- Quitar gema (use_formula 39, modo 35): `CreateRemoveJewelWnd` (59801) permite elegir la gema con ◀▶, y `OnRemoveJewelOk` envía 0x2E `[slotQuitar][slotDestino][u32 índiceGema]`.

### Espíritus (武器精靈 62 / 防具精靈 63)
- 51 objetos 武器精靈 y 0 防具精靈. Se equipan en el slot **0x202** (armadura: 0x203).
- Los textos dicen "consume objetos al atacar y aumenta el daño un 20/30/50 %", "contra humanoides". Tienen `專剋系別/專剋數值` (slayer) y 動態資料1 = 100/120, 動態資料2 = 201-203. [INF, no claro] Son un tipo de munición/slayer que el servidor descuenta al atacar; d1/d2 serían consumo y nivel.

### Runas (relacionado)
La ventana 62000 (`rune.txt`) usa equipo con +N ≥ 3 (3529) para fabricar piedras rúnicas (sacrifice, runerule/runedrop). Queda fuera de alcance.

## 4. Herencia de refuerzo (強化繼承)

- **Apertura**: **S→C op 400 (0x190)**, FUN_005d6e10: `[u16][u8 ≠0]` → Lua `CreateStrengthInheritWnd()`, que alterna crear/mostrar/ocultar la ventana 71830 "Equipment enhancement inheritance". La acción 131 EVENT_ACT_OPEN_REINFORCEMENT_INHERIT no aparece en los guiones de update22, pero las descripciones mencionan un NPC "Enhanced Inheritance Merchant" en cada ciudad. [INF] Acción 131 → op 400 [1].
- **Casillas** (`checkreinforcementwnd` → FUN_00645940; índices en client+0x265f4[4]):
  - 71842 (índice 0): libro, categoría 70 (si no, 3984).
  - 71843 (índice 1): auxiliar, categoría 71 (si no, 3985); es opcional.
  - 71844 (índice 2): "equipment to be inherited" (destino [INF]).
  - 71845 (índice 3): "main strengthening inheritance equipment" (origen [INF]). Ambos deben ser reforzables y `flag&0x81ff≠0` o montura (si no, 3978).
  - Los objetos colocados quedan bloqueados (3989).
- **Paquete C→S 0x150** (19 bytes, FUN_00645de0): `[u16 0x150][u32 slot[3]@2][u32 slot[2]@6][u32 slot[0] libro@10][u32 slot[1] aux@14][u8 ejecutar@18]`. Faltar el libro o un equipo da 3981.
  - "Inherit" → `checkreinforcementslot` → 0x150 con ejecutar=0 (consulta).
  - El servidor responde **S→C op 399 (0x18f)**, FUN_005d6db0 → FUN_00645f00: `[u16][u32 itemIdDestino][u32 probPerfecta][u32 retrocesoMin][u32 retrocesoMax]`. Abre la confirmación 71852 con 3986 "Are you sure you want to inherit the enhancement level to [%s%s]?", 3987 "Success probability of perfect inheritance: %d" y 3988 "Possible regression series:%d-%d".
  - OK (`StartStrength` → `startreinforcement`) → 0x150 con ejecutar=1.
- **strength_prob.xml** (solo servidor: el cliente no lo carga). `id` = 動態資料1 del libro o auxiliar. Columnas `繼承機率 (str_prob)`, `最小退級數 (min_degrade)`, `最大退級數 (max_degrade)`.
  - Libros: ids 1-6 = 10 % con retroceso 5-15 / 4-12 / 3-9 / 3-7 / 2-6 / 1-5. Ids 7-12 = 15…40 % con retroceso 1-5. Ids 51-56 = 45…70 % (1-5), id 57 = 30 % (2-6).
  - Auxiliares: ids 101/102/103 = +10/+20/+30 % (sin retroceso).
  - Ojo: algunas descripciones no coinciden con la tabla (25572, d1=7, dice 30 % y 3-7; la tabla da 15 % y 1-5).
- **Reglas** (strings): el origen necesita +3 o más (3979). La diferencia de 物品等級 entre los dos equipos no puede pasar de 20 (3980, ventana 71850). Con éxito: 3982 "...successful, strengthening level %s". Con fallo: 3983 "...failed, the enhancement level is reduced to %s".
- [INF] Lógica del servidor: p = 繼承機率(libro) + 繼承機率(aux). Si sale bien, destino.+N = origen.+N; si no, destino.+N = origen.+N − rand(min..max) (mínimo 0). El origen queda a +0 o se destruye (no está claro). Se consumen el libro y el auxiliar. Luego se reenvían los objetos (op 28) y op 400 para cerrar la ventana. `clearreinforcementdata`/`cancelreinforcementitem` solo limpian el estado local.

## 5. Resumen para el servidor
| Función | C→S | S→C |
|---|---|---|
|Reparar|0x3B uno (UID+desc%), 0x3C todo (desc%)|80 abrir [u8 gratis], 111 cerrar|
|+N / gema / recast / quitar gema|0x151 [slotDestino] (consulta de +N); 0x2E [u8 slotUsado][u32 slotDestino][u32 param]|401 confirmación de +N; op30 attr 148 (gema); op 28 objeto actualizado|
|Fusión / descomposición|0x2F[0x31,src,0x1f7..0x1fb] colocar; 0x16[0x32] fusionar; 0x16[0x33] descomponer; 0x16[0x34] recoger todo|objetos en los slots virtuales (op 28)|
|Quitar verde|0x2F [58][tipo*1000+slot][0]|op 28|
|Espíritu|0x2F [0x31][slot][0x202]|op 28|
|Herencia|0x150 (ejecutar 0/1)|400 abrir/cerrar, 399 confirmación|
