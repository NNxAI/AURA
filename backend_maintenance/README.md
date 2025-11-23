
1. Nettoyer tout le projet (Arrête et supprime les conteneurs actifs) :
	sudo docker-compose down --remove-orphans
2. Redémarrer proprement (Reconstruit le service web avec la nouvelle config sans clé) :
	sudo docker-compose up -d --build
	docker exec -it backend_ollama ollama run qwen2.5:1.5b
