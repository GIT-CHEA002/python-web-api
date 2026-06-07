# PythonIOT API - Deployment Guide

## Quick Start

### Local Testing with Docker

1. **Build the image:**

```bash
docker build -t pythoniot-api .
```

2. **Run with docker-compose:**

```bash
# Copy and configure environment
cp .env.example .env
# Edit .env with your Telegram credentials

# Start the container
docker-compose up
```

3. **Test the API:**

```bash
curl http://localhost:5000/api/health
```

---

## Deploy to Render.com (Recommended for Free Hosting)

### Prerequisites

- GitHub account
- Render account (free tier: https://render.com)
- Telegram Bot Token & Chat ID (optional but recommended)

### Step 1: Prepare Your Repository

1. Initialize git (if not already done):

```bash
git init
git add .
git commit -m "Initial commit: Docker setup for deployment"
```

2. Create GitHub repository and push:

```bash
git remote add origin https://github.com/YOUR_USERNAME/PythonIOT.git
git branch -M main
git push -u origin main
```

### Step 2: Deploy on Render

1. Go to [render.com](https://render.com) → Sign up/Login
2. Click **"New +"** → **"Web Service"**
3. Select **"Connect a Repository"** → Choose your PythonIOT repo
4. Fill in the details:
   - **Name:** `pythoniot-api` (or your preferred name)
   - **Runtime:** `Docker`
   - **Plan:** `Free`

5. Click **"Advanced"** and add environment variables:
   - `TELEGRAM_BOT_TOKEN` = Your Telegram bot token
   - `TELEGRAM_CHAT_ID` = Your Telegram chat ID
   - `FLASK_ENV` = `production`

6. Click **"Create Web Service"**
7. Wait 10-15 minutes for build and deployment

### Step 3: Access Your API

Your public URL will look like:

```
https://pythoniot-api.onrender.com
```

Test it:

```bash
curl https://pythoniot-api.onrender.com/api/health
```

---

## Environment Variables

Create a `.env` file (don't commit this!):

```env
TELEGRAM_BOT_TOKEN=123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11
TELEGRAM_CHAT_ID=987654321
FLASK_ENV=production
```

On Render, set these in **Environment** section of your service settings.

---

## Troubleshooting

### "Build failed" on Render

- **Issue:** Large ML models taking too long
- **Solution:** Render free tier has 30-minute build timeout. This usually works, but if it fails, consider Railway.app or upgrade to Render's paid plan

### "Service crashed" on Render

- Check logs in Render dashboard
- Verify all required environment variables are set
- Ensure `FLASK_APP=services/api/server.py` is correct

### "Timeout" errors

- First request takes 30-45s (TensorFlow model loading)
- Subsequent requests are fast
- Add health check calls periodically to keep it warm

### Port issues

- Dockerfile uses `0.0.0.0:5000`
- Render automatically exposes public HTTPS URL
- Don't need to specify port in public URL

---

## Alternative Hosting Options

### Railway.app (Good alternative)

- $5/month free credit
- 24/7 uptime
- Similar deployment process

1. Go to [railway.app](https://railway.app)
2. Click **"Start a New Project"** → **"Deploy from GitHub"**
3. Select your repo
4. Railway auto-detects Docker and builds

### Google Cloud Run (Truly free)

- Pay only for what you use
- 0 cost if under 2M requests/month
- Limitation: 15-min timeout (model loading might exceed)

---

## Updating Your API

After making changes locally:

```bash
# Test locally first
docker-compose up

# Push to GitHub
git add .
git commit -m "Update: your changes here"
git push origin main

# Render auto-deploys from GitHub
# Check Render dashboard for build status
```

---

## Monitoring

Check logs on Render:

1. Go to your service on render.com
2. Click **"Logs"** tab
3. View real-time logs from your API

Monitor health:

```bash
# Check every 5 minutes to prevent sleep (free tier)
curl -s https://pythoniot-api.onrender.com/api/health | jq
```

---

## Important Notes

⚠️ **Free Tier Limitations (Render):**

- Spins down after 15 minutes of inactivity
- First request after spin-down takes 30-45s
- Solution: Set up a monitoring script to ping health endpoint

⚠️ **Storage:**

- Images and logs are stored in-memory/locally
- On Render free tier, resets on redeploy
- Consider adding cloud storage (Firebase, AWS S3) for persistence

⚠️ **Model Loading:**

- TensorFlow/deepface models load on first run
- Takes 30-60 seconds
- Subsequent requests are fast

---

## Support

For Render issues: https://render.com/docs
For Flask issues: https://flask.palletsprojects.com/
For Docker issues: https://docs.docker.com/
