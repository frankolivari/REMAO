# MAO: puesto personal (擺攤 / "sale"), visor de puestos y comparador ("cart"), lado cliente

Fuentes: `mao_luas/txt/sale.txt` e `item.txt` (CreateSaleInterface/OnOpenSaleInterface), `decomp.c` (direcciones FUN_xxxxxxxx), tabla de bindings Lua de `bao.dat` (0x845ed8..0x847218, pares {nombre, función}), `ui_v5.json`, `mao_test/content.db` (textos, items, botin, guiones/eventos, mapas, portales) y `corpus/content.db` (`setting__eventdef`, `serv_drop`). [INF] marca una inferencia. Paquetes: `[u16 op][payload]`. Los offsets cuentan desde el inicio del paquete, op incluido. "Mensaje N" = `FUN_00651900(N)` mostrado en el canal de sistema 7 (FUN_005e9d20).

No se cubren `rune.l` ni `clothesresolve.l`.

## 0. Resumen

- **El sistema está activo.** Ni `sale.txt` ni `item.txt` comprueban `game.isdef` en ninguna ruta del puesto. El botón de apertura 50026 de la mochila 50000 tiene `wsVisible` fijo. El de la ventana antigua de herramientas 3031 (botón 3040) también existe.
- **Hay un único modelo**: un puesto inmóvil en el sitio, con dos listas. La lista de venta tiene objetos concretos de la mochila, identificados por UID. La lista de compra tiene peticiones por id de plantilla. Otros jugadores hacen clic en el cartel que flota sobre el vendedor, ven las dos listas y compran o venden contra ellas.
- **Moneda: solo plata.** No aparecen AG ni monedas de tienda. El saldo se lee de la cantidad del objeto dinero (FUN_004e18a0 → `+0x27`). El tope de cada precio y de cada total es **2.000.000.000**.
- **Ranuras por lista: 5 base.** Una tarjeta de puesto activa suma 5 (Puka), 15 (plata) o 25 (oro), para un total de 10, 20 o 30. La tarjeta es un objeto oculto en la casilla 0x125.
- **El cliente no conoce ninguna tarifa ni impuesto.** No exige nivel ni objeto para abrir el puesto. Solo pide la contraseña de seguridad (safe verify) y comprueba un flag de casilla del mapa ("no se permite puesto aquí").
- Hay un mapa dedicado, el **446 "Market"**, con entrada por portales desde las ciudades y salida con la acción **83 EVENT_ACT_LEAVE_MARKET**. El cliente no exige ese mapa (ver §8).

## 1. Estado en el cliente

El objeto del juego es `G = DAT_00927030`. El bloque del puesto es `S = DAT_0091cbe8 = G+0x1a4`; los offsets entre paréntesis son relativos a S:

| off G | off S | tipo | uso |
|---|---|---|---|
| 0x1a4 | +0 | u8 | **"estoy viendo un puesto ajeno"** (`saleistrade` / `salesettrade`). Se pone a 1 al recibir op 0x33 y a 0 al cerrar o comprar |
| 0x1a5 | +1 | u8 | **"tengo el puesto abierto"** (`saleissale`). Se pone a 1 con op 0x31 y a 0 con op 0x32 |
| 0x1a6 | +2 | char[] | mensaje del puesto ("Hawk"/"sale words") |
| 0x1d8 | +0x34 | lista | **lista de venta**: nodos de 16 bytes `{u64 UID, u32 cantidad, u32 precio unitario}` |
| 0x1f0 | +0x4c | lista | **lista de compra**: nodos de 16 bytes `{u32 idPlantilla, u32 0, u32 cantidad, u32 precio}` |
| 0x19ac0 / 0x19ac4 | | u32 | flag "clic de fila = alternar 0/1" para el visor y para el carrito (`dosaleautoadd`, `docartautoadd`) |
| 0x19ac8 | | u32 | modo de orden del carrito (0-3, rota) |
| 0x19acc / 0x19adc / 0x19ae0 | | char[16], u32, u32 | nombre y coordenadas (x, y) del último vendedor visto (op 0x33) [INF: x, y] |
| 0x19b0c | | u32 | contador de casillas virtuales de los objetos del visor; empieza en 0x17 |
| 0x19b10 | | lista | entradas del carrito (comparador) |

**Persistencia local.** FUN_004d98f0 guarda las listas y el mensaje en `save\data\%02d%s.txt` (número y nombre del personaje). El formato tiene secciones INI: `[SALE] Message=`, `[SELL] ID1/ID2 (UID alto y bajo) Num Price` y `[BUY] ID1/ID2 (ID2 = id de plantilla) Num Price`.
- **Cuándo se guarda:** al cerrar la ventana 3081 (`OnSaleListSave` → `salelistsave`), al recibir op 0x31 u op 0x32, y al salir del juego si el puesto está abierto (FUN_00546770).
- **Cuándo se carga:** al entrar al mundo (FUN_004d93a0, llamada desde S→C op 0x02).
- **Saneado al cargar:** la venta descarta los UID que ya no están y recorta la cantidad a la que se tiene. Un precio ausente o fuera de 1..2e9 pasa a valer 2e9. La compra exige tener al menos 1 objeto de esa plantilla (FUN_00420e40), que la plantilla no lleve el flag 0x20000000, y recorta la cantidad a la pila máxima de su categoría (tabla de abajo). Los objetos no apilables (sin flag 0x10000000) quedan con cantidad 1.
- **No hay copia en el servidor de la lista "en preparación".** El servidor solo la recibe con op 0x22.

