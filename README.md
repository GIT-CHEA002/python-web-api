# PythonIOT API - Face Recognition System

A Flask-based facial recognition API with Telegram notifications, built for IoT edge deployment.

## 🚀 Quick Deploy (Recommended)

### Deploy to Render.com (Free, 24/7 uptime)

1. **Push to GitHub:**

   ```bash
   git init
   git add .
   git commit -m "Initial deployment"
   git push -u origin main
   ```

2. **Go to [render.com](https://render.com)**
   - Sign up → Click "New +" → "Web Service"
   - Select your GitHub repo
   - Runtime: Docker
   - Plan: Free

3. **Set Environment Variables:**
   - `TELEGRAM_BOT_TOKEN` = your_token
   - `TELEGRAM_CHAT_ID` = your_chat_id

4. **Deploy!** (takes 10-15 min)

Your API will be live at: `https://your-api-name.onrender.com`

---

## 📋 API Endpoints

| Endpoint           | Method | Description                   |
| ------------------ | ------ | ----------------------------- |
| `/api/health`      | GET    | Health check                  |
| `/api/recognition` | POST   | Receive face recognition data |
| `/api/latest`      | GET    | Get latest recognition        |
| `/api/history`     | GET    | Full recognition history      |
| `/api/clear`       | DELETE | Clear in-memory log           |

---

## 🔧 Local Testing (Optional)

**Note:** Requires Python 3.12+ (Python 3.14 has compatibility issues)

```bash
python -m venv venv
source venv/Scripts/activate  # Windows Git Bash
pip install -r requirements.txt
python -m flask run --host=0.0.0.0 --port=5000
```

---

## 📦 Project Structure

```
PythonIOT/
├── services/api/
│   ├── server.py           # Flask API server
│   ├── camera_service.py   # Camera input handler
│   ├── face_service.py     # Face recognition logic
│   └── info_service.py     # Info utilities
├── services/utils/
│   ├── draw_utils.py       # Drawing utilities
│   └── debug.py            # Debug utilities
├── database/               # Face database by person
├── data/
│   ├── images/             # Captured snapshots
│   └── log.json            # Recognition history
├── Dockerfile              # Docker container config
├── docker-compose.yml      # Local Docker setup
├── requirements.txt        # Python dependencies
└── render.yaml             # Render deployment config
```

---

## 🌐 Configuration

Create `.env` file:

```env
TELEGRAM_BOT_TOKEN=your_token_here
TELEGRAM_CHAT_ID=your_chat_id_here
FLASK_ENV=production
```

---

## 📸 Recognition Flow

1. Camera captures frame → app.py
2. Face detection & comparison → services/api/
3. POST to `/api/recognition` with results
4. API saves image, logs entry, sends Telegram alert
5. Available via `/api/latest` and `/api/history`

---

## 🆘 Support

- **Render docs:** https://render.com/docs
- **Flask docs:** https://flask.palletsprojects.com/
- **Docker docs:** https://docs.docker.com/

---

## 📄 License

MIT
