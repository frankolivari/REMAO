# MAO: Álbum de cartas ("Collection card book", 卡冊), sets de cartas y bolsa de cartas

Fuentes: `decomp.c`, `bao.dat` (tabla de bindings Lua y cadenas, leída con pefile), `card.txt`, `item.txt`, `chat.txt`, `charinfo.txt`, `ui.json`, `corpus/content.db` (tablas `card`, `cardset`, `setting__cardicon`, `item2`, `setting__wnddef`) y `mao_test/content.db` (textos, items, guiones).
Convenciones: offsets de paquete desde el inicio del cuerpo, con el opcode u16 en +0. [INF] marca una inferencia.

## 0. Conclusión principal: el sistema está desactivado en este cliente

El álbum de cartas existe en los datos (xml, ventanas, Lua y textos), pero **el ejecutable lo tiene compilado fuera**. Cinco pruebas:

1. **No existe el define `__CARD`.** `game.isdef` (binding en 0x846fe8 → FUN_0052e7b0) compara el argumento con una lista fija de cadenas: `__TAIWAN`, `__DATA1`, `__DATAnMAP`, `__ROBOT`, `__BATTLEFIELD`, `__AUTO_DISCARDITEM`, `__WORD_CARD`, etc. La cadena `__CARD` no está en el exe, así que `game.isdef('__CARD')` siempre devuelve false.
   - `charinfo.txt` crea el botón 180 "Collection card book [Alt+C]" solo si hay `__CARD`, por lo que el botón nunca aparece.
   - `chat.txt` muestra la opción 14699 "View the card booklet" del menú de nombre (ventana 565) solo si hay `__CARD`.
   - `item.txt` `OnOpenDollCardBagInterface` hace `return 1` nada más empezar si **no** hay `__CARD`, así que la ventana 14770 no llega a crearse.
2. **Todos los bindings `game.*` del álbum son stubs.** Cada función es `return 0;` sin efecto. Tabla en bao.dat (puntero a cadena seguido de puntero a función):

| binding | fn | binding | fn |
|---|---|---|---|
| createcardsettree | 0x52c660 | changecardlistdisplayclass | 0x52c6b0 |
| onclickcardsettreeitem | 0x52c670 | onclickcardlistitem | 0x52c6c0 |
| cardsettreesortitem | 0x52c680 | cardlistsortitem | 0x52c6d0 |
| ontooltipatcardsetreward | 0x52c690 | usecardaddtocardbook | 0x52c6e0 |
| sentmsgtorewardcardset | 0x52c6a0 | viewotherplayercardbook | 0x52c6f0 |
| setotherplayercardbooktitle | 0x52c700 | createsimplfycardsettree | 0x52c710 |
| onclicksimplfycardsettreeitem | 0x52c720 | createsimplfycardlist | 0x52c730 |
| onclicksimplfycardlistitem | 0x52c740 | | |

3. **Las clases de ventana del álbum no están registradas.** `wnddef.xml` define `WND_CLASS_CARDLIST = 0x2009` y `WND_CLASS_CARDSETTREE = 0x30e`. La factoría de listas y árboles FUN_00691600 trata 0x109..0x1009, 0x3009, 0x10e, 0x20e y 0x40e, pero no 0x2009 ni 0x30e.
4. **El exe no carga `card.xml` ni `cardset.xml`.** No hay cadenas `card`, `cardset` ni `cardicon` como tag o ruta de fichero.
   - La única cadena "cardInfo" pertenece a `setting\star_client.xml` (FUN_006b75a0), que es el sistema de **Star Card / Bingo** (ventana 70010, `game.netcommand(109, n)`). Es otro sistema y está activo.
   - Ningún código hace `CreateUseCardVerifyWindow`; la cadena no existe en el exe.
5. **Las cadenas de respuesta del álbum no se referencian.** Ni 2009, 2010, 2013, 2014, 2015, 2022, 2023, 2024 ni 2025 aparecen en el código. Solo se usa **2021** (bolsa de cartas, §4).

**Para el servidor (cliente original):** no hay ningún paquete C→S ni S→C del álbum. Lo único vivo es la restricción de categorías de los slots 453..502 (§4). Si el remake web quiere el álbum, tiene que diseñar el protocolo desde cero. §5 propone uno basado en el flujo Lua.