**Pila máxima por categoría** (DAT_00841120[cat], 0x48 entradas; la usan la lista de compra y el visor): `200, 2e9, 1×16 (2-17), 200, 200, 1×8 (20-27), 200, 200, 200, 10000, 10000, 200×6 (33-38), 1, 200, 1, 1, 1, 200, 1, 1, 200, 200, 1, 200, 200, 1×5 (52-56), 200, 200, 1, 200, 10000, 1000, 1000, 1000, 10, 1, 200, 200, 1, 200, 200`.

**Categoría especial 0x3e (62, 武器精靈 "espíritu de arma")** (FUN_006bae70). Se confirma por la casilla 0x202 de espíritu en FUN_005097b0. En el puesto, su "cantidad" se vende entera, nunca fraccionada, y su precio es **el total del lote**, no un precio unitario. En la lista aparece como `nombre(N)`. [INF] Para los espíritus, la cantidad del registro es su carga o energía (pila máxima 1000).

## 2. Cómo se abre y se monta el puesto

### 2.1 Abrir la ventana de preparación
- Botones 50026 "Set up a stall" (mochila 50000, abajo a la derecha) y 3040 (ventana 3031 "Tool") → `OnOpenSaleInterface`. Pide `game.dosafeverify(1)`; si hay contraseña de seguridad sin introducir, se pide primero y al validarla FUN_005a8fc0(1) llama a `CreateSaleInterface`.
- `CreateSaleInterface` (item.txt) crea la ventana **3081**, llama a `initsalewnd` (FUN_0061b520) y muestra la página de venta 3082. Con el puesto abierto (`saleissale`) deshabilita 3100, 3775, 3086 y 3087; sin él, deshabilita 3088.
- Pulsar el botón con la ventana abierta la cierra (toggle).
- **No se exige ningún objeto.** El texto de ayuda del NPC (msg 15455: "By right-clicking on the stall card in the backpack, you can use the stall function at the bottom right of the backpack slot") habla de la tarjeta, pero el cliente deja usar 5 ranuras sin ella. [INF] Si el servidor original rechaza el puesto sin tarjeta, ningún fichero del cliente lo dice: **lo decide el servidor (desconocido)**.

### 2.2 Ventana 3081 "Set up a stall" (283×505, OnClose = OnSaleListSave)
| id | clase | función |
|---|---|---|
| 3084 / 3085 | botón | pestañas "Sell" / "Buy". Muestran 3082+3100 o 3089+3775 e intercambian los iconos 3084/3085 |
| 3082 | SALELIST 1×9, scroll 3083, `wsDrop` | **lista de venta**. OnDrop = `dropsellsalelist`; doble clic (OnCommandEx) = borrar |
| 3089 | SALELIST 1×9, scroll 3090, `wsDrop` | **lista de compra**. OnDrop = `dropbuysalelist`; OnCommandEx = borrar |
| 3100 | botón "Delete sales item" | `deletesalelist` (FUN_0050f070) |
| 3775 | botón "Delete acquisition project" | `deletesalelistex` (FUN_0050f200) |
| 3086 | botón "Hawk" | `showsalemessage` (FUN_0050f950): editor del mensaje |
| 3087 | botón "Set up a stall" | `salestart` (FUN_0050f710) |
| 3088 | botón "Close the stall" | `saleclose` (FUN_0050fbf0) |
| 3096 | STATIC (150,430) | texto de la tarjeta: 924 "Slots: %02d, forever" o 885-888 "Slots: %02d Time: %02d days/hours/minutes/seconds", refrescado por un temporizador (FUN_00488190 → FUN_00561cf0) |
| 56900-56903 | BASE en las filas 6-9 | sin tarjeta reciben el icono 50007 (FUN_0061cb00): marca visual de "ranura bloqueada" |

Fila de lista (CWndSaleList, FUN_00693470): icono, nombre (o `nombre(N)` para la categoría 0x3e), cantidad sobre el icono, 331 "Price:" + precio y, si la fila tiene cantidad elegida (≠ −1), 712 "Qty:" + cantidad. Las filas del vendedor usan −1, así que solo muestran el precio.

