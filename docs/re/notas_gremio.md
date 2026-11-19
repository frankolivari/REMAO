# MAO: Sistema de Gremio (cliente)

Fuentes: `decomp.c`, `guild.txt`, `bank.txt`, `ui_v3.json`, `content.db` (textos y guiones), `corpus/content.db` (guild_contrib y setting__level).
Convenciones:
- Los offsets de paquete cuentan desde el inicio del cuerpo, con el opcode u16 en +0.
- Las cadenas son de tamaño fijo y terminan en NUL.
- `G` = objeto `DAT_00927030`.
- [INF] marca una inferencia.

## 1. Estado en el cliente

**Datos del gremio.** Viven en `G+0x19345`, un bloque de 0x1e2 bytes que se copia tal cual desde S→C 86:

| Offset | Contenido |
|---|---|
| +0x00 | id del gremio (0 = sin gremio; lo usa `game.inguild`) |
| +0x04 | reputación (exp) |
| +0x08 | nº de miembros |
| +0x0c | nombre[17] |
| +0x1d | fundador[17] |
| +0x2e | nombres de rango, 4×[17]. Si vienen vacíos se usan 666 "President", 667 "Vice president", 668 "Cadre", 669 "Member" |
| +0x72 | permisos u32, 4 entradas (una por rango) |
| +0x82 | u32 sin identificar |
| +0x86 | logo (0 = PNG propio; 1..12 = icono 800+logo) |
| +0x8a | nivel |
| +0x8e | puntos de habilidad (SP) |
| +0x92 | SP extra / orbes |
| +0x96 | ranura activa [8] |
| +0x9e | skills u32[80]. Las entradas [30..37] son las 8 ranuras de "Mysteries" |

**Otros datos:**
- Lista de miembros: mapa en `G+0x195bc`.
- Boletín: `G+0x195dc`, char[512].
- Mi id de personaje: `G+0x1a5c8`.

**Rangos.** 0 CHIEF, 1 VICECHIEF, 2 OFFICER, 3 MEMBER.

**Permisos** (constantes de guild.txt):

| Valor | Permiso |
|---|---|
| 1 | WITHDRAW_ITEM |
| 2 | WITHDRAW_MONEY |
| 0x10000 | INVITE |
| 0x20000 | KICK |
| 0x40000 | PROMOTE |
| 0x80000 | DEMOTE |
| 0x100000 | ABDICATE |
| 0x200000 | DISMISS |
| 0x400000 | SET_RANK_NAME |
| 0x800000 | CHANGE_PERM |
| 0x1000000 | UPDATE_BULLETIN |
| 0x2000000 | UPDATE_LOGO |

**`isallowguild(p)`** (`0x519a40`):
- Comprueba `perm[miRango] & p`. INVITE es un caso especial: se mapea al bit 4 de la máscara.
- Además aplica reglas sobre el miembro seleccionado:
  - KICK: no se puede expulsar a uno mismo.
  - PROMOTE: no si el objetivo tiene rango < 2.
  - DEMOTE: no si el objetivo es rango 0 o 3.
  - ABDICATE: no si el objetivo es rango 0.
- [INF] Los bits altos los fija el servidor según el rango. Solo los bits 1, 2 y 4 son editables.

**`changeguildperm(rango, k, on)`** (`0x519de0`):
- k vale 1, 2 o 3 y se corresponde con los bits 1, 2 y 4.
- Envía CHANGE_PERM.
- En la UI son las casillas 602-609 y 56011-56014, con appdata = rango×10+k. Las columnas son Invite / Bank / Silver.

## 2. Ventanas

**Botón 123 "Guild [Alt+W]".** Llama a `OnCommandGuild` → `CreateGuildWnd`. Si no hay gremio, muestra la cadena 665 "Not currently a member of a guild.".

**572 "Guild"**: cuatro pestañas por radio.

