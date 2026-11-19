# MAO client: Achievements (60001), titles, popups, packets

Evidence comes from `decomp.c`, `achievement.txt` (Lua) and `ui_v3.json`. (inf) marks an inference.

## Data record (achievement.xml loader FUN_006a70e0; table DAT_013b48dc[1..3000], 0x84 bytes per record)
+0 id, +4 main_type, +8 sub_type, +0xc name, +0x10 special_name (稱號), +0x14..+0x40 rule1..4 (type,p1,p2), +0x44 difficulty, +0x48 visible, +0x4c finish_id_visible, +0x50 rewarditem_id, +0x54..+0x78 ability1..5 (type,value), +0x7c description, +0x80 ach_disable. Ids must be under 0xbb9 (3000).
- Enums (inf, matched against the UI): main_type 0 一般 / 1 副本 / 2 任務 / 3 系統 / 4 運氣 / 5 其他 (stat labels 60132..60137). sub_type 0..17 = appdata of buttons 60014..60031, three per main type (sub/3 = main): 0 一般(Misc), 1 角色, 2 技能 | 3 普通, 4 Extra, 5 特殊 | 6 主線, 7 支線, 8 其他 | 9 戰鬥, 10 幸福, 11 活動 | 12 打寶, 13 裝備, 14 神祕 | 15 寵物, 16 座騎, 17 探索.
- difficulty 0..3 = 藍/銅/銀/金 (inf, from the icon order metal_04..metal_01). visible: 否=0, 是=1, 完成後顯示=2 (inf, from how the code treats the values).
- ability type (FUN_005b0b70 switch; string ids): 0 MaxHP(561) 1 Attack(2129) 2 Defense(2114) 3 Accuracy(2117) 4 Block(2125) 5 Critical(2126) 6 AtkSpeed(594) 7 FireRes(2122) 8 LightningRes(2121) 9 DirectDmg(2266) 10 MaxMP(562) 11 Spell(2115) 12 Ward(2116) 13 Agility(2118) 14 Stamina(2119) 15 Soul(2120) 16 MoveSpeed(2128) 17 IceRes(2123) 18 ShadowRes(2124).

## Player state (player + 0x3a30 = achievement sub-object)
- +0x4670 bitset[0x200]: completed. +0x4870 bitset[0x200]: reward claimed. +0x4a70 byte[id]: progress 0..100. +0x5ac0 u32: chosen title achievement id.
- +0x5a70 short[4]: completed count per difficulty. +0x5a78 short[6]: completed count per main type. +0x5a84 short[30]: ability totals. All three are recomputed on the client.

## Window 60001 (Lua CreateAchInfoWnd; opened by the main-bar button 60189 "Achievements [Alt+H]" or by command menu 5)
- Left side: 6 main labels (60002..60007) and 18 category icon buttons (appdata = sub_type). OnCommandAchType resets scrollbar 60038 to 0, leaves statistics mode and calls updateachinfo(sub). The page opens on sub_type 0. updateachinfo(-1) redraws the current page; the page number is stored at +0xd0 of header 60009.
- Header 60009 shows "%s - %s" = main label text + category button text.
- List build (FUN_005b1240): goes from id 3000 down to 1 (newest first) and keeps records with sub_type == page:
  - visible==1: shown only if finish_id_visible==0 or that achievement is completed. With ach_disable==1 (關閉此成就) the record shows only when completed.
  - visible==2 (hidden): shown only when completed.
  - visible==0: never listed, never counted, no popup.
  - "Hide completed" (Lua WND_CLOSE_ISFINISH toggled by SwitchIsFinishAch, button 60011) skips completed rows. The button text becomes 2976 "Show completed achievements" while hiding, and 2977 "Hide completion achievements" otherwise.
- 6 rows (buttons 60032..60037, no OnCommand). Scrollbar shown when more than 6 entries, range n-6.
  - Row i: name in 0xea88+4i (60040...), description in 0xea89+4i, reward line in 0xea8a+4i, medal icon in 0xea87+4i, progress label in 0xea9f+i (60063..) with "Progress: %d%%" (3024, capped at 100).
  - Medal icon = 60030 + 5*difficulty + progress/25 (metal_04_0..metal_01_4, 5 fill stages).
  - Reward line = "<Ability>+<v> " for each non-zero ability, then reward item proto_name+name, then "Title:" (2960) + special_name+4 (skips the "/c$N" color prefix).
  - Reward-line color (FUN_0065f720 on the reward static): not completed → 30024 grey (128,128,128). Completed with no reward item or reward already claimed → 60002 green. Completed with reward unclaimed → 30013 red (255,0,0). This is the "red letters" of string 3495, which is only a loading tip (one of 0xda0..0xdaa) and is never referenced by code.