### 2.3 Añadir a la lista de venta (arrastrar desde la mochila → FUN_0050e620 → FUN_0061ba50)
1. Solo admite casillas de bolsa 0x16..0xdd, con el cursor libre (FUN_00799e00(...,5) = 0).
2. **Límite:** `nº filas(3082) < 5 + extra`. Si no, mensaje 625 "Your list is full.". El extra (FUN_00561900) se lee de la casilla 0x125: 6542-6545 → 5, 6546-6549 → 15, 6550-6553 → 25, otra cosa → 0.
3. Se rechaza si el puesto ya está abierto o si el UID ya está en la lista (FUN_004d8c50).
4. Una plantilla con flag 0x20000000 se ignora sin aviso [INF: no comerciable]. Un registro con `+0x3d & 1` y `+0x3c == 0` da el mensaje 800 "Bound items cannot be set up.".
5. **Ventana de precio:**
   - Objeto no apilable (sin flag 0x10000000) o categoría 0x3e → popup **3711**: 3712 "Price", edit 3713 (limit 10, esNumber, máx. 2.000.000.000), scroll 3714, OK 3715 = `salesellsingle`.
   - Apilable → popup **3721**: 3722 "$" con edit 3723 de precio (máx. 2e9), 3725 "Qty" con edit 3726 (limit 3, máx. = cantidad de la pila `+0x27`), 3728 "Sum" con 3729 = precio × cantidad (FUN_0050f390 / FUN_0050f560 lo recalculan), OK 3730 = `salesellmultiple`.
6. **Confirmación** (FUN_0050e860 / FUN_0050e980 → FUN_0061c580):
   - Cantidad vacía o 0 → mensaje 421 "Please enter the item quantity.". Precio vacío o 0 → mensaje 422 "Please enter the unit price of the item.".
   - Si la misma plantilla está en la lista de compra → mensaje 2582 "Purchased items cannot be sold at the same time.".
   - Para la categoría 0x3e la cantidad pasa a ser la pila completa.
   - Se añade `{UID, cant, precio}` y la fila. Con la primera fila se habilitan 3100 y 3087.

### 2.4 Añadir a la lista de compra (arrastrar un objeto propio como "plantilla" → FUN_0050e740 → FUN_0061bf20)
- Mismo límite de 5 + extra filas, ahora sobre 3089, con el mensaje 625. Se ignora el flag 0x20000000.
- No apilable → popup **3771** (precio, OK 3772 = `salebuysingle`).
- Apilable → popup **3773** (precio máx. 2e9; Qty 3726 con **máx. 200**; OK 3774 = `salebuymultiple`). Para la categoría 0x3e se ocultan 3728/3729.
- Confirmación FUN_0061c860: si la plantilla está en la lista de venta → mensaje 2583 "Sold items cannot be purchased at the same time.". Se añade `{idPlantilla, 0, cant, precio}`. Con la primera fila se habilitan 3775 y 3087.
- Hace falta tener el objeto para arrastrarlo, y al cargar la lista guardada se exige tener ≥1 (§1).

### 2.5 Mensaje del puesto ("Hawk")
- `showsalemessage`: crea el popup **3091** (3092 "Hawk", MEDIT 3093 de 2 líneas × 16 "words"). Con una **tarjeta de oro** (6550-6553) crea en su lugar el **3785** (MEDIT 3786 de 3 líneas × 16). El editor se rellena con el mensaje actual.
- OK (3094/3787 → `salemessage`, FUN_0050fb20): copia el texto a G+0x1a6. **No envía nada**: el mensaje viaja dentro de op 0x22. Como 3086 está deshabilitado con el puesto abierto, no se puede cambiar en marcha.
- Mensaje vacío → al empezar se usa 335 "%s sets up a stall" con el nombre del personaje.
- Límite efectivo: 0x30 bytes en el paquete (FUN_0065aeb0(dst, src, 0x30)) [INF: 47 caracteres de un byte más el NUL]. El cartel muestra 2 líneas (3 con oro) de 16.

### 2.6 Empezar
1. 3087 → `salestart`: si alguna de las dos listas tiene filas y el puesto no está abierto, abre el popup **13755** "Set up a stall?" (OK 13757 = `OnStartSale_OK`, Cancel 13758).
   - El popup **3741** ("Paid advertising allows buyers to directly purchase... "Businessman"", con radio "Pay 100 yuan to advertise" o "Set up a stall directly without advertising") está definido pero **ningún código lo crea**: vestigio.
2. `salestartok` → FUN_005ce140:
   - Si estás viendo un puesto ajeno (G+0x1a4) → mensaje 896 "No stalling is allowed during the transaction.".
   - Si la casilla del mapa bajo el jugador tiene el **flag 0x10** (rejilla G+0x14578, u16 en +2 de la celda de 7 bytes), salvo que el jugador tenga `+0x228 & 0x80000000` [INF: GM o estado especial] → mensaje 745 "No stalls are allowed here.".
   - Cierra un visor de puesto ajeno que estuviera abierto.
   - Si **suma(lista de compra) > plata** → mensaje 396 "Not enough money to purchase all items." y no envía. La suma es precio × cantidad, o solo el precio en la categoría 0x3e.
   - Si no, envía **C→S 0x22** (§5).
