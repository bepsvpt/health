# Apple Health 健康報告產生器

從 Apple Health 匯出資料產生互動式 HTML 健康報告（繁體中文），涵蓋心臟、體能、睡眠、呼吸、身體測量、行動能力、跑步指標與生活型態等面向。

![報告預覽](preview.webp)

## 使用方式

1. 從 iPhone「健康」App 匯出資料：**健康 > 個人頭像 > 輸出所有健康資料**
2. 將匯出的壓縮檔解壓至本專案目錄（需包含 `輸出.xml`）
3. 執行腳本：

```bash
python3 generate_report.py
```

以瀏覽器開啟產生的 `health_report.html` 即可檢視報告。

## 環境需求

- Python 3.6+

## 隱私說明

所有資料皆在本機處理，不會傳送至任何伺服器。

## 授權

[MIT](LICENSE.md)
