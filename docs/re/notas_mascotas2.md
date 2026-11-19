# MAO: sistemas avanzados de mascotas (gemas de EXP, objetos, fusión, crianza de fantasmas, reencarnación, secretos, formaciones)

Complemento de `notas_mascotas.md`, que cubre invocar/retirar, matriz 43000, IA, EXP/nivel, saciedad/intimidad, alimentar y resucitar. Aquí solo se documenta lo que faltaba.

Fuentes: `decomp.c` (FUN_xxxxxxxx), desensamblado de `bao.dat` (`fn.py`, `ins.pkl`), tabla de bindings `game.*` (0x8464d0..0x846f00), `mao_luas/txt/petinfo.txt`, `item.txt`, `repair.txt`, `command.txt`, `ui_v5.json`, `mao_test/content.db` (items, textos, mascotas, botin, hechizos) y `corpus/content.db` (pet, pet_array, petaspect).

Convenciones:
- Los paquetes se escriben `[u16 op][payload]` y los offsets cuentan desde el inicio del paquete.
- `netcommand(a,b)` = **C→S 0x16** `[u8 a][u32 b]` (FUN_005c7680). `netcommand2(a,b,c)` = **C→S 0x2F** `[u8 a][u32 b][u32 c]` (FUN_005c7700). FUN_005c7790 = **C→S 0x54** `[u8 a][u32 b][u32 c][u32 d]`.
- **C→S 46 (0x2E)** `[u8 slotBolsa][u32 objetivo][u32 param]` (FUN_005cf760; con slot > 255 se usa 0x132 `[u32][u32][u32]`) es el "usar objeto" genérico: sobre una mascota, objetivo = netId de la mascota. Sin objetivo va `[slot][0][0]`.
- "Objeto mascota" = el objeto de la bolsa de categoría 23 (0x17). "Struct de mascota" = el registro de pet.xml (DAT_013b4964, 0x19c bytes).
- Item de la plantilla: +0x1c categoría, +0x14c 動態資料1 (d1), +0x150 動態資料2 (d2), +0x190 使用公式 (ver `notas_reforzar.md`).
- [INF] marca una inferencia. "**Servidor**" marca un valor o decisión que no está en ningún fichero del cliente.

## 0. Resumen

**Defines.** `game.isdef` (FUN_0052e7b0) devuelve **true** para todos los nombres de su lista, que incluye `__PET_SHAREEXP`, `__PET_FUSE`, `__SAVE_PET_POS`, `__PETEQUIP_RESIDENT`, `__PET_ARRAY` y `__PET_NURTURE`. **Todos los sistemas están activos en MAO.** La única excepción práctica es la pregunta *petaspect*, que tiene el código pero nadie la dispara (§4.6).

| Sistema | Cómo se abre | C→S | S→C | ¿Solo con datos del cliente? |
|---|---|---|---|---|
| Gemas de EXP (§1) | Usar la gema sobre la mascota; botón 926 en 880 | 46, 62/cmd 3, 0x2F/59 | 102, UpdateData 55/56/73 | No: el reparto de EXP lo decide el servidor |
| Objetos para mascotas (§2) | Clic derecho + clic en la mascota | 46 | refresco de objeto, UpdateData 139 | Parcial |
| Fusión (§3) | Ventana 57700 pestaña 57703 (Alt+X, botón 45001) | 0x2F/49, 0x16/50, 0x16/52 | refresco de objetos | Parcial: el bonus de stats sale de pet.xml; EXP y potencial no |
| Crianza de fantasmas (§4) | Clic derecho en un huevo 幻獸培養皿 → 61646 | 0x2F/91, 0x16/93, 0x2F/49, 46 | **385** | Parcial: la energía sí; el tiempo no |
| Reencarnación (§5) | Clic derecho en una mascota "en reencarnación" → 68102 | 46, 0x54/105, 0x16/106 | refresco de objeto | No: el resultado lo calcula el servidor |
| Secretos (§6) | Botón 68125 en 880 → 68150; lista 68180 | 46, 0x54/107 | refresco de objeto | Parcial |
| Formaciones (§7) | Matriz 43000: 61533, 61532, 61617 | 0x14a sub 2/4, 46 | **384** | Parcial: las reglas sí; las cifras no |
| Auto-PB (§8) | Casilla 43057 de la matriz | (lanzamiento normal de magia) | — | Sí: es automatización del cliente |

## 1. Gemas de EXP (經驗寶石, categoría 59 = 0x3b)

### 1.1 Datos
- **使用公式 6, "gema de mascota"**. Son 31 objetos, por ejemplo 7066 Experience Drops, 7067/7072/7077 Crystallization Of Experience, 7068 Experience Gems, 7069 Orb, 7070 Colored Diamonds y 16540-16542 Boost. Todos son `使用目標 目標寵物`.
  - **動態資料1 = capacidad máxima de EXP** de la gema. Ejemplos: 7067 = 100 000, 7072 = 25 000 000, 7077 = 150 000.
  - **動態資料2 = porcentaje de EXP extra** que la mascota gana al matar y que se guarda en la gema: 100, 150, 200 o 250. Ejemplos: 7067 = 100 %, 7077 = 150 %.
  - Este porcentaje llega al cliente como el u8 "% de gema" (op 102 +0xd5, objeto +0x10c). La descripción dice: "The pet will gain an additional 100 % experience points from killing monsters and store them in gems. The maximum accumulated value is 100 000".
  - `等級限制` (1, 20, 40 … 180) = nivel exigido. [INF] Del jugador.
  - `常駐法術` 4960-4969 = buff "Experience essence is being digested and absorbed", con `持續時間` 1800 s … 86400 s (30 min … 24 h), `同類無法使用`. [INF] Se aplica a quien recibe la EXP y bloquea otra gema o esencia hasta que expira.
