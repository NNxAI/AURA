# AURA - Predictive Maintenance Hackathon

This is a starter repo for the AURA predictive maintenance prototype.

## Quickstart

1. Create virtualenv and install requirements:

	```bash
	pip install -r requirements.txt
	```

2. Generate dummy data:

	```bash
	python data/dummy_generator.py
	```

3. Preprocess and label:

	```bash
	python src/data_processing.py
	```

4. Train model:

	```bash
	python src/train.py
	```

5. Run dashboard:

	```bash
	streamlit run app/streamlit_app.py
	```

///
1. Nettoyer tout le projet (Arrête et supprime les conteneurs actifs) :
	sudo docker-compose down --remove-orphans
2. Redémarrer proprement (Reconstruit le service web avec la nouvelle config sans clé) :
	sudo docker-compose up -d --build
	docker exec -it backend_ollama ollama run qwen2.5:1.5b

: Entre dans le conteneur
sudo docker-compose exec web bash



Redémarrer le Service Web
Puisque votre code source a changé, et qu'il est sans volume (le code a été copié lors de la construction de l'image), vous devez reconstruire le conteneur pour inclure le fichier views.py corrigé.

Arrêtez et supprimez le service web actuel (pour forcer la reconstruction) :

Bash

sudo docker-compose stop web
sudo docker-compose rm -f web
Reconstruisez et redémarrez le service web :

Bash

sudo docker-compose up -d --build web

Étape C : Appliquer les Migrations (Base de Données)
Une fois que le service web est relancé avec le code corrigé, il devrait être stable. Nous devons ensuite appliquer les migrations pour corriger l'erreur de table manquante.

Bash

sudo docker-compose exec web python manage.py migrate
Voulez-vous que je vous guide à travers ces étapes ? Commencez par l'Étape A.
