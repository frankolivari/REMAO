# Sistemas de MAO: mapa y estado en REMAO

Inventario de los sistemas del juego armado desde el propio cliente: los guiones Lua (`script/*.l`, leidos con
`tools/lua51.py`), las ventanas (`wnd01..08.xml`), los defines compilados del exe (`bao.dat`), la data de
`setting/big5/*.xml` y cuantas veces los guiones de NPC y de mapa usan cada accion (`EVENT_ACT_*` de
`setting/eventdef.xml`, contadas en `content.db`). Estado: **hecho**, **parcial**, **falta**.

## Defines del exe (62)

`__ACHIEVEMENT __ADVERTISEMENT __ANGEL_WALK __AUTO_DISCARDITEM __BATTLEFIELD(_CHAT/_DOTA) __BONUS_MALL
__DATA1..19MAP __DUAL_PK __EXTRA_CHARINFO __FRIEND_ONLINE_BUFF __GOLD_EXCHANGE __HRA __JAIL_HITPARADE
__LOVE_DIARY __MSG_AUTOSAVE __NEWITEM_EXHIBIT __NEW_DOLLBAG_SLOT __NEW_PASSIVE_SKILL __NEW_RESOLUTION __NEW_SKILL
__PARTY_FASCIA __PETEQUIP_RESIDENT __PET_ARRAY __PET_FUSE __PET_NURTURE __PET_SHAREEXP __PS4_STREAM
__REGULAR_Q_AND_A __ROBOT __ROBOT2 __ROBOT_ENABLE __SAVE_PET_POS __SERVERMALL __SKILL_SP_NEW __SKILL_UI_NEW
__SKILL_UI_VER2 __TAIWAN __TINYDRINK __TRUE_FALSE_QUESTION __UPD__ __WIDE_SCREEN __WORD_CARD`.
No estan: `__DREAM_VIP` (moneda "Privilege" / Dream Mall), `__CARD`, `__JAPAN`, `__CHINA`.

## Sistemas

