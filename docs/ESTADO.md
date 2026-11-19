# REMAO

Ingeniería inversa y port a la web de **Myth Angels Online** (aomyth.com),
que es *天使之戀2 Online* 7.7.8.4. Mismo motor que Angels Online; el trabajo de
AO (AngelsOnlinePreservation) se reusa donde coincide y se cita.

**No se publica nada de IGG/MAO.** Todo lo gráfico y los datos se leen del
cliente instalado en la máquina (`~/Downloads/MAO`) y se cachean en
`web_cache/` (local, no se comparte).

## Cómo se juega

```
./run_game.sh            # la primera vez arma game/content/content.db (~2 min)
# abrir http://127.0.0.1:8095/
```

Crear cuenta → crear personaje (elegir clase) → *Play*. Mouse: clic en el
suelo para caminar (sostenido sigue caminando), en un monstruo para atacarlo,
en un NPC para hablar, en el radar para ir ahí; clic derecho para parar.
Teclas: flechas para caminar, `Tab` elige el monstruo más cercano y `Espacio`
lo ataca, `F1`–`F12` (o `1`–`0`, `-`, `=`) las 12 casillas de la barra (las de ataque sin objetivo van al
monstruo más cercano), `K` habilidades, `B` bolsa, `C` personaje, `Q`
misiones, `X` sentarse, `Esc` cierra ventanas, `Enter` chat y `/who`, `/pos`.
`Tab`, `Espacio`, el clic en el radar y el blanco automático son agregados
nuestros, no del original. Comandos de prueba (con `--debug` o cuenta GM): `/ir <mapa> [x y]`,
`/nivel N`, `/item id [n]`, `/oro n`, `/clase k`, `/hab hechizo`,
`/sp n`, `/bp n`, `/muerte monstruo n`, `/ag n` (Angel Gold del item mall), `/bonus n`, `/banco`, `/canje g`,
`/receta id`, `/logro id`, `/grupo g`
(mata un grupo de generadores) y `/etapa` (estado de la corrida).

Pruebas de punta a punta (sin navegador): `python3 game/tests/prueba_juego.py`
(40 chequeos) y `python3 game/tests/prueba_habilidades.py` (24, las mecánicas de
habilidades). Con navegador: `python3 game/tests/prueba_mouse.py` (lo que se
hace con el mouse, con el servidor corriendo) y `python3 game/tests/prueba_etapas.py`
(13, una corrida de Celestial Yard). Capturas con Playwright:
`python3 game/tests/capturas.py --url http://127.0.0.1:8095 --salida /tmp/caps`.
Sistemas: `prueba_mall.py`, `prueba_comercio.py`, `prueba_banco.py`, `prueba_canje.py`, `prueba_amigos.py`,
`prueba_fabricar.py`, `prueba_recolectar.py`, `prueba_logros.py`, `prueba_emotes.py`, `prueba_oro.py`,
`prueba_pd.py`, `prueba_gremio.py`, `prueba_mascotas.py`, `prueba_jefes.py`, `prueba_refuerzo.py`, `prueba_gemas.py`, `prueba_descomp.py`, `prueba_verdes.py`, `prueba_estrellas.py`, `prueba_puesto.py`, `prueba_preguntas.py`, `prueba_conjuntos.py`, `prueba_mascotas2.py` y `prueba_amor.py` (en `game/tests/`, cada una con su servidor).
Objetos: `python3 game/tests/prueba_items.py` (cajas, llaves, pociones, cristales, teletransportes, revivir,
marca, orbes, peluquería, fashion y monturas). Efectos de magic.so (con el cliente, sin navegador):
`python3 game/tests/prueba_fx.py [--parte k/N] [--efectos effect.so]`. Habilidades:
`python3 game/tests/auditar_efectos.py [--todos-los-niveles]` (el efecto de las 6131 activas, en el proceso)
y `python3 game/tests/auditar_habilidades.py` (cada clase las lanza por WebSocket).

## Qué anda (verificado)

