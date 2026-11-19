# MAO: sistema de mascotas (寵物), lado cliente

Fuentes: `decomp.c` (direcciones FUN_xxxxxxxx), `petinfo.txt`, `autopet.txt`, ventanas de `ui_v3.json`, `content.db` (paquete update22) y `corpus/content.db`. [INF] marca una inferencia. Formato de los paquetes: `[u16 op][payload]`; los offsets cuentan desde el inicio del paquete.

## 1. Modelo: la mascota es un objeto del inventario
- Una mascota es un **objeto de categoría 23 (寵物)**. Hay 315 en item.xml. `動態資料1` = id en pet.xml (ej. 2963 Goblin Eggs → pet 3267 "Goblin eggs", etapa 原型). Todas llevan `可使用=是` y `使用不扣=是`: el objeto **no se consume**. Suelen llevar `裝備綁定`/`綁定次數` (se ligan al invocar; FUN_0051aa60 muestra 689 "This equipment has zero remaining equipping times and cannot be equipped.").
- Las estadísticas de cada mascota viven en el registro del objeto (datos extra tras los 0x6f bytes base de la entrada en S→C op 28; FUN_004980e0, solo si categoría = 0x17). Offset en la entrada ← campo del objeto en el cliente:
  `+0x6f` HP(u32) · `+0x73` EXP actual(u64) · `+0x7b` EXP para el nivel(u64) · `+0x83` nombre[13] · `+0x90` MaxHP · `+0x94` MP(u16) · `+0x98` MaxMP(u16) · `+0x9c` id de pet.xml(u16) · `+0x9e` nivel(u32) · `+0xa2` saciedad(u16) · `+0xa4` intimidad(u8) · `+0xa5`/`+0xa9` EXP de gema actual/máx · `+0xad` 20×u32 stats (MaxHP, MaxMP, Attack, Direct Damage, Defense, Spell, Ward, Accuracy, Agility, Block, ATK rayo/fuego/hielo/sombra, Res rayo/fuego/hielo/sombra, Stamina, Soul) · `+0xfd` u8 % de la gema · `+0xfe` id del objeto equipado · `+0x102` **potencial** · `+0x106` nº de reencarnaciones · `+0x10a` 40 B [INF: datos de fusión] · `+0x132` u16, `+0x134` u8 · `+0x135` 40 B = 10 slots de secretos [INF] · `+0x15d` 128 B = **bitfield de secretos aprendidos** (bit = id de magia; FUN_00498800).
- Tooltip del objeto (FUN_00601cb0, string 605): "Prototype: <rareza> <etapa>, Level, Potential, Experience, HP, MP, Satisfaction /100, Intimacy /100, Experience gems (%), Skill, Attribute". Cada stat se compara con la fila de **petattrib** de índice `pet_type*300 + nivel` (DAT_013b496c). Si HP<1 añade el string 0x30c (muerta). La línea "Reincarnations: %d/10" es el string 2299.
- Rareza: string 0x8f4+rank2 → 2292 Generally, 2293 Rare, 2294 Elite, 2295 Hero, 2296 Legend, 2297 Epic, 2298 Taikoo. Etapa: string 0x971+rank → 2417 Prototype, 2418-2419 Novice 1-2, 2420-2422 Rookie 1-3, 2423-2426 Adept 1-4, 2427-2431 Elite 1-5 (también hay valores 17-23: Top/Godly/Divine/Mythical).

## 2. Ficheros de datos
- **pet.xml** (cargador FUN_006b2cf0, struct de 0x19c bytes, tabla DAT_013b4964[1..21000]; 7187 filas en update22). Campos: `id, peticon 頭像編號, pic/pic2/pic3 圖號1-3, name, rank 階段 (0 原型 … 14 頂階V), rank2 稀有度 (稀有 精英 英雄 傳說 史詩 太古), pet_type 寵物類型 (0-18, índice en petattrib), kind 系別 (人型/動物…; en la BD aparece como columna "element"), exp_index 經驗等級表 (siempre 升級表A), tensei_need 轉生需求潛能, level_up_rank 升階等級 (nivel en que evoluciona), next_rank1-3 升階變化1-3 + next_rankN_Prob, level_up_point_get 升階潛能獲得 + _rand 潛能獲得變動 (potencial ganado al subir de etapa), skill1-4_index 技能1-4 (= ids de magic.xml directamente, ej. 5011 Thunder Punishment I), stats base `hp mp attack attack_dir defend magic_attack magic_defend hit dodge block` + elementales/resistencias, cada uno con su `X_to` (columnas "…上限" = tope del rango), move_speed, attack_speed, attack_distance, critical, shoot/shoot_height (proyectil), sonidos, fuse_* 融合* (aporte como mascota secundaria de fusión), nurture_points 培育點數`.
  - Los "Prob" 升階變化機率 valen 0/40/120/200 y [INF] son **umbrales de potencial**, no probabilidades. El texto de los huevos dice "potencial > 40 → élite tras 中階I; > 120 → héroe tras 中階II" (strings 3497/3498).