| Sistema | Cliente (guion / ventanas) | Data | Uso en guiones | Estado |
|---|---|---|---|---|
| Item Mall | mall.l / 12400, 59901, 59911 | mall.xml (lista del servidor: `__SERVERMALL`) | — | **hecho** (ver abajo) |
| Gold coin exchange (plata <-> AG entre jugadores) | mall.l / 59020 (Alt+U, sale del boton del Mall) | — (servidor) | — | **hecho** (h: el 2 % se paga en la misma moneda) |
| Premios por gastar en el mall | — | mallgift.xml (eventos 2013-2015, vencidos) | — | falta (sin eventos vigentes) |
| Storehouse (deposito) | bank.l / 52000, 2880 (plata), 867 (alquilar cajas) | llaves 道具格鑰匙 d1=1: 25 base, hasta 150 | OPEN_BANK 22 (126) | **hecho** (sin cajas alquiladas ni el del gremio) |
| Canje de fichas / medallas (word cards) | word.l / 2484, 2495 | word.xml (25109 canjes por grupo) | OPEN_WORD 80 (183) | **hecho** (功勳兌換 sin creditos de guerra) |
| Dibujos de mision ("aceptada" / "cumplida") | — | magic.so magic771 / magic803 | SHOW_PIC_SP 67 (2550+), SHOW_PIC_SP2 70 (1890+) | **hecho** (h el 2.o parametro) |
| Fabricacion (recetas) | make.l / 57000, 2800, 2836 (Alt+O) | make.xml (693), recetas 配方 (713 objetos) | — (no hay NPC) | **hecho** |
| Recoleccion (minerales, plantas) | gather.l / 387; autoassist | material.xml (物產: 開採上限, 重置時間, 使用技能), 3230 nodos del .mpc | — | **hecho** (sin el auto-recolectar) |
| Reparar / evolucionar / reforzar | repair.l / 2900, 23600, 57700, 71830 | strength_prob.xml (herencia), adv.xml, jeweleffect.xml | OPEN_REPAIR 28 (33), OPEN_REINFORCEMENT_INHERIT 131 (0) | **refuerzo +N, descomponer, verdes (drop, recast, quitar, fusion), durabilidad y reparar hechos** (el desgaste es (h)); herencia falta |
| Runas y sacrificio de equipo | rune.l / 62000 | runedrop.xml, runerule.xml | OPEN_EQ_SACRIFICE 122 (0) | **no se abre en MAO**: ningun guion usa la accion 122, no hay boton ni tecla (solo /rune de GM o S->C 378); lo que sale y cuanto vale lo decidia el servidor (re/notas_runas_ropa.md) |
| Gemas / joyas | modo 12 / 35, 23600, 59801 | jeweleffect.xml, 寶石 (337 objetos) | — | **hecho** |
| Sets de equipo | tooltip FUN_0060b3a0 / 0060b7d0 | itemset.xml (470; los bonos son objetos "Set effect:" de item.xml) | — | **hecho** (stats, procs y tooltip; re/notas_boda_durabilidad.md §4) |
| Descomponer ropa (rueda de la suerte) | clothesresolve.l / 66500 | clothesrule.xml | OPEN_CLOTHES_WND 126 (0) | **no se abre en MAO**: ningun guion usa la 126 (solo S->C 386); la rueda, sus premios y costos son del servidor y clothesrule.xml el cliente ni lo usa (re/notas_runas_ropa.md) |
| Mascotas (crianza, fusion, formacion, gemas) | petinfo.l / 43000 (Alt+P), 40000, 880, 927, 58600, 2963, 57703, 68102, 68150, 61646, 61534 | pet.xml, petattrib.xml, peticon.xml, pet_array.xml | PET_RESURRECT 46 (32), OPEN_FEED_PET 79 (29) | **hecho** (gemas de EXP, esencias, sopas, evolucion por objeto, fusion, mantequilla, reencarnacion, secretos, crianza de fantasmas, formaciones, Auto-PB, Pet Breeding); evolucion de secundarias (50: el menu de 3637 armado aca, la primera forma del mismo 稀有度 (h)); re/notas_mascotas2.md |
| Heroes (DOTA) | battlefield.l | hero.xml, dotamake.xml | OPEN_DOTALOBBY 115 | falta |
| Campos de batalla / PvP / totems | battlefield.l, pvp.l / 45301.., 12700.. | server/battlefield5/6.xml, investitem.xml | BATTLEFIELD4_* 103/104, GOTO_BATTLEFIELD 84 | falta |
| Logros | achievement.l / 60001 (Alt+H), 60100.., 60122 | achievement.xml (2055) | SETACHIEVEMENT 108 (444), GETACHREWARD 109 | **hecho** (sin las reglas de sistemas que faltan) |
| Album de cartas | card.l / 14500, 14490, 14770 | card.xml, cardset.xml | — | **no va**: el exe de MAO no tiene __CARD (bindings vacios, no carga card.xml, no hay objetos 卡片); re/notas_cartas.md |
| Libro de BOSS | bosskill.l / 44000, 47000 (Alt+L) | monster.xml (王), drop.xml | — | **hecho** |
| Nucleo estelar | starcard.l / 70010, 70066 (Alt+Y, 70001) | star_client.xml, star_serv.xml | — | **hecho** (re/notas_estrellas.md) |
| Preguntas (Q&A, verdadero / falso) | q_and_a.l / 61398 (Alt+J), 61230, 61341, 61355, 61370 | qaquestion + serv_qaquestion, tfquestion + serv_tfquestion, server__questioncontrol | LEAVE_TF 121 (1) | **hecho** (re/notas_preguntas.md); los puntos y premios son reglas (h) |
| Ordenes de entrega (功勳) | — | order.xml (23) | CHECK_ORDER 65 (26) | **hecho** (h: se entregan todas las que se puedan) |
| Gremios | guild.l / 572 (Alt+W), 674, 650, 632.. | guild_contrib.xml, level.xml 社團 | OPEN_CREATE_GUILD 34 (23), GUILD_LEVELUP 77, GIVE_GUILDEXP 99, CAST_TO_GUILDMEMBER 100 | **hecho** (deposito, habilidades pasivas y las del presidente (formula 31 -> 6059..6068 -> buff a los del mapa), orbes de I+D y cristales de lavado / reset (h), logo propio en PNG (h: hasta 64 x 64, 24 KB; data/logos); misterios con la lista editable en el CMS (regla gremio_misterios, vacia: re/notas_gremio_misterios.md) ; territorios (h: puntos por etapa, liquidacion semanal, re/notas_territorios.md)) |
| Comercio entre jugadores | trade.l / 51001, 3074, 3131 | — | — | **hecho** |
| Tienda personal / carrito | sale.l / 3081, 13551, 57501 | tarjetas 6530-6553 | LEAVE_MARKET 83 (2) | **hecho** (con el comparador 57501); re/notas_tienda.md |
| Amigos, lista negra, susurro | friend.l / 2301 (Alt+F) | — | — | **hecho** (sin salas de chat ni grupos: la UI de MAO no los usa) |
| Correo | mail.l / 3201 (3205 / 3206 / 3207), 3281, 3291, 3351 | — | — | **hecho** (copias guardadas en el navegador; sin 3301 / 3331) |
| Casamiento / diario de amor | friend.l / 59839, 59821, 59850, 59857, 59870 (marry.l es codigo muerto) | level.xml 愛情, objetos 4982-4989, 4993-4997, 4948 | MARRY 58 (10), conds 35 / 68 / 69 | **hecho** (el favor por jugar juntos es (h)); grabado del diamante (4990 -> 4993, 58851, el anillo del conyuge (h)) y Love Call (6421 公式 18, 24250 / 948) |
| Emotes | emotion.l / 3001, 3011 (Alt+N; Alt+1..0) | 表情卡 (64 objetos), othericon.xml | — | **hecho** |
| Minijuegos | game01..04.l / 1011, 1101, 9011, 8001 | — | — | **no se abre en MAO**: el panel 12232 de amigos no tiene pestaña y ningun objeto [GAME] los habilita (re/notas_minijuegos_robot.md) |
| Asistente automatico (robot) | robot.l / 14200 (Alt+R, Alt+D), game.so, autosupply.so | — | — | **hecho** en el cliente (combate, ayuda, volver a la ciudad, historial); el paseo por los NPC de la ciudad: el tipo de NPC sale de su guion (OPEN_SHOP / OPEN_REPAIR / OPEN_BANK), repara, vende o guarda el botin de la lista, compra hasta N y vuelve con el Mark Teleport Scroll (server/robot.py, robot_npc) |
| Equipo (party) | group.l / 35200, 59680 | — | — | **hecho** |
| Misiones, etapas, mapas paralelos | quest.l, mapselect.l | quest.xml, stage.xml, mapselect.xml | — | **hecho** |
| Habilidades (clases, 2nd job, pasivas, SP) | skills.l | skill.xml, magic.xml | SETJOB 110, OPEN_JOBEXP_STATION 116 | **hecho** |
| Objetos, fashion, monturas, pociones | item.l, charinfo.l, quickcmd.l | item.xml, doll.xml, chardef.xml | — | **hecho** |
| Bolsas de ropa PD / PD 2 | item.l / 50004, 50006 | 紙娃娃; llaves PD Expansion (道具格鑰匙 d1=2) | — | **hecho** |

