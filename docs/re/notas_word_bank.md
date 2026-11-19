# MAO client: card-word exchange (WND_WORD_PRIZE) and Storehouse (bank)

Notes. Hex window ids: 0x9b4=2484 ... 0x9c3=2499; 0xcb21=52001, 0xcb85=52101.
S->C handler table: client+0x14a28 + op*8, so a handler at +X has opcode (X-0x14a28)/8.

## 1. Word exchange

**Opening.** S->C **op 326** (handler FUN_0058f280, slot +0x15458) has `[u16 op][u32 group]`. It stores the group at client+0x145b4, closes any old window, creates 2484 at WND_WORD_PRIZE_X/Y (default 120,100), then calls FUN_00644750.

**Client word table** (loader FUN_006a2310, XML attributes, all ints; DAT_013b4890[id], id<=40000):
+0 id, +4 proto (reward), +8 num (reward count), +0xc method, +0x10 type (字卡類別), +0x14 collect (集字數量), +0x18 group, +0x1c explain (text), +0x20.. word1..word12. If collect==0 the loader logs "(%d)集字沒有填數量!!!".

**Building the list** (updatewordprizewnd → FUN_00644750):
- 2489 shows the player's money (client+0x26850, FUN_006123f0 money format). It is display only: no code path spends money.
- 2490 progress: range 0..maxWeight (client+0x2684c, or 0..99999 if that is 0), position = current weight (client+0x26848). Tooltip FUN_005f38b0 shows str 1698 "Weight:" `%d/%d`.
- Rows: every id 1..40000 (ascending) with group == the current group and a valid reward proto. If WORD_PRIZE_ONLY (checkbox 2494, Lua OnCheckWordPrizeOnly) is set, only rows with `FUN_00562aa0(id) > 0` are kept. **"Exchangeable" means max exchangeable count >= 1.**
- Row struct (0x18): [0]=word id, [2]=reward proto (u16), [3]=qty (starts at 0), [4]=reward num, [5]=-1.
- Row draw (CWndSaleList FUN_00693470): reward icon; name (`name(N)` if item class 0x3e); reward num printed on the icon; str 712 "Qty:" + qty. The price line (str 331 "Price:") is blanked because [5]=-1.
- Row tooltip (FUN_005f7e60 → FUN_00645320): reward item tooltip plus the requirement:
  - method 0: str 2532 "Required:" then each word as 2533 white `「%s」` (have) or 2541 red (missing), separated by 2534 "、".
  - methods 1/2: the explain text, red if max<1, white otherwise.
  - method 3: str 2702 "Requires [%s]%d" (word1 name, collect).
  - method 4: str 2703 "Requires %d credits".

**Max exchangeable count, FUN_00562aa0 (gives the meaning of each method):**
- **0 = 指定**: uses word1..word[collect] (so collect = number of word slots used). For each slot, multiplicity m_i = how often that item id repeats in the list. max = min_i floor(have(word_i)/m_i). have() = FUN_00420e40, which sums stacks in bag slots 22..221 plus slots 0x202..0x203. Each exchange presumably uses each listed slot once, so a duplicated id costs m_i copies.
- **1 = (probably 任意不重複; no data uses it)**: gathers the distinct card types in the bag. A card matches when item class(+0x1c)==0x40, dyn1(+0x14c)==entry.type and dyn2(+0x150)==group. The card types are sorted by count, highest first. Each set takes 1 card from each of `collect` different types, repeated while at least `collect` types remain.
- **2 = 任意可重複**: sum of the stack counts of all matching cards (same test, bag slots 22..221 only) / collect. Any mix of the group's cards counts. For entry.type: 普通版 must equal 1 (= 動態資料1), so with 無 (0) no card matches. That is an inference.
- **3 = 指定數量**: floor(have(word1)/collect).
- **4 = 功勳兌換**: floor(credits/collect). Credits = client+0x26840, taken from the char-info packet at +0x3a5c and shown as str 1699/984 "Credits:". It sits next to the military rank (+0x26844, str 1699+rank: "Soldier", "Elite soldiers"...). So the currency is **military Credits (功勳)**, not money or items.
- The mapping of the numbers 0..4 to the Chinese labels is inferred from the semantics and the entry counts. How much is actually consumed is decided on the server; the client only computes max.

**Quantity** (setwordbuyvalue FUN_00644b00; edit 2487 + arrows 2488): qty is a multiplier per row (number of exchanges). Clicking a row (param true) toggles qty 0↔1 (1 only if max>0). Editing or scrolling sets qty = edit value. The arrow range is 0..max and the edit max is max. Several rows can each hold a qty at the same time.
- 2493 = reward weight (item +0x13c) × qty **of the current row only**. Note: it does not multiply by the reward num.
- 2492 is set to "0" and is hidden.
- The 2490 colour icon is 21001/21006 if curW+added > maxW (overweight), otherwise 21003.
- wordbuyex (FUN_0052c790): selects the row (if it is enabled) and resets edit/arrows to 0.

