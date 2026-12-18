// 貼到 Apps Script,取代全部內容。第一行 SHEET_ID 已填入你的試算表。
var SHEET_ID = '1PwoNbdLw4Tv8ZY5hkhzLyHM6F7bOGB14j9cBPl67k24';

function save_(p) {
  var ss = SpreadsheetApp.openById(SHEET_ID);
  var sh = ss.getSheetByName('成績') || ss.insertSheet('成績');
  if (sh.getLastRow() === 0) {
    sh.appendRow(['送出時間', '班級', '座號', '暱稱', '難度', '總分', '完成時間', '秒數', '答對率', '提示次數', '錯題']);
  }
  sh.appendRow([new Date(), p.cls, p.seat, p.nick, p.diff, Number(p.score), "'" + p.time, Number(p.seconds), p.accuracy, Number(p.hints), p.mistakes]);
}
function doGet(e) {
  var p = (e && e.parameter) || {};
  if (p.score === undefined) return ContentService.createTextOutput('ready');   // 沒帶成績:只回報部署正常
  save_(p);
  return ContentService.createTextOutput('saved');
}
function doPost(e) { save_((e && e.parameter) || {}); return ContentService.createTextOutput('saved'); }