## Item Mall (hecho)

Lo que hace el exe con la lista del servidor (FUN_005d3f20 / FUN_005d4580 / CWndMallList FUN_00697450):

- pestanas: Recommended 0, Special 1, Luckybags 2, Pet/Mount 3, Fashion 4, la de bonus 5 (titulo string 3040
  por `__BONUS_MALL`), Favorites 8, Help 9, vidriera 10 (12417, `__NEWITEM_EXHIBIT`). Codigo de lista = base de la
  pagina (0, 10, 20, 30, 40, 60; 70 favoritos; 100 vidriera) + subpagina. Titulos de subpagina: strings 857/858/860,
  3239/2487/2488/3240/3241/3242, 2490..2493/3626/4010, 3243..3247/2494, 1945/1946/861.
- codigo 0: marca 1 (最新商品), del id mas alto al mas bajo, sin la categoria 60 ni los ids 3901..3916; codigo 2:
  marcas 0x40 (限時特賣) / 0x80 (限時搶購); el resto por categoria ordenada por 排序. Hot Sale (codigo 1): el exe
  busca la categoria 1 que no existe; mostramos la marca 2 (熱賣商品) (h).
- registro por id: item, marcas, 排序, categoria, cantidad, precio, precio especial, minutos de validez, 下架時間
  'YYMMDDHHMM', lo que queda de los limitados.
- celda: nombre (con "(cant)" si se apila), precio ("Bonus:" 3321 en la 60, "For display" 3070 en la 100),
  "Special:" 842, "Time:" 843 con dias/horas/minutos (629..631) y New!!! 873 / Hot seller! 874 / Limited time
  sale! 1949 / Limited buying! 1950.
- Fashion y la vidriera usan el probador (12601/12602/12610); Try solo si el sexo del objeto es el del personaje
  (mallfittingchecksex).

En REMAO: lo comprado va al Mall Inventory (12541) y se saca a una casilla vacia (1989) o a la primera libre
(1988); cada 100 AG gastados dan un "1 Bonus Point" (18600, su descripcion), que al usarse (使用公式 44) suma
puntos de bonus (3207) para la pestana de bonus (3249 sin puntos); regalar pide nivel 35 (3141), un nombre que
exista (927) y llega al Mall Inventory del otro con "Gift from %s" (928), conectado o no; favoritos hasta 100;
lo que tiene 有效期限 + 立即計時 vence desde la compra ("Expires in %s" 633) y desaparece de la bolsa, el
equipo o el Mall Inventory. (h) Lo de 限時 con el 下架時間 pasado (todo, la data es de 2022) se sigue vendiendo
como normal (regla `mall_vencidos`).

## Comercio (hecho)

trade.l + strings 337..418: invitar (boton 50025 de la mochila, Alt+T, o el menu del jugador) -> 3074 con 370; 51001
con lo del otro arriba (51350.., 51010) y lo propio abajo (51300.., 51009 / 51008 -> 3131); 51005 confirma, 51007
sella cuando los dos confirmaron (la luz 51002 pasa de 50009 a 50010), 51006 cancela (372). Hasta 10 objetos
(2546); si no entra, 377; 418 al terminar. (h) Cualquier cambio apaga las dos confirmaciones y al sellar se revisa
que lo puesto siga igual en la mochila. Cambiar de mapa o desconectarse corta el comercio.

## Deposito (hecho)

