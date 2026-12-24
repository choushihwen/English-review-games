# Escape from the Timekeeper's Room 逃離魔法時間密室

國小四年級，主題 Daily Routines。自編教材，不對應正式冊別與 Unit。尚未登記首頁。

- 單字：get up、go to school、have lunch、go home、do my homework、play basketball、take a shower、go to bed
- 句型：What time do you ______? I ______ at ______.

## 故事與解謎

時間守護者的時鐘停了，一天的作息全亂。學生完成 8 個任務，把作息修好，再幫小狐狸開門回家。

1. 掛鐘停在起床時間，用它打開書包的數字鎖，得到左半頁。
2. 移開地毯，得到右半頁。兩半拼成作息書頁，用來打開便當盒，得到鑰匙桿。
3. 讀時間守護者的筆記本，找出上學、回家、上床睡覺的時間，打開抽屜，得到鑰匙頭。
4. 組合金鑰匙。8 個任務也完成後，就能開門。

第 1、2 步和第 3 步可以任意先後。任務位置每次隨機分配。

## 題目與答案

| 題型 | 題目 | 答案 | 為什麼只有一個答案 |
|---|---|---|---|
| 看圖 | 起床圖卡 | get up | 圖中有太陽，人在床上伸懶腰 |
| 選擇 | What time do you go to school? | I go to school at eight. | 其他選項回答的是別的活動 |
| 拼字 | I have ____ at twelve. | lunch | 只提供這個字的字母，Hard 另加兩個用不到的字母 |
| 閱讀 | What does Leo do with Amy after school? | play basketball | 短文只有這一句提到 Amy |
| 選擇 | I go home ____ five o'clock. | at | 幾點鐘前面用 at |
| 重組 | I do my homework at seven. | 同左 | 句號與大寫固定頭尾 |
| 聽力 | I take a shower at eight. | 淋浴圖卡 | 四張圖是不同活動 |
| 重組 | What time do you go to bed? | 同左 | 問號與大寫固定頭尾 |

閱讀題的問句依老師指定的問法，使用 What does Leo do，是唯一超出指定句型的題目。短文用第一人稱，選項用單字表原形，學生不需要做第三人稱變化。

## 修改後重新建置

`index.html` 由 game.json（房間）和 bank.json（題目）產生，不要直接修改。在專案根目錄執行：

    rm timekeeper-room/index.html
    python3 skills/english-adventure-game/scripts/build_room.py timekeeper-room --out timekeeper-room/index.html
    python3 skills/english-adventure-game/scripts/test_room.py timekeeper-room

共用引擎、共用範本或素材改變時也要重新建置，`test_engine.py` 會檢查是否過期。
