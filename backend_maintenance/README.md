
## AURA Backend (Django + Postgres + Ollama)

> ABSOLUTE BEGINNER WALKTHROUGH — Every single command from zero to running.

### 0. What You Have Right Now
You have the project repository on your machine at `AURA/`. The backend lives in `AURA/backend_maintenance/` and uses:
- Docker (to run Postgres, Django, and Ollama containers)
- Docker Compose (to orchestrate the multi‑container setup)
- Django management commands (to ingest data, train a model, create users)
- A local LLM model served by Ollama (Qwen 2.5 1.5B)

If Docker is NOT installed yet, start at Step 1. If it is, skip to Step 3.

---
### 1. Install Docker (Ubuntu/Debian)
```bash
sudo apt update
sudo apt install -y ca-certificates curl gnupg lsb-release
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/$(. /etc/os-release; echo $ID)/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/$(. /etc/os-release; echo $ID) $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
```

Verify:
```bash
docker --version
docker compose version
```

You should see versions printed. If errors appear, re-check install steps.

---
### 2. (Optional) Clean Any Existing Containers From Previous Attempts
From the project root:
```bash
cd backend_maintenance
sudo docker compose down --remove-orphans || sudo docker compose down --remove-orphans
```

---
### 3. Understand the Compose File Briefly
`docker-compose.yml` defines:
1. `db` (Postgres)
2. `web` (Django backend)
3. `ollama` (Local model server)

Data persists in named volumes: `postgres_data`, `ollama_data`.

---
### 4. Build and Start the Stack
```bash
cd backend_maintenance
sudo docker compose up -d --build
```

Check:
```bash
sudo docker compose ps
```
You should see `db`, `web`, and `backend_ollama` (the Ollama container) with STATUS "Up".

View logs (optional):
```bash
sudo docker compose logs -f web
sudo docker compose logs -f db
sudo docker compose logs -f ollama
```
Exit with Ctrl+C.

---
### 5. Apply Database Migrations
After the containers are up (Postgres may take a few seconds to be ready), create the database schema:
```bash
sudo docker compose exec web python manage.py migrate
```
If you later change models, run `makemigrations` first:
```bash
sudo docker compose exec web python manage.py makemigrations core
sudo docker compose exec web python manage.py migrate
```

### 6. Pull and Test the Ollama Model
```bash
sudo docker exec -it backend_ollama ollama pull qwen2.5:1.5b
sudo docker exec -it backend_ollama ollama run qwen2.5:1.5b   # interactive test
```
Type Ctrl+C to exit interactive run.

---
### 7. Create a Django Superuser
```bash
sudo docker compose exec web python manage.py createsuperuser
```
Answer prompts (email optional). This account lets you log into `http://localhost:8000/admin/`.

---
### 8. Generate an API Token
The project uses DRF token auth.
```bash
sudo docker compose exec web python manage.py drf_create_token <your_username>
```
Copy the Token value printed. Keep it private.

List tokens (if needed) or recreate: delete user/token via admin interface.

---
### 9. (Optional) Ingest Sensor & Failure Data
If you have the source files present (check the directory):
```bash
ls -1 Suivi_des_arrets.xlsx tags_mapping.json Dataframemin.csv || echo "Files missing"
```
Run ingestion:
```bash
sudo docker compose exec web python manage.py ingest_full_data \
  --mapping tags_mapping.json \
  --sensors Dataframemin.csv \
  --failures Suivi_des_arrets.xlsx
```
If files are absent you can skip ingestion (model training may fail without data).

Find one sample failure with overlapping sensor data:
```bash
sudo docker compose exec web python manage.py get_sample_failure
```

---
### 10. Train the Machine Learning Model
```bash
sudo docker compose exec web python manage.py train_model
```
On success, artifacts appear under `backend_maintenance/ml_models/`:
```
aura_model.pkl
aura_scaler.pkl
aura_label_encoder.pkl
```
If you see "Aucune donnée" / "no data", you must ingest first.

---
### 11. Call the Prediction Endpoint (First API Request)
Swagger shows a form; here is the equivalent curl (token auth). The `X-CSRFTOKEN` header Swagger may display when you are logged in via session is NOT needed when you use the DRF token header.
```bash
curl -X POST 'http://localhost:8000/api/predict/' \
  -H 'Authorization: Token YOUR_TOKEN_VALUE' \
  -H 'Accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
    "current_intensity": 25.4,
    "temperature_motor": 88.2,
    "vibration_motor": 5.1,
    "temperature_opposite": 70.0,
    "vibration_opposite": 4.3,
    "opening_flaps": 82.0
  }'
```
Expected JSON keys: `status`, `confidence`, `alert`, `ai_diagnosis`.

Swagger (visual docs): `http://localhost:8000/swagger/` (login first if required for token generation).

