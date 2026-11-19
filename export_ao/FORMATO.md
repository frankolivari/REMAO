# Paquete de instancias (`remao-instancias`, versión 1)

Formato de intercambio para llevar las instancias (etapas `關卡` y `BOSS關卡`) de Myth Angels
Online a otro motor —el objetivo es Angels Online— y para editarlas o armar nuevas a mano.
Es JSON plano en UTF-8, una carpeta por paquete. Lo genera `export_ao/exportar.py` desde el
`content.db` de REMAO; lo valida `export_ao/validar.py`.

Todo lo que no sale de los datos del cliente y es una decisión nuestra está marcado **(h)**.

```
paquete/
  manifest.json          qué hay adentro, versión, reglas (h) usadas
  eventdef.json          nombres de acciones / condiciones / disparadores (eventdef.xml de MAO)
  instancias/<id>.json   la instancia: textos, tiempos, entrada/salida, premio, llave, fin
  mapas/<id>.json        el mapa: objetos, generadores, puntos, rutas, eventos, diálogos
  tablas/monstruos.json  los monstruos que salen (resumen + fila completa de monster.xml)
  tablas/simpleai.json   las reglas de simpleai.xml que usan esos monstruos
  tablas/hechizos.json   hechizos (resumen + fila completa de magic.xml)
  tablas/items.json      objetos (llaves, botín, recompensas de eventos)
  tablas/botin.json      tablas de botín (serv_drop.xml)
  tablas/npcs.json       NPC que ponen los eventos (MAKE_NPC) o los generadores
  tablas/textos.json     msg.xml / string.xml que se usan (diálogos, carteles, gritos)
  graficos/              (ver «Gráficos», más abajo)
```

## Identificadores

Los ids son los de MAO (mapa, monstruo, objeto, hechizo, texto). El adaptador de destino los
**reasigna** a un rango propio (ver el adaptador) y reescribe las referencias; por eso los
eventos usan siempre ids de este paquete.

## instancias/&lt;id&gt;.json

| campo | qué es | de dónde |
|---|---|---|
| `nombre`, `texto` | nombre y descripción (nivel sugerido, gente, llave) | stage.xml `name`, `文字檔` |
| `jefe` | etapa de jefe (`BOSS關卡`) | `名稱備註` |
| `tiempo_base_s` | el tiempo de referencia del reloj y del puntaje | `副本基本時間` |
| `entrada` | casilla de llegada | TAG del destino de mapselect.xml (`地圖tagN`), si no el TAG 2 |
| `salida` | a dónde lleva Castle | `副本入口` / `副本入口tag` |
| `siguiente` | la de Next | `下一關1` |
| `abre` | la que se habilita al terminarla | `開啟副本開關` (h: candado) |
| `llave` | objeto que se gasta al entrar | `進入需求物品` / `刪除數量` |
| `premio` | exp, exp de habilidad, plata y tablas de botín | `副本經驗`, `副本經驗2`, `副本金錢`, `副本掉寶N` |
| `fin.eventos_marcador` | eventos que corren SHOW_SCORE_BOARD (terminan la corrida) | eventos del .mpc |
| `fin.jefes` | si no hay marcador: termina al caer el último de estos (`王`) | monster.xml `王` (h) |
| `fin.dialogo` | (si está) el NPC cuyo diálogo corre SHOW_SCORE_BOARD: la etapa termina al hablarle con sus condiciones cumplidas (casi siempre la variable 0 = 9 y el último grupo muerto); no hay final por `王` | guion del mapa |
| `reparto`, `copias_max` | `隊伍或個人`, `平行空間` | stage.xml |

## mapas/&lt;id&gt;.json

- `ancho`, `alto`, `casilla` (32 px), `archivo` (.mpc original), `radar`, `musica`, `brillo`, `clima`.
- Monstruos con guion del servidor (AI >= 200, no `王`) parados junto a generadores por evento
  que nada saca: al empezar la pelea desaparecen y salen esos grupos (h, `parches.disparadores_servidor`).
- `objetos`: cada objeto del .mpc: `obj` (número de server.obd / mapobj.obd / npc.obd), `clase`
  (`otro`, `marca` = TAG-*, `casa`, `npc`, `generador`, `recurso`), `x`, `y` en casillas, `tag`,
  y `evento` si lo tiene. Un objeto con `tag` lo puede cambiar `CHANGE_STATICOBJ`; si el objeto que
  queda tiene `SP_ATTRIB_HITTEST` tapa el paso (columnas, paredes invisibles `TAG-黃2(4格)`).
