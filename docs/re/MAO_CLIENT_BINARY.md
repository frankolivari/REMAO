[← Reverse engineering](../REVERSE_ENGINEERING.md)

# MAO client binary: loader, `bao.dat` and client-side rules

Static analysis of the Myth Angels Online / 天使之戀2 client 7.7.8.4 (`AOMYTH-ANGELS2.EXE` + `bao.dat`), done for
interoperability with REMAO. Nothing was executed. Tools: `objdump` (binutils 2.42, already installed) plus small
stdlib-only Python scripts in `/home/claude/re_exe/tools/` (listed at the end). All addresses are virtual addresses
(image base `0x400000` for both files).

Notation: **[P]** = proven by bytes/disassembly at the given address; **[H]** = hypothesis / interpretation.

## 1. Files

| File | Size | MD5 | What it is |
|---|---|---|---|
| `AOMYTH-ANGELS2.EXE` | 1 683 456 | `0dc8138ba82fccedeab6cabf6f1b1b02` | MFC launcher/patcher ("loader 4.5"), PE32 GUI, linked 2017-07-07 |
| `bao.dat` | 5 042 176 | `56c9c7b641c65319bcd0adbb6ebd7e8a` | **The game executable itself**: plain, unpacked PE32 GUI, MSVC 9.0 (VS2008) linker, linked 2023-03-29, entry `0x7be89f`, relocations stripped |
| `error.log` | 867 | | crash dump written by the game (EIP `0x0079E99A`) |

## 2. The loader (`AOMYTH-ANGELS2.EXE`)

- Imports: KERNEL32 (incl. `CreateProcessA`, `CopyFileA`, `CreateToolhelp32Snapshot`, `TerminateProcess`), WININET
  (FTP + HTTP update), ADVAPI32 registry, SHELL32 `ShellExecuteA`, MFC. **No** `VirtualAllocEx`/`WriteProcessMemory`/
  `ReadProcessMemory`: it does not inject or unpack anything. [P]
- Notable strings: `patch.aomyth.com`, `update.ini`, `version.ini`, `\update\`, `%s\data1.pak`, `%s\data6.pak`,
  `%s\loader%02d.exe`, `reg.ini`, `http://www.aomyth.com/notice.php`, `.../download.html`, `.../pay/members.jsp`,
  `SOFTWARE\Microsoft\Internet Explorer\MAIN\FeatureControl\FEATURE_BROWSER_EMULATION` (pointer kept in the global
  `0x4661e8`; at `0x4039a9..0x4039e6` the loader reads value `ANGEL2.exe` under HKCU and writes `10000` if it differs,
  so the embedded web page runs in IE10 mode). Crypto constants: AES T-table
  `0x452130` (MFC/IE helper, not used for the game), CRC-32 `0x466384`. [P]
- String table resource id 24 = `bao.dat`, id 23 = 執行天使之戀2失敗 ("failed to run Angel Love 2"), id 25 = 複製檔案失敗
  ("copy failed"). [P]
- **Launch** (function `0x404b70`): `LoadString(24)` → `"bao.dat"`; `sprintf("./%s", ...)` or `sprintf("./%s %s", ...)`
  (`0x451eb8` / `0x451ec0`); debug print `"exec %s"`; then `0x403140` calls
  `CreateProcessA(NULL, cmdline, 0, 0, FALSE, CREATE_DEFAULT_ERROR_MODE, NULL, <exe dir>, &si, &pi)` at `0x4031d7`. On
  failure it shows string 23. [P]
  - "Start" button path (`0x405386`): `./bao.dat` with no arguments.
  - Web-login path (`0x40e230`): reads the DOM fields `gameAccount` and `loaderParameter` of the embedded page and runs
    `./bao.dat -vslogin <account> <parameter>` (`0x454c04`). `bao.dat` has the matching parser (`"vslogin-get args"`,
    `0x840be0`). [P]
- The hard-coded name `angel2.exe` (`0x451f20`) is used only by `0x403020`, a Toolhelp process-list scan
  (`CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS)` / `Process32First/Next` + case-insensitive name compare), i.e. to
  detect a running game before patching ("close all game programs first", string 3). The loader has no `Exec` /
  `CloseExecTitle` strings, so those `LOADER.INI` keys are not read by this build (legacy). The executable actually
  started is always `bao.dat`. [P; what the scan does on a match was not followed]