- **使用公式 28, "esencia de EXP"** (24 objetos: 3077 Highlights Of A Week, 6852-6860, chocolates 3296/25947, Taoist Crystal 20949-20951).
  - Se usa directamente sobre un personaje o una mascota.
  - **d1 = nivel de referencia** (20, 40 … 150). **d2 = porcentaje** de la EXP de ese nivel (10 … 1).
  - [INF] El texto de 25947 dice "5 % of the EXP equivalent to level 50" con d1 = 50 y d2 = 8, así que d2 no siempre coincide con el texto. **Servidor:** qué tabla de niveles se usa (personaje o mascota) y la cifra final.
- **使用公式 29** (3079, 6811 "Digestion Pills"): "digests" al instante la gema o esencia para poder tomar otra. [INF] Quita el buff 4960-4969 del objetivo.

### 1.2 Flujo
1. **Equipar.** Clic derecho en la gema; el cursor pasa a USEITEM2PET (modo 0x1a). Después, clic en la mascota (marco 40000/880 o matriz). Se envía **C→S 46 `[slot][netIdMascota][0]`** (FUN_0055d8f0).
   - Si ya tiene una, el servidor responde 944 "Experience gems are already in use!".
   - La mascota guarda la gema: **objeto mascota +0x110 = id de plantilla de la gema** (entrada +0xfe; **UpdateData tipo 73**, FUN_005994c0, que también escribe en slot+0x104), capacidad y actual (entrada +0xa5/+0xa9, op 102 +0xcd/+0xd1, UpdateData 55/56) y % (+0xd5).
2. **Ventana 880.** Muestra:
   - Icono **42023** (0xa427) = la gema equipada. Es solo de lectura; su tooltip es el del objeto (FUN_005f7ca0).
   - Barra **925** "Experience gems accumulate experience %d / %d" (938). Si la gema está vacía muestra el texto 2277 (FUN_0063e980).
   - **Corrección a `notas_mascotas.md`**: el "objeto equipado" de la mascota (42023 / UpdateData 73) **es la gema de EXP**. No es un equipo genérico.
3. **Acumular.** **Servidor**: al matar, la mascota gana un d2 % extra que se acumula en la gema hasta d1.
4. **Sacar.** Botón **926** → confirmación **938** ("The taken out experience gems cannot be put back into the pet…") → `petcommand(3)` → **C→S 62 `[u32 netId][u8 3]`**.
   - Mensajes del servidor: 945 "Only when the experience points are accumulated to full can the experience be withdrawn to the character", 970 "After using it, the pet gem experience will return to zero and the intimacy will decrease. Are you sure?", 946.
5. **Gema extraída.** El objeto de categoría 0x3b lleva datos extra: **objeto +0x78 = u32 EXP almacenada** (entrada +0x6f; FUN_004980e0). El tooltip añade 2278 "Stored experience value: %d / Use: Absorb the experience value from the gem" (FUN_0060ca20).
   - **Sobre una mascota**: modo USEITEM2PET y clic en la mascota → C→S 46 `[slot][netIdMascota][0]`.
   - **Sobre uno mismo** (clic en el retrato propio, param = −1, con un objeto de categoría 0x3b): abre la ventana **58800** "Want to give experience to a character or skill?".
     - Botón 58802 "Role" (appdata = 1000 + slot) o 58803 "Skill" (appdata = 2000 + slot) → `OnGetExpForSelf` → **C→S 0x2F `[u8 59][u32 1000|2000 + slot][u32 0]`**.
   - Esto también vale para las esencias de 使用公式 28, que tienen la misma categoría.
6. **Servidor:** la cantidad que se transfiere, la bajada de intimidad, los límites de nivel ("pet level higher than owner") y el buff de digestión.

## 2. Otros objetos que se usan sobre mascotas (por 使用公式)

Enrutado en el cliente (FUN_00559f90 para el clic derecho y FUN_0055d8f0 para el objeto sobre la mascota):
- `使用目標 目標寵物` (índice 4) con fórmula ≠ 0 y ≠ 49 → cursor USEITEM2PET → C→S 46 `[slot][netId][0]`. Excepción: la fórmula 33 abre antes un popup.
- La fórmula 49 y los objetos sin objetivo se envían al momento como C→S 46 `[slot][0][0]`.
- `使用目標 道具` (fórmula 5 intimidad, 34 mantequilla) → modo "objeto sobre objeto": se hace clic en el objeto mascota de la bolsa.