*579 "Bulletin":*
- 583: editor de 5 líneas.
- 584: guardar.
- 610: emblema; 586 Reset (abre 799); 587 Upload.
- Datos: 654 nombre, 655 fundador, 658 "Slots" = `"%d / %d"` con miembros y **(nivel+1)×5**, 659 "Terras" = `"%d / 3"` con los territorios propios.
- 656 nivel y 657 barra de reputación. El máximo de la barra es `DAT_00a8ae98[nivel*8]`, una tabla de ejecución. [INF] Probablemente es la columna 社團 de level.xml: 0, 500, 2100, 6500, 22000, 65000, 200000, 580000, 1.85M, 5.66M, 16.88M, 49.95M, 100M, 300M, 500M, 800M.
- 598-601: nombres de rango (límite de 12 caracteres).
- Casillas de permisos.

*581 "Members":*
- 621: lista con 4 columnas y 16 filas.
- Botones:
  - 624 Invite (abre 632)
  - 631 click-invite (modo de cursor 27)
  - 625 Kick (abre 637)
  - 626 Promote
  - 627 Demote
  - 628 Abdicate (abre 641)
  - 629 renunciar a un territorio (abre 57800)
  - 630 Leave/Disband (abre 647)
  - 56015 Log (abre 58830)
  - 56003 cambiar vista
- Se piden datos con `GET_*`, con un intervalo mínimo de 30 s (`QUERY_GUILD_INTERVAL`).

*693 "Rep":*
- 56007-9: enemigos matados, búnkeres destruidos y honores (campos de jugador `+0x3a68`, `+0x3a6c` y `+0x3a5c`).
- 695: lista de donaciones.
- 697 "Show only donatable", 698/699 cantidad, 701 "Available rep", 702 confirmar (abre 703), 708 "Own contribution".

*51500 "Skills":* rejilla de 4 columnas × 8 filas.
- Columna 1 (Community): bases 6011, 6013, 6015, 6017, 6019.
- Columna 2 (Member): 6027-6035, de dos en dos.
- Columna 3 (President): 6043-6051.
- Columna 4 (Mysteries): ranuras 51571-51578.
- Orbes 51800-51809: hay (nivel+1)/2 utilizables y se encienden si su índice es menor que SP extra.
- 51508 abre 57900 "Guild Secret Skills".

**Diálogos auxiliares:**
- 674 "Create a guild": 676 fundador = nombre del jugador, 678 nombre (límite 12), 680 "Default" (abre 799), 681 emblema.
- 799: selector de 12 emblemas (801-812), rejilla de 4 columnas con paso de 54 px.
- 650: aviso de invitación.
- 686: menú de miembro (Whisper/Team/Add friend). Solo aparece si el miembro está en línea y no es uno mismo (`getguildoptionname`, `0x519930`).

**Columnas de la lista de miembros** (`FUN_0063be90`). Lv | Nombre | col2 | col3, según `GUILD_SHOW_TYPE`:

| Vista | col2 | col3 | Cabeceras |
|---|---|---|---|
| 0 | clase | nombre de rango | 2159/2160 "Class" |
| 1 | contribución | ratio de recompensa | 2161 "Contribute", 2162 "Reward ratio" |
| 2 | vacía | última conexión | 2471 "Last online" |

- Última conexión: 2472 "Online"; menos de 3600 s → 2473 "1h ago"; menos de 86400 → 2474 (horas); menos de 30 días → 2475 (días); menos de 360 días → 2476 (Δ/1036800); si no, 2477 "Inactive".
- Ratio = base por rango (40/30/20/10) + bonus. Para el bonus, p = (miembros con más contribución) / nºmiembros. Si p ≤ 0,1 → +60, si p ≤ 0,2 → +54, y así sucesivamente hasta p ≤ 1,0 → +6.
- Ordenación: `GUILD_SORT_KIND` 0-3, con +10 en la vista 1 y +100 en la vista 2.

## 3. Paquetes C→S

**0x41 Crear** (0x17 bytes): {nombre[17]@2, u32 logo@0x13}. Lo envía `createguild` (`0x51b2f0`) después de comprobar:
- que no se esté ya en un gremio (2344 "You already belong to a guild.");
- que el nombre mida entre 1 y 16 bytes y pase los filtros de caracteres y de palabras prohibidas (`FUN_006561d0` y `FUN_00656410`). Si no, sale la 654 "Please enter a guild name within six characters…".