3. El servidor contesta **S→C 0x31** con las listas aceptadas. Entonces el cliente:
   - reconstruye las listas internas: la venta solo con los UID que siguen en la mochila;
   - pone G+0x1a5 = 1;
   - crea el cartel propio (§6) sin botón;
   - muestra el mensaje 340 "Setting up a stall. ． ．", refresca 3081 y guarda el fichero.

### 2.7 Cerrar
- 3088 → `saleclose`: si el puesto está abierto, abre el popup **3751** "Are you sure you want to stop setting up a stall?". OK 3753 → `salecloseok` → **C→S 0x23**.
- **S→C 0x32**: quita el cartel (FUN_00559570(4, id)), pone G+0x1a5 = 0, muestra el mensaje 341 "The stall setting is over.", guarda el fichero y rehabilita 3100, 3775, 3086, 3087 (si hay filas) y deshabilita 3088.
- [INF] El servidor puede mandar 0x32 por su cuenta (cadena 2690 "If there is insufficient space or the load exceeds or the purchase amount is insufficient, the stall will be stopped."). Un 0x0D con acción 0 sobre uno mismo también quita el cartel (§6).

### 2.8 Restricciones del cliente mientras el puesto está abierto
- Los objetos de la lista de venta no se pueden usar, arrastrar ni reforzar: mensaje 376 "This item is currently on display." (FUN_005097b0, FUN_00529a30, FUN_00559f90).
- No se puede invitar a comerciar: mensaje 895 "No trading is allowed while setting up a stall." (FUN_005d1ca0).
- No se puede abrir el visor de otro puesto (`OnSaleTrade` sale sin hacer nada si `saleissale`).
- [INF] El cliente no bloquea el movimiento con G+0x1a5. El estado de acción 10 lo fija el servidor y, en el original, debe ser él quien impide moverse. La animación o postura del personaje con el estado 10 no se ha encontrado: el caso 10 de op 0x0D solo crea el cartel.

## 3. Tarjetas de puesto (Puka, plata, oro)

| tarjeta (paquete que se usa) | 動態資料1 → botín | objeto oculto (casilla 0x125) | ranuras | cartel |
|---|---|---|---|---|
| Puka stall (5408-5411, 6530-6533; prueba 20782) | 1172-1175 | 6542 Permanent / 6543 1 Day / 6544 7 Day / 6545 30 Days Puka | 10 | 3776 |
| Stall silver card (5412-5415, 6534-6537) | 1176-1179 | 6546-6549 Silver Card | 20 | 3779 |
| Stall gold card (5416-5419, 6538-6541; caja 11086 "Stall Gold Card (7 days)") | 1180-1183 | 6550-6553 Gold Card | 30 + mensaje de 3 líneas | 3782 |

Detalles:
- Las tarjetas son 紅包 con 使用公式 1. El botín (`botin`/`serv_drop`) da el objeto oculto al 100 % (原型名稱 "(hide) setting up a stall: ", 持續時間 1440/10080/43200 min o permanente).
- [INF] El servidor coloca ese objeto en la casilla 0x125. El cliente solo lo lee de ahí. La caducidad es el u32 del registro +0x32 (FUN_005618b0 da los segundos que quedan). 5265 "1 Day Permission" es otro objeto oculto de la misma familia, sin uso visto en el cliente.
- **Al usar 6530-6541** (FUN_005619f0):
  - Con la casilla 0x125 vacía se envía el uso (C→S 0x2E/0x132) directamente.
  - Si hay otra tarjeta, se comparan niveles (Puka 0 < plata 1 < oro 2; las permanentes se normalizan a la de 1 día). Solo si el nuevo nivel es **estrictamente mayor** aparece el popup **2957** (2961 "Are you sure to use:", 2958 = 882 "%s？", 2962 "Using will overwrite the old effect.", OK 2959 → `useextrasaleslot` → C→S 0x2E). Si no, mensaje 883 "You already have one with the same or better effect.".
  - 5408-5419 y 20782 no pasan por esta comprobación (uso normal). [INF] Lo que el servidor hace con una tarjeta igual o peor queda en el servidor.
- **No tienen relación con tarifas.** Solo amplían ranuras, cambian el cartel y (oro) el largo del mensaje.

## 4. Ver un puesto ajeno y comerciar con él

### 4.1 Abrir
- Clic izquierdo en el botón del cartel (3650/3778/3781/3784) → `OnSaleTrade`:
  - si ya estás viendo uno (`saleistrade`) → `addsystemmessage(339)` "You are already trading. ． ．";
  - si tienes puesto propio, o el visor ya existe → no hace nada;
  - si no, crea la ventana **13551** "Personal store", deshabilita 13568 y llama a `saletradewnd(btn)`.
- `saletradewnd` (FUN_005ce9e0): guarda en la ventana el id de personaje del vendedor (appdata del botón = `player+0x224`), pinta la plata propia en 13566 y envía **C→S 0x24** `[u32 idVendedor]`.
- **S→C 0x33** rellena el visor (§5). Con ambas listas vacías lo cierra. Si no, pone G+0x1a4 = 1 y, si es la primera vez, muestra el mensaje 342 "Start trading. ． ．". Las pestañas sin filas quedan deshabilitadas.

