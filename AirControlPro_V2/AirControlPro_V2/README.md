# AirControl Pro V2.0
智慧視覺互動控制平台｜Python 專題說明書

## 主題、用途與理念
利用一般攝影機及本機 AI 模型將手部座標轉成電腦操作，提供免接觸互動、簡報與媒體控制、QR 解碼、臉部姿態估測。採安全預覽預設關閉輸出、單手控制、遺失追蹤解除拖曳、模組化及本機資料儲存。此為研究原型，非醫療或安全關鍵設備。

## Windows / VS Code 安裝
保留 V1 資料夾，不要覆蓋。解壓本 ZIP，以 VS Code 開啟含 main.py 的資料夾。建議 Python 3.11 x64，終端機 PowerShell：

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -X faulthandler -u main.py
```
若 py 不存在，先確認 python --version 為 3.11，再用 python -m venv .venv。Ctrl+Shift+P → Python: Select Interpreter → 選擇本資料夾 .venv/Scripts/python.exe。可選擇在關閉兩版程式後將 V1 events.db 複製至新版根目錄。

## 操作
啟動鏡頭 0，若失敗試 1。先安全預覽，再在空白桌面測試控制。上方選模式，勾選控制；單手食指移動游標，先張開再捏合觸發。拖曳捏合按下、放開解除；滾輪捏合後上下移動。簡報與媒體指令作用於目前有焦點的應用程式。虛擬鍵盤頁以食指位置映射 10×4 格，停留 0.8 秒輸入至本程式文字欄，可複製；需啟用控制。AI 頁輸入標籤、擷取單手樣本，每類建議 20 筆以上，最近鄰即時分類，並非深度模型重新訓練。效能頁顯示最近 120 筆資料（約 30 秒）。設定頁可調整閾值、平滑及靈敏度，設定本次有效。QR 文字只顯示及記錄，不自動開網址。

語音：從 https://alphacephei.com/vosk/models 下載英文小模型 vosk-model-small-en-us-0.15，解壓，於媒體頁選模型根目錄，啟動語音。指令 next slide、previous slide、volume up、volume down、play pause、stop；除 stop 外需啟用控制。模型不含於 ZIP。麥克風需允許存取。辨識在本機進行。

安全：Windows 按住 Ctrl+Alt+F12 約半秒全域停止（輪詢，非 OS 獨立保證）；ESC 需視窗焦點；也可移手離開畫面、取消控制。若程式無回應，以實體鍵鼠關閉程式。勿在重要文件或付款畫面測試。

## 架構
main.py → ui.py（Qt GUI、控制派送、監控）→ vision.py（QThread、OpenCV、MediaPipe）/ voice.py（Vosk、音訊執行緒）/ advanced.py（濾波、分類、捏合狀態）/ logic.py（原有座標與比例）/ store.py（SQLite）。影像採最新幀 mailbox，由 GUI 定時讀取，避免排隊堆積。Qt 原生 event() 不覆寫，資料紀錄使用 record_event()。

## 數學
捏合比例 r=||p4-p8||₂/max(||p0-p9||₂,ε)，使用雙閾值遲滯避免重複點擊。座標映射 u=clip((x-0.15)/0.7,0,1)，再依螢幕尺寸及靈敏度轉換。Kalman 隨機游走模型 P←P+Q，K=P/(P+R)，x←x+K(z-x)，P←(1-K)P；Q 隨移動速度調整。EMA s←s+α(x-s)，α 隨速度提高。手勢分類以手腕為原點、掌長正規化 42 維特徵，最近鄰歐氏距離分類。頭姿使用六點近似 3D 模型與 solvePnP 求 R,t，再分解旋轉矩陣；未校正相機，角度僅供參考。FPS 為幀間隔倒數的平滑值；延遲為擷取至影像轉換的耗時，非端到端輸入延遲。CPU/RAM 為整機使用率。

## 測試與限制
TEST_RESULTS.txt 為本次實際單元測試。核心測試及語法檢查不代表 Windows GUI、攝影機、語音、熱鍵已驗收。逐項實測：GUI 啟動、雙手、臉部、QR、各滑鼠模式、鍵盤、媒體、語音、AI 樣本、圖表、參數、失去手部時解除拖曳、全域停止、重啟。若失敗以 faulthandler 指令執行並保留輸出。尚未量測新版 FPS 或改善幅度。模型分類、姿態及手勢規則均需實機校驗。