Después cierra la ventana 674.

**0x42 Invitar** (0x13 bytes): {nombre[17]@2}. Se envía desde:
- el popup 632;
- el modo de cursor 27 (`0x54ea40`, caso 0x1b);
- el menú de chat `OnClickChatOptionGuild`.

**0x43 Comando de gremio** (0x17 bytes + texto): {u8 evento@6, u32 a@0xb, u32 b@0xf, char texto[]@0x17}. Lo emite `guildcommand` (`0x519580` → `0x5d3840`). Los bytes @2-5, @7-0xa y @0x13-0x16 no se usan.

| Evento | Nombre | a | b | Texto |
|---|---|---|---|---|
| 1 | JOIN | 0 | 1 = acepta / 0 = rechaza | |
| 2 | KICK | idMiembro | | |
| 3 | LEAVE | | | |
| 4 | PROMOTE | idMiembro | | |
| 5 | DEMOTE | idMiembro | | |
| 6 | ABDICATE | idMiembro | | |
| 7 | DISMISS | | | |
| 8 | CHANGE_PERM | rango | máscara | |
| 9 | SET_RANK_NAME | rango [INF] | | nombre |
| 10 | UPDATE_BULLETIN | | | texto de hasta 511 bytes (si no, 1826 "Announcement length exceeds the upper limit."). También se copia en local |
| 11 / 12 / 13 | GET_BULLETIN / GET_GUILDDATA / GET_MEMBERS | | | |
| 14 | GIVEUP_REGION | | | |
| 17 | UPDATE_LOGO | 0 | idxLogo | |
| 33 | GIVEUP_OCCUPY | 0 | idTerritorio | |
| 36 | CLAIMLOG | offset | 22 | |

- Al salir, el líder envía DISMISS en lugar de LEAVE. Las cadenas son 647/648 "Are you sure you want to leave/dissolve…" y 670/671.

**0x4B Donar** (`guildcontrib`, `0x5d6630`): {u8 n@2, n×{u16 idContrib, u32 unidades}@3}, con n ≤ 100.

**0x3F Logo** (0x49 bytes): {fichero[64]@2 = `"%02d_%s_logo.png"` (servidor, nombre del gremio), u32 hwnd@0x43, u16 0@0x47}.
- Se envía desde `defaultguildlogo` solo si el logo actual es 0 (PNG propio). [INF] Retira el logo propio.
- Para subir uno nuevo, `uploadguildlogo` abre un diálogo de fichero en `save\pic`.

**Comandos genéricos (C→S 47):**
- `0x30`: subir de nivel una habilidad de gremio. a = id de habilidad.
- `0x3c`: asignar un "Mystery". a = ranura 0-7, b = id de magia. Viene de `dropskillspmagic` al arrastrar desde 57900 (iconos 58000-58039) a 51571-51578.

## 4. Paquetes S→C

**83 Resultado de crear:** {u16 código@6}.
- 0 → 686 "The guild was established successfully."
- 116 → 2399 "Failed to create guild, please try again later."
- Otro valor → cadena código+550.

**84 Evento** (`0x5a71e0`, 0x24 bytes): {u32 a@2, u32 ?@6, u8 evento@10, nombre[17]@11, u32 b@0x1c, u32 c@0x20}. Todos los mensajes van al canal de gremio.

