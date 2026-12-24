# 教材與題庫覆核（V2.2 試行）

老師只要提供年級、學期、冊別、單元、主題、單字、句型及題數。例如「六上 Here We Go 7 Unit 4，Daily Routines，get up、have lunch、go to bed，What time do you ____? / I ____ at seven.，3 題」。這是自編示例，教材歸屬以老師確認為準。

1. AI 將資料整理成 assets/lesson.sample.json 所示格式。年級用 4 或 6，學期用 1 或 2，題數用整數。教材規格與遊戲題庫分開，勿把額外欄位塞進題庫。
2. 依 assets/sample.json 設計題庫。單字、句型各至少一筆。先逐題寫下正解理由，再把每個干擾選項代入。若兩個選項都合理，補上時間、場景等限定線索或改選項。
3. 在共用母版目錄執行以下指令。正式使用時換成新檔路徑。

    python3 scripts/check_bank.py assets/lesson.sample.json assets/sample.json --strict
    python3 -B scripts/test_bank.py

格式錯誤或題數不符回傳 2。提醒預設回傳 0，加 --strict 有提醒則回傳 1。格式通過且沒有提醒回傳 0。工具不會改寫題庫。

4. 核對題幹或提示是否含完整正解、標點近似選項、未作為完整正解的詞彙。工具依英數詞序比對，句子題可能產生誤報，中文翻譯與同義暗示可能漏報。另須人工核對句型、語意、圖像是否洩題與程度。
5. 教師或審查者逐題複核後再使用 build.py。此工具目前獨立執行，未接入網站部署。