| 使用公式 | Objetos (ejemplos) | Campos | Qué hace / quién decide |
|---|---|---|---|
| **3** evolución ("1st Growth", "Pedigree") | 215: 5587-5600, 17737-17933 (1★-5★), 25796…, 30465… (9★), 18732-18745 | **d1 = etapa actual exigida** (0 原型 … 13 頂階IV; ver la escala de `rank` en notas_mascotas §2). **d2 = nº de reencarnaciones exigido** (ausente = 0). 物品等級 = nivel base | Sube la mascota a la etapa siguiente. **[INF] La evolución no es automática al llegar a 升階等級: hace falta este objeto.** La mascota 3001 tiene 升階等級 10 y "1st Growth" lo pide "above level 10". Las versiones ★ dicen nivel 20 + 10·n mientras 物品等級 queda en 20/30/50/90/140, así que [INF] el servidor usa el 升階等級 de la forma actual. **Servidor:** la forma elegida (next_rank1-3 según los umbrales de potencial), el potencial ganado (`level_up_point_get` ± `_rand`) y las validaciones |
| **4** saciedad | 3540, 7045-7052, 3882-3885 | d1 = +saciedad, d2 = 0/1 | Ver notas_mascotas. Ojo: hay objetos de "+1000" que hablan de umbrales 75/201/401/601/801; [INF] vienen de otra versión con escala mayor |
| **5** intimidad | 7329 | d1 = +intimidad (`使用目標 道具`) | Se usa sobre el objeto mascota |
| **6** gema de EXP | §1 | d1 capacidad, d2 % | §1 |
| **18** reencarnación / secreto | Jaleas 17195-17736, 18731, 18750, 28605…; 110 objetos 寵物奧義 | Jalea: **d1 = nº de reencarnaciones actual exigido** (0..9), 物品等級 = nivel exigido (150 + 10·n). Secreto: d1 = id de magia 601-710 | §5 y §6 |
| **28** esencia de EXP | §1.1 | d1 nivel, d2 % | §1 |
| **29** digestivo | 3079, 6811 | — | §1.1 |
| **33** sopa de potencial | 3541, 5655-5656, 7063-7065, 8768, 9821… | **d1 = potencial si sale bien**, **d2 = potencial si falla** (negativo = pérdida; 10/10 = siempre +10) | Usada sobre la mascota, abre **59401** (WND_PET_POWERSOUP) con 2786 "Use on %s?\nSuccess probability %d%%". **Probabilidad (cliente)** = tabla DAT_00848e9c `[100,90,80,70,60,50,40,30][potencial/10]` si potencial < 71, si no 30 (potencial = objeto mascota +0x114). Confirmar (59403) → `useitem2pet(slot, índice)` → C→S 46 `[slot][netId][0]`. **UpdateData tipo 139** (FUN_00599ef0) = nuevo potencial de la mascota; refresca el texto del popup, con la tabla gemela DAT_00849bf0. **Servidor:** la tirada. [INF] Usa la misma tabla |
| **34** mantequilla (Pet Butter 7097/9971) | `使用目標 道具` | — | Sobre el objeto mascota: si no tiene fusiones muestra 2790 "Only pets that have been fused can be used!". Si tiene, abre **59410** "Select the secondary pet you want to adjust" con hasta 20 filas (59413+) que describen cada secundaria (FUN_005094b0). Clic → `OnClearPetFuse` → **C→S 46 `[slotMantequilla][slotMascota][idPetSecundaria]`**. Quita esa secundaria del registro de fusión ("The removed pet will disappear") |
| **49** cristal de vida | 10667-10671 (120 objetos) | d1 = cargas (200/1000/2000); `常駐法術` 4950/4951/4952 ("Pet Red Potion", hp 900/1800/3000, aunque el texto dice 300/600) | Uso directo, C→S 46 `[slot][0][0]`. [INF] Datos extra: objeto +0x1fc = cargas restantes (FUN_00498040). Cura a todas las mascotas y comparte enfriamiento con la poción roja de mascota |
| **50** evolución de secundaria | 10957-10962 | d1 = 9..14 (etapa tope) | "Can only be used on sub-pets below…", sube una etapa a una **secundaria de fusión**. Se usa sobre la mascota principal (C→S 46). La elección de la secundaria (3637 "Which of the following fusion sub-pets do you want to evolve?", 3638/3639, 3635, 3636) **no está en el cliente**: ningún código empuja esas cadenas. [INF] El servidor muestra un menú. **Servidor:** todo |
| **51** reducir tiempo de crianza | Tears 11500-11506, 14098-14100, Fusion Catalyst 7981 | **d1 = 1 → d2 %**; **d1 = 2 → d2 minutos** | §4 |
| **52** energía de reencarnación | 17934-17945, 18748-18753 | **d1 = 1 → poción** (\|d2\| = energía; **d2 < 0 → si falla resta \|d2\|**, d2 > 0 → si falla no resta). **d1 = 2 → mezcla** (d2 = +% de éxito) | §5 |

## 3. Fusión de mascotas (`__PET_FUSE`)

### 3.1 Ventana y apertura
- **57700** "Decomposition and fusion" (`CreateEquipEvolve`, `repair.lua`). Se abre con el botón **45001** "Item decomposition and fusion [Alt+X]" de WND_COMMAND y con los menús PS3 49812/49962.
  - Pestañas 57701 "Break down" (57750) y 57702 "Fusion" (57703).
  - Con `__PET_FUSE` se muestra el texto **57725**: "Pet fusion: Pets can be placed in the main and secondary object grids (regardless of type) to enhance the experience, potential and attributes of the main pet."
- Las casillas (plantilla 57700, `OnDropEvolveItem` → `setevolveitem` FUN_00517e10) se vinculan a **casillas especiales de la bolsa** (initevolvewnd FUN_00517cc0 / FUN_00613cd0):