Lo del exe (FUN_006336f0 / FUN_006337e0 y los paquetes 56 / 57 / 47 / 22): 150 casillas, 25 siempre y 5 tramos de
25 que se abren de a una con las llaves de 動態資料1 = 1 (tramo = 動態資料2; las cerradas con el icono 50070 + tramo);
la plata es la casilla 0 (50021 guarda, 52003 saca, ventana 2880); arrastrar entre la mochila y el deposito,
mover y partir adentro, clic derecho guarda / saca rapido, el tacho 52001 tira. El deposito es del personaje
(los tramos abiertos vienen en el paquete del personaje). Falta: las 6 cajas de alquiler (867: ninguna llave
de caja en item.xml) y el deposito del gremio (op 90, 685 "Guild Warehouse").

## Canjes de fichas (hecho)

word.xml por grupo (EVENT_ACT_OPEN_WORD) con el DEFINE del xml: 集字方式 指定 0 / 任意不重複 1 / 任意可重複 2 /
指定數量 3 / 功勳兌換 4. Cuantas veces se puede (FUN_00562aa0): 0 una de cada word1..word[集字數量]; 1 fichas
distintas del grupo; 2 fichas cualesquiera del grupo (字卡 con 動態資料1 = 字卡類別, 動態資料2 = grupo); 3
`集字數量` de word1; 4 creditos de guerra. La lista 2485 (premio, cuantos da, "Qty:" 712), "Show only exchangeable
prizes", la confirmacion 2495 y un op 308 (canje, cantidad) por premio; el tooltip con "Required:" 2532 y las
fichas en blanco / rojo, el 說明, "Requires [%s]%d" 2702 o "Requires %d credits" 2703.

## Logros (hecho; las notas del exe en re/notas_logros.md)

achievement.xml: 主類別 / 次類別 / 難度, hasta 4 reglas (todas), bonos 附加能力1..5, 稱號, 獎賞道具編號. Hecho: las
reglas que se pueden medir (matar N de un monstruo, botin, usar un objeto, buffs recibidos, morir por un monstruo,
comprar a un NPC, pasar una etapa por dificultad, nivel, plata, stats, habilidades aprendidas / a nivel 10, sentado,
logros compuestos) y SETACHIEVEMENT 108 / 119; el aviso 2957 y las ventanas 60100..60106; los bonos se suman a la
ficha (h: todos; el exe habla de "equipar" logros, 2958). Falta: la ventana 60001, elegir titulo (60122), los
premios del tasador (GETACHREWARD 109, 3495) y las reglas de sistemas que no hay (mascotas, casamiento, campos de
batalla, alquimia, refuerzo).

Ventana 60001 (lo del exe): 18 categorias (三 por 主類別; 次類別 -> boton), del id mas alto al mas bajo; 顯示 是 se ve si
su 完成成就編號顯示 esta cumplido (y 關閉此成就 solo cumplido), 完成後顯示 solo cumplido, 否 nunca (tampoco avisa);
medalla 60030 + 5*難度 + progreso/25; el premio en gris / verde / rojo (sin cobrar: lo da el tasador, GETACHREWARD
109, 3465); estadisticas (60128). Los bonos 附加能力 valen siempre (no hay "equipar": dragach / dropach no estan en
el exe). Titulo: el 稱號 de un logro cumplido (60122, desde la ficha) va bajo el nombre (Set ITF "Word Info").

## Amigos y correo (hecho; re/notas_amigos_correo.md)

Amigos hasta 300, invitar por nombre o con el cursor, aceptar / rechazar, borrar (a los dos), estados 301..310,
Online / Offline, bono de botin por amigos conectados (5 / 10 / 20 / 30 -> +5 / 11 / 18 / 20 %). Lista negra hasta
100 en el servidor: bloquea susurros, chat (lo filtra el cliente), invitaciones y correo (220). Susurro: 178 / 179
/ 180 (/w Nombre texto). Correo sin adjuntos: 100 de plata por copia, 217..222, buzon de 100 (h), avisa los no
leidos (3351) al entrar y al llegar.

## Fabricacion y recoleccion (hecho; re/notas_crafting.md)

Fabricacion: Alt+O, recetas aprendidas con el 配方 (動態資料1 = make.xml), 等級1 = nivel del personaje, cola del
cliente (un 0x36 por unidad), 製作時間, 成功機率, 製作數量 o una tirada de drop.xml (參考掉寶), 額外製作 (h: un objeto mas),
386 / 387 / 388 / 2909. Recoleccion: los 物產 del .mpc son entidades 'recurso' con su dibujo (sprite_id de
material.xml); 採集時間, un objeto por los pesos 機率NN contra 不產機率, 開採上限 veces y vuelve a los 重置時間 s.

## Emotes (hecho; re/notas_oro_pd_emotes.md)

12 gratis (Help..Lol) y los de las tarjetas 表情卡 (動態資料1 = i -> emote 12+i; 920 / 921). e < 34: icono 4012+T[e]
(othericon.xml -> emot/emNNN), sobre la cabeza emNNN_k con NNN = 12+T[e] durante 360 ticks (6 s), sonido g/b(T+17).ogg;
las de Mao Gu (dibujo 549..) van en emot/phiz/NNN. Barra de 10 casillas (57101..) con Alt+1..Alt+0 (lo dice el dibujo
w057_07 / w057_08), arrastrar de la lista 3017 la pone, soltarla afuera la borra.

