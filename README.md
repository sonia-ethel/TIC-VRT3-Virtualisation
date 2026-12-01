# Labo de virtualisation & conteneurs

Projet ETNA (module TIC-VRT3) : construire, étape par étape, un petit laboratoire d'infrastructure virtualisée, du simple hyperviseur local jusqu'aux conteneurs, pour comprendre concrètement comment une application est hébergée et déployée.

Le compte-rendu complet, avec toutes les commandes, les incidents rencontrés et leurs résolutions, se trouve dans [`docs/REX.md`](docs/REX.md). Les captures d'écran de chaque étape sont dans `Captures/`.

## Étapes réalisées

1. **Hyperviseur local (VirtualBox)** : première VM Debian, réseau NAT + Host-Only, accès SSH, snapshot et test de retour en arrière (rollback).
2. **Diversité de systèmes UNIX** : 4 VMs différentes (Debian, Alpine, FreeBSD, OpenBSD), chacune avec sa propre gestion des services (systemd / OpenRC / rc.d), son propre pare-feu (`iptables` ou `pf`) et son réseau configuré, avec tests de communication entre les VMs.
3. **Dualboot Debian / Windows** (sous Hyper-V, démarrage UEFI) : double démarrage avec GRUB, incident de perte du menu de démarrage provoqué puis réparé.
4. **Virtualisation imbriquée** : Proxmox VE installé dans une VM Hyper-V, avec à l'intérieur une VM Alpine et un conteneur LXC Debian — la preuve qu'un hyperviseur peut lui-même héberger d'autres machines virtuelles.
5. **Docker & Docker Compose** (`containers/etape5/`) : une application web (Flask) connectée à une base PostgreSQL, conteneurisée, avec persistance des données prouvée par un volume Docker : le compteur de visites survit à la suppression des conteneurs, mais repart à zéro si le volume est supprimé.

Chaque étape documente aussi les incidents rencontrés et leur résolution (mémoire insuffisante, erreurs de pare-feu, perte du bootloader...).

## Lancer l'étape 5 (Docker)

```bash
cd containers/etape5
cp .env.example .env     # renseigner un mot de passe
docker compose up -d --build
curl http://localhost:8080/
```

## Outils

VirtualBox, Hyper-V, Proxmox VE, Docker & Docker Compose, Linux (Debian, Alpine, FreeBSD, OpenBSD), Flask, PostgreSQL.

## 🔗 Perspective Embarqué & Robotique

L'edge computing consiste justement à répartir des traitements entre plusieurs niveaux de machines, souvent avec des ressources limitées — ce que ce labo pratique directement : faire tourner un système complet dans seulement 256 Mo de RAM (le conteneur LXC), choisir entre une VM complète et un conteneur léger selon ce qu'on peut se permettre, ou isoler un service avec son propre pare-feu. Le choix entre une VM (son propre noyau, plus lourde) et un conteneur (noyau partagé, plus léger et plus rapide à démarrer) est une décision que l'on retrouve constamment en edge computing et en robotique, où chaque watt et chaque mégaoctet comptent. Le réflexe de garder les mots de passe hors du dépôt Git ou de figer les versions pour qu'une image se reconstruise à l'identique est aussi directement transposable à un système embarqué qui doit rester fiable et reproductible sur le terrain.