| Ventana | Casilla de bolsa | Qué admite |
|---|---|---|
| 57712 "Catalytic stabilizer" | **0x1f7** | Solo los ids fijos **6839** (Fusion Catalyst de equipo), **7098** y **9972** (Pet Juice) |
| 57713 principal | **0x1f8** | |
| 57714 secundaria | **0x1f9** | |
| 57715 producto | **0x1fa** | |
| 57754 descomponer | 0x1fb | |

- **Meter un objeto en una casilla** = **C→S 0x2F `[u8 49][u32 slotOrigen][u32 slotDestino]`** (mover a casilla especial).
  - Una mascota (categoría 23) se acepta en principal o secundaria si **no está invocada**. Si lo está: 2788 "Pets must be put away to fuse." (FUN_005a6a90).
  - Si no es mascota ni equipo: 2457.
  - Para la secundaria, además, **`fuse_hp` (pet+0x134) ≠ −1**. Si no: 3784 "This pet cannot be fused as a secondary object". En update22, `融合HP` = −1 en 4960 de 7173 filas.
- Pet Juice (7098/9972): "when the potential of the secondary pet is transferred to the main pet, it can obtain better values… if you use pets above level 20 to fuse, the experience gained by the main pet… Improved by 2 times".

### 3.2 Confirmar y fusionar
- **57710 "Fusion"** → `showfusecheck` (FUN_00518710) → popup 57720. Si principal y secundaria son mascotas, el texto es 2792 "Are you sure you want to fuse pets?" + "NombreSecundaria (HP +x, MP +y, …)".
  - La lista sale de los 20 `fuse_*` de la secundaria (pet+0x134..+0x180) más `fuse_critical` (+0x18c), con etiquetas 571 HP, 572 MP, 520, 2266, 521, 2115-2118, 2125, 532-539, 526, 527, 528. Solo se muestran los valores ≠ 0.
- **OK** → `startfuse` (FUN_00518af0). Comprueba:
  - producto 0x1fa vacío (2372);
  - principal (2373) y secundaria (2374) presentes;
  - **misma categoría y mismo byte objeto +0x2b** (2375). [INF] +0x2b es el color/calidad de la instancia; las mascotas son 黃, 藍 o sin color.
  - Si todo cuadra → **C→S 0x16 `[u8 50][u32 0]`**.
- "Get them all" 57751 → C→S 0x16 `[u8 52][0]` (recoger las casillas especiales). La descomposición (0x16 / 51) es de equipos (ver notas_reforzar).

### 3.3 Registro de fusión en la mascota
- **Objeto mascota +0x11c = 20 × u16 ids de pet.xml de las secundarias absorbidas** (entrada +0x10a, 40 B; FUN_00498590 lee el elemento i).
- **Máximo de fusiones por rareza** (`rank2`, tabla DAT_0084c96c, FUN_00601cb0): 一般 **3**, 稀有 **3**, 精英 **6**, 英雄 **10**, 傳說 **8**, 史詩 **10**, 太古 **10**.
  - Fuera de rango vale 3. El tooltip muestra 2789 "Number of fusions: %d/%d". Al llegar al tope, el servidor manda 2787.
  - [INF] El 8 de 傳說 (menor que 英雄) es así en el exe.
- **Bonus de stats (cliente, tooltip FUN_00601cb0 / FUN_004985c0)**: Σ de `fuse_X` de todas las secundarias de la lista. El cargador lee los `fuse_*` como **enteros** (FUN_006e8930 tipo 1), así que [INF] 100.8 → 100.
  - Crítico (0x84e), velocidad de ataque (0x84f) y velocidad de movimiento (0x850) se muestran así: `valor_pet.xml + Σ fuse_critical / fuse_attack_speed / fuse_move_speed`.
  - Los otros 20 stats se muestran como `petattrib[pet_type*300+nivel] + extra_del_objeto` (entrada +0xad, que envía el servidor).
- **Servidor:** la EXP y el potencial que transfiere la secundaria, el efecto de Pet Juice (×2) y del catalizador, cómo se suma a los 20 "extra" ([INF] probablemente con `fuse_*`), la destrucción de la secundaria y dónde queda el resultado (0x1f8 o 0x1fa).

## 4. Crianza de "bestias fantasma" (`__PET_NURTURE`, 幻獸培養皿)

No es una crianza entre dos mascotas. **Se "invierten" mascotas como energía en un huevo de bestia fantasma**; con la energía llena, el huevo se abre y da una mascota rara.

### 4.1 Datos
- **Huevo** = categoría **幻獸培養皿** ([INF] 0x43 = 67) **sin 使用公式**. Ejemplos: 11491-11493, 14043, 14695, 16998-17000, 18754, 19157, 21754, 40064, 40071.
  - **d1 = id de `drop.xml`** (tabla DAT_013b4994) con las mascotas posibles. Ejemplo: 3809 → 11498 Ghost Baby 10‰, 11495 Archangel 35‰, 11497 Demon 35‰, 11494 Angel 460‰, 11496 Familiar 460‰ (factor 1000).
  - **d2 = energía necesaria** (1500, 1400; 40071 = 1).
  - Ojo: algunos d1 de update22 apuntan a drops que no cuadran (5148 = "Elven Concoction", 5510 = pack). [INF] Es un desfase entre versiones.
  - **Datos extra del huevo** (FUN_004980a0, 8 B tras la base): **objeto +0x1f4 = energía actual** (u32), +0x1f8 = u32 sin identificar.
  - Tooltip: 3751 "Energy: %d / %d" (energía actual / d2). Mientras convierte no se puede borrar (3748) ni comerciar (3749).
