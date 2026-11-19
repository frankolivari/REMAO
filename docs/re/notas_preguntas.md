# Preguntas: "Cherubian Academy" (opción múltiple Q&A y Verdadero/Falso)

Fuentes: `decomp.c`, `mao_luas/txt/q_and_a.txt` (contiene el Q&A y también el T/F), `ui.json`, `content.db` (textos, guiones de mapa 173) y `corpus/content.db` (qaquestion, tfquestion, serv_*, server__questioncontrol, setting__eventdef). [INF] marca una inferencia. Paquetes: `[u16 op][payload]`, con offsets desde el inicio del paquete.
- **netcommand2(a,b,c)** (bao `0x5122a0` → FUN_005c7700) = **C→S 0x2F `[u8 a][u32 b][u32 c]`** (11 bytes).
- **UpdateData2** = S→C 30 (0x1E) `[u32 obj@2][u8 n@6] n×{u8 tipo, i32 a, i32 b}`. Tabla de handlers en client+0x188c8+tipo*8. Los tipos van de 102 a 109.

Hay dos juegos con un gestor común, **CQAManager** (`DAT_00927030+0x2690c`, ctor FUN_0040f4d0, reset FUN_00412210). Existe también un CTFManager casi vacío. Defines: `__REGULAR_Q_AND_A` y `__TRUE_FALSE_QUESTION` (también controlan las pestañas 10 del ranking: HITPARADE_TYPE_QA_RECORD (3607) y TF_RECORD (3609)).

## 1. Cómo se entra
- Botón de bombilla **61396** "Cherubian Academy [Alt+J]" → `CreateActivityInfoWnd` → ventana **61398**. Ahí están 61402 "T/F Question" (`OnCreateConfirmJoinTandF`, se habilita según `TF_ENABLE`) y 61404 "M.C. Question" (`OnCreateConfirmJoinQandA`). 61397/61351 también abren la confirmación del T/F.
- **Q&A (opción múltiple)**: a demanda, en cualquier momento (msg 25983: "At any time in the game..."). No hay acción de NPC ni horario.
- **T/F**: con horario del servidor (`server__questioncontrol`), avisado por push (UpdateData2 104) y jugado en el **mapa 173 "Intelligent Angel Activity Area"**. La salida es la acción NPC 121.

## 2. Q&A de opción múltiple (ventana 61230)
### Ventanas
- **61406**: confirmación de entrada. 61408 "Practice mode" (appdata 1) y 61409 "Normal mode" (appdata 2), ambos con `JoinQA`.
- **61230** (564×422, OnClose=`OnAcceptExitQA`). Controles:
  - 61231: cuenta atrás (string 3612 "Countdown %d seconds").
  - 61235: enunciado.
  - **61236-61239**: respuestas, botones con appdata 1-4 [INF: OnCommand `OnCommandQAChoose`, que llega del template `derive`].
  - 61333-61336: porcentajes.
  - **61240** "Will be in"/must-win (1), **61241** "Pick one of two" (2), **61242** "Percentage" (3) [INF: `OnCommandQASpecial`]. 61243 "Special features 4" no se usa.
  - **Ruleta de 16 casillas 61244-61259** (anillo; índice = id−61244): 0 "Correct answer Double", 2 "Plus 10 points", 3 "Plus 1 point", 5 "Wrong answer deductions, correct answer three times", 8 "Each answer is worth points", 10 "Points divided by 2", 11 "Points 2x", 13 "Points are awarded for correct answers". Las demás están vacías [INF: casilla sin efecto].
  - 61260/61327: "World points" (manager+0x78). 61261/61326: "Number of connected questions" (racha, +0x7c). 61325: "Extra chapter" (icono 60071/60072 si la racha es ≥10).
  - 61262-61273: contadores. 61268 = preguntas hoy (o restantes en práctica), 61269 oro AG, 61270 plata, 61271 puntuación de esta vez, 61272 puntuación de hoy, 61273 sin reclamar.
  - Lista de jugadores: 61274/61275 Player/Friends (`OnCommandPlayerList`), 61286-61299 (14 filas) y scroll 61276.
  - "Today's ranking": 61300-61309 (nombres) y 61310-61319 (puntos).
  - 61320 Illustrate (`OnShowDesc` → 61429), 61321 Top up, 61322 Receive the award, 61323 Leave, 61328 Model (`OnChangeMode`), 61324 título del modo, 61340 icono de acierto o fallo.
