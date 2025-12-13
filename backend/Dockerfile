# 1. Image de base (Linux léger avec Python installé)
FROM python:3.11-slim

# 2. Empêche Python de mettre en cache les fichiers .pyc
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# 3. Création du dossier de travail dans le conteneur
WORKDIR /app

# 4. Copie des dépendances et installation
# On le fait avant de copier le code pour optimiser le cache Docker
COPY requirements.txt /app/
RUN pip install --upgrade pip && pip install -r requirements.txt

# 5. Copie de tout ton code projet dans le conteneur
COPY . /app/

# 6. Commande qui se lance au démarrage du conteneur
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]