### 4.2 Ventana 13551 "Personal store" (283×505, OnClose = OnSaleCloseTrade)
| id | función |
|---|---|
| 13552 "Sell" / 13553 "Buy" | pestañas. 13552 muestra 13554 (lo que **vende** el vendedor; WND_PLAYERSALE = 0). 13553 muestra 13555 (lo que **compra**; WND_PLAYERSALE = 1). Ambas llaman a `setsalenum()` |
| 13561 (en 13554) | SALELIST 1×8 de los objetos en venta. OnCommand = `OnSaleNum` → `dosaleautoadd` (el clic alterna la cantidad 0↔1) + `setsalenum` |
| 13568 | "Sure" → `saletradebuy` (comprar) |
| 57500 | "Join price comparison" → `OnAddToCart` (§4.5) |
| 13571 (en 13555) | SALELIST 1×8 de las peticiones de compra del vendedor |
| 13579 | → `saletradesell` (venderle) |
| 13563 "Quantity", 13564 (edit, limit 7) y 13565 (scroll) | cantidad de la fila seleccionada (`saletradeeditchange` / `saletradescroll` → FUN_0061dcc0(1)) |
| 13566 | tu plata. Se pinta en rojo (0x5209) si el total la supera |
| 13569 | total en plata de lo marcado. Si desborda int32 muestra el mensaje 4011 "Exceeds the maximum amount that can be purchased" |
| 13570 / 13567 | peso total / barra de carga (actual + seleccionado frente al máximo; rojo si se pasa) |
| 13580 | 910 "%02d products" (nº de filas de la pestaña) |

La ventana antigua **3651** "Players set up stalls and trade" (213×298, ids 3652-3679) tiene los mismos handlers, pero `OnSaleTrade` crea siempre la 13551.

**Máximo de cantidad por fila** (FUN_0061dcc0):
- Pestaña de venta del vendedor: la cantidad publicada, o 1 en la categoría 0x3e (todo el lote).
- Pestaña de compra: `min(cantidad pedida, tus unidades no ligadas de esa plantilla en la bolsa 0x16-0xdd)`. En la categoría 0x3e, 1 si tienes suficiente y 0 si no.

### 4.3 Comprar al vendedor
1. 13568 → `saletradebuy` (FUN_005ceb70): pide `dosafeverify(8)`. Con las filas de cantidad > 0:
   - 0 filas → mensaje 421;
   - total ≥ 2.000.000.001 → mensaje 343 "The transaction amount is too large and cannot be purchased.";
   - total > plata → mensaje 338 "Not enough money to buy.";
   - peso (`+0x13c` de la plantilla × cantidad) + carga > máximo → mensaje 377 "The transaction item exceeds the load.".
2. Si pasa, abre la confirmación **13591** (SALECLIST 13592 "Purchase item unit price quantity", total 13594, peso 13595, Buy 13596 = `saletradebuyconfirm`, Cancel 13597).
3. `saletradebuyconfirm` (FUN_005d0000) repite las comprobaciones de plata y del tope de 2e9 y envía **C→S 0x25**. Después **cierra el visor** (G+0x1a4 = 0): para seguir comprando hay que volver a hacer clic en el cartel.

### 4.4 Vender al vendedor (su lista de compra)
1. 13579 → `saletradesell` (FUN_005cf1b0): pide `dosafeverify(9)`. 0 filas → mensaje 421. Si la plata propia más el total supera 2e9, o el total supera 2e9 → mensaje 343.
2. Confirmación **13601** (13602 "Sold items unit price quantity", 13604 total, 13605 peso, Sell 13606 = `saletradesellconfirm`, Cancel 13607).
3. `saletradesellconfirm` (FUN_005d04a0): si la plata más el total supera 2e9 → mensaje 766 "Exceeds the maximum amount of money a character can have!". Si no, envía **C→S 0x26** y cierra el visor.
4. **El cliente no elige qué UID concreto entrega**: solo manda plantilla, cantidad y precio. [INF] El servidor escoge los objetos de la bolsa, sin contar los ligados.

### 4.5 Comparador de precios ("cart", ventana 57501 "Parity"): **solo cliente**
- 57500 "Join price comparison" (pestaña de venta) → `OnAddToCart`: crea 57501 si no existe (x = 0.7·ancho − 152, y = 100), `initcartwnd`. Después `addtocartlist` (FUN_0061b140) copia la fila seleccionada de 13561 si su UID no está ya. La copia lleva el objeto, la cantidad, el precio, el nombre del vendedor y sus coordenadas (de op 0x33).
- 57514: CARTLIST 1×6. 57503/57504/57505: cantidad (limit 7). 57506/57508/57509/57507: totales y carga, como en el visor. 57516 "Sort by" y 57502 (clave de orden).
- 57511 "Delete" → `deletecartlist`.
- 57512 "Sort" → `sortcartitem`: rota entre 2280 "Selling price", 2281 "Quantity", 2282 "Seller" y 2283 "Category" (FUN_0061a260).
- 57513 "Go to" ("Go to this seller") → `gotoseller` (FUN_0061a5c0): activa el piloto automático hacia (x, y) del vendedor en el mapa actual. Mensajes: 2284 "Automatically go to seller %s (%3d,%3d)", 2285 "Change direction to seller %s (%3d,%3d)" o 2270 "Can't reach (%d,%d)".
- **No envía nada al servidor, no compra y no se guarda.** 57510 (`OnCloseCartWnd`) está definido fuera del árbol.