- 61282: confirmación de salida. 61337: "More than 10 questions in practice mode..., switch to normal". 61278 y 61288: restos de un flujo antiguo de enviar/borrar.
- **61341**: "Topic Reward" (premios). 61227 puntuación anterior (=+0x94−+0x84), 61228 aciertos, 61229 puntuación, 61342 "20%", 61343 total, 61344 racha máxima, 61345 EXP, 61346 Skill EXP, 61331/61332/61347 "+%d". 61232/61233 "Choose to receive" (`GetReward` 1/2), 61224 "Add points" (`OnCommandFunction`) y 61350 cerrar.

### C→S (todos 0x2F)
| Paquete | Origen |
|---|---|
| `[85][0][modo]` modo 1 práctica, 2 normal | `JoinQA` (falla con 3625 si 61230 o 61341 está abierta; llama a `resetqaInfo`) |
| `[86][qid][botón 1..4]` | `OnCommandQAChoose` (solo con `QA_GAME_STATUS==1`; en modo normal exige dinero ≥100, si no 3605; deshabilita los botones y marca el elegido con el icono 60074) |
| `[86][qid][100]` | **automático al agotarse el tiempo sin respuesta** (FUN_004100a0) |
| `[85][1/2/3][0]` | must-win / dos opciones / porcentaje |
| `[85][11][0]` | salir (`OnAcceptExitQA`, `OnQAGameOver`) |
| `[85][13][0]` | abrir premios (solo si `getrewardrating()`=+0x94 >0; si no, 3573) |
| `[85][14][0]` | Add points +20 % |
| `[85][15][0]` / `[85][16][0]` | cobrar EXP / Skill EXP |
| `[85][200][reset*10+qid*100+resp]` | "QA Errlog", diagnóstico que se envía una sola vez |

Al crear 61230 se envía también 0x16 `[0x15][0]` (comando genérico) [INF].

### S→C
- **op 375 (0x177)** abre o refresca 61230. Campos: `+2 u8 modo` (1 = práctica: 61324=3560, `WND_QA_MODE`=1; en otro caso 3561 y modo 2), `+3 u32 world points`, `+7 u32 preguntas hoy/restantes`, `+0xb u32 puntuación hoy`, `+0xf u32 sin reclamar`.
- **UpdateData2 106**: inicio de ronda. `a = desde*100 + hasta` hace girar la ruleta (FUN_00412390: pasos = 32 + distancia, módulo 16, con desaceleración). `b` = world points. Si llega un 106 a menos de **20 s** del anterior, se ignora la siguiente pregunta (flag +0xd0).
- **op 370 (0x172)**: pregunta. `+2 u32 qid` (1..1023, índice en la tabla cliente **qaquestion**), `+6 u32 world points`, `+10..+13 u8 perm[4]`: el botón k muestra `choice[perm[k]]`. El cliente pinta el texto desde su propia tabla, habilita los botones (`QA_GAME_STATUS`=1) y pone **10 s** de reloj (now+10).
- **op 374 (0x176)**: resultado. `+2 u8 refrescar ya`, `+3 u8 acierto` (icono 61340 60082/60083), `+4 u32 racha`, `+8 u32 hoy`, `+0xc u32 puntuación de esta vez`, `+0x10 u32 hoy`, `+0x14 u32 sin reclamar`, `+0x18 u8 botón correcto 1..4` (100 = ninguno), que resalta 61235+idx. Sin el flag, el refresco espera al final del reloj.
- **op 376 (0x178)**: porcentajes (función 3). `+6 u32 qid` y `+10..13 u8 %` para los 4 botones. Solo se aplica si coincide con `WND_QA_QUESTION_ID`.
- **UpdateData2 107**: resultado de la función especial. a=1 must-win (`QA_THIS_ROUND_CHOOSE`=5, marca los 4 botones). a=2 dos opciones (`b` = dígitos decimales con los botones 1..4 que se quitan). a=3 muestra los porcentajes.
- **UpdateData2 108**: a=0 cierra 61230, a=1 world points=b, a=2 pone a cero la ventana de premios (tras cobrar), a=3 vacía el ranking.
- **op 377 (0x179)**: abre 61341. Campos: `+2 EXP, +6 SkillEXP, +10 aciertos, +0xe racha máx, +0x12/+0x16 ?, +0x1a bonus Add points, +0x1e +EXP, +0x22 +SkillEXP` (todos u32).
- **op 371 (0x173)**: ranking del día. `+6 u32 n`, entradas de 25 B desde +0xe: `char nombre[17]` y `u32 puntos @+0x11`. Se muestran 10.
- **op 372 (0x174)**: lista de jugadores. `+2 u32 n`, entradas de 25 B desde +6: `+2 u32 id, +6 nombre[17], +0x17 u8 amigo`.
- **op 373 (0x175)**: una entrada con el mismo formato y `+0x18 u8` (0 = alta, 1 = baja).