- Cuenta y hasta 3 personajes (contraseñas con PBKDF2, `saves.db`).
- Creación con el muñeco real de 14 capas: género, 13 peinados, colores de pelo
  y piel de `chardef.xml`, y **la clase**: Warrior, Hunter, Mage, Priest,
  Spellsword o Fighter, con su descripción de `class.xml`. En MAO la clase se
  elige al crear (el mensaje de creación de `bao.dat` la lleva; ver docs). Se
  arranca con la ropa, el arma de la clase y las 3 habilidades iniciales.
- **Habilidades** (`game/server/habilidades.py`), con la ventana del cliente
  (`wnd06.xml`, ventana 36000): dos pestañas, **Active** (Universal, la clase
  en dos columnas y Mysteries) y **Passive** (Universal, las dos ramas de la
  clase -Onslaught y Guard del Warrior, de `class.xml`- y Mysteries, cuyas
  casillas abren a los niveles 100, 112… 184), más **2nd Job** y "Second Job
  Passives" con clase avanzada. Qué habilidad va en cada casilla sale de la
  tabla del propio cliente (`FUN_0062a180` de `bao.dat`). Cada casilla tiene
  su nivel y el botón **+**.
  - Las activas suben con **experiencia de habilidad** (`技能經驗` de cada
    monstruo) y las pasivas con **puntos de habilidad**; las nuevas salen de
    los **pergaminos** (`卷軸`). Los **secretos** (`奧義`) se aprenden de
    pergaminos y se usan puestos en Mysteries ("List of mysteries"). La
    **estación de experiencia** cambia monedas por experiencia de habilidad
    (5 por punto, hasta el 70% del tope, como dice la ventana 66002).
  - Al lanzarlas: camina hasta quedar a tiro, gasta MP, se enfría, pega en
    área, se descarga varias veces (`連續發動`), pone buffs, cura, cura por
    tiempo y salta (Rush). Los **derivados** (`轉嫁法術`) salen con su
    probabilidad y lo que piden (`消耗法術`: las tácticas pasivas habilitan
    golpes extra; las marcas se gastan); dejan **estados** en los monstruos
    (lentitud de Burden Bash, bajas de atributos, veneno por tiempo). Los
    **disparadores** (`觸發法術`) de pasivas y buffs saltan al golpear, al
    pegar con habilidad, al recibir, al matar o cada tanto. Las pasivas
    suman al personaje. Se ven los efectos de `shape/magic/`.
  - **Estados** de `魔法狀態`: aturdir (Charge), atar, silenciar, miedo,
    encantar, invisibilidad, inmunidades; los jefes con `免疫暈` no se aturden.
    **Daño elemental** (fuego, rayo, hielo, sombra) contra las resistencias.
    **Lámparas de SP** (Fury Attack, los secretos: se llenan peleando) y el
    **BP** del Berserker y del Fighter, con su HUD. **Invocar** (Call to
    Valor: Loire pelea con Lava storm), **transformarse** (Killing Wolf: el
    lobo y su Deadly Claw cada segundo), la **postura** del Fighter (Tiger /
    Crane), empujar y cargar. `python3 game/tests/prueba_habilidades.py`.
- **Clases avanzadas** de punta a punta: en Eye of the Sky (nivel 80) el NPC
  de cada una da su misión (la del Berserker: 30 Revengeful Warrior Brute) y
  al volver hace `SETJOB`; aparecen las habilidades de 2nd Job de su nivel y,
  si se cambia de una avanzada a otra, se olvidan las de la anterior (como
  dice Ares). Las condiciones de clase de los guiones (`JOB`, `ALLJOB`,
  `SKILL_LEVEL`, `HAVE_LEARN_SKILL`, `HAVE_MAGIC_STATE`) ya andan.
