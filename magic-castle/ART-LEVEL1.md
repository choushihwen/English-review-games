# 第 1 關「月光魔法臥室」美術素材需求

**狀態（2026-12-24）**：背景與 16 張物件全部換成正式插畫，放在 `assets/images/bedroom/`，共約 1.5 MB。仍由程式繪製的只有窗簾桿、火焰、時鐘刻度與指針。鑰匙道具已改用插畫（見第 7 節）。

下方第 2、3 節是當初給 ChatGPT 的需求。插畫入庫後的實際座標以 `index.html` 的 `ROOM1` 為準。

參考圖（在 `docs/`）：

- `level1-background-guide.png`：背景構圖參考圖，請和提示詞一起上傳給 ChatGPT。
- `level1-hit-map.png`：每個物件的點擊範圍標示圖，給老師和 Codex 對照。

## 1. 背景圖片尺寸

| 項目 | 規格 |
|---|---|
| 比例 | 16:9 橫式。五種裝置都用同一張，不需要直式版 |
| 建議尺寸 | 1920 × 1080 以上。首頁夜景圖是 1672 × 941，這個大小也能用 |
| 格式 | 老師提供 PNG 即可，放進遊戲前會轉成 WebP，目標 400 KB 以內 |
| 不可出現 | 文字、數字、時鐘、人物、小狐狸、浮水印 |

## 2. 背景裡要畫好的固定物件

位置用 1600 × 900 的舞台單位表示，左上角是 (0, 0)。

| 物件 | 位置範圍 x, y → x, y | 說明 |
|---|---|---|
| 牆面、木地板 | 整張，牆與地板交界約 y 660 | 深藍壁紙、金色腰線，地板中央保持空曠 |
| 拱形窗與滿月 | 600, 50 → 910, 392 | 窗外夜空、滿月、遠方城堡剪影 |
| 床 | 46, 372 → 584, 718 | 床頭在左，深藍星星被子、白枕頭 |
| 泰迪熊 | 362, 455 → 448, 602 | 坐在床上 |
| 床頭櫃 | 606, 524 → 814, 712 | 正面平視。上層抽屜畫成打開的黑色空格（635, 552 → 785, 614） |
| 層板與三本書 | 層板 986, 352 → 1386, 370；書 1232, 246 → 1346, 352 | 書剛好三本，層板左半邊留空給便當盒 |
| 書桌 | 980, 558 → 1380, 714 | 桌面左側到中央留空，給筆記本和蠟燭 |
| 盆栽 | 1258, 412 → 1372, 558 | 書桌右端 |
| 城堡畫 | 1008, 60 → 1182, 178 | 金框，畫中是城堡 |
| 門洞 | 1408, 256 → 1572, 666 | 只畫深色拱形空洞，門板另外做 |
| 魔法書、星星吊飾 | 書桌下方、天花板 | 純裝飾，不要太搶眼 |

泰迪熊、書、盆栽、畫和窗戶點了會出現英文介紹，種類、數量不能改（書三本、植物是綠色）。

## 3. 需要獨立去背 PNG 的物件

每張一個物件，1024 × 1024 即可（窗簾、門、毛巾可用直式，地毯可用橫式）。物件要完整不裁切、四周留一點空白、不畫地面陰影。

| 優先 | 檔名 | 物件 | 放置位置 x, y, 寬, 高 | 點擊範圍 x, y, 寬, 高 | 特別要求 |
|---|---|---|---|---|---|
| 1 | alarm-clock.png | t0 鬧鐘 | 645, 382, 130, 146 | 610, 330, 200, 199 | 鐘面空白，沒有指針和數字 |
| 1 | school-bag.png | t1 書包 | 1040, 706, 150, 182 | 1015, 690, 200, 199 | 正面站立 |
| 1 | lunch-box.png | t2 便當盒 | 1020, 236, 146, 120 | 990, 188, 200, 199 | 有提把，看得出是便當盒 |
| 1 | towel.png | t3 毛巾 | 402, 196, 136, 196 | 370, 190, 200, 212 | 掛在金色橫桿上 |
| 1 | notebook.png | t4 筆記本 | 1016, 444, 146, 118 | 980, 390, 205, 199 | 旁邊一枝鉛筆，封面不寫字 |
| 1 | wall-clock.png | p_clock 牆上時鐘 | 170, 158, 160, 160 | 150, 138, 200, 215 | 只要外框，鐘面空白 |
| 1 | rug.png | p_rug 地毯 | 470, 728, 540, 160 | 470, 716, 540, 180 | 橢圓，斜視扁平，約 3.4:1 |
| 1 | drawer-front.png | p_drawer 抽屜面板 | 635, 552, 150, 62 | 610, 530, 200, 184 | 只要面板，正面平視，約 2.4:1 |
| 1 | door-panel.png | door 門板 | 1408, 256, 164, 410 | 1388, 232, 206, 440 | 拱形木門，正面，不含門框和鎖頭 |
| 1 | door-frame.png | 門框 | 1376, 216, 228, 458 | 同門 | 中間鏤空，會蓋住門板邊緣 |
| 1 | padlock.png | 門鎖 | 1448, 413, 84, 104 | 同門 | 金色鎖頭 |
| 2 | curtain-left.png | 左窗簾 | 560, 60, 130, 400 | 不可點 | 束起的紫色絨布 |
| 2 | curtain-right.png | 右窗簾 | 820, 60, 130, 400 | 不可點 | 與左邊對稱 |
| 2 | sconce.png | 壁掛燭台（用兩次） | 50, 250, 80, 130 | 不可點 | 不畫火焰，火焰由程式做動畫 |
| 2 | candle.png | 桌上蠟燭 | 1187, 470, 56, 92 | 不可點 | 不畫火焰 |
| 2 | slippers.png | d_slippers 拖鞋 | 310, 798, 140, 72 | 290, 775, 170, 115 | 粉紅色一雙 |