### Reglas (de 61430 y los tooltips; las aplica el servidor)
- Práctica: 10 preguntas gratis al día, con la mitad de los premios. Al gastarlas pasa automáticamente al modo normal (3562).
- Normal: cobra una cantidad fija de plata por pregunta.
- Funciones: must-win 5 Angel Gold, dos opciones 3, porcentaje 1. Add points: 100 Angel Gold, +20 %.
- "World points": +1 cada vez que alguien del servidor encadena aciertos. Las casillas de la ruleta lo modifican (×2, ÷2, reparto).
- `OnChangeMode` solo muestra 3569 o 3835 ("Practice mode service is not provided").
- **Premios de racha**: estados mágicos **3929-3938** "Solve N questions in a row" (N = 10/20/30/45/60/80/120/180/300/500, duración 7200 s) [INF: los pone el servidor]. Se canjean en el NPC "Angel" 2069 del mapa 173 (diálogo 2, opción 25981):
  - Comprueba el estado mayor (cond 38 HAVE_MAGIC_STATE) y el espacio en la bolsa (cond 8; si falla, msg 25992).
  - Lanza NPC_CAST 3939 ("Award judgment", 2 s) [INF: consume el estado].
  - Da con CREATE_ITEM el objeto **9376 "Wisdom Proves"** ×1/2/3/4/6/8/12/18/30/50, más 9381-9385 (regalos de 80/120/180/300/500).
  - 9376 se canjea con OPEN_WORD 120 (canjes grupo 120, por ejemplo 70 → 9379 God Riding Small Gift, 5 → 9380 Reward Pack).

## 3. Verdadero/Falso (圈叉問答)
### Horario (`server__questioncontrol`, solo servidor)
9 filas, todas con 分流 1, mapa 173, tipo 圈叉問答 y nivel 20-150:
- weekday 1-6 y 0: inscripción a las **18:54 durante 5 min**, inicio a las **19:00**.
- Sábado (6) y domingo (0) además a las 9:54 → 10:00.

Bonus por participantes: 10→1, 50→7, 100→20, 500→200 [INF: porcentaje].

Textos: 30 preguntas (25986/25990), cuota de **10 000 monedas** (25989), premio de EXP según los aciertos.

### Ventanas
- **61352**: aviso con 61354 "Challenge" (`OnAcceptJoinTandF`).
- **61355**: ventana principal (`WND_TF_MAIN_WND`).
  - 61356: "N.texto".
  - **61357 O** (appdata 0), **61358 X** (1), **61359** "winning answer" (2), **61360** "Change selection" (3), todos con `OnTFAnswer`.
  - 61365: reloj (3612). 61416/61431: "Currently selected:" + icono.
- 61361: confirmación de coste en Mall money (3516).
- **61419**: bonus por gente.
- **61370**: "settlement" (liquidación). 61381 aciertos, 61382 racha máx, 61383 bonus de racha, 61384 bonus por gente, 61385 bonus de función, 61386 icono de nota (60104..60100), 61387 EXP, 61389 Skill EXP, 61410-61412 barras por bloques de 10 preguntas, 61394 "Receive award", 61395 "Add points".

### C→S (0x2F, código 89)
| Paquete | Acción |
|---|---|
| `[89][0]` | inscribirse |
| `[89][1]` | O |
| `[89][2]` | X |
| `[89][4]` | must-win (5 Mall) |
| `[89][3]` | cambiar respuesta (5 Mall; 3516 dice 50) |
| `[89][5]` | Add points (50 Angel Gold, +20 %) |
| `[89][6]` | cobrar el premio |

Tras O/X/must-win el Lua oculta 61357-61359 y muestra 61360 (excepto con `__JAPAN`).

### S→C
- **UpdateData2 104** (FUN_005bb870), estado de la inscripción:
  - a=1: abre 61352, cuenta atrás de b·60 s (la bombilla 61397 parpadea) y `TF_ENABLE`=1.
  - a=2: Lua `CloseTFConfirmBtnWnd`.
  - a=3: como a=1 pero sin popup.
  - a=4: cierra el aviso, `TF_ENABLE`=2 y deshabilita 61402 con 3525 ("only on non-battlefield maps").
  - a=5: `TF_ENABLE`=0.
  - Los avisos 3627/3628/3629 los envía el servidor como texto [INF].