- **petattrib.xml** (5700 filas): `寵物類型 (0-18) × level 1-300` → hp, mp, atk_avg, atk_var, 直接傷害, def, matk, mdef, accuracy, agility, 格擋, prob. elementales. El cliente solo la usa como referencia en el tooltip. [INF] Es la curva base de stats del servidor.
- **niveles (level.xml)**: columnas `寵物A/B/C` = 10 % / 50 % / 75 % de exp_char, con niveles hasta 301. Todas las mascotas usan A. El cliente no las lee: la EXP máxima llega del servidor.
- **petskill.xml** (79 filas: id, name, 技能類型 補血/輔助/atk, 技能1級..10級 = ids de magia) y **petex.xml** (17 filas, árbol tipo AO: Egg(Wolf)→Little wolf/Husky…, 條件成長值, 技能1階級表 → petskill). [INF] Restos de AO: MAO pone las skills directamente en pet.xml.
- **petaspect.xml** (82 filas): `type, 敘述句` (texto con %1 dueño y %2 mascota) y 3 × (`選項N`, `反應值N` −2..+1). Es la pregunta de crianza "(主人的舉動將影響寵物的成長方向)". Se muestra en la ventana 931 (CreateAskAspectWnd(texto, op1, op2, op3)) y la respuesta es petcommand 4+opción. [INF] El servidor la dispara (no encontré quién llama a CreateAskAspectWnd) y el valor de reacción altera el crecimiento.
- **pet_array.xml** (33 filas, formaciones): `id, shape_num 介面圖號, name, magic1_num 第一段法術編號, magic2_num 第二段法術編號, comment, pos0..pos23 位置1-24` (tipo exigido en cada casilla: 攻擊型 防禦型 堅毅型 敏捷型 狂怒型 靈巧型). La magia 1 es la base (ej. 13018 "Pet Formation: Destruction", objetivo 只有寵物). La 2 se aplica "si se cumple la configuración" (13019). Se aprenden con objetos de categoría 66 陣行 (動態資料1 = id de formación).

## 3. Invocar y retirar (núcleo)
- **Formación/matriz** (ventana 43000 "Formation", abre `CreatePetMatrixWnd`, comando 45002 Alt+P): rejilla 5×5 (43020-43044), posiciones 0-24. La **12 (centro) es el dueño** y no se puede usar. String 2345: "Please drag your pets here to release them. The pets will be arranged according to the position of their owners." [INF] La posición de la matriz es el desplazamiento de la mascota respecto al dueño cuando lo sigue.
- **Invocar** = arrastrar un objeto 寵物 de la bolsa a una casilla (FUN_0052a670) → **C→S 47 `[u8 47][u32 slotBolsa][u32 posMatriz]`**.
- **Retirar**: clic derecho en la casilla (FUN_0052a480), "close" en el marco de la mascota, o el botón 58610 "Collect/release pets". Todos envían **C→S 62 (0x3e) `[u32 petNetId][u8 7]`** (7 bytes; FUN_005d33a0). Con petNetId = 0 se aplica a todas (lua `petcommand(x, -2)`).
- **Límite**: hasta 12 slots internos (client+0x26884, 12 × 0x110) y 10 marcos en pantalla (ventana 40000, hijos 41000-41009; Prv/Next recorren 0..9). El máximo controlable es `extra + 1`. `extra` es un u8 en S→C op 2 +0xcbb y en op 67 +0xde, y se muestra como "Number of pets n/max" (43008). Las skills pasivas "Pet Control I-X" (magia 331-340, 公式 28, 動態參數1 = +N) y "Advanced Pet Control" (361-370) suben ese extra. Su tooltip es 3580 "+%d Controllable pets". Strings de servidor: 2317 "The number of pets that can be controlled at the same time becomes %d.", 2324 "The number of pets allowed has reached the upper limit.", 974 "Pets cannot be released continuously within a short period of time.", 1829/3217/3871 (no se puede sacar una mascota de nivel mayor que el tuyo, o +10/+20), 2304 "Reincarnated pets cannot be released.", 2593, 2379 "No pet has been released."
- Mientras está en uso, el objeto no se puede borrar, vender, comerciar, guardar en el almacén ni poner en el puesto (615-619). Al venderlo muerta: 4014.