| Evento | Efecto |
|---|---|
| 1 | 672 "%s joins the guild." |
| 2 / 3 | 674 "…was kicked out" / 673 "…left the guild". Si a es mi id: se borra el gremio y se fija `jugador+0x3b1c = ahora+86400` ([INF] espera de 24 h para volver a entrar). Si no, se quita a del mapa |
| 4 / 5 | 675 / 676. El rango del miembro a pasa a ser b |
| 6 | 677 "%s becomes the president.". a pasa a rango 0 y b a rango 1 |
| 7 | 678 "The guild was dissolved.", y se borra el gremio |
| 8 | perm[b] = c. Si b es mi rango, se activan 624 y 631 según `c&4` |
| 9 | nombreRango[a] = nombre. 679 "%s position name changed to %s." |
| 14 | 1756 "Territory-%s has been abandoned." |
| 17 | logo = b |
| 19 | reputación = c. Contribución del miembro a += b (con mínimo 0). 1761 "%s [%s] earned %d reputation for the guild!" |
| 20 | nivel = b; se refresca el almacén |
| 25 | SP = b |
| 26 | skills[b] = c (b < 80) |
| 28 | 2353 "The guild has a high online member rate! +%d reputation points." |
| 29 | SP extra = b |
| 30 | se borran skills[0..29] y SP = b |
| 31 | ranura activa [b] = 1 |
| 32 | 2531 "%s in [%s]: Added %d territory points!" |
| 33 | 2499 "Abandoned territory [%s]." |
| 34 / 35 | 2481 / 2482 "Guild member %s is online/offline." No sale si soy yo |
| 37 | 3137 "The club name is duplicated… changed the club name to "%s"." |
| 117 | 2460 "This position is filled." |
| Otro | cadena evento+550 |

Errores del servidor (cadena evento+550):

| Evento | Cadena |
|---|---|
| 100 | 650 "Insufficient permissions." |
| 101 | 651 "The target already has a guild." |
| 102 | 652 "The target has no guild." |
| 103 | 653 "Cannot be promoted to president." |
| 104 | 654 nombre inválido |
| 105 | 655 "The guild name already exists." |
| 106 | 656 "Qualifications not met." |
| 107 | 657 "System error." |
| 108 | 658 "The guild leader cannot leave the guild." |
| 109 | 659 "The president cannot be demoted…" |
| 110 | 660 "The character is not currently in the world." |
| 111 | 661 "The guild is full." |
| 112 | 662 "Members cannot be downgraded." |
| 113 | 663 "Editing is complete." |
| 114 | 664 "There are still items in the guild warehouse…" |

**Resto de opcodes:**
- **85** Boletín: {texto@6}, que se guarda en `G+0x195dc`.
- **86** Datos: {bloque de 0x1e2 bytes@6}.
- **87** Miembros: {u8 n@0xe, n×0x25@0xf}. Los bytes @2-0xd no están identificados. Cada registro:

| Offset | Contenido |
|---|---|
| +0 | u32 id |
| +4 | nombre[17] |
| +0x15 | u32 nivel |
| +0x19 | u8 clase |
| +0x1a | u8 rango |
| +0x1b | u8 en línea |
| +0x1c | u32 contribución |
| +0x20 | u8 sin identificar |
| +0x21 | u32 última conexión (unix) |

- **88** Invitación: {quienInvita[17]@6, gremio[17]@0x17}. Abre el aviso 650 con la cadena 643 "%s wants to invite you to join the guild %s" (tiempo 0x708). Si la opción "NoGuild" está activa, responde solo con 0x43 JOIN b=0.
- **91** Respuesta al logo: si el byte @0x47 no es 0, el cliente envía 0x43 evento 17 a=0 b=0 (logo propio).
- **334** Log: {u32 n@6, n×0x34@10}. Cada registro: u8 tipo, u32 hora@4, nombres@8/@0x19, u32 item@0x2c, u32 cantidad@0x30. Tipo 1 → 2693 "%2d/%2d Deposit %s"; tipo 2 → 2694 "…withdraw %s". Se pagina de 22 en 22 (2695 "Page %2d").
- **68** Cadena de objeto, tipo 6: nombre de gremio del personaje (`obj+0x2ee`).
- **4** Aparición de jugador: nombre de gremio en `+0x2ee` y logo u8@0x67 en `+0x300`. El panel del objetivo y el mapa de territorios usan el icono 800+logo o, si el logo es 0, el PNG `save\pic\NN_<gremio>_logo.png`, que se descarga con `FUN_00464060`.
- La opción `showguildname` está en `G+0x192e8 +0xf2`.
- **UpdateData2 (S→C 30) tipo 20** → `CreateRegisterGuildWnd`. [INF] Así es como la acción NPC 34 abre la ventana 674.

## 5. Creación y subida de nivel (servidor y guiones)