So "angel2.exe" is just `bao.dat` under another name: Windows `CreateProcess` runs a PE regardless of its extension.

## 3. `bao.dat` format: recovery

`bao.dat` is **not packed, compressed or encrypted**: valid `MZ`/`PE` headers, sections `.text` (raw 4.43 MB, entropy
6.26), `.rdata`, `.data`, `.rsrc` (7 KB), normal import table (DDRAW `DirectDrawCreateEx`, DINPUT8, DSOUND, WS2_32,
IPHLPAPI, IMM32...), MSVC RTTI (~290 classes: `CStageProc`, `CCharObject`, `CPlayerObject`, `CNetObject`,
`CCrypt_BLOWFISH`, `CCrypt_RIJNDAEL`, `CCrypt_MARS`, `CCrypt_RC62`, `CCrypt_XOR`, `PetNurture`, ...). The code is
compiled essentially without optimisation (frame pointers, every local on the stack), which makes it easy to read.

Verification against `error.log`: the 24 code bytes `8B 08 8B 15 E8 AC 4A 01 52 8B 41 64 FF D0 89 45 FC 81 7D FC C2 01 76 88`
occur exactly once in `bao.dat`, at file offset `0x39dd9a` = VA `0x39dd9a - 0x400 + 0x401000` = **`0x0079E99A`**, the
crash EIP. [P] The "recovered" image is therefore a byte-identical copy: `/home/claude/re_exe/angel2_recovered.exe`
(SHA-256 `623b47c1...0cc0`).

What the crash was (function `0x79e940`): a DirectDraw surface `Lock` retry loop — `IDirectDrawSurface7::Lock`
(vtable `+0x64`) on the global surface `[0x14aace8]`, retrying while the result is `DDERR_WASSTILLDRAWING`
(`0x8876021C`) and calling `Restore` (`+0x6c`) on `DDERR_SURFACELOST` (`0x887601C2`). `EAX=0` at the fault means the
surface pointer was NULL (the back buffer was never created, e.g. the 1600x900 window mode from `bao.ini` failed).
It is a rendering-init failure, not game logic. [P for the code, H for the cause]

## 4. Engine timing [P]

- Main loop `0x796110` (PeekMessage loop) → app vtable `+0x78` = `0x48b7b0`.
- `0x48b7b0` runs one logic step when `0x6ed300` says a frame is due, otherwise `Sleep(1)`. Time is
  `GetTickCount() * 1024.0 / 1000.0` (`0x6eaa70`); the frame budget is `0x400 / fps` with `fps = [0x8949c8] = 60`
  (initialised data; its setter `0x6ed260` has no callers). Logic steps per frame `[app+0x24] = 1` (ctor `0x4885ce`).
- So **the client simulates at a fixed ~60 ticks/s** (17/1024 s = 16.6 ms per tick). All "frames" below are these
  ticks.

## 5. Movement (client) [P]

Positions of map objects are 16.16 fixed-point pixels at `+0xc4` (x) / `+0xc8` (y); tile = 32 px
(`(px + 31) >> 5`, map cell size `[map+0x10]`).

**S->C 6 – move** (handler `0x584bc0`, opcode = index in the `CStageProc` table, see §9):

| Offset | Type | Meaning |
|---|---|---|
| +0x02 | u32 | object id |
| +0x06 / +0x0a | i32 | segment start x / y (px; `-1,-1` = append to current path) |
| +0x0e / +0x12 | i32 | segment end x / y (px) |
| +0x16 | u16 | **speed** → `obj+0x358` |
| +0x18 | u8 | z (height) velocity → `obj+0xd8 = v << 16` (jumps) |
| +0x19 | u8 | non-zero = play `Dead` action while sliding |

Catch-up ratio: `r = |current → end| / |start → end|` (1.0 if start = end), stored in `obj+0x3f4`; if `r > 2.0`
the object is teleported to the end point instead (`0x584d52`, constant `2.0` at `0x83b9a8`).

Per-tick velocity (`0x435280` and `0x436ff0`, identical code):