- **Energía que aporta una mascota** = columna `nurture_points` / 培育點數 (pet+0x190).
  - **−1 = no se puede invertir**: 3773 "This pet cannot be used as an energy source…". Es el caso de 4676 de 7173 filas.
  - **Fórmula (cliente, FUN_00512880)**: propia = `nurture_points` de la mascota. **Bonus de fusión = round(0.2 × Σ max(0, nurture_points) de sus secundarias de fusión)** (constantes 0.2 y 0.5 en 0x8473b0/0x83df58). Final = propia + bonus.
  - Texto 3754: "%s\nOriginal energy: %d\nFusion bonus: %d\nFinal evaluation: %d\n\nNote: Once the pet is used as the energy source…, it cannot be retrieved."

### 4.2 Ventana 61646 "Cultivation of fantasy beasts" (WND_PET_NURTURE_WND)
- **Se abre** con clic derecho en un huevo (FUN_00559f90: categoría 0x43 y 使用公式 0 → FUN_005c99b0). El huevo se guarda en el hijo oculto **61650** (0xf0d2).
- Hijos:
  - **61651** (0xf0d3): casilla donde se suelta la mascota (`droppetnurture`).
  - 61652: barra de energía (rango d2, posición +0x1f4).
  - **61647 "Sure"**: confirmar.
  - **61653 "Start converting"**: despertar.
  - 61658: vista previa de la mascota posible, recorriendo las entradas no vacías del drop d1 con las flechas 61659/61660 (`OnChangePetNurturePetShape`). El tooltip es el del objeto mascota con stats `petattrib[tipo*300+1]` (FUN_005c8f90).
  - 61649: texto de estado.
  - 61661-61667: tiempo restante HH:MM (dígitos con iconos 0xf0e2+d, FUN_0062f8c0).
- **Soltar** (FUN_00512f30): el origen debe ser un objeto de la bolsa de categoría 23, no en uso (FUN_004cbdd0) y con `nurture_points` ≥ 0. Si no: 3773. Muestra la mascota y 3772 "Press the OK button to start energy conversion".
- **Sure** → popup **61654** con el texto 3754 (FUN_00512880) → `OnConfirmNurture` → `requeststartnurture` (FUN_00512ce0):
  - Solo si **no hay otra conversión en marcha** (el temporizador player+0x466c no corre).
  - Si la mascota tiene `nurture_points` < 0: 3773.
  - Si no: **C→S 0x2F `[u8 91][u32 slotHuevo][u32 slotMascota]`**.
- **Durante la conversión** la mascota está en la **casilla especial 0x208**. La ventana muestra 3776 "The egg of the fantasy beast is undergoing energy conversion", con prefijo 3777 "This" si el temporizador es de este huevo o 3778 "Already" si es de otro.
- **Clic derecho en 61651** (`clearpetnurture`, FUN_00512710): si 0x208 está vacía, limpia la casilla. Si no, envía **C→S 0x2F `[u8 49][u32 0x208][u32 slotLibre]`** para cada casilla libre de 0x2f a 0xdd.
  - [INF] El bucle no tiene `break`, así que manda varios paquetes. El servidor solo aplicará el primero.
  - [INF] El servidor puede negarse, porque la mascota "no se recupera".
- **S→C 385 (0x181)**, temporizador de conversión (FUN_0058b280): `+2 u32 segundos restantes · +6 u64 UID del huevo`. Crea o actualiza el contador player+0x466c y refresca la ventana.
  - Al terminar con la ventana abierta: 3775 "Energy conversion completed" (o 3779 si es de otro huevo).
- **Energía llena** (+0x1f4 ≥ d2; FUN_0062faa0): oculta "Sure", muestra **61653** y el texto 3780 "Please press the switch button to wake up the sleeping fantasy beast". `requestconvertnurture` → **C→S 0x16 `[u8 93][u32 slotHuevo]`**.
- **Lágrimas** (使用公式 51): uso directo, C→S 46 `[slot][0][0]`. Mensajes: 3755 "…waiting time… reduced by %s seconds", 3753 "There is no phantom beast undergoing energy conversion". 3752 "There are still %d left before the end…: %d:%d" es [INF] la respuesta a una consulta.
- **Servidor:**
  - la **duración** de la conversión (no está en ningún fichero; [INF] puede depender de los puntos);
  - la suma de energía al huevo (cuándo y cuánto: [INF] "Final evaluation" al terminar el temporizador);
  - el **sorteo** al despertar (drop d1, prob/factor) y la entrega de la mascota;
  - la eliminación del huevo y de la mascota invertida;
  - el envío del huevo actualizado (+0x1f4).

### 4.3 Pregunta *petaspect* (WND_PET_ASPECT, ventana 931)
- `petaspect.xml` (83 filas: `敘述句`, 3 × `選項N` / `反應值N` de −2 a +1, "主人的舉動將影響寵物的成長方向") se carga en DAT_013b4974 (FUN_006b4ac0, hasta 512 entradas).
- Responder = `petcommand(4+opción)` = C→S 62 `[u32 netId][u8 4..6]`.
- **Pero en este cliente no hay nada que la abra**:
  - el nombre `CreateAskAspectWnd` no aparece en el exe ni en ningún otro lua;
  - el id de la pregunta actual (client+0x2a8cc) **solo se pone a 0**, nunca se escribe;
  - el único lector es una callback del bot/robot (0x1da → FUN_0055fa60), que ordena las 3 reacciones y responde con C→S 62 `[0xffffffff][4+i]` más un bocadillo (string 699 + i).
