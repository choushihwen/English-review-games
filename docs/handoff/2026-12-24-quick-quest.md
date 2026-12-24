# 交接報告｜2026-12-24 快速闖關產生工具（給 Codex）

- 未合併、未部署、未登記首頁。沒有修改魔法城堡遊戲檔、題庫、`games.json` 和共用範本。
- 前一階段的素材庫與工具見 [共用工具交接](2026-12-24-shared-tools.md)。

## 1. 產生工具｜分支 claude/project-thread-1kk9mf

在 `skills/english-adventure-game/` 執行：

    python3 scripts/new_game.py assets/examples/daily-routines.lesson.json assets/examples/daily-routines.bank.json --id fox-busy-day

- 檢查教材與題庫，依填入答案後的句子從素材庫配圖，建立含 `lesson.json`、`bank.json`、圖卡和 `index.html` 的新資料夾，最後印出 `games.json` 登記草稿（`coming`）。
- 資料夾或 id 已存在就停止。過程先在暫存資料夾完成，失敗不留下半成品。
- 範例教材是自編的 8 題 Daily Routines。產生的示範遊戲只給老師試玩，沒有放進 Git。

## 2. 驗收工具補強｜同一分支

- `guard.py` 增加保護：出題與答案判定、過關條件、提示順序、開始與重玩、共用範本計分、成績收集程式、既有遊戲題庫，以及首頁上架狀態。新遊戲直接設成 `ready` 會被擋下。
- `run.py` 改為依改到的地方選擇測試，例如只改第一關圖片就不跑共用範本。認不得的檔案一律完整檢查。

## 3. 舊版 Chrome 修正｜分支 fix/chrome-level3-items

- 從 main（3de81d3）建立，提交 a6b61facbff13e954e9170a4e34241eecc8943ef，只改 `magic-castle/index.html` 第 68 行。
- main 在 Chrome 141 的第 1 關就點不到地毯下的鑰匙，比先前報告的第 3 關更早卡住。修正後 Chrome 141 與 159 都以三種難度完成五關。
- 開發分支已有相同修正（058b3b8），日後合併時內容一致。

## 測試

- 工具測試 7 項通過，包含不覆蓋、不登記、拒絕錯誤單元與題數、失敗不留檔案。
- 示範遊戲以 Chrome 141 與 159 各測五種尺寸，三種難度都完成。
- 未測：實機、Safari，以及老師的題意判讀。

## 請 Codex 確認

1. `new_game.py` 的配圖規則：剛好一張符合才配圖，其餘列出由人工選圖。
2. `guard.py` 是否還有遺漏的保護區塊。
3. Hard 要打完整片語，可能有其他合理答案，例如 get up 與 wake up。範本目前只接受一個答案，是否要支援多個答案。

下一步：老師試玩並決定修正是否上線。共用密室引擎暫緩。
