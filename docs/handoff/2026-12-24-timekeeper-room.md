# 交接報告｜2026-12-24 逃離魔法時間密室（給 Codex）

- 分支 feature/timekeeper-room，起點 feature/shared-room-engine 的 f130ad7。
- 未合併、未部署、未登記首頁。沒有改動魔法城堡、共用引擎、共用範本、示範密室、`games.json`，也沒有新插畫或新套件。

## 完成內容

| 項目 | 位置 |
|---|---|
| 房間、道具、鎖與故事 | timekeeper-room/game.json |
| 8 題，涵蓋六種題型與 8 個單字 | timekeeper-room/bank.json |
| 可直接開啟的遊戲（自動產生，2.7 MB） | timekeeper-room/index.html |
| 教學設定、解謎順序、答案與唯一性理由 | [timekeeper-room/README.md](../../timekeeper-room/README.md) |
| 驗收加入這間密室 | .github/checks/run.py、GitHub Actions、test_tools.py |
| 檢查 index.html 是否和資料、引擎一致 | scripts/test_engine.py |

和示範密室不同的地方：兩個數字鎖（時鐘、筆記本）、兩次道具組合（書頁、金鑰匙），書包由任務改為上鎖的容器，窗戶、掛畫、泰迪熊、盆栽改為任務。

## 測試

- 本機 Chromium，`test_room.py timekeeper-room` 十個部分全部通過：七種尺寸（三種難度都通關）、只照提示通關並得 100 分、存檔續玩、無插畫通關。
- 點擊區在七種尺寸都至少 44 px。資料檢查、題庫工具、素材索引、受保護內容比對通過。
- 引擎沒有改動，示範密室未在本機重跑，由 GitHub Actions 執行。
- 未測：實機、Safari、Firefox、實際聽力。真人試玩依老師指示暫停。

## 請 Codex 確認

1. 八題的答案是否唯一，理由見 README。
2. 閱讀題依老師指定的問法使用 What does Leo do，是唯一超出指定句型的題目。
3. 解謎線索對四年級是否清楚，特別是 Hard 的三位數密碼鎖。

## 限制與下一步

開始畫面的班級範例文字沿用共用範本，顯示 6-1。題目或房間改版後，舊進度不再沿用。驗收後由老師決定教材歸屬、試玩、登記首頁與合併。合併前需先合併共用引擎與第 1 關分支。
