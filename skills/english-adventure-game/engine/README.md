# 共用密室引擎

用兩份資料產生一間密室：game.json 寫房間、道具和線索，bank.json 寫題目。建置後是一個 HTML 檔，可離線開啟。

    python3 scripts/build_room.py assets/examples/moonlight-room --plan
    python3 scripts/build_room.py assets/examples/moonlight-room --out /tmp/room.html
    python3 scripts/test_room.py assets/examples/moonlight-room

加 `--no-art` 會以名牌代替插畫，畫圖前可先試版面與流程。

## 檔案

| 檔案 | 負責 |
|---|---|
| core.js | 存檔、計分、難度、音效、朗讀、卡片 |
| tasks.js | 六種題型 |
| room.js | 場景、點擊、背包、組合、提示、手機滑動、開門、結算、證書 |
| engine.css、shell.html | 房間版面。開始畫面、按鈕與卡片樣式取自 assets/template.html |

## 房間資料 game.json

scene 由後往前排列。座標用 1600×900，`box` 是圖片位置，`hit` 是點擊區，寬高至少 126（手機上約 44 px）。`art` 填素材庫的 id。

| type | 用途 | 主要欄位 |
|---|---|---|
| task | 英文任務，題目隨機分配 | 數量要和題庫相同 |
| look | 觀察，顯示一句話 | say |
| cover | 可移開，例如地毯 | slide 移動距離 |
| pickup | 撿道具 | item、under 藏在哪個 cover 下 |
| box | 抽屜或盒子 | gives、lock；open 填 drawer 時面板會拉出 |
| clock、book | 線索 | face 與 hour；pages |
| exit | 出口 | needs 需要的道具 |

鎖有兩種：`lock.code` 用數字密碼，必須用 `clue` 指向線索；`lock.item` 用道具開啟。沒有 type 的是裝飾，`move: sway` 會飄動，`flame: true` 會加燭火。

## 題庫 bank.json

`words` 放單字的中文與圖卡。題型：picture 看圖選字、choice 選擇、spell 拼字、listen 聽力選圖、order 句子重組、read 閱讀。

- 選擇類需要 4 個選項，錯誤選項由最像排到最不像。Easy 顯示 3 個，Hard 優先使用最像的。
- 整間滿分 100，平均分給各題。每次答錯扣該題的四分之一；提示在 Normal 扣四分之一、Hard 扣一半；答對至少保留四分之一，Easy 保留一半。

## 建置會擋下

- 道具拿不到、沒有用途或有兩個來源，走不到出口。
- 密碼沒有線索、和線索對不上，或提示直接寫出密碼。
- 點擊區重疊、超出舞台，或在手機上太小。
- 任務數和題數不同、選項重複、題幹含答案、含網址或電子郵件。

程式不能判斷題意、答案是否唯一和插畫是否合適，仍要人工確認。

## 界線

- 進度存在 `foxRoom_<id>_v1`，不含班級、座號和暱稱。題目或房間改版後，舊進度不再沿用。
- 目前只支援一間房，不傳送成績，不登記首頁。
- 魔法城堡不使用此引擎。