地毯下的鑰匙頭（p_rug_item，點擊範圍 720, 716, 200, 180）和抽屜裡的鑰匙桿，與背包圖示共用同一張圖，本次不需要新圖。

**為什麼鐘面要空白**：牆上時鐘顯示的 7 點是抽屜密碼的線索。圖片工具常把指針畫錯，所以鐘面、指針和「get up」牌子都由程式疊上去。

## 4. 給 ChatGPT 的提示詞

### 背景

上傳兩張圖：圖 1 是 `level1-background-guide.png`，圖 2 是小狐狸夜景首頁圖。

```text
Image 1 is a layout guide. Image 2 is the art style reference.

Repaint the room in Image 1 as a finished storybook illustration, 16:9 landscape,
1920x1080 or larger. Preserve the exact layout, proportions, positions and straight-on
camera view of Image 1. Do not move, add or remove furniture.

Style: match Image 2. Japanese hand-painted watercolor fairy-tale illustration, visible
paper texture, soft brush edges, rich detail, warm and dreamy.

Scene: a moonlit enchanted bedroom inside a European fairy-tale castle. Deep blue
moonlight from the window mixed with warm golden candlelight. Dark blue wallpaper with a
subtle damask pattern and gold trim. Carved walnut furniture with fine gold ornaments.

Keep these where Image 1 shows them: arched window with a full moon and a distant castle;
bed on the left with a navy star blanket, white pillow and a teddy bear; nightstand with
its top drawer slot open, dark and empty; wall shelf with exactly three story books on its
right half; writing desk with one green potted plant at its right end; gold-framed
painting of a castle; small stack of magic books under the desk; hanging gold stars;
a dark empty arched doorway on the right.

Leave these areas empty: the wall left of the window, the left half of the shelf, the desk
top except the plant, the top of the nightstand, the middle of the floor, and the doorway.
No curtains, no candles, no clock, no rug, no door.

Child-friendly for ages 9 to 12, cozy and mysterious, not scary.
No text, no letters, no numbers, no people, no animals, no watermark.
```

### 去背物件（共用開頭，後面接一個物件）

上傳已完成的背景當風格參考，每次只做一個物件。

```text
Use the attached room illustration as the style reference: same Japanese hand-painted
watercolor look, same palette, light from the upper left plus warm candlelight.
Create ONE isolated game object as a PNG with a real transparent background
(true alpha channel, not a drawn checkerboard, not white).
Front view, whole object visible, centered, small empty margin, clean edges.
No ground shadow, no glow, no background, no text, no numbers, no hands, no people.
Easy for a child to recognise at small size.

Object: 
```

| 檔名 | 接在 Object: 後面 |
|---|---|
| alarm-clock.png | a round brass twin-bell alarm clock on two short feet, ornate gold rim. The clock face is a plain blank cream disc with no hands, no numbers and no marks. |
| school-bag.png | a warm orange-brown leather school backpack standing upright, front pocket, two buckles, small top handle. |
| lunch-box.png | a closed pink lunch box with a rounded handle and a gold clasp, small star decorations. |
| towel.png | a light blue bath towel with two white stripes and a small star, hanging from a short gold wall rail. Portrait format. |
| notebook.png | a blue spiral notebook standing upright with a blank cream label, a yellow pencil leaning beside it. |
| wall-clock.png | a round wall clock frame, carved walnut and gold with a small crescent moon on top. The face is a plain blank cream disc with no hands, no numbers and no marks. Square format, the frame perfectly circular. |
| rug.png | an oval rug lying flat on the floor seen at a low angle, so it looks like a wide flat ellipse about 3.4 times wider than tall. Purple and navy with a gold border, crescent moon and stars. Landscape format. |
| drawer-front.png | a single wooden drawer front panel, flat straight-on view, about 2.4 times wider than tall, carved gold border, one round gold knob in the center. Only the panel. |
| door-panel.png | a tall arched wooden castle door leaf, flat straight-on view, height 2.5 times its width, gold hinges on the left, round gold knob on the right. No door frame, no lock. Portrait format. |
| door-frame.png | an ornate gold arched door frame, flat straight-on view, completely empty transparent opening in the middle, about twice as tall as wide. No door. Portrait format. |
| padlock.png | a closed golden magic padlock with a keyhole and a tiny star. |
| curtain-left.png | the LEFT half of a pair of velvet window curtains, purple with gold trim, tied back toward the left with a gold cord. Tall portrait format. Only the left curtain, no curtain rod. |
| curtain-right.png | the RIGHT half of a pair of velvet window curtains, purple with gold trim, tied back toward the right with a gold cord. Tall portrait format. Only the right curtain, no curtain rod. |
| sconce.png | an ornate gold wall sconce holding one cream candle, unlit, no flame. |
| candle.png | a short cream candle in a small gold holder, unlit, no flame. |
| slippers.png | a pair of soft pink slippers with white pompoms, side by side. |

