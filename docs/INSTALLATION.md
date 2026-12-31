# Installation Guide

## Prerequisites
- Python 3.11+
- Node.js 18+
- PostgreSQL 15+
- Redis 7+

## Backend Setup

\\\ash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your configuration
python main.py
\\\

## Frontend Setup

\\\ash
cd frontend
npm install
npm start
\\\

## Docker Setup

\\\ash
docker-compose up -d
\\\

## Troubleshooting

### Port already in use
\\\ash
# Change port in .env or config
PORT=8001
\\\

### Database connection failed
Check DATABASE_URL in .env

### Voice synthesis not working
Ensure audio drivers are installed
