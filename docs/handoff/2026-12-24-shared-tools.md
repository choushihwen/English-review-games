# 交接報告｜2026-12-24 共用素材庫與工具（給 Codex）

- 分支 `claude/project-thread-1kk9mf`，由 Claude Code 製作。起點是 feature/magic-bedroom-v1，已併入 a5c4ee2（第 1 關與金鑰匙）。
- **合併順序**：本分支包含尚未核准的夜景首頁和第 1 關。先驗收 feature/magic-bedroom-v1，再驗收本分支，不要單獨把本分支併入 main。
- 未合併、未部署。`games.json`、首頁和題庫沒有修改。`magic-castle/index.html` 只改兩行 CSS，見下一節。

## 重要修正｜舊版 Chrome 無法通關第 3 關

- 現象：Chrome 141 上，第 3、4 關場景裡的鑰匙、瓶子和月光草看不到也點不到，學生無法通關。Chrome 149、158、159 正常。GitHub Actions 使用 Chrome 141，因此第一次執行五關通關就發現。
- 原因：`#scene svg{width:100%;height:100%}` 也套用到場景內層的道具圖。改為只套用最外層的 `#scene>svg`，第 1 關手機樣式同步修改。
- 影響範圍：**main 也有同樣問題**，而且第 1 關就會卡住。修正在 fix/chrome-level3-items，見 [快速闖關交接](2026-12-24-quick-quest.md)。
- 驗證：Chrome 141 與 159 各完成三種難度通關，Chrome 141 另測第 1 關 390×899、keys、art。Safari 與 Firefox 未測。

## 階段 2｜共用素材庫（5694690，金鑰匙於後續提交補入）

- `assets/library/index.json` 登記 41 項、52 個檔案，圖片位置不變。新增 8 張單字圖卡和 11 個道具圖示，由遊戲內的程式圖匯出。說明見 `assets/library/README.md`。
- 臥室 17 張和金鑰匙的 PNG 原圖太大，不放 Git，存在專案檔案庫 `art-originals/`。
- 請核對：索引欄位是否夠用，圖卡 `alt` 是否洩題。

## 階段 3｜共用引擎規劃

- 只有文件：[shared-engine.md](../plans/shared-engine.md)。建議引擎先用在新遊戲，建置時合成單檔，魔法城堡暫不改寫。待老師決定。

## 階段 4｜自動化工具（dcf71d4 與後續提交）

原有工具都保留，沒有改動。盤點後補上這些缺口：

| 缺口 | 新工具 |
|---|---|
| 沒有第 2 至 5 關的通關測試，內嵌題庫沒人核對 | `magic-castle/tests/test_full.py` |
| 「題庫計分未變」靠人工比對 | `scripts/guard.py` |
| 老師的原圖每次手動裁切轉檔 | `scripts/prepare_art.py` |
| 圖片重複、過大或漏登記沒人發現 | `scripts/asset_index.py` |
| 要自己判斷該跑哪些測試 | `.github/checks/run.py`，依改動範圍選擇並同時執行 |
| 新工具本身的測試 | `scripts/test_tools.py` |

`scripts/` 指 `skills/english-adventure-game/scripts/`。GitHub Actions 增加素材索引、工具測試和五關通關。

## 階段 5｜新遊戲產生工具規劃

- 只有文件：[game-generator.md](../plans/game-generator.md)。建議先做快速闖關類型，現有範本就能支援。

## 測試

本機執行 `python .github/checks/run.py --base a5c4ee2 --scope full`，全部通過，約 5 分鐘（CSS 修正前）。修正後重跑的範圍見上方「驗證」。五關通關：Easy 820×1180、Normal 1366×768、Hard 390×899，各完成 25 題、5 把鑰匙。測試故意答錯一次，結算 99 分正確，重新整理後紀錄保留，重玩會歸零。

答題按鈕由程式點選，場景物件用真實滑鼠或觸控座標。未測：實機、Safari、聽力發音、人工題意判讀。

## 已知問題（未修，等第 2 至 5 關改版）

- 390 px 手機上，第 2 至 5 關多數物件小於 44 px。第 2 關會飛的書容易誤點到門，測試會列出點空的物件。
- 遊戲內有 7 個重複的舊函式，沒有作用。第 2 關提示文字 `d_float` 沒有對應物件。

## 下一步

1. Codex 驗收 `run.py` 的範圍判斷和 `guard.py` 的保護區塊是否完整。
2. 老師決定引擎做法，以及是否先做快速闖關產生工具。
