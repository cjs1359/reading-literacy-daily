# 日日薪・一天一題刷出新視野（閱讀素養網站）

國文語文學習平台試做版（2026/12/4–2027/1/3）的公開網站。每天 1 組閱讀題組＋1 題邏輯推理；只發布學生版內容與「正確選項字母」，**不發布教師版六欄詳解**。

- 發布方式：GitHub Pages，來源為本 repo 的 `main` 分支、`/docs` 資料夾
- 內容來源：`/workspace/reading-platform/dayNN/dayNN_data.py`（與 Word 檔同一份資料）
- `docs/` 是產生出來的檔案，請勿手動修改

## 每天更新（單一指令）

在 `/workspace/reading-platform` 底下：

```
.venv-rp/bin/python site/tools/build_site.py --publish
```

它會：掃描所有 `dayNN/dayNN_data.py` → 重建 `site/docs/`（首頁、每日頁、縮圖）→ 檢查沒有教師版內容外流 → `git commit` → `git push`。約 1 分鐘後網站更新。
只想在本機看結果、不發布：去掉 `--publish`，再 `cd site/docs && python3 -m http.server 8765`，開 http://localhost:8765 。

資料還沒做完整的 dayNN（缺 `DAY`／`PISA`／`LOGIC`／`SOURCES`）會被略過並印出訊息，不會擋住其他天。

## 網站功能

- 首頁：新到舊列出每天；可依年級（小五～國三）、題型（閱讀題組／邏輯推理）、科目（跨科標籤）篩選
- 每日頁：素材、圖片（附出處或 AI 生成標示）、題目；每題「核對答案」只顯示正確選項字母
- 手機、電腦都可使用；選項大、好點

## 檔案

| 路徑 | 內容 |
|---|---|
| `tools/build_site.py` | 網站產生器 |
| `tools/static/site.css`、`site.js` | 樣式、篩選與核對答案互動 |
| `docs/` | 產生出的網站（GitHub Pages 發布來源） |