## Gold coin exchange (hecho; re/notas_oro_pd_emotes.md)

Ventas de plata por AG de la cuenta (100.000..100.000.000 de plata, 50..10.000 AG; 3110 / 3111), 24 h, boveda con 2 %
de almacenaje, tope de 10 entre ventas y boveda (3116 / 3121), no se compra lo propio (3124). Mercado ordenado por
plata / AG / relacion en el servidor (20 por pagina, 20 paginas); mis ventas ordenadas en el cliente.

## Bolsas de ropa (hecho)

PD 150 casillas siempre abiertas, PD 2 100 casillas en 4 tramos de 25 (cada llave PD Expansion abre una del tramo de
動態資料2; h: los tramos en orden). Solo 紙娃娃 (2020 / 1990). Se arrastra entre pestanas, clic se pone la ropa (lo
puesto vuelve a la casilla si es ropa), vence como en la mochila.

## Gremios (hecho; re/notas_gremio.md)

Crear (accion 34 -> 674: nivel > 20, Magic Crystal 6828, 50.000; 683 / 654 / 655 / 656), invitar por nombre (643, 24 h
de espera tras salir o ser echado, h), echar / salir / ascender / bajar / traspasar / disolver (672-678, 653, 658,
659, 662, cupos h: 1 vice y 3 cuadros, mas con 6017 / 6018 -> 2460), permisos editables (bits 1 / 2 / 4) y los altos
por rango (h), nombres de rango, boletin (1826), emblemas 1..12, lista de miembros con las tres vistas (clase / rango,
contribucion / ratio, ultima conexion) y el orden, conectado / desconectado (2481 / 2482), canal [Guild] (199, 554;
/g texto), el nombre del gremio en la placa (13009, Set ITF "Word Info" = Name+Title+League), donaciones de
guild_contrib (fama por unidad -> reputacion y contribucion, 1761), subir de nivel (accion 77 tras 44 / 45 / 46: 社團
de level.xml, la plata de FUN_005f8f00 y Magic Crystal x (nivel + 1); hasta 16; h: +1 SP por nivel), habilidades de
gremio (h: las sube el presidente con SP; 6033 / 6034 rebajan las tiendas NPC). Falta: deposito del gremio
(BANK_TYPE_GUILD: ningun guion lo abre, los 126 OPEN_BANK son [0]), misterios (57900), territorios, registro (58830)
y el logo propio (PNG).

## Mascotas (hecho lo basico; re/notas_mascotas.md)

La mascota es el objeto 寵物 (動態資料1 = pet.xml) y lleva sus datos (nivel, EXP, HP, saciedad, intimidad, potencial,
nombre, modo, skills). Se saca soltandola en la formacion 43000 (Alt+P; la casilla 12 es el dueño; 974, 2324, 1829) o
con clic (h: a la primera casilla libre); clic derecho / comando 7 la retira. Controlables: 1 + las pasivas 公式 28. En el
mapa sigue al dueño en su casilla y pelea segun el modo (Aggro 15 / Support 0 / Safe -1; 608 / 609 / 942) con el golpe
y las skills 技能1-4 de ataque que esten activadas (h: las de apoyo no). EXP: la del dueño por muerte (+ pasivas 公式 27,
repartida en modo 1), no pasa el nivel del dueño (2397) ni sin saciedad (1832); tabla 寵物A; a 升階等級 cambia de forma
(升階變化1-3: el mayor 升階變化機率 que no pase el potencial; 3440 / 3441). Stats (h): la curva petattrib.xml del tipo y
nivel mas un plus de la forma (entre el valor de pet.xml y su 上限). Saciedad -1 cada 2 min (h), comida del NPC (accion
79, 58600; precio de FUN_0063f1c0: (100 - saciedad) x 10 x (1 + nivel / 10)) o 使用公式 4; intimidad con 使用公式 5. Muere (604, -10 de intimidad h) y la revive el NPC (accion 46,
2963, precio por nivel de la tabla del exe; con intimidad < 40 puede escaparse: 960, h 30 %). Sacada no se tira, vende,
comercia ni guarda (615-618). Marcos 40000, detalles 880 (nombre, stats, skills, modo), menu 927.
Falta: crianza / fusion, renacer (68102), secretos (68150 / 68180), gemas de EXP (使用公式 6), evolucion con objeto
(使用公式 3), equipo de mascota, formaciones (pet_array) y la pregunta de crianza (petaspect).

## Libro de BOSS (hecho; re/notas_bosskill.md)

La lista son los 641 王 de monster.xml (el cliente la arma; los 3 de npc.xml no estan porque no son monstruos aca). El
servidor cuenta las muertes de cada jefe por dificultad (Normal / Advanced / Excellent = la dificultad de la corrida; 0
fuera de las etapas) para cada uno de los que cobran la muerte, y las manda (S->C 322). Premio (2455): 9 / 99 / 999
muertes, 5 / 10 / 15 % menos dano de ese jefe y mas dano contra el. 47000 muestra 一般掉寶 / 特殊掉寶1 / 特殊掉寶2 como
Easy / Medium / Hard; por sus tooltips ("[extra]"), en una corrida Advanced / Excellent se tira ademas la tabla
especial (antes: un multiplicador inventado).