## 1. Datos: `setting/big5/card.xml` (tabla corpus `card`)

- Hay 121 cartas, con **id 61..181**, todas de update22. data1 contiene los mismos ficheros.
- **Columnas** (fila DEFINE `_update22_121`: atributo inglés = columna china):

| attr | columna | contenido |
|---|---|---|
| id | 編號 | id de carta (61..181) |
| pic_id | 圖號 (`sprite_id` en el corpus) | id de icono = 25000+id, en `setting/cardicon.xml` |
| name | 卡片名稱 | nombre |
| level | 星等 | estrellas: 2..8 (4:23, 5:50, 6:32, 3:8, 2:4, 7:2, 8:2) |
| card_class | 類別 | enum `一般怪物=1, 特殊怪物=2, 人物場景=3, 裝備道具=4` |
| explain | 卡片說明 | descripción (control 14634) |
| tip | 卡片提示 | cómo conseguirla (controles 14622 y 14532) |

- **Reparto por clase:** 特殊怪物 38, 一般怪物 32, 人物場景 28, 裝備道具 23. Los textos de las clases son las strings 1993..1996 ("Normal monster", "Special monster", "Character scene", "Equipment props"), más 1992 "All cards" para el filtro 0.
- **Obtención, según `卡片提示`** (no hay más datos que ese texto):
  - 69 cartas: "打倒 X 有機會可以獲得", es decir, botín de un monstruo concreto.
  - El resto:
    - Recompensa de misiones repetibles ("相關任務: …").
    - Recolección (黑銀礦, 血竹木…).
    - Fabricación avanzada (進階製作).
    - Entregar pedidos de 索夫特.
    - Cartas 131..135: "集滿 X 套卡的獎勵", la recompensa de otros sets.
  - [INF] El servidor genera la carta como **item** (categoría 卡片 = 51) en drops, quests, recolección y crafting.
- **No hay items de carta en los datos.**
  - En `mao_test.items`, la categoría 卡片 tiene 0 items. En corpus `item`/`item2` ningún item tiene `物品類別=卡片`; la categoría solo aparece en el enum DEFINE (卡片=51).
  - Tampoco hay drops, scripts NPC ni acciones `<動作>` que mencionen cartas.
  - No se sabe cómo enlazaba el item con el id de carta. [INF] Probablemente `動態資料1` = id de carta, como en los 表情卡.