- **op 380 (0x17C)**: pregunta. `+2 u32 qid` (tabla cliente **tfquestion**), `+6 u8 número`. Cierra 61419, abre 61355 y pone **10 s** de reloj.
- **UpdateData2 102**: respuesta aceptada (oculta O/X/must-win y muestra "Change").
- **UpdateData2 109**: a = selección actual (0 → icono 60111, 1 → 60110) [INF: qué icono es O y cuál X]. Strings 3578/3579.
- **op 383 (0x17F)** abre 61419. Campos: `+2 u32 gente`, `[INF +6] %`, `+10 u32 gente de menor nivel`, `+0xe u32 %`.
- **op 381 (0x17D)** abre 61370. Campos: `+2 aciertos`, `+6 % racha`, `+10 % gente` (formato 2461 "%d%%"), `+0xe u8 nota 0-4`, `+0xf EXP`, `+0x13 SkillEXP`, `+0x1b/+0x1c/+0x1d u8 %` de los bloques 21-30/11-20/1-10, `+0x1e u32 racha máx`.
- **op 382 (0x17E)**: tras Add points. `+2 % función`, `+6 +EXP`, `+10 +SkillEXP`.
- **UpdateData2 105**: cierra 61355 y 61419 (fin del evento).

### Salida y guiones
- **EVENT_ACT_LEAVE_TF = 121 "離開圈叉問答"**, sin parámetros (setting__eventdef). **Solo se usa una vez, en el mapa 173**: el evento 1 del mapa (觸發 3, en el portal 2060) hace BEGIN_MESSAGE 1, y el diálogo 25900 "If you leave... cannot enter again" lleva con "OK to leave" a la acción 121 [INF: el servidor saca al jugador del evento y lo teletransporta].
- No hay más acciones ni condiciones de eventdef propias de los quizzes. El canje de rachas usa las genéricas 38, 8, 92, 10 y 80, también solo en el mapa 173 (el 9376 aparece además en el guion del mapa 175).
- El mapa 173 tiene 150×100 celdas, flags 不懲罰 y 不可標記, y grupos de TAG azul (3), morado (8), naranja (18) [INF: puntos de aparición].

## 4. Tablas de datos
- **qaquestion** (cliente; 995 filas en el corpus, 973 preguntas, id ≤ 989). Columnas: `id, question(題目), choice..choice4(答案選擇1-4), answer(正確答案), achid(成就索引), close(關閉 是=1)`.
  - En el cliente `answer` vale 0 (está borrado). **La respuesta real solo está en serv_qaquestion** (1..4: 225/244/246/258).
  - 146 tienen close=1. 26 tienen achid 1154-1185 (logros "For judgment", por ejemplo Bomb Hell).
  - Las opciones pueden ser enlaces de objeto `/i#...`.
  - El cargador FUN_006a67a0 lee id<0x400 en `DAT_013b48d4`.
  - Ejemplo: 13 "Who is the first instructor you encounter as a novice at Celestial Gate?" → Holy Distributor / Holy Officer / **Holy Instructor (3)** / Angel Teacher.
- **tfquestion** (cliente; 256 preguntas). Columnas: `id, context(題目), answer(答案), achid, close`. Respuesta en **serv_tfquestion**: 對=1 (126), 錯=0 (130). 8 cerradas. Cargador FUN_006a6300 → `DAT_013b48c8`.
  - Ejemplos: 11 "Clean emeralds embedded in weapons increase attack speed" → 對; 12 "The amount of MP replenished by the medium-effective blue potion is 200" → 錯.
- **choice** (45) y **truefalse** (26): versiones antiguas. El cliente no las carga.
- `serv_*` y `server__questioncontrol` son datos de servidor; el loader con prefijo `serv_` (FUN_006a6d50/6f00) solo existe en el binario.

## 5. Qué decide el cliente y qué el servidor
- **Cliente**: pinta enunciados y opciones desde sus tablas (con el qid y la permutación que manda el servidor), lleva los relojes locales de 10 s, envía el timeout `[86][qid][100]`, comprueba el dinero (≥100 en modo normal), bloquea la respuesta fuera de la fase, anima la ruleta (destino que da el servidor), aplica el anti-duplicado de 20 s y gestiona los avisos y la bombilla.
- **Servidor**:
  - El horario, la inscripción (nivel ≥20, 10 000 de oro, mapa no de batalla, sin repetir: 3523/3524/3525/3582) y el teletransporte al mapa 173.
  - Qué pregunta sale (excluyendo close=1), la permutación y si la respuesta es correcta (perm[botón]==answer) [INF].
  - La puntuación (casillas de la ruleta, world points, racha), los cobros (plata, Angel Gold, Mall), los límites de práctica, el ranking y las listas, los porcentajes y las funciones.
  - Los premios de EXP/SkillEXP con sus bonus (gente, racha, función), la nota, los estados de racha 3929-3938, los logros por achid y la salida (acción 121).