- **Conclusión [INF]: no está activo en MAO.** No tiene relación con 61650/61651, que son la crianza de fantasmas. Si se quisiera reactivar, el disparador y el efecto de `反應值` serían **servidor** (no hay datos).

## 5. Reencarnación (轉生, ventana 68102, WND_PET_TENSEI_WND)

### 5.1 Requisitos y entrada
- Se usa una **jalea** (使用公式 18 en una 一般) sobre la mascota invocada: C→S 46 `[slot][netId][0]`.
  - **d1 = nº de reencarnaciones que debe tener ya** (3861/3864 "The number of pet reincarnations does not match…").
  - 物品等級 = nivel exigido (150, 160 … 240).
- El servidor valida etapa 頂階V (3851), nivel (3850), rareza (3852 "must reach %s"; el texto de la jalea dice "intermediate rarity or higher"), potencial ≥ `tensei_need` / 轉生需求潛能 (2290) y máximo 10 (2291).
- Al aceptar: 3857 "%s begins reincarnation!" y **objeto mascota +0x146 = flag "en reencarnación"** (u8, entrada +0x134).
  - Con el flag, el icono pasa a ser pet+0x198 ([INF] la copia de `pic2` que hace el cargador) con marco 70036 (FUN_00497dd0).
  - Mientras dura no se puede invocar (2304) y el tooltip muestra 2300 "(Pet is being reincarnated…)".
- **Energía de reencarnación = objeto mascota +0x144 (u16, entrada +0x132)**. Según la jalea, "+1 every hour until 100; will no longer increase once it reaches 100" (**servidor**).

### 5.2 Ventana
- **Se abre** con clic derecho en un objeto mascota con +0x146 ≠ 0 → `CreatePetTenseiWnd(slot)` → `updatetenseiwnd` → FUN_005c7820. Una mascota normal abre la matriz 43000.
- Hijos:
  - 68104: mascota (+0xd0 = objeto).
  - **68108**: barra de 0 a 200 con la energía.
  - 68105: texto 2301 "Rebirth upon reaching 100".
  - **68106**: poción (fórmula 52 con d1 = 1).
  - **68107**: mezcla (fórmula 52 con d1 = 2). La casilla guarda el tipo y muestra la cantidad total de la bolsa.
  - **68103 "Infuse energy / blend"**.
  - **68120**: probabilidad.
  - **68112 "Confirm reincarnation"**: [INF] se activa con energía ≥ 100.
- **Probabilidad mostrada (cliente, FUN_005c7db0)**: `P = escalón(energía + |d2_poción|) + d2_mezcla`, con FUN_006bb9b0:

| energía + \|d2\| | ≤100 | ≤120 | ≤140 | ≤160 | ≤180 | ≤190 | >190 |
|---|---|---|---|---|---|---|---|
| P base % | 100 | 80 | 60 | 40 | 20 | 10 | 5 |

  Se muestra como 2305 "Infusion probability: %d %%".
- **Inyectar** (`requestaddtenseipower`, FUN_005139e0) → **C→S 0x54 `[u8 105][u32 slotMascota][u32 idPlantillaPoción][u32 idPlantillaMezcla o 0]`**. Ojo: son **ids de plantilla** (objeto+0, u16), no casillas.
  - Mensajes del servidor: 3853 "%s reincarnation energy increased by %s points", 3862 "…diarrhea… reduced by %s points" (si falla con d2 < 0), 3860 "Pets have no reaction after eating…", 2303 "…energy is full!".
- **Reencarnar**: 68112 → `showconfirmtensei` → popup 68113 con 2302 "%s\nOriginal energy: %d\nReincarnate the pet?\n\nNote: Pet green & potential will decrease." → `requeststarttensei` (FUN_00513660). Si energía ≥ 100: **C→S 0x16 `[u8 106][u32 slotMascota]`**; si no, cierra.
  - Respuesta: 2289 "The pet is reincarnated as %s!" y 3854 "…reincarnated successfully and opened a new secret". Contador en objeto +0x118 ("Reincarnations: %d/10", 2299).
- **Servidor:**
  - la **tirada** de la inyección. [INF] Usa la misma tabla; el cliente no hace nada más;
  - el consumo de pociones;
  - la nueva forma (qué fila de pet.xml);
  - **cuánto de stats y potencial conserva** según la energía por encima de 100 ("the higher the energy, the more abilities retained"; no hay tabla);
  - la bajada de verdes y potencial;
  - el +1 por hora.

## 6. Secretos de mascota (寵物奧義, ventanas 68150 / 68180)

- **Aprender**: objeto 寵物奧義 (110 objetos, 使用公式 18, **d1 = id de magia 601-710**, grupo `寵物通用奧義`) usado sobre la mascota → C→S 46 `[slot][netId][0]`.
  - El servidor pone el bit: **objeto mascota +0x170 = 128 B de bitfield (bit = id de magia)**, entrada +0x15d; FUN_00498800.
  - Mensajes: 3855 "%s successfully learned %s skill". [INF] 3864 si no coinciden las reencarnaciones: los objetos llevan "Pet Lv N: ".