- Statistics (button 60010 → CreateAchStatic → showachstatic(1), FUN_0051df40) shows panel 60128 and hides the scrollbar:
  - Per main type (60139..60144): completed visible>0 count × 100 / total visible>0 count, shown as "%d%%".
  - Per difficulty (60145..60148 = d 0..3, x = 500/360/220/80): completed visible>0 counts.
  - "Achievement ability" (60170+t): sum of the abilities of **all** completed achievements, any visible value (FUN_0051e340/FUN_0051e3c0).
  - While in statistics mode, scrolling and the hide toggle do nothing. A category click returns to the list.

## Equipping / drag
- `game.dragach` / `game.dropach` are NOT in the Lua binding table (neighbors: initachwnd 0x508880, initSpecialNamewnd 0x5088a0, decidespecialname 0x51e580, updateachinfo 0x51dd00, showachstatic 0x51df40, finishashWnd 0x51dd30). OnDragAch / OnDropAch are never attached to any control.
- String 2958 (0xb8e) is never fetched through FUN_00651900. No equip slots exist in this client: the feature is dead (likely left over from AO).
- The client sums bonuses over every completed achievement with no slot concept. +0x5a84 is read only by the display, so the server applies the real stats. (inf) The bonuses are always active.

## Titles
- Character window 33800: "Title" 33861, editable box 33862 (player+0x278, limit 16), button 33866 (icon 60009). The button is shown only if `game.isdef('__ACHIEVEMENT')` (charinfo.txt L111-129) and opens ShowSpecialNameWnd → window 60122.
- initSpecialNamewnd (FUN_005b0820): list 60124 (5 rows, single check) holds the raw special_name of every completed achievement whose special_name is non-empty, in ascending id order. Scrollbar 60125 when more than 5.
- "Sure" 60126 → decidespecialname (FUN_0051e580): for the checked row, finds the completed achievement whose special_name matches the row text (strcmp), sets +0x5ac0 = id and sends C→S 22/76. The window then closes. 60127 "Disabled" → OnCloseAutoDiscardWnd (Cancel). There is no "clear title" action.
- A free-text title can also be typed into 33862: validation 641 "It cannot contain white space, special characters and indecent text.", then C→S 64.
- Display: S→C 68 kind 1 writes player+0x278 (FUN_005fa850). Spawn packets ops 2/4 also copy +0x278. The head nameplate (FUN_00617de0, windows 0x32cc+ShowCharWords) shows the name in 13007, the **title on the second line under the name** (13008) when ShowCharWords ≥ 1, and the guild in 13009 when ShowCharWords ≥ 2. (inf) The server turns the id into special_name and broadcasts it through op 68.

## Completion popups 60100/60102/60104/60106
- On progress == 100 with visible > 0, the client calls Lua CreateAchFinishWnd(id, scrW/2, scrH/2).
- It uses the first free of 4 slots. Each popup goes at (x-152, y-144-70*slot). If all 4 are busy, no popup.
- finishashWnd(id, slot) (FUN_0051dd30) writes the name into 60101+2s, the icon 60034+5*diff (full medal) into 60112+s, and for visible==2 replaces header 60108+s ("Achievements achieved!") with 2974 "Achieve hidden achievements!".
- Main loop (0x547acc / 0x549182): when WND_FINISH_ACH exists it records time() and plays player effect "achievementFinish" (vfunc+0x1c, 100). More than 4 s later it calls CloseAchFinishWnd, which closes all 4 popups.
- 2957 "%s completed achievement: [%s]" and 2975 "Player %s has completed [%s] hidden achievement." are never used by the client. (inf) The server sends them as messages.

## Packets
- S→C 347 (FUN_0058b360, full sync, 0x1406 bytes): +2 completed bitset[0x200], +0x202 progress[0x1000], +0x1202 u32 title id, +0x1206 claimed bitset[0x200].
- S→C 30 OnUpdateData2 (FUN_0058c0d0): u32 obj, u8 n, then n × {u8 type, i32 a, i32 b}.
  - type 82 (FUN_0059d550), a = id, b = pct: b 1..100 sets progress; 100 also sets the completed bit and shows the popup. b = 0: id 0 clears all progress/completion (not the claimed bits), otherwise clears one. The list redraws every time.
  - type 83 (FUN_0059d7a0): b = 1 sets claimed; otherwise id 0 clears all claimed bits, else clears one.
- C→S 22 (FUN_005c7680, 7 bytes): u8 76 (0x4c), u32 achId = choose title.
- C→S 64 (0x40, 19 bytes): title string.
- S→C 68: u32 obj, u8 kind (1 = title), string.
- There is no client request to claim rewards. Claiming happens through NPC dialogs (EVENT_ACT 109 GETACHREWARD is server-only; the name is absent from bao.dat), and the result arrives as type 83.
- Other: tfquestion/qaquestion XML has an `achid` field. HitParade type 37 is the weekly achievements ranking.
