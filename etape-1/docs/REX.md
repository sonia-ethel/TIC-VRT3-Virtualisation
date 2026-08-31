# REX - TIC-VRT3 : Virtualisation locale, dualboot et Proxmox

## Étape 1 : Mise en place hyperviseur local

### Infos machine hôte

| Élément | Détail |
|---|---|
| Machine | Lenovo ThinkPad (poste professionnel) |
| Processeur | Intel Core 5 210H, 2.20 GHz |
| RAM | 16 Go (15,5 Go utilisables) |
| Stockage disponible | 290 Go libres |
| Hyperviseur | VirtualBox (Type 2, hébergé sur Windows 11) |
| Réseau hôte | Wi-Fi, avec VPN d'entreprise actif |

### Organisation du projet

Toutes les VMs et fichiers du projet sont isolés dans :
C:\Users\s.montchon\Downloads\ETNA\TIC-VRT3
├── VMs
├── ISO
├── docs
├── captures
├── scripts
└── containers\


Cet emplacement a été choisi car hors synchronisation OneDrive (contrairement à Documents/Images/Bureau qui sont synchronisés automatiquement par la politique de l'entreprise), pour éviter tout risque de corruption des fichiers `.vdi` pendant leur écriture par VirtualBox.

### Tableau récapitulatif des VMs

| Nom VM | OS | Version | Rôle | Mode réseau |
|---|---|---|---|---|
| Debian-UNIX1 | Debian | 13 Trixie (64-bit) | UNIX #1 / hyperviseur de base | NAT (Adaptateur 1) et Host-Only (Adaptateur 2) |

### Configuration matérielle de la VM

| Paramètre | Valeur |
|---|---|
| RAM | 1024 Mo |
| CPU | 1 |
| Disque principal | 10 Go, VDI, dynamiquement alloué |
| Disque secondaire | 2 Go, VDI, dynamiquement alloué |
| Chipset | PIIX3 (BIOS, pas UEFI) |

### Configuration réseau

**Adaptateur 1 (NAT)**
- Permet l'accès Internet sortant pour les mises à jour et paquets
- Redirection de port configurée :

| Nom | Protocole | Port hôte | Port invité |
|---|---|---|---|
| SSH | TCP | 2222 | 22 |

**Adaptateur 2 (Host-Only)**
- Réseau : `VirtualBox Host-Only Ethernet Adapter`
- Plage : `192.168.56.1/24`
- Choisi plutôt que Bridge à cause du Wi-Fi et du VPN d'entreprise, qui rendent le mode Bridge risqué (mode promiscuous souvent bloqué par les pilotes Wi-Fi et la politique réseau de l'entreprise)

### Commandes importantes utilisées

**Création et formatage du disque secondaire**
```bash
lsblk
sudo fdisk /dev/sdb
# dans fdisk : n (nouvelle partition), Entrée x3, w (écrire)
sudo mkfs.ext4 /dev/sdb1
sudo mkdir /mnt/disque2
sudo mount /dev/sdb1 /mnt/disque2
df -h
```

**Installation et configuration de sudo (absent de l'installation minimale)**
```bash
su -
apt update
apt install sudo -y
usermod -aG sudo sonia
exit
```

**Vérification et test SSH**
```bash
sudo systemctl status ssh
```
Depuis PowerShell (hôte Windows) :
```powershell
ssh -p 2222 sonia@127.0.0.1
```

**Test snapshot et rollback**
```bash
touch ~/fichier-test-avant-rollback.txt
ls -la ~
```
Puis restauration du snapshot `post-install-propre` depuis VirtualBox, suivie d'une nouvelle vérification `ls -la ~` confirmant la disparition du fichier.

### Snapshots

| Nom | Description | Date |
|---|---|---|
| post-install-propre | État juste après installation, sudo configuré, SSH fonctionnel | 31/08/2026 |

Rollback testé et validé : création d'un fichier test, restauration du snapshot, disparition confirmée du fichier après redémarrage.

### Problèmes rencontrés et solutions

**1. Absence de `sudo` après installation minimale**

L'écran de sélection des paquets (tasksel) a été sauté pendant l'installation, ce qui a mené à une installation strictement minimale. Résultat : la commande `sudo` était introuvable pour l'utilisateur créé pendant l'installation. Solution : connexion en `su -` avec le mot de passe root, installation du paquet avec `apt install sudo -y`, puis ajout de l'utilisateur au groupe sudo avec `usermod -aG sudo sonia`, suivi d'une reconnexion pour que le changement de groupe soit pris en compte.

**2. Avertissement SSH "REMOTE HOST IDENTIFICATION HAS CHANGED"**

Lors de la première tentative de connexion SSH sur `127.0.0.1:2222`, une alerte de sécurité s'est affichée côté Windows, indiquant que l'empreinte du serveur SSH avait changé. Cause : le fichier `known_hosts` de Windows conservait encore l'empreinte d'une ancienne VM (Crowdin), précédemment supprimée, qui utilisait la même redirection de port. Solution : suppression de l'entrée obsolète avec `ssh-keygen -R "[127.0.0.1]:2222"`, puis nouvelle connexion acceptée normalement.

**3. Redémarrage inattendu sur l'installateur au lieu d'un arrêt propre**

Après la commande `sudo shutdown now` dans la VM en vue de tester le rollback, la machine a redémarré directement sur l'installateur Debian au lieu de s'éteindre, créant un snapshot automatique supplémentaire (`Instantané 1`). Cause probable : redémarrage non abouti ayant déclenché un nouveau boot. Solution : fermeture forcée de la VM (Power off) depuis VirtualBox, vérification que le contrôleur IDE ne contenait plus l'ISO de départ, puis restauration explicite du snapshot `post-install-propre` (et non `Instantané 1`) une fois la VM correctement éteinte.

### Captures d'écran (dossier `captures/`)

- Création de la VM (nom, dossier, ISO, RAM, CPU, disque)
- Configuration réseau NAT avec redirection de port SSH
- Configuration réseau Adaptateur 2 Host-Only
- Choix de l'interface réseau principale pendant l'installation
- Partitionnement du disque et confirmation d'écriture
- Installation GRUB
- Écran de fin d'installation
- Connexion réussie et statut du service SSH actif
- Connexion SSH réussie depuis PowerShell
- Création du snapshot post-install-propre
- Ajout et formatage du disque secondaire, résultat lsblk et df -h