## Refuerzo +N (hecho; re/notas_reforzar.md)

Piedra 強化道具 (clic) y despues el equipo (modo 14): tasa (S->C 401, 736 / 3814), confirmacion 23600, resultado 1613 /
1614 / 2519, anuncios 3431-3434. Categorias 2-17, 25, 52-56 (item2.xml). Piedras normales: equipo de nivel <= 物品等級 + 9
(2166) hasta +10; Stellar / Celestial / Ethereal de +10 a +15 / +20 / +25 (3833); los stats con la formula del tooltip del
cliente (FUN_0060ca20). Desde el 4.o refuerzo puede fallar y el equipo desaparece (descripcion de 3866). Lo unico que no
esta en el cliente: la tasa desde +4 y el costo desde +10 (reglas refuerzo_prob / refuerzo_costo; h: la curva de las
gemas del cliente y 0). El brillo del +N no se ve en MAO (effectpoint2.xml solo tiene las carpetas de armas de AO; ver re/notas_verdes.md B.5).

Reparar: el cliente tiene la ventana y la formula del costo, pero el desgaste (cuando baja el 耐久) lo decide el servidor
original y no esta en ningun archivo: por eso todavia no hay durabilidad ni reparacion. La herencia (accion 131) no la usa
ningun guion.

## Gemas (hecho)

Gema sobre el equipo (cursor), confirmacion 23600 con 735 y la probabilidad de la tabla fija del cliente segun las gemas
ya puestas (100, 100, 100, 90 ... 20), 1608 / 1604 / 1607 / 1610 / 825; huecos por 顏色 (黃 10, 藍 6, otro 3). Lo que suma:
jeweleffect.xml (影響武器 las armas, 影響裝備2..9 la categoria 2..9, 影響盾 escudo y 法器; hasta tres estadisticas) con el
valor del mismo campo de la gema (Ruby Shard: 火焰攻擊 40 en el arma, 體質 en la armadura, 火抗 en el escudo); el 直接傷害 y
el ataque elemental de las gemas (y de los buffs) tambien entran en el golpe normal; 經驗加倍 / 技能經驗加倍 / 掉寶加倍 = +N %.
Gem Remover (使用公式 39, 59801): la gema desaparece. h: si falla, la gema se pierde.

## Descomponer (hecho)

57700 Break down (Alt+X): equipo azul o amarillo con 分解對應 (2459 / 2458), 57730 confirma, se tira la tabla de drop.xml
de 分解對應 y los resultados quedan en las 5 casillas hasta "Get them all".

## Atributos verdes (hecho; ver docs/re/notas_verdes.md)

Hasta 5 [tipo, valor] por objeto (categorias 2-17, 24, 25, 52-56 sin 無組合變化). Cuantos: serv_drop adv_probk /
adv_factor (el del monstruo en el drop, el del martillo en el recast), x (100 + 綠字率) %. Cuales y cuanto: adv.xml, fila
(parte de la tabla del cliente @0x849dd0, siempre 輕 en las armaduras; indice parte*62 + nivel/5 + 1 = fila del multiplo de
5 siguiente), el nivel del monstruo en el drop y 物品等級 en el recast; x1.2 el maximo con 動態資料2 = 1. Suman a la ficha
(HP, MP, ataque, defensas, elementos, resistencias, velocidad y velocidad de ataque %, 直接傷害, 格擋, EXP / EXP de
habilidad / botin / 綠字率 %). Recast con 重鑄道具 (57600; 2358 / 2359 / 2705), Green Purifier (使用公式 22, 57650) y la
fusion (57703): azul o amarillo de la misma categoria y color (2458 / 2375 / 2372-2374), confirmacion 57720 con 2522 y
2523 / 2524 segun la vista previa del cliente; el secundario se destruye y el principal se queda con los verdes del
secundario que superan a los suyos y los tipos nuevos si tiene menos de 5.
h: el tipo se elige parejo entre las columnas de la fila y el valor parejo en [下限, 上限]; el 耐久 (43) no hace nada (no
hay durabilidad). No hechos: el catalizador de la fusion (57712: que el secundario reciba verdes nuevos y el +N pase al
principal, lo dicen los textos pero no cuanto) y la fusion de mascotas.

## Nucleos estelares (hecho; ver docs/re/notas_estrellas.md)

