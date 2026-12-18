# Escape from the Magic Castle 逃離魔法城堡

給台灣國小五、六年級的英語密室逃脫遊戲(單一 HTML 檔,不需要伺服器)。
有 Easy / Normal / Hard 三種難度。

## 使用
直接用瀏覽器開啟 `index.html`,或整個資料夾上傳 Netlify。

## 成績回傳(選用)
1. 建立 Google 試算表,複製網址中 `/d/` 與 `/edit` 之間的 ID。
2. 在「擴充功能 > Apps Script」貼上 `Apps-Script-成績收集.gs`,把 `SHEET_ID` 換成你的 ID。
3. 「部署 > 新增部署作業 > 網頁應用程式」,執行身分選「我」,存取選「所有人」。
4. 把產生的 `/exec` 網址貼進 `index.html` 的 `const SCORE_URL = '';`。
5. 修改 Apps Script 後,需「管理部署作業」選「新版本」再部署才會生效。

`SCORE_URL` 留空時不會回傳成績。公開倉庫請勿提交真實網址。
