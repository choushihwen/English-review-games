# 交接報告｜2026-12-24 共用密室引擎（給 Codex）

- 分支 feature/shared-room-engine，起點 249c641，另併入 feature/magic-bedroom-v1 的測試報告（0e29abd）。
- 未合併、未部署、未登記首頁。沒有改動魔法城堡、題庫、計分、存檔、`games.json` 和共用範本。
- 沒有新增插畫，示範密室全部使用素材庫現有圖片。

## 完成內容

| 項目 | 位置（skills/english-adventure-game/） |
|---|---|
| 計分、存檔、難度、音效、朗讀 | engine/core.js |
| 六種題型：看圖、選擇、拼字、聽力、重組、閱讀 | engine/tasks.js |
| 場景、背包、組合、提示、手機滑動、開門、結算 | engine/room.js |
| 檢查並建置成單一 HTML | scripts/build_room.py |
| 自動通關與離線測試 | scripts/test_room.py、scripts/test_engine.py |
| 示範密室 Moonlight Room，6 題自編 | assets/examples/moonlight-room/ |
| 無插畫的版面試作房間，3 題自編 | assets/examples/layout-room/ |

房間流程寫在 game.json。通關測試與建置檢查使用同一份資料，遊戲內提示另由 `nextStep()` 從出口往回推算，測試會只照提示走完全程。格式見 [引擎說明](../../skills/english-adventure-game/engine/README.md)。

`run.py` 新增 engine 範圍，GitHub Actions 會測兩間房。`site.py` 改為能辨識密室題庫。

## 和魔法城堡不同的地方

- 答對或開鎖後卡片會鎖住，動畫播完才關閉，避免中途點掉。
- 道具在點擊當下就存檔，重新整理不會遺失。
- 不保存班級、座號和暱稱，續玩時要重新輸入暱稱。
- 場景圖片不用巢狀 `<svg>`，避開舊版 Chrome 的放大問題。

## 測試

- Chrome 141 與 159 各跑示範密室：七種尺寸，含直式與橫式手機，三種難度都通關。另測照提示通關、續玩、壞掉的存檔、重玩歸零、無插畫通關。
- 版面試作房間以 Chrome 159 跑相同項目。
- 故意改壞計分、提示、過關條件、點擊區大小、道具顯示與隱私，測試都能抓到。
- 未測：實機、Safari、Firefox、實際聽力、老師的題意判讀。

## 請 Codex 確認

1. game.json 的欄位是否足夠描述下一款密室。
2. 計分改為整間 100 分平均分配，扣分比例與魔法城堡相同，是否合適。
3. 六題自編題的答案是否唯一。

## 限制與下一步

目前只支援一間房，不傳送成績。下一步是由老師選定單元，用引擎做第一款正式密室；多房間與成績回傳等有需要時再加。