- **Etapas (關卡)** (`game/server/etapas.py`): cada corrida es una copia propia
  del mapa (`動態空間`). Las columnas de luz (`光柱閘門-白`, con su TAG) tapan el
  paso hasta limpiar la zona: los eventos de los monstruos (disparador 11,
  condición `GENERATOR_ALIVE`) corren `CHANGE_STATICOBJ` y la columna se apaga
  con el cartel "GO!!" (`新GO`). Adentro no reaparece nada. Hay reloj
  (`HH:MM:SS` con las cifras de la ventana 58700), contador de muertes con la
  calavera y combo. Con el jefe muerto sale la ventana "Instance Run Results"
  (32000): muertes, jefes, caídas, combo, puntaje, nota, tiempo, y el premio de
  `stage.xml` (`副本經驗`, `副本經驗2`, `副本金錢` y las tablas de botín
  `副本掉寶`), con **Next** (`下一關1`) y **Castle** (vuelve a la entrada).
- **Monstruos con IA** (`game/server/ia.py`): `主動` de `monster.xml` es el radio
  en casillas en el que se tiran encima (con el "!", emote 47); los de la zona
  de principiantes no lo traen y son pasivos. No atacan primero al que les saca
  10 niveles salvo los `忽略呆呆模式` (h), ni al recién llegado (3 s, h). Usan sus
  `攻擊法術1..4` (con `施展機率` o 30%, h) y `補血法術`, escapan con `逃跑`
  numérico y las Lucky balls huyen; `追目標到死` no tiene correa. Corren los
  **guiones de `simpleai.xml`** (`SimAI`/`SimAI2`/`SimAI3`: hablar con globo,
  usar hechizos, cambiar de regla, llamar monstruos, forzar un generador —así
  sale Pandora—, moverse, efectos). `python3 game/tests/prueba_ia.py`.