Ventana 70010 (Alt+Y / 70001; aviso 70005 cuando el nivel abre una casilla). Import 'estrellas': star_client.xml leido del
.pak (el corpus perdio las filas 1..27) y star_serv.xml. Adivinar I..V con plata (las 7 loterias de star_serv con sus
probabilidades), AG Draw (25 AG, loteria 101), zona temporal de 20, almacen de 10, astrolabio de 8 casillas que se abren
por nivel (1/20/50/80/110/140/170/200) y suman sus stats a la ficha (no dos del mismo nombre: 3968), convertir a poder
(轉化獲得; los fragmentos al contador), subir de nivel con el 升級所需 de la fila siguiente (3967), bingo 3x3 con AG Bingo
(3 AG) y los premios por lineas (星力 / IV extra), canje (20 fragmentos -> Perfecto, dos Perfectos Lv5 -> dios;
confirmacion 70066 con 3952, 3965). Protocolo como el original: 0x16 [109][b], 0x14D, 0x14E -> 'estrellas' (= 395).
h (reglas estrellas_falla_vuelve, estrellas_extra_gratis): 上升機率 = pasar al romano siguiente y si no volver a I; las
extra IV / V usan el boton sin estar en ese nivel pagando su precio (V: loteria 102); la AG Draw da una V extra con su
上升機率; el bingo son 9 cartas del tarot, se abre la de la carta que sale; Receive cobra cada premio una vez por tablero;
Reset gratis; la auto-adivinacion tira de una vez.

## Puesto personal (hecho; ver docs/re/notas_tienda.md)

Boton 50026 de la mochila -> 3081 "Set up a stall": lista de venta (arrastrar de la mochila; precio 3711 o precio y
cantidad 3721) y de compra (3771 / 3773, hasta 200), 5 ranuras + la tarjeta (Puka +5, plata +15, oro +25; las filas sin
tarjeta con 50007; 924 / 885-888), Hawk (3091, o 3785 de 3 renglones con la de oro), montar (13755; 340, 396, 625, 2582,
2583, 619) y cerrar (3751, 341). Los demas ven el cartel de la tarjeta (3648 / 3776 / 3779 / 3782) con el boton que abre
13551 "Personal store": clic alterna 0 / 1, Quantity 13564, total, plata, 13591 / 13601 confirman (338, 343, 766, 378,
380, 1997); comprar / vender cierra el visor. Con el puesto abierto: 376, 895. Tarjetas: el 紅包 da el objeto escondido
(6542-6553) que queda en la casilla 0x125 (883 si no es mejor). Mercado: mapa 446; LEAVE_MARKET 83 vuelve adonde estaba.
h (reglas puesto_inmovil, puesto_distancia): el que monta no camina; distancia minima entre puestos (0 = sin); 2689 hace
falta lugar para lo que se pide; se cierra al cambiar de mapa o salir y cuando no queda nada (2690); sin impuesto; a
igual nivel de tarjeta se queda la que dura mas. Comparador 57501 "Parity" (solo del cliente): Join price comparison, Sort
(2280-2283), Go to (2284 / 2270).

## Cherubian Academy: preguntas (hecho; ver docs/re/notas_preguntas.md)

Alt+J o la bombilla 61396 -> 61398. **Opcion multiple** (61406 -> 61230; MAO no tiene modo practica: 3835): el servidor
gira la ruleta (16 casillas, 61244..61259) y manda la pregunta con las opciones mezcladas; 10 s y la respuesta 100 al
agotarse; cada respuesta cuesta plata (3605) salvo con "Pick one of two" (3 AG) o "Percentage" (1 AG); "Will be in" (5 AG)
la da por buena; World points (+1 cuando alguien acierta seguido; las casillas x2, /2 y reparto); racha y los estados
3929-3938 (10..500 seguidas, 2 h) que canjea el Angel del mapa 173; ranking del dia y jugadores; premios 61341 (Add points
100 AG +20 %, EXP o EXP de habilidad). **Verdadero / Falso**: el horario de server__questioncontrol (18:54 inscripcion 5 min,
19:00; fines de semana tambien 10:00), aviso 61352 (3627 / 3628 / 3629), nivel 20-150 (3524), 10.000 de plata (3523) y al
mapa 173, 30 preguntas de 10 s (O / X, must-win y cambiar 5 AG), bono por gente (人數加成), liquidacion 61370 (Add points
50 AG +20 %), salida con la accion 121. GM: /tf [min], /tf ya.
h (reglas qa_puntos 10, qa_costo 100, qa_exp 5, qa_exp_hab 1 (x nivel por punto), tf_exp 50, tf_exp_hab 10 (x nivel por
acierto), tf_funcion_ag 5, tf_preguntas 30): la casilla de la ruleta al azar, el bono de racha del T/F = la racha maxima
en % (el ejemplo de 61370), la nota 0-4 por aciertos y que la inscripcion lleve al mapa 173.

## Sonidos de combate (hecho)

chardef.xml <右手 號碼 攻擊音效1 擊中音效1> -> sound/<punch|dagger|sword|axe|hammer|spear|staff|bigsword|bigaxe|bighammer|bow|catapult>
_attack(2) / _hit(2) / _critical (FUN_0043b510); miss.wav al errar; el quejido g001-g004 / b001-b004 al recibir;
monster.xml snd_atk al atacar y snd_die al morir; SHOW_PIC_SP tipo 4 quest1 / quest2 y tipo 7 go1 / go2.



## Sets de equipo y durabilidad (conjuntos.py, durabilidad.py)