收圖時檢查：背景是真的透明（不是畫出來的灰白格子）、鐘面空白、沒有文字、書包等物件沒有被切到。ChatGPT 網頁版實際輸出的尺寸可能不同，把原始檔給 Claude 即可，裁切和轉檔由 Claude 處理。

## 5. 如何避免點擊位置偏移

1. 背景、物件、點擊範圍都放在同一個 1600 × 900 的 SVG 座標系裡，縮放時整組一起縮放，不用各裝置分別調整。
2. 房間在所有裝置都維持 16:9，不換直式背景。直式手機把整間房放大，左右滑動或按 Left、Right 看其他部分，座標不變。
3. 背景和物件在同一個圖層，畫面微微晃動時一起移動，書包不會離開地板。
4. 點擊範圍是獨立的透明方塊，不看圖片形狀，圖片透明處也點得到，彼此不重疊。
5. 圖片載入失敗時保留原型圖，遊戲仍可進行。
6. 收到背景後，若家具和參考圖有落差，只需調整 `index.html` 裡 `ROOM1` 表格的數字，再跑一次測試。

## 已做的影像處理

- 每張裁掉透明留白，轉 WebP，全部約 1.2 MB。沒有重畫內容。
- 抽屜面板原圖比例約 3.6:1，櫃子開口約 2.2:1。外框左右、花紋和拉環維持原比例，只在花紋上下補同一張圖的素木紋，避免拉環被拉成橢圓。
- 門框為了蓋滿門洞，高度多拉長約 13%。門板維持原比例。
- 牆鐘鐘面原圖略呈橢圓，寬度微調約 3% 讓鐘面變圓。

## 6. 換圖步驟（給 Claude 或 Codex）

1. 圖檔裁掉多餘空白後轉 WebP，放入 `magic-castle/assets/images/bedroom/`。物件長邊 512 px 已足夠。
2. 在 `index.html` 的 `ROOM1` 填入檔名，例如 `t1: { img: 'school-bag.webp', ... }`。門有 `img`、`frame`、`lock` 三個欄位。
3. 時鐘用 `face`（圓心 x, y, 半徑）把刻度和指針對準插畫的空白鐘面。門框用 `frameBox`、鎖頭用 `lockBox` 對位，門框左右兩側要蓋住背景的黑色門洞邊緣。蠟燭用 `at` 對準燭芯。
4. 執行 `python magic-castle/tests/test_level1.py --shots 截圖資料夾`，五種尺寸都要通過。

## 7. 五關共用的金鑰匙插畫

老師已同意五關共用新的金鑰匙。三張圖都從老師提供的同一張原圖（1024 × 1536 去背 PNG）切出，放在 `assets/images/items/`。

| 道具 | 檔案 | 尺寸 | 使用範圍 |
|---|---|---|---|
| 金鑰匙 gkey | `golden-key.webp` | 226 × 600 | 第 1 至 5 關的背包、查看卡片、飛入動畫、過關卡片 |
| 鑰匙頭 keyHead | `key-head.webp` | 226 × 305 | 第 1 關 |
| 鑰匙桿 keyShaft | `key-shaft.webp` | 105 × 295 | 第 1 關 |

- 原圖皇冠上方有一圈半透明白光，縮圖前已清掉，否則深藍色卡片上會出現灰白斑塊。
- 換圖位置是 `index.html` 的 `KEY_ART`。圖片載入失敗時保留原本的程式圖示。
- 上方計分列、地圖和結局寶箱的小鑰匙，以及證書，都維持原版圖示。
- 物件 ID、撿取、組合和開門邏輯沒有改變。

原圖的生成提示詞，接在第 4 節去背物件共用提示詞的 `Object:` 後面：

```text
one ornate golden fairy-tale key standing perfectly vertical, round bow (head) at the top
with a small crescent moon and star cut-out, straight shaft pointing down, simple key teeth
at the bottom right. Leave a plain, straight, undecorated section of shaft just below the
head. Thick, chunky proportions that stay readable at 40 pixels. Portrait format.
```
