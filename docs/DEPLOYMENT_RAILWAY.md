# Deploying JARVIS v2.0 on Railway

## Steps
1. Fork or connect `sridhar27-tech/Jarvis-version-1-` in Railway.
2. Add a service pointing to the `backend/` root directory (Railway automatically detects `backend/Dockerfile`).
3. Add a managed **Redis** plugin in Railway and link `REDIS_URL`.
4. Set required environment variables from `.env.example` (such as `JWT_SECRET_KEY`, `OPENAI_API_KEY`, `OPENWEATHER_API_KEY`).
5. Deploy and verify `https://<your-app>.up.railway.app/docs`.