- **Sets** (itemset.xml, 470 filas en update22): las piezas y los bonos 兩樣..九樣 son ids de item.xml; los bonos son los
  objetos "Set effect:" (stats planas y, en 224, un 常駐法術 con 觸發方式 / 施展機率 / 最短觸發間隔). La cuenta de piezas es la
  del tooltip del cliente: una pieza rota no cuenta, los dos accesorios valen uno, dos armas iguales una. El tooltip
  muestra 1600 "nombre ( n / total )", las piezas puestas en amarillo y "N Pieces bonus:" en naranja si vale.
- **Disparadores del equipo** (item.xml, ~4400 objetos): 攻擊觸發, 普攻觸發, 受擊觸發, 物理 / 法術技能觸發, 爆擊觸發, 閃躲 /
  格擋觸發 (h: el fallo del atacante), 目標死亡觸發... lanzan el 常駐法術 con 施展機率 %; los 使用裝備觸發 con hechizo
  permanente (持續時間 -1) valen mientras se lleva puesto.
- **Durabilidad**: maximo = 耐久 + el verde 43 (si la base no es 0); tooltip 2269, tinte del icono (rojo 0, amarillo <= 9 %).
  El desgaste no esta en el cliente: reglas (h) dur_arma_cada / dur_armadura_cada (golpes), dur_muerte_pct (al morir;
  3326 Cupid's Guardian lo evita), dur_rota_sin_stats. Reparar (accion 28, ventana 2900): coste max(1, trunc((max - act)
  / base x precio x 0.1)); los cupones 59000.. no estan.
- **持續時間** (item.xml time): el objeto vence a los N minutos de obtenerlo (h, notas §3.3), tambien los marcadores ocultos.

## Mascotas avanzadas (mascotas.py, mascotas_avanzado.py, formaciones.py)

- **Gema de EXP** (使用公式 6): se equipa en la mascota (42023), guarda un d2 % extra de su EXP hasta d1 (925); 926 + 938 la
  saca llena (945 si no; regla mascota_gema_llena) con -10 de intimidad (h); la gema llena o la esencia (28: d2 % de la EXP
  del nivel d1) se usan en una mascota o en uno mismo (58800 Role / Skill) y ponen el buff de digestion (4960-4969); el
  digestivo (29) lo saca.
- **Evolucion**: con el objeto de 使用公式 3 (d1 = etapa actual, d2 = reencarnaciones) al llegar a 升階等級 (regla
  mascota_evo_auto = 0: no es automatica). Sopa (33): la tabla del cliente [100..30][potencial / 10] (59401).
- **Fusion** (57703): dos mascotas guardadas; la secundaria (融合HP != -1) se va y suma sus 融合* a la principal (tope por
  rareza 3/3/6/10/8/10/10); Pet Juice duplica lo que pasa (h: mascota_fus_pot / mascota_fus_exp). Mantequilla (34, 59410)
  quita una secundaria.
- **Reencarnacion** (jalea 18, 68102): pociones (52) con la tabla de probabilidad del cliente; con >= 100 de energia vuelve
  a nivel 1 y abre una casilla de secreto (h: conserva renacer_pot % del potencial). **Secretos** (寵物奧義, 68150 / 68180).
  **Crianza** (幻獸培養皿, 61646): la mascota se invierte como energia (培育點數 + 0.2 x las secundarias), tiempo (h)
  crianza_seg_por_punto, lagrimas (51) y despertar con el drop d1.
- **Formaciones** (pet_array.xml, 61534 / 61524): magic1 sobre las mascotas mientras esta activa y magic2 cumplida (h).
- **Auto-PB** (43057, local) y **Pet Breeding** (公式 32, 只有寵物): (h) d1 % de las stats de la mascota al dueño.

## Diario de amor y boda (amor.py)

- Pestaña 59825 de amigos, hasta 5 amantes, nivel 1..9 contra 愛情 de level.xml con los objetos 4982..4989; C->S 0x52
  (invitar, aceptar, subir, romper, proponer, aceptar la propuesta); accion 58 del guion (boda, divorcio con 4948,
  repetir); condiciones 35 / 68 / 69; canal Lover; los anillos 限定結婚 solo casados.
- (h): el favor por monstruo matado con el amante en el equipo (amor_pts_muerte, tope amor_tope_dia); -20 cada 2 dias sin
  sumar (texto 3047 del cliente); la boda gasta 4993 y 4994.

## Angel Baby (robot.js)

- Bot del cliente como en MAO (los guiones game.so / autosupply.so manejan al personaje con las acciones normales): Combat
  (autoataque en un radio desde el centro, magias de apertura / normal / SP / area, reservar MP, revivir en la ciudad, no
  atacar jefes), Aid (auxiliares propios, seguir, curar compañeros, recoger la mascota), Supply (volver con el objeto de
  teletransporte sin pociones, con el equipo roto o con la mochila llena), Course (historial). 3 perfiles en el navegador.
- La barra de atajos tiene 2 paginas (33501, QUICK_COMMAND_PAGE): las teclas usan la que se ve.
