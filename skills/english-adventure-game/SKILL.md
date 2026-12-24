---
name: english-adventure-game
description: 製作、改版、驗收及交接國小英語網頁遊戲。當老師提到英語冒險島、小狐狸版型、魔法城堡、單元闖關、三種難度、題庫轉遊戲或 Claude 與 Codex 的遊戲開發交接時使用。單純製作紙本學習單時不使用。
---

# 英語冒險島遊戲設計 v2.3

使用繁體中文與臺灣國小教師合作。先辨識任務是新作、既有遊戲調整、唯讀驗收或工作交接。只做指定範圍。

## 先確定教學內容

新建或驗收選擇與拼寫題庫時，先讀 references/lesson.md，將教材與題庫分檔保存，執行 scripts/check_bank.py，逐項解釋提醒並記錄人工複核結果。

- 優先讀取老師給的年級、教材冊別、單元、單字與句型。沿用已確認內容，缺少會影響正確性的教材時再詢問。無指定教材的示範可用 assets/sample.json，標示自編示例。
- 預設四、六年級，免登入。每題鎖定一個教學目標，檢查英文、中文、答案唯一性及干擾選項。逐題試填所有選項。避免只看句首大小寫就能猜答案。避免宣稱已測得 Lexile。
- 每次交付說明學生要做什麼、如何計分、哪些支援已測試。分開列出人工教學判讀和自動化結果。

## 圖片與自動驗收

Easy 可選配同資料夾的靜態圖片與中文替代文字，參閱 references/design.md。含圖建置先安裝 Pillow。先執行 scripts/test_images.py、scripts/test_bank.py，再依 .github/checks/README.md（專案根目錄）測試共用範本。須另測既有密室與實機。

做新圖前先查共用素材庫 assets/library/README.md（專案根目錄），用 scripts/asset_index.py --find 搜尋。老師的原圖以 scripts/prepare_art.py 轉檔。修改魔法城堡時，用 scripts/guard.py 確認題庫、計分與存檔未變，再執行 .github/checks/run.py（專案根目錄）。

## 新遊戲

1. 讀 references/design.md。複製 assets/sample.json 到工作區新檔，保留原始範例。指定活動時依活動設計，不強迫套成選擇題。
2. 選擇與拼寫遊戲使用 scripts/new_game.py 建立草稿資料夾，會檢查題庫、配上素材庫圖卡，不登記首頁。範例教材在 assets/examples/。只要單檔試玩時用 scripts/build.py。從技能目錄執行，題庫與輸出使用絕對路徑。assets/template.html 是版型來源，使用產生的單檔 HTML 試玩。 單間密室使用共用引擎，先讀 engine/README.md，以 scripts/build_room.py 檢查並建置，scripts/test_room.py 自動通關。
3. 冒險解謎需求另設場景、可點物件、道具、過關條件及卡關提示。版型只提供開場與基礎題型。擴充時保留介面契約並增加對應測試。
4. 依 references/workflow.md 驗收。交付試玩檔與可編輯題庫，簡述玩法、限制與下一步。

## 改版或交接

先讀 references/workflow.md 和目標專案當前規範。保留既有遊戲的關卡、存檔鍵、回首頁路徑、計分及資料設定，除非指定更改。禁止用範例覆蓋完整遊戲。依授權區分本機、遠端分支與正式站。只要求教學或規劃時不修改網站。

## 共用版本與驗證

本目錄是唯一維護來源。從儲存庫根目錄開始工作。Claude Code 可輸入 `/english-island`，Codex 可指定 `$english-island`。兩個入口只負責找到這份母版，避免與個人版 english-adventure-game 混用。

- 版型與插畫放在 assets/，設計規範在 references/design.md，驗收與交接在 references/workflow.md。
- 從專案根目錄執行 `python3 skills/english-adventure-game/scripts/check_shared.py`，檢查兩個入口並在暫存目錄建立遊戲。此命令不會推送或發布。
- 在此目錄執行 `python3 scripts/build.py assets/sample.json --out demo.html` 可試玩自編的三題範例。勿將 demo.html 加入正式網站。
- 修改共用規範後，應在兩個工具都能讀取該提交的工作階段驗證。未合併的其他分支和個人版不會自動更新。GitHub Actions 與 Netlify 建置檢查需另行設定。