**Acción 34.** Aparece 23 veces, en el NPC "guild manager" (msg 5318), opción 10112 "Create a guild", y no lleva parámetros. Requisitos según el msg 15441 (los comprueba el servidor):
- nivel mayor que 20;
- 1 "Magic Crystal" (item 6828);
- 50.000 monedas.

**Acción 77.** Aparece 15 veces, tras las condiciones 44, 45 y 46 (las tres son obligatorias), con los mensajes 5296 "The guild has been upgraded!" y 5297 "not yet reached the conditions". La ayuda del nivel (`FUN_005f8f00`) muestra:
- 2466 "Upgrade conditions:"
- 2467 "Reputation: %d" = tabla[nivel]
- 2468 "Money: %d"
- item 6828 × (nivel+1), con el formato 3846 "%s : %d"
- Nivel máximo: 16 (2469 "…highest level").

Dinero por nivel, de 0 a 15 o más:

| Nivel | Dinero |
|---|---|
| 0 | 50.000 |
| 1 | 100.000 |
| 2 | 200.000 |
| 3 | 430.000 |
| 4 | 870.000 |
| 5 | 1,72M |
| 6 | 3,3M |
| 7 | 6,28M |
| 8 | 11,55M |
| 9 | 37,05M |
| 10 | 109,02M |
| 11 | 294,43M |
| 12 | 350M |
| 13 | 500M |
| 14 | 800M |
| 15 o más | 1,1G |

Si la cantidad supera 2·10⁹ se mostraría en cheques (item 10162).

La cadena 3845 "A total of %s pieces of %s are needed to upgrade…" no se referencia en el cliente. [INF] La envía el servidor por id.

**Acción 99 GIVE_GUILDEXP [rep].** Valores: 25, 100, 180, 1000 y 3000. **Acción 100 CAST_TO_GUILDMEMBER [hechizo].** Valores: 6475, 6225, 4499, 11946 y 11947. Ambas son recompensas de misión (mapas 6, 17, 44 y 108).

**Acción 103 BATTLEFIELD4_SIGN_GUILD [castillo 66/67/68, bando].** Bandos: 4 = sitiador (msg "siege party"), 3 = defensor, 999 = neutral. Aparece 37 veces.

**Acciones 50 y 61** (región / alineamiento): no aparecen en los guiones. Los eventos 23 y 24 de alineamiento no tienen manejo propio en S→C 84.

## 6. Donaciones, habilidades y almacén

**Donaciones** (`guild_contrib`, 19 filas):
- Cada fila tiene id, item, cantidad por unidad y fama por unidad:
  - 1-8: minerales 1041…1055, 50 de cada, fama 10…80
  - 9-16: hierbas 1081…1095, 50, fama 10…80
  - 17: 7422, 50, fama 50
  - 18: 6828, 1, fama 500
  - 19: 1222, 1, fama 3000
- Unidades máximas = poseídos / cantidad.
- "Available rep" = Σ unidades × fama.

**Habilidades:**
- Las de cada columna tienen 2 niveles (id e id+1).
- 6013/6014 "Bank Expansion": +5 / +10 casillas.
- 6033/6034 "Misc. Expenses Subsidy": multiplicador de precio NPC que crece con el nivel, de 0,997 a 0,90 (`FUN_00561000`).
- 6017/6018 aumentan los cupos de vicepresidente y cuadro, lo que explica el error 117.

**Almacén** (`BANK_TYPE_GUILD` = 1, título 685 "Guild Warehouse", S→C 90):
- Rejilla de 150 casillas.
- Casillas utilizables = 25 + extra. Extra = (nivel−1)×5 si nivel > 3, más 5 con la habilidad 6013 o 10 con la 6014 (`FUN_00633bc0`). El resto aparece bloqueado (icono 0xc357).
- La retirada se controla con los bits de permiso 1 y 2.

## 7. Chat

- La cadena 199 "/c$a[Guild]/c*%s>/c$a%s/c*" es el formato de la línea de gremio y la 554 "Switched to [GUILD] chat.". [INF] El canal de gremio es el 4 (554 = 550+4).
- No he localizado el código C de envío.
