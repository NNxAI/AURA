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
