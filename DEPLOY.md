# How to Deploy

To keep your service running 24/7 for the evaluator:

## Option 1: Render (Recommended, Free Tier)
1. Push your code to GitHub.
2. Sign up at [render.com](https://render.com).
3. Click **New +** -> **Web Service**.
4. Connect your repo.
5. Settings:
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
6. **Environment Variables**:
   Add these in the "Environment" tab:
   - `UNDETECTABLE_API_KEY`: `ljqs7eWZYFtQhtgSxTOg228EoJ6O3j7P`
   - `GEMINI_API_KEY`: (Your Gemini Key)
   - `API_KEY`: `test-secret-key` (or change it to something else, but remember to use it in the evaluator form)

## Option 2: Railway
1. Sign up at [railway.app](https://railway.app).
2. "New Project" -> Deploy from GitHub.
3. Railway usually auto-detects Python.
4. Go to **Variables** and add the keys listing above.
5. It will generate a domain for you (e.g., `web-production-1234.up.railway.app`).

## Final Step
Once deployed, copy the **URL** (e.g., `https://my-app.onrender.com/detect`) and paste it into the Endpoint Evaluator.
Don't forget to use strict `x-api-key`!