**Exchange button** (wordbuy FUN_00644ef0):
- Security-code gate FUN_0055e6d0(0xd). If locked: str 889 "...too many verification failures... %d seconds".
- No row with qty>0 → str 421 "Please enter the item quantity.".
- Σ(weight×qty) + curW > maxW → str 377 "The transaction item exceeds the load.".
- Otherwise it opens 2495 as a child of 2484. 2496 (CWndSaleCList) gets a copy of every row with qty>0: icon, name, reward num, qty. 2498 = "0" (an unused total, probably meant for money). 2499 = total weight.

**Confirm** (wordbuyconfirm FUN_005d6b90; button 2461): sends one packet per row with qty>0, then closes WND_WORD_PRIZE. Cancel 2462 only destroys 2495.
- **C->S op 308 (0x134), len 10: `[u16 308][u32 wordId][u32 qty]`**.
- No client-side message on success or failure after sending. The result comes from the server; I did not trace that reply.

## 2. Storehouse / bank

**Opening.** S->C **op 79** = personal bank (FUN_005a62a0) and **op 90** = guild bank (FUN_005a63e0).
- Layout: `[u16][u32 n][n item records]`. Each record is 0x70 bytes + a variable part, with the variable length as a u16 at +0x37.
- The client loads the records into the bank container (client+0x199d8), opens the bag, then runs Lua CreateBankWnd(0|1).
- The guild bank first passes the security gate FUN_0055e6d0(10).
- Window title: str 684 "Private warehouse" / 685 "Guild Warehouse".

**initbankwnd / updatebankui** (FUN_006336f0 / FUN_006337e0):
- 150 bank slots (bank slot n = window 52100+n, n=1..150). 50 are visible, starting at scroll pos×5 (scrollbar 52004, range 0..20 rows).
- The first 25 slots are always usable.
- **Personal:** slots 26..150 form 5 blocks of 25. For block b, the unlocked count is player+0x5c70[b] (0..25). It comes from the char-info packet (op 2, +0xcec, 5 ints) and is updated singly by FUN_0059f810. Slots beyond that count show lock icon 50070+b (0xc396..0xc39a).
- **Guild:** extra unlocked = FUN_00633bc0. If guild level (+0x193cf) > 3 it is (lvl-1)×5, plus +5 if the guild list at +0x193e3 (80 ints) contains 6013 or +10 if it contains 6014. Other slots show lock icon 50007.
- 52002 shows bank money (client+0x19a00 = count of bank container slot 0).
- Lua also has 6 "bank bags" (rent: RENTBANK 1/7/30 days/forever, `sendrentbank`, `isbankrent`), personal only. I did not trace them; they are probably what the per-block unlock counts mean.

**Packets** (FUN_005d29a0 / 5d2a30: len 10 `[u16 op][u16 a][u16 b][u32 count]`; FUN_005c7700: op 47 len 11 `[u16][u8 sub][u32 a][u32 b]`; FUN_005c7680: op 22 len 7 `[u16][u8 sub][u32 a]`):
- Bag → bank drop (dropbankitem FUN_005170d0): **op 56** (bagSlot, bankSlot, 0); count 0 means the whole stack.
  - If a split count is pending: str 549 "Items cannot be stacked into another container.".
  - A beast egg in conversion: str 3810.
  - CUR_BANK_TYPE is read but ignored (same packets for the guild bank).
- Bank → bank: **op 47 sub 14** (src, dst). With a split count n: **op 47 sub 15** (src<<16|dst, n).
- Bank → bag (bag drop FUN_0050b9c0): **op 57** (bankSlot, bagSlot, 0). A split here is also refused with str 549.
- Bag slots are 22..221. Bag right-click while the bank is open (FUN_0050d9e0): **op 47 sub 17** (bagSlot) = quick deposit. The auto-store feature sends op 56 with bankSlot 0xFFFF (any free slot).
- usebankitem (right-click a bank slot): **op 47 sub 16** (bankSlot, 0). Probably a quick withdraw.
- closebank: **op 22 sub 18** (0). It also clears client+0x19a04 and is sent from other close paths too.
- Money (window 2880, setsplitmoneynum FUN_005174b0):
  - Opened from 50021 (bag "Store in warehouse"): amount ≤ bag gold → **op 56 (0,0,amount)** = deposit.
  - Opened from 52003 ("Take out"): amount ≤ bank gold → **op 57 (0,0,amount)** = withdraw.
  - Gold is item slot 0 of each container. getmoney caps at 2e9.
- 52001 delete: no handler in ui_v3. Bag button 50023 is identical. Inferred flow: Lua OnDestroyItem → safe-verify(4) → confirm → destroyitemslot (FUN_0050d370). For a bank slot that sends **op 47 sub 19** (containerType=2, slot). Bag items use FUN_005c9e50 instead. Main/off-hand weapons are refused with str 3139.
- 52005 "stack": the shift-click path in dragbankitem (FUN_00516d30) opens CreateSplitItemWnd when item flag 0x10000000 is set, then setsplititemnum. So this is really the **split** button; "stack" is probably a mistranslation of 拆分. Dragging is blocked in player states 10-14, 21, 28, 29, 32, 34-37.

**Per account or per character?** Not settled. The bank contents arrive fresh on each open (op 79). The unlock counts arrive in the per-character info packet, which hints at per character, but the server could still store them per account.
