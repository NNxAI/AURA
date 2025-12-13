# Script de gestion Docker pour AURA

## Démarrer tous les services
wsl -e bash -c "cd /mnt/c/Users/L13/Desktop/AURA && sudo docker-compose up -d"

## Arrêter tous les services
wsl -e bash -c "cd /mnt/c/Users/L13/Desktop/AURA && sudo docker-compose down"

## Voir les logs en temps réel
# Backend
wsl -e bash -c "cd /mnt/c/Users/L13/Desktop/AURA && sudo docker-compose logs -f backend"

# Frontend
wsl -e bash -c "cd /mnt/c/Users/L13/Desktop/AURA && sudo docker-compose logs -f frontend"

# Tous les services
wsl -e bash -c "cd /mnt/c/Users/L13/Desktop/AURA && sudo docker-compose logs -f"

## Vérifier l'état des conteneurs
wsl -e bash -c "sudo docker ps"

## Redémarrer un service spécifique
wsl -e bash -c "cd /mnt/c/Users/L13/Desktop/AURA && sudo docker-compose restart backend"
wsl -e bash -c "cd /mnt/c/Users/L13/Desktop/AURA && sudo docker-compose restart frontend"

## Reconstruire et redémarrer
wsl -e bash -c "cd /mnt/c/Users/L13/Desktop/AURA && sudo docker-compose up --build -d"