- **Iconos** (`setting__cardicon`, dir `\card\`):
  - 25001..25499 = `c0001..c0499`: arte de cada carta, sprite_id.
  - 25950 `b01`: [INF] dorso o marco.
  - 25951..25962 `s011..s043`: [INF] 4 marcos de color por clase (rojo, negro, verde, blanco) × 3 colores de estrella (blanco, azul, oro).
  - La ayuda (14691) dice: ≤5 estrellas blancas < 1..5 azules < 1..n de oro. [INF] Con `星等` 2..8: 6 = 1 azul, 7 = 2 azules, 8 = 3 azules.

## 2. Datos: `setting/big5/cardset.xml` (tabla corpus `cardset`)

- Hay 26 sets, **id 16..41**. `sprite_id` (圖號) vale 1 en todos.
- **Columnas** (DEFINE `_update22_26`):
  - id 編號, pic_id 圖號, name 套卡名稱, rewardtype 獎賞方式, explain 套卡說明.
  - **reward1..3 / amount1..3** = 兌換獎賞n / 數量n (id de item y cantidad).
  - **card1..card12** = 卡片1..卡片12. Ojo: el atributo de 卡片8 se llama `card`, no `card8`, por una errata del xml.
  - Enum de rewardtype: **全部=0** (se dan todas las recompensas) y **擇一=1** (elegir una).
- **Uso real de las columnas:** 4 a 7 cartas por set (卡片6 en 3 sets, 卡片7 en 1). reward2 aparece en 14 sets y reward3 en 8. 卡片8..12 no se usan.
- **Cartas compartidas:** 71, 72, 73, 74, 109, 118 y 142 están en dos o tres sets. Las 121 cartas están en al menos un set.
- **Ejemplos:**

| id | nombre | tipo | cartas | recompensas (id×n) |
|---|---|---|---|---|
| 16 | 噩夢狂想 | 全部 | 61-65 | 4780×20 |
| 19 | 芙蘿菈的願望 | 擇一 | 76-81 | 6020, 6021, 6022 |
| 26 | 轉生 | 全部 | 109-113 | 4028, 5014, 5988 |
| 31 | 工匠入門成名之作 | 全部 | 131-137 | 6018 |
| 41 | 泰莉的藝術支持者 | 擇一 | 177-181 | 6089, 6090 |

- **Los ids de recompensa no cuadran con la tabla de items actual.** En update22, 6018..6031 y 6080..6090 son items "Set effect: AP n / Agi n…" con `原型介面 70000`, y 4780 es un hechizo de Exorcista Lv176. [INF] Los ids vienen de una tabla de items antigua, de cuando el sistema estaba vivo, y en un remake habría que reasignarlos. Las cartas 131..135 ("recompensa del set X") sugieren que las recompensas de los sets 26..30 incluían originalmente la carta correspondiente.

## 3. Ventanas y controles (`ui.json`, `card.txt`)

### Álbum propio: 14500 "Collection card book" (721×411)

- **Cómo se abre:** botón 180 (`OnClickOpenCardBook`, tooltip "Collection card book [Alt+C]", hijo creado en la ficha de personaje 158). Con `game.setboltwindow` alterna entre mostrar y ocultar.
- **Pestañas:** radios 14511 "Set of cards", 14512 "Card list" y 14513 "Collection card book description" (`OnRadioCardBookChange`). Muestran respectivamente los paneles 14520, 14600 y 14690.

**Panel de sets 14520**

- **Cabeceras de ordenación:** 14521 "Set of cards", 14522 "Exchange", 14523 "Category" (static) y 14524 "Progress". `OnRadioSortCardSetTree` → `cardsettreesortitem(tree, col)`.
- **Árbol 14530** (`WND_CLASS_CARDSETTREE`, 19 filas, expand/collapse 2328/2329, tooltip 10044): `OnClickCardSetTreeItem` → `onclickcardsettreeitem(tree, 14630, 14532)`.
- **14532:** "Tips for setting cards", texto del set.
- [INF] La columna "Exchange" muestra 2002 "Redeemed" o 2003; "Progress" muestra cartas tenidas / total.

**Panel de lista 14600**

- **Radios de clase 14601..14605:** títulos `getstring(1992+i)`. `OnRadioCardListClass` → `changecardlistdisplayclass(list, 0..4, 14630)`.
- **Cabeceras de ordenación:** 14606 (vacía, [INF] columna "tengo"), 14607 "Serial number", 14608 "Name", 14609 "Category" y 14610 "Magnitude" (estrellas).
- **Lista 14620** (`WND_CLASS_CARDLIST`, 18 filas, tooltip 10042).
- **14622:** "Card tips", el `卡片提示`.

**Vista de carta 14630**, compartida por los dos paneles

| Ctrl | Contenido |
|---|---|
| 14631 | nombre |
| 14632 / 14633 | "No." / número, plantilla "0000" |
| 14634 | descripción (4 líneas) |
| 14636..14640 | 5 iconos de estrella |
| 14641 | marco (color de la clase) |
| 14642 | arte (icono 25001 + n) |

**Recompensas 14650**, dentro de 14630, en la vista de set

- **14651:** modo de reparto, 2023 "〈Rewards are all given away!〉" o 2024 "〈Please choose one of the gifts!〉".
- **14652:** "This set of cards can be redeemed for:".
- **14653..14655:** radios de recompensa 1..3. `OnSelectCardSetReward` no hace nada; el tooltip `ontooltipatcardsetreward` usa la plantilla 10041.
- **14656..14658:** cantidad.
- **14659:** "(Rewards will be given away)".
- **14660 "I want to redeem":** `OnClickDoRewardCardSet` → `sentmsgtorewardcardset(panel, 0|1|2)` según el radio marcado, o **-1** si no hay ninguno. [INF] Con -1 y tipo 擇一, el cliente muestra 2025 "Please select a reward!".

**Ayuda 14690**

- **14691:** texto largo de instrucciones. Dice que con clic derecho la carta se pega en el álbum y que una carta ya pegada no se puede volver a pegar. También explica las estrellas, los colores por clase, los dos modos de recompensa y que cada set se canjea **una sola vez**.
- **14692:** imagen.

### Álbum de otro jugador: 14700 "XXXXs card collection album" (552×411)

- **Cómo se abre:** opción de chat 14699 → `viewotherplayercardbook(dwNetID, nombre)`. [INF] Esa llamada enviaría C→S, y la respuesta abriría `CreateSimplfyCardBookWindow`.
- **Título:** `setotherplayercardbooktitle` pone la string 2013 "%s's card collection".
- **Pestañas:** 14701 "Set of cards" y 14702 "Card list" (la segunda arranca marcada).
- **Sets:** árbol 14720 con cabecera 14711.
- **Lista:** 14740, con cabeceras 14731 "Serial number" y 14732 "Name".
- **Vista de carta:** usa 14630, desplazada +288/+27.
- [INF] Strings asociadas: 2014 "%s is unwilling to share his collection of cards." y 2015 "%s is viewing your card album.", este último avisando al observado.

### Confirmación de uso: 14490 (popup)

- **Texto:** 14491 "Are you sure you want to add this card to the collection?".
- **Botones:** 14492 OK (`OnUseCardItem_OK` → `usecardaddtocardbook(USECARD_SLOT)`) y 14493 Cancel.
- **Creación:** `CreateUseCardVerifyWindow(slot)` la abre centrada sobre `WND_ITEM`. [INF] El exe original la llamaba al usar con clic derecho un item de categoría 51.
- **Error asociado:** 2022 '"%s" cannot be put into the card collection book. It is already in the card collection book.'

## 4. Bolsa de cartas: slots 453..502 (ventana 14770)

- **Corrección a `notas_oro_pd_emotes.md`:** la ventana que abre `OnOpenDollCardBagInterface` es la **14770**, no la 2270.
  - La 2270 (mismo título, "Makeup/card bag") solo la usa `test.txt`. Es una versión antigua con controles 2101..2125 y `OnChangeDollBankPage`.
- **Ventana 14770 "Makeup/card bag":**
  - Radio 14771 "Makeup carry-on bag" → panel 14780.
  - Radio 14772 "Card bag" → panel **14790**.
  - Se abre con el botón 3049 "Makeup/card bag" de la bolsa 3031. El botón no tiene `wsVisible`, y la función sale sin hacer nada si no hay `__CARD`, así que **en este cliente no se puede abrir**.
- **Panel 14790:**
  - Páginas 14796..14799, de 25 slots cada una: controles 14900..14999.
  - El Lua limita a `CARD_BAG_PAGE_MAX = 2`. Paginador: 14792/14793 (`OnChangeCardBagPage` ±1) y etiqueta 14791 "p / 2".
  - `game.inititemwnd(wnd, 4)` (FUN_0060f100, caso 4) marca como slot de item solo **50 controles, 0x3a34 = 14900 .. 14949**, con máscara 0x80000000.
  - FUN_00614xxx refresca `WND_DOLLCARD_BAG`: para `slot = 0x1c5..0x1f6` (453..502) pinta el control `slot + 0x386f` (control = 14447 + slot).
- **Mover items:** `OnDragCardBagItem`/`OnDropCardBagItem` → `dragcharitem`/`dropcharitem` (FUN_0050b9c0).
  - Si el destino está en 453..502, el item que se suelta debe tener categoría **0x33 (51, 卡片) o 0x40 (64, 字卡)**.
  - En un intercambio, si el origen está en 453..502, el item del destino también tiene que ser 0x33 o 0x40.
  - Si no se cumple, el cliente muestra la string **2021** 'Cannot put "%s" in the card bag!' y no envía nada.
  - El movimiento se envía con **C→S 0x12** (FUN_005c9dc0): `+0 u16 op=0x12, +2 u16 src, +4 u16 dst` (6 bytes).
  - Si es una división de pila: C→S 0x2F sub 0xB (FUN_005c7700(0xb, src<<16|dst, n)).
- **Usar un item de la bolsa:** `OnUseCardBagItem` → `usecharitem(slot, false, wnd)` (FUN_0050d9e0 → FUN_00559f90). No hay rama especial para la categoría 0x33.
  - Si el item es usable (flag 0x40000000) y su tipo de uso (+0x20) es 0 o 3, el cliente llama FUN_005cf760(slot, 0, 0).
  - Para slot ≥ 256 envía **C→S 0x132**: `+0 u16 op=0x132, +2 u32 slot, +6 u32 0, +10 u32 0` (14 bytes).
  - Para slot < 256 envía **C→S 0x2E**: `+0 u16, +2 u8 slot, +3 u32, +7 u32` (11 bytes).
  - [INF] Sin la ventana 14490, usar una carta (51) desde la mochila iría por este uso genérico, y el servidor decidiría qué hacer.
- **Uso práctico:** los únicos items de esas categorías que existen son los **101 字卡** (cat. 64: Guild Pay Slip, HBS Badge, cartas de letras del Word Bank) y ningún 卡片. [INF] El servidor no debería colocar items en 453..502 con este cliente, porque son inalcanzables desde la interfaz.
- **Nombres de categoría:** la string de nombre es 2168 + categoría; 2219 "Card" = 51.

## 5. Qué tiene que hacer el servidor

**Con el cliente original:**
- No implementar nada del álbum.
- Validar que en 453..502 solo entren categorías 51 y 64 al recibir C→S 0x12 o 0x2F/0xB. El cliente ya lo comprueba, pero el servidor debe repetirlo.
- Opcional: tratar C→S 0x2E/0x132 sobre un item de categoría 51 como "pegar en el álbum". [INF] El cliente no tiene forma de mostrar el resultado salvo con mensajes de sistema.

**Si el remake web reimplementa el álbum** [INF, diseño propuesto a partir del flujo Lua]:

1. **Estado por personaje:** un bitset de cartas (ids 61..181, caben en 128 bits) más un bitset de sets canjeados (16..41).
   - El servidor lo envía al entrar y en cada cambio, con algo como S→C `{u8 nCards, ids[]} + {u8 nSets, ids[]}`.
2. **Pegar una carta:** la petición equivale a `usecardaddtocardbook(slot)` y lleva el slot.
   - El servidor comprueba que el item del slot es de categoría 51 y obtiene su id de carta ([INF] `動態資料1`).
   - Si la carta ya está en el álbum, responde con la string 2022.
   - Si no, consume una unidad, activa el bit de la carta y envía el nuevo estado.
3. **Canjear un set:** la petición equivale a `sentmsgtorewardcardset(set, choice)`, con choice 0..2 o -1.
   - Comprobaciones: todas las cartas del set en el álbum (máx. 12), set no canjeado, y elección válida si rewardtype = 1 (si no, 2025).
   - Si todo es correcto: entregar reward1..3 × amount (todas si rewardtype = 0, o solo la elegida), marcar el set y responder 2010 "The set of cards has been redeemed!".
   - Si algo falla (incluida la mochila llena): responder 2009 "Failed to redeem the card set!".
   - El texto de ayuda no dice si las cartas se consumen al canjear. [INF] No se consumen: el set solo se marca como canjeado y las cartas se pueden compartir entre sets.
4. **Ver el álbum de otro jugador:** la petición equivale a `viewotherplayercardbook(netID)`.
   - Si el otro no comparte: responder 2014.
   - Si comparte: enviar su estado al solicitante (ventana 14700, título 2013) y avisar al observado con 2015.

## 6. Strings (fuente `string`)

| id | texto |
|---|---|
| 1992..1996 | All cards / Normal monster / Special monster / Character scene / Equipment props |
| 2002 / 2003 | Redeemed / Reserve |
| 2009 | Failed to redeem the card set! |
| 2010 | The set of cards has been redeemed! |
| 2013 | %s's card collection |
| 2014 | %s is unwilling to share his collection of cards. |
| 2015 | %s is viewing your card album. |
| 2021 | Cannot put "%s" in the card bag! (**la única que usa el exe**) |
| 2022 | "%s" cannot be put into the card collection book. It is already in the card collection book. |
| 2023 | 〈Rewards are all given away!〉 |
| 2024 | 〈Please choose one of the gifts!〉 |
| 2025 | Please select a reward! |
| 2219 | Card (nombre de la categoría 51) |

- **Textos de ventana:** 14491, 14652, 14659, 14660, 14691 (ayuda) y 14699, todos citados en §3.
- **Strings ajenas al sistema:** la msg 25241 'I want to redeem "Card Set Redemption"' no la usa ningún guion NPC.