- `generadores`: `tipo` (`monstruo` / `npc`), `ref`, `x`, `y`, `cantidad`, `radio`, `grupo` (el
  TAG del generador: lo nombran GENERATE, ENABLE_GENERATOR y la condición GENERATOR_ALIVE),
  `evento` (el que corre al morir: disparadores 11 / 4), `por_evento` (no sale solo: lo saca un
  evento o un guion), `una_vez`, `dialogo` (NPC), `ruta`.
  - `pos` (u16[17] del registro, el parametro 位置 de SET_GENERATOR) y `pos_casillas`: si esta,
    los monstruos salen en una casilla al azar de esas marcas TAG-* (no al lado del generador). Las
    olas de Protoss battlefield tienen el generador en la sala del jefe y el 位置 en la entrada.
  - GENERATE [grupo, 位置]: 0 donde dice el generador, 1 donde esta el objeto que dispara, 2 lo
    del generador (max). Tambien saca generadores de NPC (`tipo: npc` con `por_evento`).
  - Si todas las `pos_casillas` caen en pared o fuera del mapa, el monstruo es una "bandera" (h): se
    queda quieto ahi, donde nadie lo alcanza, y los eventos lo cuentan con GENERATOR_ALIVE (Hyakki
    Festival 287). GENERATOR_ALIVE cuenta tambien los NPC de generador.
  - GENERATE sobre un generador fijo (no `por_evento`) ya muerto lo vuelve a sacar.
  - `contadores` del mapa (h): cada GENERATE de ese grupo agrega un monstruo quieto en la casilla del
    generador (Dark cave 299, grupo 137).
  - `parche: true` = hipotesis de REMAO (h) para lo que hacia un guion del servidor que no viene
    en el cliente (ver `game/server/parches.py`); `tras_grupo` + `demora`: sale N s despues de que
    algo saca ese grupo (una vez por copia).
- `puntos`: `{TAG: [[x, y], ...]}` (llegadas, saltos, lugares de MAKE_NPC).
- `rutas`: `{id: [[x, y], ...]}` rutas de patrulla.
- `eventos`: `{id: {cursor, disparadores: [{disparo, alguna, si: [condiciones], hacer: [acciones]}]}}`.
  - `disparo`: 0 ninguno (relojes), 1 pisar, 2 apretar, 3 chocar, 4 muerte (grupo), 5 tiempo,
    10 al crearse, 11 muerte (personal), 14 entrar al mapa, 15 tiempo límite en cero.
  - condición: `{"cond": "GENERATOR_ALIVE", "args": [101, 0, 0], "no": true?}`; `alguna`: basta una.
  - acción: `{"accion": "CHANGE_STATICOBJ", "args": [101, 61000]}`.
  - Los nombres son los `EVENT_COND_*` / `EVENT_ACT_*` sin prefijo; qué es cada argumento está en
    `eventdef.json` (`params`: nombre, tipo, lista de valores). Comparadores (`ComboEqual`):
    0 =, 1 <, 2 >, 3 <=, 4 >=, 5 !=.
- `guion`: los diálogos del mapa: `{nodo: {msg, siguiente, cara, opciones: [{msg, ir}], pasos:
  [{si, alguna, ir} | {hacer}]}}`; `msg` es un id de `tablas/textos.json`.
- `relojes`: los `計時器` (TAG, evento): corren el disparador 0 de su evento cada vuelta.
- `barreras`: casillas que tapa cada TAG (informativo; lo recalcula el motor).

## tablas

- `monstruos[id].datos` es la fila completa de monster.xml: `主動` (radio de aggro), `逃跑`,
  `SimAI/SimAI2/SimAI3` (reglas de `simpleai.json`), `攻擊法術1..4`, `補血法術1..2`, `王`,
  inmunidades, elementos… `resumen` son los campos que usa el servidor (hp, ataque, defensa…).
- `simpleai[id]`: `cond_type`, `cond_v1`, `cond_v2`, `trigger_interval` (s) y `動作N`, `動作N機率`
  (%), `動作N值1..3`, `動作N喊話`. `變換AI` cambia de regla; `強迫產生器產生一隻怪` saca un monstruo
  del generador (así aparecen los jefes con "trigger").
- `hechizos[id].datos` es la fila de magic.xml (`對象`, `射程`, `範圍`, `hp`, `平均傷害`,
  `持續時間`, `前置時間`…).

## Gráficos

`graficos/` lleva los archivos del cliente de MAO que hacen falta para dibujar los mapas del
paquete (el `.mpc`, los pinceles, los `.shp` de objetos, monstruos, NPC y efectos, y los
`.obd` con sus definiciones), con las mismas rutas que en los `.pak`. Son del juego: el
paquete es para uso privado y **no se publica**.

## Editar

- Cambiar números (tiempos, premios, monstruos de un generador, textos) es editar el JSON.
- Una instancia nueva: copiar un `mapas/<id>.json` + `instancias/<id>.json` con otro id, cambiar
  generadores y eventos. Los eventos se escriben con los nombres de `eventdef.json`.
- `python3 export_ao/validar.py paquete/` revisa que todo lo nombrado exista (TAGs, grupos,
  monstruos, textos, eventos) antes de llevarlo al juego.
