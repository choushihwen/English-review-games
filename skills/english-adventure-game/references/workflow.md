# 開發、測試與交接

## 本機重現

在技能目錄執行。前兩個工具只需 Python 3。最後一個另需 Playwright 及 Chromium。範例輸出選未使用的檔名。

    python3 scripts/build.py assets/sample.json
    python3 scripts/build.py assets/sample.json --out demo.html
    python3 scripts/test_game.py demo.html
    python3 scripts/handoff.py /path/to/repo --base main --tested "填入實測範圍" --pending "待驗收內容" --next "下一步"

有本機瀏覽器時測試可加 --chrome /path/to/chromium。只對可信的本範本輸出執行。缺少 Playwright 時，先在專案外建立虛擬環境並執行 pip install playwright。測試會檢查標題與按鈕是否被切掉、回首頁連結是否存在。測試會依題庫輸入答案，無法自動保證語意正確。缺少工具時列明未測範圍。

## 專案流程

1. 預設專案 choushihwen/English-review-games。讀目標版本的 PROJECT、DESIGN、PROGRESS、HANDOFF 與工具適用的 AGENTS 或 CLAUDE 文件。若功能分支沒有規範，讀 main 並比對差異。確認目前分支、基準與未提交修改。
2. 指定一方編輯，另一方驗收。同一檔案不要並行覆寫。新遊戲用獨立資料夾，整合時核對 games.json、平台入口與返回。未經要求不推送、開 PR、合併或部署。main 可能觸發正式站自動發布。
3. 驗收 1920×1080、1366×768、1180×820、820×1495、390×899。確認圖片、標題、鍵盤操作、超出畫面、答錯重試、提示、計分、結算、重玩與返回。實體 iPad、Safari 和音訊另列。完整密室另測續玩、道具組合、五關解鎖和通關，不能用範本測試替代。
4. 只使用虛構資料。不要把學生資訊、金鑰或成績端點放入公開檔案。確認 SCORE_URL 及實際資料流，保持既有隱私承諾。
5. 本機有 Git 時以 handoff.py 整理差異。雲端則查實際分支與提交，無權查看時標明未知。交接包含日期、工作工具、教學目標、分支、完整提交、異動檔案、學生看到的改變、已測、未測、下一步與是否已發布。讓接手者可從同一份資料重現。
