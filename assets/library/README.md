# 共用素材庫

[index.json](index.json) 登記全站圖片：用途、標籤、尺寸、來源和使用位置。圖片留在原本的遊戲資料夾，既有網址不變。只有跨遊戲都用得到的新素材放進這裡。

## 做新圖之前先查

在專案根目錄執行（需要 Pillow）：

    python3 skills/english-adventure-game/scripts/asset_index.py --find 鑰匙
    python3 skills/english-adventure-game/scripts/asset_index.py --sheet /tmp/素材圖卡.html

圖卡可用瀏覽器直接開，不要提交到 Git。

## 新增或更換圖片

1. 老師的原圖存到專案檔案庫 `art-originals/`，並在索引的 `original` 註明。用 `prepare_art.py` 裁切轉檔。原圖若有半透明光暈，先清掉，否則深色背景上會出現灰白斑塊。
2. 在 index.json 加一筆，填 id、title、kind、tags、source，以及 files 裡的 path 和 role。
3. 執行 `asset_index.py --write` 填入尺寸、大小與指紋，再執行一次不加參數的檢查。

檢查會擋下漏登記、檔案遺失、內容改了但索引沒更新、未註明的重複圖，以及超過 700 KB 的學生用圖。`docs/` 的說明截圖，以及遊戲資料夾裡和素材庫完全相同的圖卡複本不列入。

單字圖卡的 `english` 列出會配到這張圖的英文說法，`new_game.py` 依此自動配圖。新增圖卡時請一併填寫，並用中文寫 `alt`，不可含英文答案。

## 目前內容

| 類別 | 內容 | 可直接重用的程度 |
|---|---|---|
| 場景背景 | 冒險島白天、魔法城堡夜景、月光魔法臥室 | 整張使用，小狐狸和城堡無法拆開 |
| 場景物件 | 臥室 16 張去背插畫 | 可放進其他臥室、學校或日常作息主題 |
| 共用金鑰匙 | 月星雕紋完整鑰匙、鑰匙頭、鑰匙桿 | 完整鑰匙可當各遊戲的過關道具 |
| 單字圖卡 | 8 個日常作息動作，SVG 和 512 px WebP | WebP 可直接當 Easy 題目圖片，`alt` 是替代文字 |
| 背包道具 | 11 個 SVG 圖示 | 可直接使用，鑰匙請優先用上面的插畫 |

圖卡和道具圖示從 `magic-castle/index.html` 的 `ACT`、`ITEM_ART` 匯出，遊戲本身仍用內建版本。改了其中一邊，另一邊要一起更新。

## 只存在程式裡的圖

第 2 至 5 關場景，以及時鐘、寶箱、書本、藥水、幽靈、火把等物件，由 `magic-castle/index.html` 的 `SCENES`、`clockFace`、`chestProp`、`bookProp`、`potion`、`ghost`、`torch` 畫出，樣式相依共用漸層，尚未匯出。音效與音樂也是程式合成，沒有音檔。

## 缺少的素材

- 獨立去背的小狐狸：目前兩張小狐狸都畫在背景裡，新遊戲無法單獨放角色。
- 第 2 至 5 關的正式插畫。
- 日常作息以外的單字圖卡。
