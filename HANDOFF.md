# 工作交接

共用素材庫、自動化工具與引擎規劃的交接另見 [2026-12-24 共用工具](docs/handoff/2026-12-24-shared-tools.md) 、[快速闖關產生工具](docs/handoff/2026-12-24-quick-quest.md) 與 [共用密室引擎](docs/handoff/2026-12-24-shared-engine.md)。

## 目前交接｜2026-12-24（逃離魔法時間密室）

- 工具與範圍：Claude Code，用共用密室引擎製作第一款獨立密室。分支 feature/timekeeper-room，起點 f130ad7。未合併、未部署、未登記首頁。
- 內容：timekeeper-room/，四年級 Daily Routines 自編教材，8 題、三種難度、滿分 100。
- 已測：七種模擬尺寸、三種難度通關、照提示通關、續玩。未測：實機、Safari、聽力、真人試玩（老師指示暫停）。
- 細節與待確認事項：[交接報告](docs/handoff/2026-12-24-timekeeper-room.md)、[題目與答案](timekeeper-room/README.md)。
- 下一步：Codex 驗收題意與解謎線索，之後由老師決定試玩、教材歸屬與上架。

## 先前交接｜2026-12-24（第 1 關月光魔法臥室，正式插畫）

- 工具與範圍：Claude Code，只處理魔法城堡第 1 關。分支 feature/magic-bedroom-v1，起點 preview/magic-castle-v23 的 6c75cc5。未合併、未部署。
- 學生看到的改變：第 1 關新版面、燭火、月光微粒、窗簾、點擊回饋，房間名稱改為 The Enchanted Bedroom 月光魔法臥室。背景與 16 張物件都是老師提供的插畫。
- 金鑰匙：老師同意五關共用新插畫，鑰匙頭與鑰匙桿從同一張圖切出，放在 magic-castle/assets/images/items/，由 KEY_ART 載入，失敗時退回程式圖示。過關卡片的大鑰匙也一起換。計分列、地圖、結局寶箱與證書的鑰匙維持原版。這是第 2 至 5 關唯一的外觀改變。
- 手機版（只有第 1 關）：直式手機房間放大並可左右滑動，Found 標籤移到舞台下方，橫式手機舞台加高。第 2 至 5 關版面不變。
- 保留：物件 ID、解謎順序、題庫、計分、難度、存檔鍵、空白的 SCORE_URL。地毯下的鑰匙零件改為地毯移開後才出現，避免用鍵盤提早拿到。
- 共用程式的小改動：decorate 與 sceneHint 用 artBox 取得標記位置，renderLevel 切換 room1 樣式，magnify 與 sceneHint 會先把房間捲到目標。這些在第 2 至 5 關不起作用。
- 素材需求、提示詞與換圖步驟：[ART-LEVEL1.md](magic-castle/ART-LEVEL1.md)。測試：magic-castle/tests/test_level1.py。
- 已測（[測試報告](magic-castle/docs/level1-test-report.md)）：五種模擬尺寸加兩種手機尺寸以滑鼠或觸控座標完成第 1 關並進入第 2 關、重新整理後續玩、減少動態效果、17 張插畫載入、插畫載入失敗時退回原型、第 1 關 Easy 與 Hard 各兩種尺寸、五關的鑰匙背包圖示與卡片。未測：實體平板與手機、Safari、聽力、第 2 至 5 關重新通關。
- 舊版瀏覽器修正：Chrome 141 會把房間內道具撐大，第 1、3、4 關受影響，已改兩行共用樣式並以 Chrome 141 與 159 重測第 1 關。main 若要修正，需另行處理。
- 下一步：老師試玩，Codex 驗收本分支。共用素材庫由另一條開發線建立，會收錄鑰匙檔案。

## 先前交接｜2026-12-24（V2.3）

共用工具整合 8527745 與 4f11adc。新遊戲沿用共用題庫、圖片、五尺寸及返回首頁檢查。查看 GitHub Actions 的 English Adventure checks，另行驗收教學語意及聽力。

魔法城堡試玩請使用 preview/magic-castle-v23。此分支結合共用工具與 cc80d22 的三個遊戲檔案。第一關改版從試玩分支另開分支，保留互動物件與存檔，未經老師試玩確認勿合併遊戲到 main。只用虛構測試資料。

## 歷史交接｜2026-12-24（V2.1）

- **從最新的 main 建立新分支開始工作。** V2 共用母版已於 6b89dfe 納入 main，feature/shared-game-skill-v2 不再使用。
- Claude Code 已驗收 6b89dfe：能辨識 /english-island，四支腳本可執行。Codex 端的自動辨識尚未在這次驗收中確認。
- 範本修正：長標題自動換行或縮小、開始畫面加上回英語冒險島首頁的按鈕，test_game.py 會檢查這兩項。
- 夜景版仍在 feature/magic-castle-night（cc80d22），未合併，與 main 試合併無衝突。續作時將 main 的規範帶入獨立開發分支，未經老師確認勿將夜景版合併至 main。
- 下一步：Codex 在獨立分支處理教材與題庫檢查，Claude 負責範本美術。夜景遊戲仍暫停改版。main 會自動發布，合併前需老師同意。

## 先前交接｜2026-12-24（V2 建立時）

以下為歷史紀錄，分支說明已過期。

遊戲改版暫停。先在 feature/shared-game-skill-v2 使用 [共用母版](skills/english-adventure-game/SKILL.md)。兩個工具各自以新工作階段讀取同一分支，請它們說明版型、題庫欄位與測試命令。只測試範本，勿替換正式遊戲。尚未設定自動化工作流程。

夜景版 Normal 已用程式依答案操作 25 項任務，取得 5 把鑰匙、98 分。尚待真人試玩、聽力與實機檢查。開發文件已於 b236fcd 納入 main。以下為歷史紀錄。

## 先前交接｜2026-12-18

**下一項工作建議**：以學生身分完整試玩魔法城堡。先驗收，記錄問題，再決定修改範圍。

- 儲存庫：choushihwen/English-review-games
- 遊戲分支：[feature/magic-castle-night](https://github.com/choushihwen/English-review-games/tree/feature/magic-castle-night)
- 驗收提交：[cc80d222e757287fadb669171c6208f46ecec294](https://github.com/choushihwen/English-review-games/commit/cc80d222e757287fadb669171c6208f46ecec294)
- 文件分支：docs/ai-collaboration，基於 main 的 0d6a8d8。這份文件分支沒有夜景版變更。
- 已知限制與測試範圍見 [進度](PROGRESS.md)。兩個分支尚未整合，切換前請保留本次任務所需的規範。

### 建議試玩順序

1. 用本機靜態伺服器開啟遊戲分支，從平台首頁進入六上 Unit 4。使用虛構班級、座號和暱稱。
2. 選 Normal，查看玩法後開始。第一關答錯一次，檢查提示及計分，完成部分任務後重新整理並繼續。
3. 逐關收集道具及線索，操作最後的密碼鎖。核對結算、重玩、回首頁。避免直接跳關。
4. 抽查 Easy 與 Hard 的提示差異。回報可重現問題，標明裝置、難度、關卡與預期結果。

## 下次交接範本

- 日期、負責工具、任務範圍：
- 基準與工作分支、完整提交編號、是否已推送：
- 修改檔案與學生可見的變化：
- 已測步驟、結果、未測項目：
- 已知問題與重現方法：
- 下一步、待老師決定事項：
