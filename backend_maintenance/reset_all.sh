#!/bin/bash
# filepath: /home/maroua/1337/AURA/reset_all.sh

echo "🛑 Stopping containers..."
sudo docker compose down -v

echo "🗑️  Removing database and models..."
rm -f backend_maintenance/db.sqlite3
rm -f backend_maintenance/core/ml_models/*.pkl
rm -f backend_maintenance/core/ml_models/*.txt

echo "🔨 Rebuilding containers..."
sudo docker compose build --no-cache

echo "🚀 Starting containers..."
sudo docker compose up -d

echo "⏳ Waiting for services to start..."
sleep 10

echo "📦 Running migrations..."
sudo docker compose exec web python manage.py migrate

echo "📊 Ingesting data..."
sudo docker compose exec web python manage.py ingest_full_data

echo "🤖 Training model..."
sudo docker compose exec web python manage.py train_model

echo "✅ Done! Your system is reset and ready."