```
v = ftol( r * (speed * 4 / 100.0) * 65536 )      // 16.16 px per tick  (0x4352cd..0x4352fc)
MoveTo(x_end, y_end, v)                           // 0x4ef870: (vx,vy) = unit(dx,dy) * v
each tick: pos += (vx, vy)                        // 0x4bac20 (split into sub-steps by 0x4f1a60, same total)
```

So **one speed point = 0.04 px/tick = 2.41 px/s = 0.075 tiles/s**; speed 100 (the default written by the `CCharObject`
constructor `0x426640`, at `0x426784`) = 4 px/tick ≈ 241 px/s ≈ 7.5 tiles/s. A GM/debug key handler (`0x5ddc37`) changes the own
speed in steps of 10, clamped to 0..400 (`0x190`).

The local player does **not** move by itself: a click runs the client A* (`0x437120`), keeps at most **5 waypoints**
(`0x4351e0`) and sends **C->S 4** (`0x4ea810`): `u16 op=4, u16 cur_x, u16 cur_y, u8 n, u16 ?, n x (u16 x, u16 y)` (px).
It refuses while the player has state 0x0c or 0x19 (`"NO_CONTROL_MOVE"`). Then it waits for S->C 6 like any other
object. S->C 3 (`0x584670`) = stop at `[x][y]` (warps if the tile differs); S->C 8 (`0x584e80`) = remove object.

## 6. Actions, attack timing and range [P]

**S->C 11 – action** (`0x584f70`, `"OnAction() SetServerAction"`): `+0x02` actor, `+0x06` target, `+0x0a` u8 action
(0..0x2e, picks the animation set), `+0x0b` u8, `+0x0c` u16 **wTime in ms**, `+0x0e` u8 hand/style. The client only
converts it: animation length = `wTime * 60 / 1000` ticks (`0x5855d2`); animation speed bucket = first `i` with
`wTime >= thr[i]` in `thr = 1000, 933, ..., 66` (`0x893a9c`) → `val = 8,8,8,8,8,8,8,8,7,6,5,4,3,2,1` (`0x893a60`), +3
when `+0x0e == 2`. The gather window uses the same `wTime` as its progress time.

- **The attack interval is decided by the server** (it is the `wTime` it sends). The client's auto-attack
  (`0x43ef40`, `"ProcAutoModeAttack"`) only re-requests the attack every **20 ticks (333 ms)** while the target is in
  range.
- **Range check** (`0x4363a0` → `0x435480` → `0x6bb0d0`, a 500x500 table of Euclidean distances): in range when the
  Euclidean distance between the two tiles is `<= range + 0.5` (`0.5` at `0x83df58`). `range` = weapon item
  `attack_distance` (item record `+0x108`), 1 if unarmed; for skills the magic `shoot_range` (magic record `+0x110`,
  set by `Cast()` `0x440320`). Against objects with flag `0x80040202` the minimum is 4 (attack) / 2 (skill), i.e.
  4.5 / 2.5 (`0x83df48`, `0x83df3c`).
- **Cast pre-checks** (`0x440320`): if the skill has `cost_mp` (magic `+0x124`) and MP < cost → string 489
  "Insufficient MP."; else if it has `cost_sp` (`+0x12c`) and SP < cost → string 490 "Insufficient SP.". No time check.

## 7. Combat results [P]

**S->C 12 – hit result** (`0x586e60`): `+0x02` victim id, `+0x06` attacker id, `+0x0a` u8 result, `+0x0b` u32 damage
(shown as is: `FlyHP...`/`FlyCriticalHP2`), `+0x0f` u16 hit-stun ms (→ `Hurt` for `ms*60/1000` ticks, `0x439510`),
`+0x11` u32 weapon/sound id for the hit sound (`0x43b510`), `+0x15` u32 skill id (0 = normal attack).

The client's damage meter (`0x5af200`, display `0x5f4960`: 命中 / 失誤 / 爆擊 / 被擊中 / 被爆擊 / 閃躲 / 格擋 / 抵抗)
classifies the result byte:

