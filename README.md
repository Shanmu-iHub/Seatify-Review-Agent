# 🎓 College Review Agent — Setup Guide

## Project Structure
```
review-agent/
├── backend/          ← Python FastAPI + Scheduler
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── models.py
│   ├── woocommerce_client.py
│   ├── review_scraper.py
│   ├── review_poster.py
│   └── requirements.txt
└── frontend/
    └── src/
        └── App.jsx   ← React Dashboard
```

---

## ⚙️ BACKEND SETUP

### 1. Install Python dependencies
```bash
cd backend
pip install -r requirements.txt
```

### 2. (Optional) Set environment variables instead of hardcoding
```bash
export WC_URL="https://he.seatifyai.com"
export WC_KEY="ck_35e0b9948aa0cb9d4eff856640439be6c52a7218"
export WC_SECRET="cs_a543b2e9364cb82a57da9cb3ca98693bcd352eda"
```

### 3. Run the backend
```bash
python main.py
```
Backend runs at: **http://localhost:8000**

### 4. API Endpoints
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/status` | GET | Agent online check |
| `/api/products` | GET | All WooCommerce products |
| `/api/logs` | GET | Last 50 sync logs |
| `/api/sync/now` | POST | Trigger manual sync |
| `/api/reviews/{product_id}` | GET | Reviews for a product |

---

## 🖥️ FRONTEND SETUP

### 1. Create React app
```bash
npx create-react-app frontend
cd frontend
```

### 2. Replace src/App.jsx with the provided App.jsx

### 3. Run
```bash
npm start
```
Frontend runs at: **http://localhost:3000**

---

## 🔄 How It Works

```
Every 1 Hour:
  1. Fetch all WooCommerce products
  2. Extract college name from 'select-school' attribute
  3. Scrape reviews from:
     - Shiksha.com
     - CollegeDunia.com
     - CollegeIndia.com
  4. For each review:
     - Check if already exists in local DB (dedup by MD5 hash)
     - If new → POST to WooCommerce product reviews
     - Save to local DB to prevent future duplicates
  5. Log sync result
```

---

## 🚀 Production Deployment

### Run backend as a service (Linux)
```bash
# Create systemd service
sudo nano /etc/systemd/system/review-agent.service
```

```ini
[Unit]
Description=College Review Agent
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/path/to/backend
ExecStart=/usr/bin/python3 main.py
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable review-agent
sudo systemctl start review-agent
```

### Frontend — Build for production
```bash
npm run build
# Serve with nginx or deploy to Vercel/Netlify
```

---

## ⚠️ Notes
- Scraping depends on site HTML structure — may need updates if Shiksha/CollegeDunia change their layout
- Reviews are deduplicated using MD5 hash of (source + reviewer + review text)
- All duplicate reviews are SKIPPED (not re-added)
- SQLite DB file: `review_agent.db` — backup regularly
# Seatify-Review-Agent
