# 英語冒險島驗收

含此流程的分支推送、對 main 的 PR，以及主分支啟用後的手動執行都可觸發。至 Actions → English Adventure checks 查看失敗步驟。流程唯讀，不發布網站，也未設定為合併必要條件。main 上的 Netlify 發布獨立運作，請在合併前確認開發分支結果。

最省事的方式是一個指令依改動範圍執行，加 `--scope full` 為發布前完整檢查，加 `--list` 只看會跑哪些項目：

    python .github/checks/run.py --base origin/main

與 main 相比，`受保護內容未變` 會列出第 1 關改名，這是老師同意的改動。做美術時請把 `--base` 設為本次起點的提交。

也可從專案根目錄逐項執行。使用 Python 3.12 與獨立虛擬環境。

    python skills/english-adventure-game/scripts/check_shared.py
    python .github/checks/site.py
    python -m pip install playwright==1.56.0 Pillow==12.2.0
    python -m playwright install chromium
    python .github/checks/browser.py
    python skills/english-adventure-game/scripts/asset_index.py
    python magic-castle/tests/test_full.py
    python skills/english-adventure-game/scripts/test_engine.py
    python skills/english-adventure-game/scripts/test_room.py skills/english-adventure-game/assets/examples/moonlight-room

- 掃描 games.json 的 ready 入口、已加入的 HTML 靜態相對路徑及 CSS 圖片；不抓外部網站，不解析 JavaScript 動態選用圖。魔法城堡內嵌題庫由 test_full.py 核對答案、密碼與提示的對應，並實際玩完五關三種難度。題意仍需人工判讀。
- 額外題庫命名 bank.json 或 *.bank.json，放在圖片所在目錄。共用範例由 check_shared.py 處理。V2.2 工具存在時另驗證教材範例與單元測試。
- 個資保護僅初篩部分金鑰、成績端點及敏感檔名，無法辨識所有學生資料。請勿提交真實學生資料。失敗時檢查紀錄，若已洩漏憑證，立即撤銷。
- 兩種標題各測五個 Chromium 視窗，有圖版另測圖片。手機和 Safari 實機、聽力、題目語意需另驗。
