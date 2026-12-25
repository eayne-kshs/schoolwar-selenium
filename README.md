## 本專案使用輔助ai:Gemini、Claude、Kimi、Chatgpt、Qwen、Grok
# SchoolWar DFS 自動點擊腳本 (`schoolwar.py`)

**以下文字由gemini生成**
這是一個針對「全台學校領土戰」（`https://schoolwar.yunhaigames.com`）的自動化腳本，使用 Python + Selenium 搭配 Chrome CDP 真實滑鼠事件 (`Input.dispatchMouseEvent`) 運作。腳本會讀取地圖上的節點與道路連線建立圖結構，並以 DFS（深度優先搜尋）方式自動尋找並切換可攻擊目標（`.node.can`）。

> **免責聲明**：本腳本僅供學習與個人測試研究使用。使用自動化程式可能違反遊戲服務條款，請自行評估風險並遵守網站規範。

## 功能特色

- **獨立臨時瀏覽器**：自動啟動全新且隱藏 `navigator.webdriver` 特徵的 Chrome 視窗，方便手動完成登入與驗證。
- **圖結構建置**：自動解析 SVG 地圖中的節點（`#map g.node`）與道路（`#map line.road`），建立鄰接表以供 DFS 遍歷。
- **智慧目標切換（DFS）**：
  - 優先透過 DFS 尋找畫面可視範圍內的可攻擊節點；若無，則退而選擇範圍外或其他可用節點。
  - 支援**單一節點逾時強制切換**與**非攻擊狀態（如無選取、按鈕停用或處於補血狀態）等待後切換**。
  - 支援**備用節點清單（Fallback）**：當沒有其他可攻擊節點時，可自動循環返回指定節點（例如防守或主營點），或直接結束腳本。
- **擬人化點擊節奏**：透過 CDP 派發滑鼠移動、按下與放開事件，並支援自訂點擊間隔與隨機抖動（Jitter）。

## 環境需求

- **Python**：3.8 以上
- **套件**：`selenium`
- **瀏覽器**：Google Chrome（Selenium 4.6+ 通常會自動透過 Selenium Manager 下載對應版本的 ChromeDriver）

## 安裝方式

```bash
pip install selenium
```

## 已打包程式操作
按照終端要求操作