| Result | Attacker counts | Victim counts | Visual |
|---|---|---|---|
| 0 | miss | **dodge** (閃躲) | |
| 1 | hit | hit | |
| 2 | **critical** | hit + crit received | critical number |
| 3 | – | – | special (creates object, `0x587fb0`) |
| 4 | heal (category 1) | – | heal number |
| 5..9 | hit | hit | plus effect `Magic070_Collide`, `Magic120_Collide`, `Magic053_Burst`, `Magic036_Ice2`, `magic055` (jump table `0x5880f0`; probably the element procs) [H for "element"] |
| 10 | miss | **block** (格擋) | |
| 11 | miss | **resist** (抵抗) | |

There is no client formula for hit, dodge, critical multiplier or damage: the server sends the final number.

## 8. Stats, SP and cooldowns [P]

- **S->C 65 – own stats** (`0x582040`, `"OnSelfEx() UpdateSP"`): u32 HP, HPmax, MP, MPmax (`+0x02..+0x0e`), u16 SP,
  SPmax, BP, BPmax (`+0x12..+0x18`), then ~20 u32/u16 stat pairs (`+0x22..+0xa2`, `+0xd6`, `+0xda`) and `+0xe7..+0xec`.
  The client stores and displays them; **it does not compute attack/defense/hit/dodge/crit itself**.
- **SP lamps**: the HUD uses `lamps = SP / 100` and the bar `SP % 100` (`0x582519`); `Cast()` compares the raw SP with
  magic.xml `cost_sp`. So on the wire **100 SP = 1 lamp** and `cost_sp` is in hundredths of a lamp.
- **Cooldowns are server-driven**: **S->C 28** (`0x58c0d0`, `"OnUpdateData2"`) = `u32 obj, u8 n, n x {u8 type, u32 a,
  u32 b}`, dispatched through a second table of 99 sub-types (`this+0x188c8`, built in `0x592d90`). **Sub-type 3**
  (`0x59a640`) = cooldown: `a` = magic id, `b` = duration in ms (0 clears). It is stored as `b/1000` whole seconds with a
  `time()` timestamp in a map at `player+0x36d8` (`0x43d8d0`); remaining = `dur - (now - start)` (`0x43d7f0`). Uses:
  auto-potion skips items on cooldown (`0x5632e0`), the shortcut overlay is drawn only when magic.xml `magic_time`
  (record `+0x1fc`) is ≥ 1000 ms and shows `remaining*100 / (magic_time/1000)` % (`0x620203`). `Cast()` has no
  cooldown or global-cooldown check of its own.
- magic.xml columns the client reads (loader `0x6a8c10`, 0x300-byte records in table `[0x13b48fc]`): `cast_time`
  `+0x1f4`, `hit_time` `+0x1f8`, `magic_time` `+0x1fc`, `period` `+0x200`, `time` `+0x204`, `hit_repeat` `+0x208`,
  `CDReduce` `+0x298`, `repeat_period` `+0x2b0`, `range` `+0x114`, `shoot_range` `+0x110`, ... (150 columns).
  monster data (`0x6a38b0`, table `[0x13b48b0]`): `move_speed` `+0xc0`, `attack_speed` `+0xc4`, `attack_distance`
  `+0xc8`.

Other sub-types of S->C 28 identified by their strings: 1 equipment change, 5 gather window, 10 skill change window,
17 pet command, 41 job exp, 44/45 equipped active/passive secret skill, 51 magic strength, 53/54 weapon visuals, 72 a
module scan requested by the server (reports to C->S `0x43`) — full list in `tools/out/s2c28_subtypes.txt`.

## 9. S->C dispatch table [P]

`CStageProc` builds a 512-entry table of member-function pointers at `this+0x14a38` in `0x57d780`; the opcode is the
index. 196 handlers are registered (same count as in the REMAO catalogue). The full list with the strings each handler
uses is in `/home/claude/re_exe/tools/out/s2c_handlers.txt`. Handlers confirmed in this pass:

| Op | Handler | Meaning |
|---|---|---|
| 0 | `0x580440` | own character / enter (`OnSelf()`) |
| 3 | `0x584670` | stop at x,y |
| 6 | `0x584bc0` | move (§5) |
| 8 | `0x584e80` | remove object |
| 11 | `0x584f70` | action + wTime (§6) |
| 12 | `0x586e60` | hit result (§7) |
| 28 | `0x58c0d0` | batched updates, 99 sub-types (§8) |
| 65 | `0x582040` | own stats, HP/MP/SP/BP (§8) |
| 313 | `0x58cea0` | magic effect (`OnMagicEffect`) |