## 4. Paquetes S→C
- **op 81 (0x51) "OnPet"**, spawn del objeto mascota (FUN_005a6870, ≥69 B, clase 0x80010202): `+2 u32 netId · +6 u32 →obj+0x228 [INF flags/estado] · +10 u32 x · +14 u32 y · +0x12 char nombre[17] · +0x23 u8 dir · +0x24 u32 圖號 (sprite) · +0x28 u8 →obj+0x3b8 · +0x29 u8 (7 → estado especial [INF muerta]) · +0x2a u32 nivel · +0x2e u8 · +0x2f u16 id de pet.xml · +0x35 u16, +0x37 u16 · +0x39 u64 UID del objeto mascota · +0x45 u32 netId del dueño · +0x49 char nombreDueño[]`. Si el dueño soy yo y el UID ≠ 0, refresca la bolsa y los atajos. Se muestra como "%s's pet %s" (613) / "Own pet"/"Teammate's pet" (1953/1954).
- **op 102 (0x66) "PetInfo"** (FUN_005a9770, ≥0xe6 B). Rellena el slot de mi mascota (busca por netId o usa el primer slot libre). **Con HP ≤ 0 vacía el slot.** Layout:
  `+2 u32 netId · +6 u32 sprite · +0xa u64 UID del objeto · +0x12 u8 posMatriz · +0x13 u16 id de pet.xml · +0x15 nombre[13] · +0x22 u32 nivel · +0x26 u64 EXP actual · +0x2e u64 EXP al inicio del nivel (mín. de la barra) · +0x36 u64 EXP del siguiente nivel · +0x3e i32 HP · +0x42 i32 MP · +0x4a i32 MaxHP · +0x52 i32 MaxMP · +0x56..0x95 8 pares (base, actual) i32: Attack, Defense, Spell, Ward, Accuracy, Agility, Block, Critical · +0x9a..0xbd pares u16 (base, actual): Res rayo 0x9a/9c, Res fuego a2/a4, Res hielo aa/ac, Res sombra b2/b4, Stamina b6/b8, Soul ba/bc ([INF] 9e/a6/ae = ATK elementales) · +0xbe 4×u16 ids de magia de las skills · +0xc6 4×u8 skill activada · +0xca u16 saciedad · +0xcc u8 intimidad · +0xcd u32 / +0xd1 u32 EXP de gema actual/máx · +0xd5 u8 % de gema · +0xda u32 "Magnitude" (0-200; estrellas 42040-42049) · +0xde u32 reencarnaciones (0-10) · +0xe2 i32 IA (15 = Aggro, 0 = Support, −1 = Safe)`. En la ventana 880, un stat actual < base sale en color 0x5209 y uno > base en 0x520a.
- **op 82 (0x52)** renombrar: `+2 u32 netId · +6 nombre[12]`.
- **op 103 (0x67)**, sin payload: abre la ventana 2963 "Pet resurrection" (FUN_005aa000).
- **op 22 UpdateData** (`[u32 objId][u8 n] n×{u8 tipo, i32 v}`, con objId = netId de la mascota): 0 HP, 1 MaxHP, 2 MP, 3 MaxMP, 29 nivel, 31 EXP del siguiente nivel, 32 EXP actual (32 bits), **53 intimidad, 54 saciedad**, 55 EXP de gema, 56 máx. de gema, 73 id del objeto equipado.
- **op 30 UpdateData2** (`{u8 tipo, i32 a, i32 b}`):
  - **17** respuesta a un comando: a = comando, b = petId. a=0 → "Pet attack mode: support" (608); a=1 → "Pet attack mode: active" (609); a=2 → "Pet attack mode: save your life" (942); a=11 → la mascota se retiró y se vacía el slot.
  - 23: a = índice de atributo (<20), b = cantidad → 973 "The pet's %s has been increased by %d."
  - 32: EXP de 64 bits (a = parte baja, b = parte alta).
  - 59: a = skill 0-3, b = activada.
  - 61: abre la ventana "Feed pets".
  - 77: modo de EXP (0 exclusivo, 1 repartido).