## 5. Protocolo

### C→S
| op | función | formato |
|---|---|---|
| **0x22** | FUN_005ce140 (`salestartok`) | `[u16 0x22][u32 nVenta@2][u32 nCompra@6][u32 idPersonaje@10 (player+0x224)][char mensaje[0x30]@14][1 byte sin escribir @0x3e][entradas @0x3f]`. Tamaño 0x3f + 16·(nVenta+nCompra). Primero las nVenta `{u64 UID, u32 cant, u32 precio}` y después las nCompra `{u32 idPlantilla, u32 0, u32 cant, u32 precio}` |
| **0x23** | FUN_005ce960 (`salecloseok`) | `[u16 0x23]` (2 bytes), solo con G+0x1a5 ≠ 0 |
| **0x24** | FUN_005ce9e0 (`saletradewnd`) | `[u16 0x24][u32 idPersonajeVendedor]` (6 bytes) |
| **0x25** | FUN_005d0000 (comprar) | `[u16 0x25][u32 idVendedor@2][u32 n@6]` y n × `{u64 UID@+0, u32 cant@+8, u32 precioUnitario@+0xc}` desde @10. Tamaño 10 + 16n. Solo filas con cantidad > 0. [INF] Manda el precio visto para que el servidor detecte cambios |
| **0x26** | FUN_005d04a0 (vender) | `[u16 0x26][u32 idVendedor@2][u32 n@6]` y n × `{u16 idPlantilla@+0, u32 cant@+2, u32 precio@+6}` desde @10. Tamaño 10 + 10n. En la categoría 0x3e la cantidad es la pedida completa |
| 0x2E / 0x132 | FUN_005cf760 (`useextrasaleslot`) | uso genérico de objeto `[u8 slot][u32 0][u32 0]` o `[u32 slot][u32 0][u32 0]`, para las tarjetas |

### S→C (CStageProc)
| op | handler | formato y manejo |
|---|---|---|
| **0x31** | FUN_005a29f0 | puesto aceptado. `[u32 nVenta@2][u32 nCompra@6]` y entradas de 16 bytes desde @10, con el mismo formato que en 0x22. Las de venta se aceptan si el UID existe (FUN_00498c80) y las de compra si la plantilla existe. Pone el puesto abierto, crea el cartel propio (tipo según la tarjeta de 0x125), mensaje 340, guarda el fichero |
| **0x32** | FUN_005a2f40 | puesto cerrado (sin payload útil). Ver §2.7 |
| **0x33** | FUN_005a32a0 | contenido del puesto ajeno. `[char nombre[16]@2][u32 x@0x12][u32 y@0x16][u32 nVenta@0x1a][u32 nCompra@0x1e]` y desde @0x22: nVenta entradas variables `{u64 UID, u32 cant, u32 precio, u16 idPlantilla, registro de objeto 0x6f + parte variable}` (longitud 0x81 + u16 en entrada+0x48 = registro+0x36). Después nCompra entradas de 0x12 bytes `{u32 idPlantilla, u32 aux, u32 cant, u32 precio, u16 idPlantilla}`. A los objetos de venta se les asigna una casilla virtual 0x17+i (registro+0x25) para el tooltip. En las mascotas (categoría 0x17) el nombre sale de registro+0x9c. [INF] x, y son las coordenadas del vendedor (las usa "Go to") |
| **0x34** | FUN_005a39a0 | venta realizada (lo recibe el vendedor). `[u64 UID@2][u32 cantVendida@10]`: resta o quita la fila de 3082 y la lista interna (FUN_004d9d70) |
| **0x4B** | FUN_005a3bd0 | compra completada (vendedor). `[u64 clave@2 (= idPlantilla, 0)][u32 cant@10]`: resta o quita la fila de 3089 (FUN_004d9f30) |
| 0x04 | FUN_0057fd70 | aparición de otro jugador. Si el estado `@0x3f == 10` → cartel con tipo `@0x66` y texto `@0x82` (FUN_0061eb70) |
| 0x0D | FUN_00584f70 | cambio de acción. `[u32 netId@2] … [u8 acción@10][u8 parámetro@11]`. Acción **10** = puesto: crea el cartel con tipo = parámetro y texto vacío. Acción **0** quita el cartel (si es uno mismo, FUN_0061ed40 cierra también el visor) |
| 0x44 | FUN_0058c250 | `[u32 netId@2][u8 tipo@6][texto@7]`. **Tipo 0** = cambia el texto del cartel del puesto (FUN_0061ee00) |

