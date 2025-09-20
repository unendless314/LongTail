# API Keys 設置指南

## 🔐 安全設置流程

### 1. 複製環境變數範本
```bash
cp .env.example .env
```

### 2. 取得 API Keys

#### Gemini API Key
- 網址：https://makersuite.google.com/app/apikey
- 格式：`AIza...`
- 填入 `.env` 檔案：`GEMINI_API_KEY=AIza...`

#### OpenAI API Key
- 網址：https://platform.openai.com/api-keys
- 格式：`sk-proj-...`
- 填入 `.env` 檔案：`OPENAI_API_KEY=sk-proj-...`

### 3. 驗證設置
```bash
# 檢查 API key 是否正確讀取
python3 verify_phase2.py
```

## 🛡️ 安全保護

- ✅ `.env` 檔案已被 `.gitignore` 保護
- ✅ 絕不會提交到 git repository
- ✅ 只存在於本機環境

## 📋 配置選項

### 開發環境（節省成本）
```yaml
# config/dev.yaml
apis:
  gemini: {enabled: true}
  chatgpt: {enabled: false}  # 只用一個 API
```

### A/B 測試環境
```yaml
# config/ab-test.yaml
apis:
  gemini: {enabled: true}
  chatgpt: {enabled: true}   # 雙 API 對比
```

## 🚀 使用方式

### 立即可用（Mock 開發）
```bash
python3 verify_phase2.py  # 無需 API key
pytest tests/ -v          # 完整測試套件
```

### 真實 API 測試（需要 API key）
```bash
# 設置好 .env 後
python3 main.py --config config/dev.yaml
```

## ⚠️ 重要提醒

1. **永遠不要**將 API key 貼到程式碼中
2. **永遠不要**將 `.env` 檔案提交到 git
3. **測試時**建議使用 `config/dev.yaml` 降低成本
4. **生產時**確保 API key 有適當的使用限制