## 5. Paquetes C→S
| op | layout | origen |
|---|---|---|
| 62 (0x3e) | `[u32 petNetId (0 = todas)][u8 cmd]` | `game.petcommand`. cmd: 0 GUARD = "Support", 1 AGGRESS = "Aggro", 2 PASSIVE = "Safe", 3 sacar la gema de EXP, 4-6 opción de aspect, 7 retirar, 8-11 activar/desactivar skill 1-4 |
| 61 (0x3d) | `[u32 petNetId][char nombre[13]]` (19 B) | `game.setpetname` (edit 881) |
| 47 sub 47 | `[u32 slotBolsa][u32 posMatriz]` | invocar |
| 47 sub 69 | `[u32 modo][0]`: 0 exclusivo, 1 repartido | botones 43016/43017 (`__PET_SHAREEXP`) |
| 46 (0x2e) | `[u8 slotBolsa][u32 targetNetId][u32 0]` (0x132 si slot > 255) | objeto sobre mascota (`game.itemonpet`, cursor USEITEM2PET); también los secretos 寵物奧義 |
| 79 (0x4f) | `[u64 UID del objeto mascota]` | "Feed designated pets" |
| 80 (0x50) | vacío | "Feed all pets" |
| 74 (0x4a) | `[u8 n][u16 slotBolsa × n]` | resurrección individual o de todas |
| 0x14a (330) | `[u32 sub]` + sub 2: `[u32 idFormación]` / sub 4: `[u32 pos 0-23][u32 bitTipo 1..0x40]` | formación (`__PET_ARRAY`) |
| 47 sub 91 / 22 sub 93 | `[slot principal][slot secundaria]` / `[slot]` | crianza/fusión: start / convert |
| 22 sub 106 / 0x54 sub 105 | `[slot]` / `[u8][u32 slot][u32 obj1][u32 obj2]` | reencarnación: start / añadir energía |
| 0x54 sub 107 | `[u32 índicePet][u32 slotSP][u32 idMagia]` | equipar un secreto (FUN_005c8380). Hay 10 slots SP; el slot i se abre con reencarnaciones > i |

## 6. Combate e IA
- La IA se ejecuta **en el servidor**. El cliente solo envía el modo y nunca la posición de la mascota (no hay C→S de movimiento de mascota). [INF] Los movimientos y ataques llegan con los paquetes normales de objeto.
- Textos de los modos (ventanas 927 y 40600 = todas):
  - **Aggro**: "Actively attack all approaching enemies. When the master attacks an enemy, he will help the master attack the same enemy".
  - **Support**: "only fight back when it or its owner is attacked. When the owner attacks an enemy, it will help attack the same enemy".
  - **Safe**: "do not join the battle at all and will only move with their owners and will run away when attacked".
- Skills: las 4 de pet.xml (magias normales) se activan o desactivan una por una (checks 42024-42027, "Whether pets are allowed to use this trick"). [INF] El servidor las lanza según la IA. Las 4 skills cambian con la forma de cada etapa (技能1-4 de esa fila).
- Pasivas del dueño (通用被動, ocultas): "Pet Training" (311-320, 公式 27 = +N % de EXP a las mascotas, tooltip 2316), "Pet Control" (+N controlables) y "Pet Assist" (141-150, 寵物吸收 = % del daño recibido que absorbe la mascota).

## 7. EXP, nivel, saciedad, intimidad
- Barra de EXP: mín = EXP al inicio del nivel, máx = EXP del siguiente nivel, pos = EXP actual (64 bits). Tablas: niveles.寵物A. [INF] El servidor la calcula. Mensajes del servidor: 962/963 gana/pierde %s EXP, 941 "The pet level is upgraded to %s!", 2397 "The pet's level is higher than that of its owner and cannot give experience points."
- Modo de EXP: "exclusive" / "evenly divided". [INF] Repartido = la EXP se divide entre todas las mascotas invocadas; exclusivo = cada una se queda la suya.
- **Saciedad** 0-100, se muestra como "Satiety %d / 100" (936). **Intimidad** 0-100, "Closeness %d / 100" (937). 1832: "The pet's satiety is 0, and it cannot obtain experience or props." Otros: 967 "satiety level is only %s!", 957 "The pet is full!", 969 "Pet satiety increases by %s.", 956/966 sube la intimidad, 965 baja, 958 "intimacy … is full", 2416 "…cannot be used if it exceeds 250". Auto-retirada: 2948 (HP), 2949 (intimidad), 2950 (saciedad). Huida: 960 "Your pet %s escaped!" (intimidad < 40 al resucitar, texto de la ventana 943). El bot cliente (autopet) retira la mascota por defecto con HP < 40 %, comida < 20 o amor < 20.
- **Alimentar** (NPC, EVENT_ACT_OPEN_FEED_PET 79 → [INF] UpdateData2 61): la ventana 58600 lista las mascotas invocadas vivas con saciedad < 100. Precio [INF] = (100 − saciedad) × 10 × f(nivel) (FUN_0063f1c0). Muestra el oro del jugador. También hay comida en objetos: 使用公式 4 = +動態資料1 de saciedad (ej. 3540 Mysterious Eggshell +10).
- **Resucitar** (NPC, EVENT_ACT_PET_RESURRECT 46, opción "Please revive my pet…" → op 103): lista los objetos 寵物 de la bolsa con HP < 1. Precio por nivel: tabla DAT_00893bd0[(nivel−1)/5] = 10, 20, 30, 90, 150, 400, 930, 2300, 4500, 6600, 8700, 15000, 25000, 41000, 60000, 90000, 110000, 150000, 240000, 470000. Se confirma en la ventana 943 y se envía C→S 74. Mensajes: 961 "Your pet %s is resurrected!", 604 "The pet has died.", 992 "Pet killed by %s." También hay "Pet Life Crystal" (使用公式 49).
- Objetos que se usan sobre mascotas (使用目標 目標寵物 / 道具), por 使用公式: 3 evolución de etapa (215 objetos, ej. 5587 "1st Growth"), 4 saciedad, 5 intimidad (se usa sobre el objeto, también con la mascota muerta), 6 gema de EXP (categoría 59 經驗寶石: 動態1 = capacidad, 動態2 = %), 28 esencia de EXP, 29 digestivo, 33 sopa de potencial (+éxito/−fallo, ventana WND_PET_POWERSOUP con "Success probability" 2786), 18 aprender secreto (110 objetos 寵物奧義, 動態1 = magia 601-710 del grupo 寵物通用奧義) o jalea de reencarnación, 50 evolución de la secundaria de fusión, 52 poción de energía de reencarnación.