- **Todas las etapas** (las 107 `關卡` y las 48 `BOSS關卡`, que piden su llave
  `進入需求物品`): la entrada es el TAG del mapa del mundo; se abren en cadena
  (`開啟副本開關` y la acción 76, h: con candado hasta terminar la anterior; GM
  `/etapas` abre todas). 97 terminan hablando con el NPC del marcador ("Copy
  Scored Edition", 2246, o el "Dying hughes" de Scorched Area) cuando sus
  condiciones se cumplen (casi siempre la variable 0 en 9 y el último grupo
  muerto); la 54 y las que no tienen ni marcador ni ese NPC, con el último `王`
  (h). Los generadores sacan a sus monstruos en su TAG `位置` (u16[17] del `.mpc`),
  en casillas a las que se llega caminando; GENERATE también saca NPC y vuelve a
  sacar generadores fijos ya muertos; `GENERATOR_ALIVE` cuenta los NPC; los
  diálogos que salen de un piso o un cartel se pueden contestar. Lo que hacían los
  guiones del servidor que no vienen en el cliente (monster.xml `AI` >= 200: Ruin
  Cave, Protoss battlefield, Remiel, Hella, el Sharvat de Withered Forest, los
  contadores de Dark cave, las "banderas" de Hyakki Festival) está en
  `game/server/parches.py`, todo marcado (h). Lo que los eventos usan y faltaba (`guion_mapa.py`): `MAKE_NPC`,
  `ENABLE_GENERATOR`, `GOTO_TAG` (los pisos que teletransportan), `CAST`, los
  relojes `計時器` (`ENABLE_TIMER`, condiciones 30/31), `CHANGE_EVENT`,
  `SET_TRIGGERTIME`, `FORCE_ALLPLAYER_TO_MAP`, `REMOVE_NPC_AT_MAP_BY_TAG`, el buff
  del mapa, el pisar (`踏入`) al pasar y los monstruos que se aprietan. Las
  barreras son todo objeto con TAG que tenga `SP_ATTRIB_HITTEST` (columnas, las
  paredes invisibles `TAG-黃2(4格)`, fuego…), se abren y también se cierran. Las
  variables de mapa son por copia. Generadores fuera del mapa: el monstruo sale
  en la casilla jugable más cercana (h; Albert de Emerald Lake).
  `game/tests/auditar_mapas.py` (sin servidor) y `game/tests/recorrer_etapas.py`
  (entra y limpia cada etapa, `--seguir` para hacerlo por partes): **151 de las
  152** con mapa terminan solas, en 2 vueltas de promedio; Twilight Market (53)
  depende de que caigan las llaves (7468) y a veces no termina.
- **Equipos (party)** (`game/server/equipo.py`, ventanas 59680 "Team", 35200 los
  marcos, 304 la invitación, 310 invitar por nombre, 282 el menú del compañero):
  hasta 5 (`MAX_PARTNER_NUM` 4 de `group.lua`), invitar haciendo clic en un jugador
  (o clic derecho sobre él, o por nombre), capitán, echar, salir, disolver, y los
  cuatro modos de reparto del cliente: Equal Split, Solo Mode, EXP Share (Loot
  Solo) y Loot Share (EXP Solo). Canal [Team] (`/t texto`). El equipo comparte la
  copia de la etapa (`隊伍或個人`) y quien deja el equipo adentro sale (string 837);
  las habilidades `對象 隊伍` llegan a los compañeros cerca; la condición `GROUP`
  (39) cuenta el equipo y `CHECKTEAMSTAGE` (80) las etapas terminadas en equipo; la
  muerte de equipo (disparador 4) les corre a los compañeros las acciones de misión.
  Lo que no dice la data (h, reglas `equipo_*`): el radio para compartir (20), el bono
  de experiencia (10% por compañero) y de botín (5%), que el oro se divida y los
  objetos vayan por turno, y los tiempos de invitación y desconexión.
  **Reclutar** (`__PARTY_FASCIA`): Recruit pone sobre la cabeza el cartel del cliente
  (59651, `w091_03`) con el mensaje y, al pasar el ratón, la información (string 2923:
  modo, dificultad, nivel esperado); los demás lo cliquean para pedir entrar (con la
  clave si la tiene, 59669) y el capitán acepta o rechaza (59655, strings 2912 / 2911).
  Se saca solo al llegar a Party Size. `python3 game/tests/prueba_equipo.py`.
- **La interfaz del cliente** (`game/web/js/wnd.js`, `hud.js`): las ventanas se dibujan
  desde `wnd01..08.xml` + `wndtext01..08.xml` (`/api/ui.json`) con sus iconos (estados
  normal / focus / down / disable y el `pos` de cada icono). El HUD es el original: la
  ficha 33000 (nivel, nombre, SP / HP / MP, EXP y la cara), el radar 269 (mapa, coordenadas,
  clic para ir), el chat 143 / 101 con General / Battle y el cambio de tamaño, la barra de
  atajos 33500 (12 casillas, `quickcmd.lua`), los botones de la derecha 116 (Item Mall,
  Equipment, Team, Angel Journal, System, Backpack 55900, Skills 55901) y los marcos del
  equipo 35200, y la barra de pociones 58500 (se arrastra una poción o un cristal; se usa sola bajo su %,
  70 / 65 / 8 / 29 % de arranque como en las capturas (h)). La mochila (50000), la tienda (13401, Buy / Sell) y el diario (54000,
  "Angel Diary") son las ventanas del cliente; el resto usa el marco DLG_1 (30011..30019,
  con las alas y la bola 30033 para cerrar) y los botones btn067 alrededor del contenido de
  HTML. El primer hijo de una ventana queda arriba (los fondos van al final de la lista). Lo
  que dibuja el código del cliente y no está en los xml es (h): dónde va la X, la franja del
  título (17 px), las misiones seguidas bajo el radar (string 697) y las posiciones del HUD
  según las capturas. Sin `/api/ui.json` (copia sin el cliente) queda el HUD de HTML.
  `python3 game/tests/captura_hud.py` saca capturas (privadas).
- **Mapa del mundo** (ventana 30000 "Instance"): el dibujo `shape/smap/areaNN`
  con un marcador por destino en `座標x/y`, la info de la etapa (`文字檔`, tiempo
  base, premio, llave, candado) y la **dificultad** Easy / Medium / Hard (ventana
  31500, `mapselect.lua`). Cuánto cambia cada una no está en la data (h, reglas
  `dif_*`: vida y ataque de los monstruos, exp y botín).
- **Item Mall** (ventana 12400, `mall.py` / `mall.js`, como lo arma el exe con la lista del servidor): las
  pestañas Recommended (New!! / Hot Sale / Limited), Special, Luckybags, Pet / Mount, Fashion (con el probador),
  la de bonus, Favorites, Help y la vidriera, las celdas con precio, "Special:", "Time:" y las etiquetas; lo
  comprado va al **Mall Inventory** (se saca arrastrando o con doble clic), cada 100 AG da un "1 Bonus Point"
  (puntos para la pestaña de bonus), **regalar** a otro personaje (nivel 35, aunque esté desconectado),
  favoritos y lo que **vence** (`有效期限`). Ver `docs/SISTEMAS.md`.
- **Sistemas** (inventario completo y estado en `docs/SISTEMAS.md`, con lo que hace el exe):
  - **Comercio entre jugadores** (51001: invitar con el botón de la mochila, Alt+T o el menú del jugador; 10
    objetos y plata por lado, confirmar y sellar con la luz verde).
  - **Depósito** (Storehouse 52000, NPC `OPEN_BANK`): 150 casillas (25 + 5 tramos que abren las llaves de banco),
    plata, arrastrar entre mochila y depósito, partir pilas.
  - **Canje de fichas y medallas** (2484 / 2495, `OPEN_WORD`, 25.109 canjes de word.xml con sus 5 modos) y las
    **órdenes de entrega** (order.xml, `CHECK_ORDER`: dan créditos).
  - **Amigos, lista negra, susurro y correo** (2301, Alt+F): amigos hasta 300 con estado y bono de botín por
    amigos conectados, lista negra en el servidor, `/w Nombre texto`, correo con copias (100 de plata cada una).
  - **Fabricación** (57000 / 2800, Alt+O): recetas aprendidas con los 配方, cola, tiempo, chance, tablas de drop.
  - **Recolección**: los 3.230 nodos 物產 del `.mpc` (minerales, plantas, árboles) se recolectan, se agotan y
    vuelven.
  - **Logros** (60001, Alt+H): 2.055 de achievement.xml, reglas que se miden solas, `SETACHIEVEMENT` de los
    guiones, bonos de atributos, títulos bajo el nombre y premios del tasador.
  - **Emotes** (3001 / 3011, Alt+N): los 12 gratis y los de las tarjetas, sobre la cabeza con su sonido, barra
    de 10 con Alt+1..Alt+0.
  - **Gold coin exchange** (59020, Alt+U): vender plata por Angel Gold entre jugadores, bóveda con 2 % de
    almacenaje, tope de 10.
  - **Bolsas de ropa** PD (150) y PD 2 (100, con las llaves PD Expansion) en la mochila.
  - **Mascotas** (formación 43000, Alt+P): sacar y retirar, siguen y pelean según el modo, EXP, niveles, saciedad e
    intimidad, comida y resurrección en los NPC; **evolución** con su objeto (使用公式 3), **gemas de EXP** y esencias
    (58800), sopas de potencial, cristal de vida, **fusión** (57703) y mantequilla, **reencarnación** (68102),
    **secretos** (68150), **crianza** de bestias fantasma (61646), **formaciones** (pet_array.xml), Auto-PB y Pet Breeding.
  - **Sets de equipo** (itemset.xml: los bonos son los objetos "Set effect:"), los **disparadores del equipo**
    (攻擊觸發, 受擊觸發...), **durabilidad** y **reparar** (2900), y el vencimiento de `持續時間`.
  - **Diario de amor y boda** (pestaña Love diary de amigos, acción 58, canal Lover).
  - **Angel Baby** (14200, Alt+R / Alt+D): el asistente automático del cliente (cazar, curar, recoger la mascota,
    volver a la ciudad).
  - **Libro de BOSS** (44000, Alt+L): los 641 jefes, muertes por dificultad, premio de daño a 9 / 99 / 999 y el
    botín de cada uno.
  - **Gemas** en el equipo (jeweleffect.xml, la tabla de éxito del cliente) y **descomponer** equipo (Alt+X).
  - **Atributos verdes** (adv.xml): salen en los drops con la probabilidad del monstruo, suman a la ficha, recast con los
    martillos, Green Purifier y **fusión** de equipo (pestaña Fusion de Alt+X).
  - **Cherubian Academy** (Alt+J): preguntas de opción múltiple con la ruleta, rachas y premios, y el Verdadero /
    Falso con su horario en el mapa 173.
  - **Puesto personal** (botón de la mochila): listas de venta y compra, tarjetas de puesto, cartel sobre la cabeza y la
    tienda de otro jugador (13551) para comprarle o venderle.
  - **Núcleos estelares** (70010, Alt+Y): adivinación con plata / AG, almacén, astrolabio con stats por nivel, poder
    estelar para subirlos, bingo y canje de fragmentos y dioses.
  - **Refuerzo +N** del equipo con las piedras (Pestles / Golden Hammers), con la fórmula de stats del cliente.
  - **Gremios** (572, Alt+W): crear en el guild manager, invitar, rangos y permisos, boletín, canal `[Guild]`
    (`/g texto`), donaciones, subir de nivel y habilidades (sin depósito, misterios ni territorios).
- **Las cifras del juego**: el daño con los juegos `a00–a99` de `shape/font`
  (blanco el hecho, naranja con explosión el crítico, rojo el recibido; cuál va
  dónde es h), el nivel, HP/MP, oro y la ventana de resultados con las `c`/`d`
  /`e`/`f`/`g`.
- **393 mapas** importados de los `.mpc`: suelo, objetos, colisiones, NPC
  (3.467), generadores de monstruos (38.035 apariciones), puntos y rutas.
- Celestial Athens con sus 45 NPC; los diálogos salen del guion del mapa
  (`.mpc` sección 15) con condiciones y acciones de `eventdef.xml`: misiones
  (pasos), premios, tiendas, dinero, cambio de mapa, punto de reaparición,
  mensajes, `SETJOB`.
- Portales de los eventos del mapa (19.457) y el **mapa del mundo**
  (`mapselect.xml`): el piso de la ciudad y el NPC Portal lo abren.
- Combate cuerpo a cuerpo contra los monstruos de `monster.xml` /
  `serv_monster.xml`, muerte, experiencia (`level.xml` hasta 301), oro y
  botín de `serv_drop.xml`, reaparición.
- Bolsa, equipo (con los requisitos de clase/nivel/género), comprar y vender. La mochila arranca con
  25 casillas ("25 base squares + 25 expansion squares", item 3901). **Usar objetos**
  (`game/server/usar.py`, lo decide `使用公式` / `使用目標` / `常駐法術` / `動態資料1..2` de item.xml):
  - las cajas 紅包 / 禮物 / 扭蛋 abren su tabla de drop.xml (`動態資料1`): una al azar por tirada, o todo en
    las cajas de regalo con probabilidad 1 (h); el globo dice lo que traen y con qué chance;
  - pociones (comparten el enfriamiento por `高權位`), cristales con cargas (`使用公式 49`: "500 Times Mega
    Potion Stone"), Angel Wings y los pergaminos de ciudad (`公式 16`: mapa y punto), los pergaminos de
    secreto que lanzan su hechizo sobre el objetivo, las tarjetas de 3x (`計時道具`: el buff por
    `動態資料2` s; `經驗加倍` / `技能經驗加倍` / `掉寶加倍` multiplican);
  - revivir donde se cayó (Revival Scroll, Phoenix Feathers con su límite de 24 h), Marker Stone / Mark
    Teleport Scroll, llaves de mochila por tramos, Skill Orb, Reset Crystal y Wash Some Crystals (bajan
    pasivas y devuelven puntos), SP Energy Expansion, la peluquería (peinado, color, piel).
  - Lo que pide un sistema que no está (mascotas, recetas, gemas y mejoras de equipo, banco, héroes)
    lo dice.
  **Dos armas** (雙持): las armas que el xml marca 右手裝備 y 左手裝備 van a la izquierda si la derecha ya
  tiene un arma (el Holy Fist Fighter usa dos puños). **Fashion** (紙娃娃, 7173 piezas): ranuras propias por parte; el aspecto sale de doll.xml y tapa la pieza
  de esa parte. **Monturas** y robots: la capa `<騎乘>` de chardef.xml, el jinete con `hwait` / `hrun1`, más
  velocidad. De las 637 monturas de chardef solo 83 tienen dibujo en esta instalación.
- **Todas las habilidades activas hacen algo**: `auditar_efectos.py --todos-los-niveles` corre las 6131 (cada
  nivel de cada clase, 2nd Job y secretos) sin excepciones y con efecto; `auditar_habilidades.py` las lanza por
  WebSocket con cada una de las 18 clases (con el arma que piden). Se agregaron Purification y Dispel
  (清除類型), Revival (公式 6 sobre un 屍體) y el tope de BP que se suma (BP最大值: +1..+10, +20).
- **Efectos de las habilidades como en el original**: `script/magic.so` y `effect.so` corren en la máquina
  de `script_fx.js` (la de AO, con las nativas de MAO) y arman cada efecto (castNNN / magicNNN con el
  `特效編號`, los objetos de m01..m03.obd, sonidos de `sound/`). Los 1014 `特效編號` de magic.xml corren sin
  errores ni nativas faltantes (`prueba_fx.py`, también los 483 `命中特效` y las effectNNN); para MAO se agregaron las ops 0x54 (++ de un arreglo),
  0x45 (esperar hilos), 0x3e / 0x3f (corrimientos) y que effect.so llame funciones de magic.so.
- Música de `music.pak`.
- Login del protocolo original descifrado (ver abajo).

## Qué falta (honesto)

Ordenado por lo que más se nota al jugar.

1. **Lo que las habilidades no hacen todavía:** elegir un nivel más bajo
   con la rueda y las fórmulas raras (`公式` que no
   son daño, cura, salto, carga, empuje o postura). A quién va un derivado
   que dice `對象 自己`, cuánto SP dan los golpes, el tope de BP y la resta de
   las resistencias son reglas nuestras (h).
2. **Fórmulas de combate.** Daño, golpe, crítico, defensa y el daño de las
   habilidades son una **hipótesis** (`content.REGLAS`, marcadas), igual que
   los puntos de habilidad por nivel y el tope de experiencia de habilidad.
   No hay capturas de MAO para medirlos. La IA de los monstruos sigue
   `monster.xml` / `simpleai.xml`; lo que no dicen (cuánto pesa la dificultad,
   el "modo bobo", la huida) es regla nuestra (h).
3. **Etapas.** Las 151 terminan, pero varias lo hacen gracias a `parches.py`
   (h): ahí están los guiones del servidor reconstruidos a partir de la data
   que sí hay (eventos sin dueño, TAG, misiones del mapa). 372-374 no tienen
   `.mpc` en este cliente (salen con candado). El recorrido automático es un GM
   (mata lo que alcanza caminando, toca, contesta diálogos y habla con el NPC del
   marcador desde cualquier lado): una etapa que termina sola no prueba que un
   jugador no se pueda quedar encerrado (Wisdom Sanctuary 163: matar el grupo 54
   antes que a Asberg la traba, igual que en la data original).
   **Lo que es hipótesis.** La cuenta del puntaje y la nota (S/A/B/C/D),
   cuánto dura un combo y que el premio no dependa de la nota son reglas
   nuestras (`etapa_*` en `REGLAS`); al morir adentro se revive en la entrada de
   la etapa sin perder la vuelta (h).
4. **Misiones con contador.** Los pasos de "matar N" avanzan con el texto
   del paso (`%item% / N` y `承接` = el monstruo): regla nuestra (h), porque el
   cliente no trae cómo los cuenta el servidor. No se revisaron uno por uno.
5. **Interfaz:** la ventana de personaje es la 33800 del cliente (qué casilla es qué pieza sale de la tabla del exe;
   Offense / Guard son h), las de habilidades / equipo todavía son HTML con el marco del cliente. La barra de atajos
   tiene sus 2 páginas (33501); las filas 2 y 3 el cliente no las muestra nunca.
6. **Sistemas que faltan** (ver `docs/SISTEMAS.md`): héroes (DOTA), los misterios del gremio (la lista la mandaba el
   servidor), las murallas y el cuartel de la guerra de ciudades. Ya están la herencia del refuerzo, el depósito del
   gremio, los campos de batalla, la evolución de secundarias, el grabado del diamante, Love Call, las habilidades del
   presidente, los escudos (吸收盾 / 法力盾), el revivir de los 死亡觸發 y el paseo del robot por los NPC. Lo que en MAO no se abre (runas,
   rueda de ropa, minijuegos, álbum de cartas) queda así a propósito. Varias reglas del servidor original
   (desgaste, favor del diario, tiempos de crianza, reencarnación) son hipótesis `(h)` en `REGLAS`.
7. **Efectos visuales:** los de magic.so corren; los efectos que piden un objeto en particular (effect016,
   217..222: los cojines de pareja) no se dispararon todavía. Los sonidos de golpe, error, quejido y monstruos ya
   suenan (chardef / monster.xml).
8. **El protocolo original.** El juego web usa su propio JSON por WebSocket;
   el cliente original de MAO **no** se puede conectar a este servidor. Para
   eso hace falta terminar el mapa de opcodes (abajo) y emularlo.
9. Faltan `update3..18.pak` en esta instalación: lo que hayan traído (si algo
   no pisaron los siguientes) no está.

## Ingeniería inversa

`docs/01_CLIENTE_Y_PROTOCOLO.md` resume todo. Lo principal:

- El juego es `bao.dat` (no el `.exe`, que es el launcher). Transporte idéntico
  al de AO, hasta los offsets del socket.
- **Login 0x0002: la contraseña viaja en claro**, Blowfish con clave fija
  `d593b7880791f844` (mitades little-endian). Mismo código en el Angel.exe de
  AO: destraba lo que AO daba por imposible. `tools/login_0002.py`; falta
  validarlo contra un 0x0002 capturado.
- **La clase se elige al crear**: el c2s `0x0003` (`FUN_00448ea0`) lleva la
  clase en `+8`, y la pantalla (`FUN_0044bc80`) solo acepta 1, 2, 3, 4, 13 y
  16 (seis modelos de muestra) y muestra el `help` de `class.xml`. El resto del
  mensaje: ranura, bytes de apariencia de la ranura, nombre en `+9` y siete
  datos de perfil (mes y día de nacimiento, tipo de sangre, personalidad,
  contextura… strings 1371–1440).
- 196 mensajes del servidor en la tabla de `CStageProc`
  (`docs/opcodes_s2c.tsv`), 118 del cliente (`docs/opcodes_c2s.tsv`,
  heurístico). Falta cruzarlos uno por uno con los de AO.

## Estructura

| carpeta | qué |
|---|---|
| `game/server/` | el servidor del juego (Python, solo stdlib) |
| `game/web/` | el cliente web (Preact + htm sin compilar, canvas) |
| `game/content/import_mao.py` | arma `content.db` desde el cliente |
| `export_ao/` | las 152 instancias como paquete editable (`exportar.py`, `validar.py`, `FORMATO.md`) y `export_ao/ao/`: el pack + adaptador que las carga en Angels Online sin tocar su código (`LEEME.md`) |
| `game/tests/` | prueba de punta a punta, capturas, precalentar caché |
| `server/` | decodificadores de gráficos, copiados de AO sin cambios |
| `tools/` | extracción de paks, Ghidra, `guion.py` (ver el guion de un NPC), `login_0002.py` |
| `docs/` | protocolo y opcodes |
| `corpus/content.db` | las 120 tablas xml de MAO crudas |