[INF] Secuencia vista desde los demás: 0x0D (acción 10, tipo de cartel) y luego 0x44 tipo 0 con el mensaje. A quien llega más tarde le basta 0x04 con todo. Después de cada operación, el inventario, la plata y la carga cambian con los paquetes genéricos de objeto y dinero (op 27/28 y demás), que no son específicos del puesto. **Los mensajes de error o de resultado del servidor tampoco tienen opcode propio**: se ven como cadenas de sistema (§7).

## 6. Lo que ven los demás en el mapa
- Un **cartel** (ventana UI anclada a la entidad en la capa 4 sobre la cabeza: FUN_00559250(4, netId, wnd, −50, alturaSprite − altoCartel − 8); con altura 0 se usa −90). Lleva un MSTATIC con el mensaje y un botón-icono que abre el visor. La appdata del botón y de la ventana es el id de personaje.

| tipo (op 0x04/0x0D) | tarjeta | ventana | MSTATIC | botón | tamaño |
|---|---|---|---|---|---|
| 0 | ninguna | 3648 | 3649 (2 líneas × 16) | 3650 (25×25) | 119×28 |
| 1 | Puka | 3776 (icono 3649) | 3777 | 3778 (32×32) | 119×28 |
| 2 | plata | 3779 | 3780 | 3781 (36×36) | 120×30 |
| 3 | oro | 3782 | 3783 (3 líneas) | 3784 (36×36) | 120×42 |

- El cartel propio usa la misma ventana (tipo = nivel de la tarjeta + 1) con el **botón oculto**. El texto es el mensaje o 335 "%s sets up a stall".
- Al crear el cartel de otro se llama a FUN_00447920(3999) [INF: sonido o efecto, sin confirmar].
- No se ha encontrado un sprite de "tenderete" ni una animación propia del estado 10 en el cliente. **Desconocido.**

## 7. Cadenas
**Del cliente** (ids de `string`):
- Puesto y visor: 331 "Price:", 335 "%s sets up a stall", 338 "Not enough money to buy.", 339 "You are already trading. ． ．", 340 "Setting up a stall. ． ．", 341 "The stall setting is over.", 342 "Start trading. ． ．", 343 "The transaction amount is too large and cannot be purchased.", 376 "This item is currently on display.", 377 "The transaction item exceeds the load.", 396 "Not enough money to purchase all items.", 421 "Please enter the item quantity.", 422 "Please enter the unit price of the item.".
- Listas y restricciones: 625 "Your list is full.", 712 "Qty:", 745 "No stalls are allowed here.", 766 "Exceeds the maximum amount of money a character can have!", 800 "Bound items cannot be set up.", 895 "No trading is allowed while setting up a stall.", 896 "No stalling is allowed during the transaction.", 910 "%02d products", 2582 "Purchased items cannot be sold at the same time.", 2583 "Sold items cannot be purchased at the same time.", 4011 "Exceeds the maximum amount that can be purchased".
- Tarjetas: 882 "%s？", 883 "You already have one with the same or better effect.", 885-888 "Slots: %02d Time: %02d days/hours/minutes/seconds", 924 "Slots: %02d, forever".
- Comparador: 2270 "Can't reach (%d,%d)", 2280-2283 (orden), 2284/2285 (ir al vendedor).

**Solo del servidor** (no las referencia el cliente):
- Comercio: 337 "Transaction failed!", 374 "The other party is trading or setting up a stall.", 378 "The item does not exist.", 379 "Lack of funds.", 380 "Insufficient space or excessive load.", 1997 "The amount carried by the seller is too large and cannot be purchased.".
- Montaje y cierre: 619 "Pet props that are in use cannot be stored in the stall.", **2562 "It is too close to players setting up stalls nearby. Please set up stalls elsewhere."**, 2689 "The backpack space is less than the items you want to purchase or the load is full, so you cannot set up a stall.", 2690 (cierre automático), 2914 "Teams cannot be recruited when setting up a stall.".
- Mercado: **2588 "Insufficient money means that you cannot speak or whisper in the market stalls."**, **2589 "If you set up a stall in the market and make a call, a processing fee of %s will be charged."**, 2665 "Pandora's Box cannot be used in the market stalls.", 3149 "Stall area: %s people".

**Textos de ventana:** 3081 "Set up a stall", 13551 "Personal store", 57501 "Parity", 13756 "Set up a stall?", 3752 "Are you sure you want to stop setting up a stall?", 3092 "Hawk" y tooltips "Delete sales item", "Delete acquisition project", "Close the stall", "Join price comparison", "Go to this seller", "Sort", "Delete".

**Ayuda del NPC:** msg 15447-15462 (tutorial de comercio y puestos; 15462 regala una "stall card" de prueba).