## 8. Rareza, reencarnación, fusión, crianza (alto nivel)
- **Evolución**: al llegar a 升階等級, la mascota pasa a next_rank1/2/3 según su potencial ([INF] el mayor umbral alcanzado). Anuncios: 3440 (élite) y 3441 (héroe).
- **Reencarnación** (ventana 68102): exige la etapa 頂階V (3851), nivel suficiente (3850), rareza ≥ X (3852) y potencial ≥ tensei_need (2290). Máximo 10 (2291). Abre slots de secreto (3854). Strings 2289, 2300-2303, 3853-3864.
- **Fusión/crianza** (`__PET_FUSE`/`__PET_NURTURE`): una mascota principal absorbe secundarias usando fuse_* / nurture_points (3491, 2787-2792, 3635-3639). Detalle pendiente.
- **Formación** (`__PET_ARRAY`): a cada una de las 24 posiciones se le asigna un tipo (bitmask), guardado en player+0x4500[24]. La formación activa (player+0x45e8) da magic1, y magic2 si las posiciones coinciden.
- **Equipo de mascota**: un único objeto (botón 42023 / UpdateData 73). `__PETEQUIP_RESIDENT` añade 43056/43057 a la matriz. [INF] Usa la ranura item.xml 寵物座騎裝備.
- **Gemas de EXP** (categoría 59): acumulan EXP (barra 925). El botón 926 + confirmación 938 envían petcommand 3. Strings 2277, 938, 943, 944, 970.

## 9. Ventanas
40000 marcos (10); 880 "Pet details"; 927/40600 menús de IA; 931 aspect; 938 confirmar sacar la gema; 943 confirmar resurrección; 2963 resurrección; 58600 alimentar; 58610 recoger/soltar todas; 35150 tooltip de buffs; 43000 formación; 61500 "tiny pet drink" (pociones automáticas de mascota, bot cliente); 61524/61534 modo y skills de formación; 68102 reencarnación; 68150/68180 secretos.

## 10. Lógica de servidor sugerida [INF]
- **C→S 47/47**: validar que el objeto es 寵物, no está en uso, está vivo, el nivel cumple el límite, count < extra+1 y la posición ≠ 12. Crear el objeto, enviar op 81 a todos y op 102 al dueño, y marcar el objeto como en uso.
- **cmd 7**: quitar el objeto, enviar UpdateData2 17 (a=11) y guardar HP/EXP en el objeto.
- **Tick**: bajar la saciedad. Con 0 no gana EXP ni objetos; con umbrales bajos se retira sola.
- **Al matar**: dar EXP a la mascota (según el modo de reparto y Pet Training) siempre que su nivel ≤ el del dueño. Subir de nivel con niveles.寵物A y stats de pet.xml/petattrib. Al llegar a 升階等級, evolucionar según el potencial.
- **Al morir**: HP = 0, enviar op 102 con HP 0 (vacía el slot) y bajar la intimidad. La resurrección vía NPC cobra según la tabla.
