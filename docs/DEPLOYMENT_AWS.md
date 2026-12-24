# Deploying JARVIS v2.0 on AWS (EC2 / ECS)

## Option 1: EC2 with Docker Compose
1. Launch an Ubuntu 24.04 EC2 instance (`t3.medium` or larger) and open ports `80` and `8000`.
2. Install Docker & Docker Compose:
   ```bash
   sudo apt-get update && sudo apt-get install -y docker.io docker-compose-plugin
   ```
3. Clone the repository and start the stack:
   ```bash
   git clone https://github.com/sridhar27-tech/Jarvis-version-1-.git
   cd Jarvis-version-1-
   cp .env.example .env
   docker compose up -d --build
   ```

## Option 2: AWS ECS Fargate
1. Push the backend image from `backend/Dockerfile` to Amazon ECR.
2. Create an ECS Task Definition exposing port `8000` with environment variables from `.env.example`.
3. Attach an Application Load Balancer with WebSocket support enabled (`/ws/`).