## 8. Mapa de mercado y acción 83
- **Mapa 446 "Market"** (`map446.mpc`, 不懲罰 = sí, 不可標記 = sí). No tiene portales de salida. Se entra por portales desde muchas ciudades (mapas 1, 6, 17, 44, 79, 91, 108, 141, 161, 175, 196, 212, 233, 259, 270, 281, 292, 323, 334, 345, 356, 367 …), todos al tag 2 (9,8). El objeto **40024 "Market Stalls"** ("Right click and use to be transported to the stall market.", 使用公式 27, 常駐法術 33002, precio 10000) también lleva allí.
- **Acción 83 EVENT_ACT_LEAVE_MARKET** (fila `_update22_207` de `setting__eventdef`, "離開市場地圖", un parámetro "前往Tag"). Aparece en `eventos` del mapa 446 (evento 1, cursor 3, disparo 3, parámetro **5**) y del mapa 43 "Star Temple" (evento 7, parámetro **10**). [INF] Saca al jugador del mercado de vuelta a su origen. El parámetro es un tag de destino, y qué mapa y punto se usan (seguramente el de entrada guardado por el servidor) **lo decide el servidor (desconocido)**. El cliente no implementa la acción.
- **El cliente no restringe el puesto al mapa 446.** Solo comprueba el flag 0x10 de la casilla (rejilla del .mpc). Los mensajes 2562/2588/2589/2665/3149 indican reglas propias del mercado que aplica el servidor: distancia mínima entre puestos, cobro por hablar en el mercado y aforo. Los valores no están en el cliente.

## 9. NPC shop (solo lo que comparte código)
- Las ventanas **3601** y **13401** "Shop" (la 13401 = 0x3459 la crea FUN_00626670; S→C op 0x36, FUN_005a3f30, la actualiza) y 24300 "Construction totem" usan la misma clase CWndSaleList y los mismos `OnSale_Cancel` / `OnNPCSaleClose`. Sus handlers son otros: `npcsalebuy*`, `npcsalesell*`, `setbuyvalue`, `setsellvalue`, `updatenpcsaleitemwnd`, las casillas NPCSALE_LEARN_SCROLL_ONLY / NPCSALE_BUY_EQUIP_ONLY.
- No comparten estado ni paquetes con el puesto de jugadores.
- La ventana 3501 "Advertisements for buying and selling items" (adtrade.l: búsqueda de puestos por objeto, vendedor y coordenadas, "Hawking slogans") no se abre desde ningún Lua. [INF] Vestigio, igual que el popup 3741 de publicidad de pago.

## 10. Qué decide el cliente y qué el servidor

**Lo decide o valida el cliente** (copiar en el port como validación de interfaz):
- Ranuras por lista: 5 + {0, 5, 15, 25} según la casilla 0x125.
- Precio entre 1 y 2.000.000.000 (edit de 10 dígitos). Cantidad de venta ≤ pila. Cantidad de compra ≤ 200 (o la pila máxima de la categoría al cargar).
- Categoría 0x3e: lote entero y precio total.
- Rechazo de objetos ligados (800) y de plantillas con flag 0x20000000. No se puede comprar y vender la misma plantilla a la vez (2582/2583).
- Mensaje de hasta 0x30 bytes; 2 o 3 líneas (oro).
- Al empezar: plata ≥ suma de la lista de compra, flag 0x10 de la casilla, no estar viendo otro puesto.
- Al comprar o vender en otro puesto: plata, tope de 2e9, peso y unidades propias.
- Persistencia local de las listas.
- El comparador entero.
- Normas de sustitución de las tarjetas (nivel estrictamente mayor).

**Lo decide el servidor** (no está en ningún fichero del cliente):
- Si hace falta tarjeta o nivel para montar puesto (el cliente no lo exige): **desconocido**.
- Mapas o zonas permitidas aparte del flag 0x10, distancia mínima entre puestos (2562) y aforo (3149): valores **desconocidos**.
- **Tarifas o impuestos:** el cliente no aplica ninguno. Existe la "processing fee of %s" por hablar en el mercado (2589), con importe **desconocido**. No hay pruebas de impuesto sobre ventas; [INF] probablemente no lo haya, sin confirmar.
- Validación de propiedad, cantidades y precios en 0x22/0x25/0x26. Elección de los UID entregados en 0x26. Atomicidad del intercambio. Espacio y carga del comprador y del vendedor (380, 2689). Cierre automático (2690).
- Reparto de los paquetes 0x31/0x34/0x4B/0x0D/0x44 y del inventario y dinero resultantes.
- Si el vendedor puede moverse, desconectarse o seguir vendiendo desconectado: **desconocido**. [INF] Lo normal es quedarse inmóvil con el estado 10 y que desconectarse cierre el puesto.
- Caducidad real de las tarjetas, colocación del objeto oculto en 0x125 y qué pasa al usar una tarjeta igual o peor.
- Destino de la acción 83 (tag y mapa de vuelta).
- Si el servidor reenvía 0x33 o algún aviso al vendedor cuando alguien mira su puesto: no hay handler para ello. [INF] No lo hace.
