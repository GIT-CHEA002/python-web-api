# Quick Reference for Docker & Deployment

## 🐳 Docker Commands

### Build Image

```bash
docker build -t pythoniot-api .
```

### Run Container Locally

```bash
docker run -p 5000:5000 \
  -e TELEGRAM_BOT_TOKEN=your_token \
  -e TELEGRAM_CHAT_ID=your_chat_id \
  pythoniot-api
```

### Run with Docker Compose

```bash
docker-compose up
docker-compose down
docker-compose logs -f
```

### View Images

```bash
docker images
docker rmi pythoniot-api
```

---

## 📤 Deployment Checklist

Before pushing to production:

- [ ] Create `.env` file with real Telegram credentials
- [ ] Test locally with `docker-compose up`
- [ ] Push code to GitHub
- [ ] Create account on Render.com
- [ ] Connect GitHub repo to Render
- [ ] Set environment variables on Render
- [ ] Monitor build (takes 10-15 minutes)
- [ ] Test public URL health endpoint
- [ ] Update client apps with new public URL

---

## 🔗 Your Endpoints

### Local Development

```
http://localhost:5000/api/recognition    (POST)
http://localhost:5000/api/latest         (GET)
http://localhost:5000/api/history        (GET)
http://localhost:5000/api/clear          (DELETE)
http://localhost:5000/api/health         (GET)
```

### Production (Render)

```
https://pythoniot-api.onrender.com/api/recognition    (POST)
https://pythoniot-api.onrender.com/api/latest         (GET)
https://pythoniot-api.onrender.com/api/history        (GET)
https://pythoniot-api.onrender.com/api/clear          (DELETE)
https://pythoniot-api.onrender.com/api/health         (GET)
```

---

## 📝 File Summary

| File                 | Purpose                                |
| -------------------- | -------------------------------------- |
| `Dockerfile`         | Container configuration for deployment |
| `.dockerignore`      | Files to exclude from Docker image     |
| `docker-compose.yml` | Local development with Docker          |
| `render.yaml`        | Render.com deployment config           |
| `.env.example`       | Template for environment variables     |
| `.gitignore`         | Git exclude patterns                   |
| `DEPLOYMENT.md`      | Full deployment guide                  |
| `start-local.sh`     | Linux/Mac startup script               |
| `start-local.bat`    | Windows startup script                 |

---

## ⚡ Next Steps

1. **Test locally first:**

   ```bash
   docker-compose up
   curl http://localhost:5000/api/health
   ```

2. **Push to GitHub:**

   ```bash
   git add .
   git commit -m "Add Docker & deployment configs"
   git push origin main
   ```

3. **Deploy to Render:**
   - Go to render.com
   - Create new web service
   - Connect GitHub repo
   - Set environment variables
   - Deploy!

---

## 🆘 Common Issues

| Problem                  | Solution                                   |
| ------------------------ | ------------------------------------------ |
| Build fails              | Increase Render timeout or use Railway.app |
| Service crashes          | Check logs, verify env vars                |
| Slow first request       | TensorFlow model loading (normal, 30-45s)  |
| Port already in use      | `docker-compose down` then try again       |
| Permission denied on .sh | `chmod +x start-local.sh`                  |