- **Ventana 68150 "Pet mystery"**: botón **68125** de la ventana 880 → `CreatePetSPWnd` → `initpetspwnd` (FUN_005c8620/FUN_005c87e0). Muestra la mascota PET_SELECT_INDEX1.
  - **10 casillas 68160-68169**; la casilla i está **abierta si i < nº de reencarnaciones** (objeto +0x118). Si no, icono de candado 36005 (0x8ca5); el servidor dice 3858 "This grid has not been opened yet!".
  - Contenido: **objeto +0x148 = 10 × u32 ids de magia equipados** (entrada +0x135). Etiquetas 68170-68179 = nivel (magia +0x2cc).
- **Lista 68180 "List of pet secrets"** (botón 68151, FUN_005c8a40):
  - recorre las magias 600-1000 con el bit puesto;
  - **agrupa por magia +0x2c8** y se queda con la de mayor **+0x2cc**. [INF] Son 高權位 / 低權位 (grupo / nivel 1-10);
  - hasta 40 celdas 68200-68239, con etiquetas 68300-68339.
- **Equipar**: arrastrar de 68180 a 68160+i (`dropskillspmagic` → FUN_005c8380) → **C→S 0x54 `[u8 107][u32 índiceMascota (PET_SELECT_INDEX1, 0..11)][u32 casilla 0..9][u32 idMagia]`**.
  - Comprobaciones del cliente: el bit aprendido (si no, 4016 "Pets have not learned this secret.") y casilla < reencarnaciones.
  - **Quitar**: clic derecho en la casilla (`unequipspmagic`) → lo mismo con idMagia = 0.
  - Mensaje del servidor: 3856 "installed".
- **Servidor:**
  - la regla de nivel de casilla: 3863 "This mystery must be equipped in a skill slot above Lv.%s". [INF] Casilla ≥ `所屬階層` de la magia; el desc de 710 dice "必需要放置在9階以上的奧義格" con 所屬階層 = 8;
  - el lanzamiento o la aplicación de los secretos. Son magias normales: pasivas con `持續時間` 60 a sí mismo, o activas (fórmula 38/23). [INF] Las lanza la IA del servidor.

## 7. Formaciones de mascotas (`__PET_ARRAY`, pet_array.xml)

### 7.1 Datos
- **pet_array.xml**: 30 formaciones (ids 1-15 y 16-30 "Super"). Registros de 0x78 B en DAT_014997f4 (n = DAT_014997f0).
  - Campos: `id`, `shape_num` icono, `name`, `magic1_num` (magia base, p. ej. 13018 "Pet Formation: Destruction", objetivo 只有寵物, `持續時間` −1), `magic2_num` (magia de "configuración cumplida", p. ej. 13019), `comment`.
  - **registro +0x18 + pos·4 = tipo exigido en la posición pos (0..23)**.
- **Tipos (bits)**, que son también las opciones del menú 61524:

| Bit | Ventana | Tipo | Descripción |
|---|---|---|---|
| 1 | 61525 | 無 "No form" | |
| 2 | 61526 | 攻擊型 Aggressive | "own direct damage + all pets' phys/magic attack" |
| 4 | 61527 | 防禦型 Defensive | "healing received + pets' def/mdef" |
| 8 | 61528 | 堅毅型 Perseverance | "recovery speed + pets' max HP/MP" |
| 0x10 | 61529 | 敏捷型 Agile | "block + pets' dodge" |
| 0x20 | 61530 | 狂怒型 Furious | "crit + pets' attack speed, less cooldown" |
| 0x40 | 61531 | 靈巧型 Dexterous | "move speed + pets' hit" |

- **Aprender**: objeto de categoría 陣行 (d1 = id de formación, "Formation can be learned after use"; 10743 es un regalo mal clasificado) → uso directo, C→S 46 `[slot][0][0]` → el servidor pone el bit.

### 7.2 Estado en el cliente (objeto player+0x44fc; FUN_006cd7c0..FUN_006cdf10)

| Offset | Contenido |
|---|---|
| +0 | estado: **0** sin formación o con una posición exigida vacía, **1** todas ocupadas pero algún tipo no coincide, **2** configuración cumplida (FUN_006cdf10) |
| +4 | 24 × u32 tipo por posición (0 = vacía) |
| +0x64 | 8 contadores por tipo |
| +0x84 | 24 × u32: lo que ocupa cada posición. [INF] El netId de la mascota |
| +0xe4 | nº de posiciones ocupadas |
| +0xec (= player+0x45e8) | **formación activa** |
| +0xf0 | 128 B = bitfield de formaciones aprendidas (bit id−1) |

- Una mascota que entra en una posición recibe por defecto el tipo que exige la formación activa en esa posición, o 1 si no exige nada (FUN_006cdb00).
- [INF] Las 24 posiciones son la rejilla 5×5 sin el centro: las celdas 61619-61642 de la matriz saltan el centro.
- **[INF] magic1 actúa mientras la formación está activa; magic2 solo con estado 2.**

### 7.3 UI y paquetes
- Con `__PET_ARRAY`, la matriz 43000 muestra:
  - 61619-61642: tipo de cada posición;
  - 61643: nombre;
  - **61617**: casilla de formación (`OnDropPetArraySkill` / `OnClearPetArray`);
  - 61616: etiqueta;
  - **61533 "Formation"** → ventana **61534** "Pet formation skills" (lista de aprendidas 61536+, `skillsp1update(3)`);
  - **61532 "Click to set pet mode"** → menú 61524.