## 10. Impact on REMAO (h) rules

| REMAO rule | What the client says | Confidence |
|---|---|---|
| `vel_puntos_jugador` 130 px/s, `vel_casillas_por_punto` 1/32 ("1 point = 1 px/s") | Speed travels in S->C 6 (u16). Client: **1 point = 0.04 px/tick = 2.41 px/s = 0.075 tiles/s**; default 100 = 241 px/s. REMAO's 130 px/s equals speed ≈ 54. The player's base speed value itself is chosen by the server (not in the client). | Unit: proven. Player value: unknown |
| Monsters move at `move_speed` px/s (`world.py:205`) | Same unit as above. If the original server sent monster.xml `move_speed` unchanged (likely, same name and 100-185 range), REMAO monsters move 2.4x slower than the original. | Unit: proven; "server sent it raw": hypothesis |
| Catch-up when client and server disagree | Client speeds up by `|cur→end| / |start→end|`, teleports if > 2.0. A web client can copy this. | Proven |
| `ataque_base_ms`, `vel_atk * 12`, `monstruo_intervalo_min_ms` | Server rule: S->C 11 `wTime` (ms) sets each action's length; client auto-attack retries every 333 ms. No interval formula in the client. | Proven (no client rule) |
| `hab_cd_min_ms`, `hab_global_ms`, `hab_buff_permanente_s` | Cooldowns come from the server (S->C 28 type 3, ms, kept in whole seconds); no global cooldown in the client. The display uses magic.xml `magic_time` as the cooldown length. | Proven (no client rule) |
| `critico_mult`, `precision_*`, `atk_*`, `def_por_nivel`, `hp_base`/`mp_base`, `CLASE_HP` | All derived stats arrive already computed (S->C 65) and damage arrives final (S->C 12). Not recoverable from the client. | Proven (no client rule) |
| `world.py:1493` "(h) el fallo cuenta como esquive / bloqueo" | The client distinguishes dodge (0), block (10) and resist (11), all counted as the attacker's miss; crit = 2; heal = 4. | Proven |
| Range `+0.5` / `+0.6` (`world.py`) | Client: Euclidean tile distance `<= range + 0.5` for attacks (weapon `attack_distance`, 1 unarmed) and skills (`shoot_range`); min 4.5 / 2.5 against flagged objects. `+0.6` in REMAO is slightly looser. | Proven |
| `sp_interno` (h): magic.xml SP / 消耗SP燈 in hundredths of a lamp | Confirmed: client shows `lamps = SP/100` and checks `SP >= cost_sp` directly. (REMAO's internal 1000/lamp is fine if converted; per-hit gains are server rules.) | Proven |
| `refuerzo_prob`, durability loss, pet satiety/intimacy, death exp, drop rates, regen | Not in the client (consistent with the existing REMAO notes: these come from server messages such as S->C 401). | — |
| `pisar_radio` | Not re-examined here. | — |

## 11. Method and tools

1. Triage with the reverse-engineering skill's `triage.py` (stdlib): both files are PE32; `bao.dat` has normal entropy
   and imports, so it is not packed.
2. Byte search for the `error.log` code bytes → VA match.
3. `objdump -d -M intel` for both files. Inline switch tables in `.text` desynchronise a linear sweep, so
   `tools/redis.py` finds the 729 `jmp [reg*4+table]` / byte-index tables and disassembles the gaps between them.
4. Navigation and reading: `tools/dis.py` (function bounds, callers, string/IAT annotation, constant xrefs),
   `tools/fnscan.py` (functions matching several patterns), `tools/lift.py` (a small symbolic lifter that turns the
   unoptimised MSVC code into pseudo-C assignments, calls and branches), `tools/rtti.py` (classes → vtables),
   `tools/imports.py`, `tools/rsrc.py` (string tables), `tools/bstr.py` (Big5 strings), `tools/s2c_table.py` and
   `tools/s2c_names.py` (handler tables).

Not done / open: naming all 196 S->C handlers and the 20 stat pairs of S->C 65 one by one; the server-side values of
the player's base speed, SP gain per hit and cooldown lengths cannot be obtained from the client.
