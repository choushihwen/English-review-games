# 專案進度

更新日期：2026-12-24。分支可能繼續前進，接手時請核對遠端。

| 項目 | 狀態 | 依據 |
|---|---|---|
| 平台首頁 | 正式站基準 | main，最新提交以遠端為準 |
| 魔法城堡夜景 | 已推送，尚未合併 | feature/magic-castle-night，cc80d22 |
| 共同規範 | 已納入 main | b236fcd |
| 魔法城堡第 1 關美術 | 17 張插畫、手機版面與五關共用金鑰匙已整合，待老師試玩與 Codex 驗收 | feature/magic-bedroom-v1 |
| 共用素材庫與自動化工具 | 已完成，待 Codex 驗收，合併順序在第 1 關之後 | claude/project-thread-1kk9mf |
| 快速闖關產生工具 | 已完成，待老師試玩與 Codex 驗收 | claude/project-thread-1kk9mf |
| 舊版 Chrome 修正 | 已推送，待老師決定上線 | fix/chrome-level3-items，a6b61fa |
| 共用密室引擎 | 第一版與單間示範完成，待 Codex 驗收 | feature/shared-room-engine，[說明](skills/english-adventure-game/engine/README.md) |
| 逃離魔法時間密室 | 第一款獨立密室完成，自動驗收通過，待 Codex 驗收，未登記首頁 | feature/timekeeper-room，[說明](timekeeper-room/README.md) |

## 共用遊戲工具

- V2.3 整合教材檢查、Easy 圖片與替代文字、44px 控制項及 [Actions](.github/checks/README.md)。自動驗收不取代正式站發布前的人工確認。

- V2.1 收錄 eb0f96b 的長標題、首頁導覽和交接修正。一般與長標題各五種模擬尺寸通過，尚未實機驗收。

- [V2 共用母版](skills/english-adventure-game/SKILL.md) 與兩個工具的入口已於 6b89dfe 納入 main，新工作從 main 開始。

## 已驗證的範圍

- 夜景版相較基準只改遊戲 HTML，新增 PNG、WebP 兩張圖。成績回傳網址空白。
- Chromium 模擬五種尺寸，使用替代字型。已測填表、玩法、開始、重新整理及繼續。三種難度分散測試。
- Normal 已完成自動化五關測試，詳見 HANDOFF.md。真人體驗仍待驗收。

## 待辦與驗收條件

- [ ] 由老師試玩五關，複核聽力、解謎、計分、結算與重玩。
- [ ] 檢查直式版選用的 mobile、tablet PNG 缺檔請求。現有共用背景可顯示，評估移除無效請求或補圖。
- [ ] 以實際字型、平板和手機測試觸控、聽力與版面。
- [ ] Netlify 已確認由 main 自動發布。獨立預覽設定及老師試玩待確認。
- [ ] 老師確認後再決定合併與發布。成績回傳維持關閉。

每次驗收後更新對應項目，註明提交、測試方式與限制。