---
### 12. Useful Admin URLs
- Admin: http://localhost:8000/admin/
- Swagger: http://localhost:8000/swagger/
- Redoc: http://localhost:8000/redoc/
- Team endpoints (example): http://localhost:8000/api/team/

---
### 13. Restart / Stop Everything
```bash
sudo docker compose restart       # quick restart
sudo docker compose down          # stop & remove containers (keeps volumes)
sudo docker compose down -v       # also remove volumes (DESTROYS data)
```

Rebuild after code changes in dependencies:
```bash
sudo docker compose build web
sudo docker compose up -d
```

---
### 14. Local Development Without Docker (Optional)
```bash
cd backend_maintenance
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 8000
```
Predict endpoint will be: `http://127.0.0.1:8000/api/predict/` (SQLite used automatically).

Ollama integration (AI text) requires running Ollama separately and adjusting host if not in Docker.

---
### 15. Troubleshooting Cheat Sheet
| Symptom | Likely Cause | Fix |
|---------|--------------|-----|
| `permission denied /var/run/docker.sock` | Not in docker group | Add user to group & re-login or use `sudo` |
| `psycopg2` errors / cannot connect | Postgres still starting | Wait; `docker compose logs db` |
| `ML models not loaded` | Training not run or files missing | Run `python manage.py train_model` |
| `IA unavailable` in response | Ollama not ready / model not pulled | Pull model & check `docker logs backend_ollama` |
| 403 Unauthorized | Missing/invalid token header | Add `Authorization: Token <token>` |
| Curl hangs | Container not running | `docker compose ps` and restart |

Deep dive logs (for debugging):
```bash
sudo docker compose logs -f web
sudo docker compose logs -f db
sudo docker compose logs -f ollama
```

---
### 16. Ultra-Fast Recap (Minimal Command List)
```bash
# Install docker (once) -> Step 1
cd backend_maintenance
sudo docker compose up -d --build
sudo docker compose exec web python manage.py migrate          # NEW: must run before createsuperuser
sudo docker exec -it backend_ollama ollama pull qwen2.5:1.5b
sudo docker compose exec web python manage.py createsuperuser
sudo docker compose exec web python manage.py drf_create_token <user>
sudo docker compose exec web python manage.py ingest_full_data  # if data available
sudo docker compose exec web python manage.py train_model
curl -X POST http://localhost:8000/api/predict/ -H "Authorization: Token TOKEN" -H "Content-Type: application/json" -d '{"current_intensity":25.4,"temperature_motor":88.2,"vibration_motor":5.1,"temperature_opposite":70.0,"vibration_opposite":4.3,"opening_flaps":82.0}'
```

If something fails, revisit Troubleshooting (Step 15).

---
### 17. Next Steps (After First Success)
- Add persistent monitoring (Prometheus/Grafana)
- Implement JWT auth for better token lifecycle
- Store prediction history for dashboards
- Add unit tests for ingestion & prediction

---
### 18. Glossary (Jargon Quick Reference)
| Term | Meaning |
|------|---------|
| Container | Isolated runtime for an app/service |
| Image | Template used to create containers |
| Volume | Persistent storage managed by Docker |
| Compose | Tool to define & run multi-container apps |
| Management Command | Django CLI extension (e.g. `train_model`) |
| Token Auth | DRF method to secure API requests |
| Ollama | Local server to run LLMs (Qwen etc.) |

---
### 19. Safety Notes
- Never commit real secrets (DB passwords here are dev defaults).
- For production: use `.env` files, rotate tokens, disable DEBUG, set `ALLOWED_HOSTS` properly.

---
### 20. Questions?
If you get stuck, gather: output of `docker compose ps`, `docker compose logs web`, and the exact command you ran. Those three usually pinpoint the issue.



## 🚀 Simulation Temps Réel & IA Générative

Ce projet intègre une simulation de flux de données industrielles en temps réel connectée à un LLM (OpenRouter/GPT-4o) pour le diagnostic des pannes.

### Prérequis
1. Obtenir une clé API sur [OpenRouter](https://openrouter.ai/).
2. OPENROUTER_API_KEY=sk-or-v1-votre-cle-ici...



nstallation & Démarrage Lancer l'environnement Docker :

sudo docker-compose up -d --build

Préparer la base de données et l'IA :
(À faire une seule fois au début)

# Migration de la structure DB
sudo docker-compose exec web python manage.py migrate

# Ingestion des données historiques
sudo docker-compose exec web python manage.py ingest_full_data

# Entraînement du modèle et définition de la date de coupure (Train/Test split)
sudo docker-compose exec web python manage.py train_model

# Redémarrer pour charger le nouveau modèle
sudo docker-compose restart web
📡 Lancer la Démo
Démarrer le flux de données (Backend) :
Cette commande rejoue les données de la dernière panne connue (Décembre 2019) comme si elle arrivait maintenant.

sudo docker-compose exec web python manage.py simulate_stream --speed 1.0 