- **C→S 0x14a** (FUN_0058b1a0) `[u32 sub][datos]`:
  - **sub 2 `[u32 idFormación]`**: se envía al soltar en 61617 una formación aprendida distinta de la activa (`droppetarrayskill`). Con 0 = quitar (clic derecho, `clearpetarray`).
  - **sub 4 `[u32 pos][u32 bitTipo]`**: `setpettypearray` (menú 61524). Solo si hay formación activa y el tipo cambia.
- **S→C 384 (0x180)** (FUN_0058b040) `+2 u32 sub`:
  - **1**: estado completo, copiado con el mismo layout desde +6 (FUN_006cd800). +0x0a 24 × u32 tipos · +0xea u32 nº ocupadas · +0xf2 u32 formación activa · +0xf6 128 B de bits aprendidos. Las posiciones de mascota no se copian.
  - **3** `+6 u32 id`: formación activa (si no está aprendida → 0).
  - **5** `+6 u32 pos, +10 u32 tipo`: cambia el tipo.
  - **6** `+6 u32 pos, +10 u32 x`: una mascota ocupa pos ([INF] x = netId).
  - **7** `+6 u32 pos`: posición vaciada.
  - Después refresca la matriz (FUN_005536a0) y la UI 0x2c.
- **Servidor:** el efecto numérico de cada tipo sobre el dueño y las mascotas (no hay tabla en el cliente), la aplicación de magic1/magic2 ([INF] con la misma regla de estado), el aprendizaje y la asignación de posiciones al invocar.

## 8. `__PETEQUIP_RESIDENT`: casilla "Auto-PB" (43056/43057)

- No es "equipo para mascotas". La casilla **43057** (0xa831) de la matriz admite un **objeto mascota**.
  - Su **UID (objeto +0x18, u64)** se guarda en la **configuración local 0x1783** (FUN_004d0e90/FUN_004d3100; `droppetitem`).
  - Clic derecho la borra (`clearpetitem`).
- Tooltip: 3319 "When a pet placed in a breeding suit can be cast, %s will be used automatically. Can be cleared by right-clicking the mouse." (FUN_005f58e0).
- En cada tick (FUN_00563e40), si esa mascota está invocada, el cliente busca la **"Pet Breeding" de mayor nivel aprendida (magias 151-160, de mayor a menor) que no esté en enfriamiento** y la **lanza sobre ella** (FUN_00440320). Es un lanzamiento normal de magia, sin paquete nuevo.
  - Pet Breeding I-X: 公式 32, `動態參數1` 2..20, "For a time, absorb stats from your pet", `持續時間` 300.
  - **Servidor:** el efecto de la fórmula 32.
- Las casillas 43050-43052 (43053 objeto, 43054 % de 0 a 100, 43055 etiqueta) son las 3 pociones automáticas de mascota (configuración local 0x1777-0x1779), igual que 61500 "tiny pet drink".
- Todo esto es **lado cliente** (bot) y se puede implementar sin datos del servidor.

## 9. Correcciones y añadidos a `notas_mascotas.md`
- 42023 / UpdateData 73 / objeto +0x110 = **gema de EXP equipada**, no un equipo genérico. `__PETEQUIP_RESIDENT` = Auto-PB (§8).
- La evolución de etapa necesita los objetos de 使用公式 3 (§2). [INF] No es automática.
- "Crianza" (`__PET_NURTURE`) = invertir mascotas en huevos de bestia fantasma (§4). No usa petaspect, que está muerto (§4.3).
- Nuevos S→C: **384** (formaciones), **385** (temporizador del huevo), **UpdateData 139** (potencial de la mascota).
- Clic derecho en un objeto mascota: abre la matriz, o la ventana de reencarnación si tiene el flag +0x146.
- Más campos del objeto mascota:

| Offset | Campo | Origen en la entrada |
|---|---|---|
| +0x110 | id de la gema | |
| +0x114 | potencial | |
| +0x118 | reencarnaciones | |
| +0x11c | 20 × u16 secundarias de fusión | +0x10a |
| +0x144 | u16 energía de reencarnación | +0x132 |
| +0x146 | u8 en reencarnación | +0x134 |
| +0x148 | 10 × u32 secretos equipados | |
| +0x170 | bitfield de secretos aprendidos | |

## 10. Qué falta para una réplica fiel (solo servidor)
1. **Gemas**: reparto exacto de la EXP extra, regla de "llena para sacar", bajada de intimidad al sacarla, cifra de las esencias de fórmula 28 (qué tabla de niveles se usa) y buffs de digestión.
2. **Evolución (fórmula 3) y sopas**: elección de next_rank y potencial ganado. La tirada de la sopa tiene la tabla del cliente, pero quien tira es el servidor.
3. **Fusión**: EXP y potencial transferidos, efecto del Pet Juice o del catalizador, cómo se reparten los 20 stats "extra" y casilla donde queda el resultado.
4. **Fantasmas**: duración de la conversión, momento en que se suma la energía, sorteo del drop y retirada de la mascota invertida.
5. **Reencarnación**: tirada de la inyección, nueva forma, stats y potencial conservados según la energía, y +1 de energía por hora.
6. **Secretos**: regla de nivel de casilla (3863) y uso de los secretos en combate.
7. **Formaciones**: valores de los 6 tipos y aplicación de magic1/magic2.
8. **Evolución de secundarias (fórmula 50)**: el menú de selección y su efecto.
