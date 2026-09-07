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

### Tableau récapitulatif des VMs (mise à jour)

| Nom VM | OS | Version | IP Host-Only | Rôle | Mode réseau |
|---|---|---|---|---|---|
| Debian-UNIX1 | Debian | 13 Trixie (64-bit) | 192.168.56.10 | UNIX #1 / hyperviseur de base | NAT (port 2222) et Host-Only |
| Alpine-UNIX2 | Alpine Linux | 3.24.1 (64-bit) | 192.168.56.11 | UNIX #2 / diversité minimaliste (musl, OpenRC) | NAT (port 2223) et Host-Only |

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

## Étape 2 : 4 systèmes UNIX (diversité obligatoire)

### Alpine-UNIX2

#### Configuration matérielle de la VM

| Paramètre | Valeur |
|---|---|
| RAM | 256 Mo |
| CPU | 1 |
| Disque | 2 Go, VDI, dynamiquement alloué |
| Type OS déclaré dans VirtualBox | Other Linux (64-bit), pas d'entrée Alpine dédiée |

#### Configuration réseau

**Adaptateur 1 (NAT)**

| Nom | Protocole | Port hôte | Port invité |
|---|---|---|---|
| SSH | TCP | 2223 | 22 |

**Adaptateur 2 (Host-Only)**
- Réseau : `VirtualBox Host-Only Ethernet Adapter`
- IP statique : `192.168.56.11/24`, configurée dans `/etc/network/interfaces` (interface `eth1`)

#### Installation

Installation via le script interactif `setup-alpine` depuis le live ISO : hostname `alpine-unix2`, clavier fr, fuseau `Europe/Paris`, mirror choisi automatiquement (option "find fastest"), serveur SSH `openssh`, disque `sda` utilisé en mode `sys` (installation complète sur disque, pas `data` ni `lvm`). Création de l'utilisateur admin `sonia` en plus de `root` : le paquet `doas` (équivalent Alpine de `sudo`) a été installé automatiquement par le script à cette étape.

#### Commandes importantes utilisées

**Mise à jour du système**
```bash
doas apk update
doas apk upgrade
```
Résultat : 175,2 MiB dans 60 paquets mis à jour.

**Configuration de l'IP Host-Only statique**

Contenu final de `/etc/network/interfaces` :
```
auto lo
iface lo inet loopback
iface lo inet6 loopback
auto eth0
iface eth0 inet dhcp
iface eth0 inet6 auto
auto eth1
iface eth1 inet static
    address 192.168.56.11
    netmask 255.255.255.0
iface eth1 inet6 auto
```

```bash
doas rc-service networking restart
ip a
```

**Test réseau inter-VM**
```bash
# Depuis Alpine-UNIX2
ping -c 4 192.168.56.10
# Depuis Debian-UNIX1
ping -c 4 192.168.56.11
```
Ping bidirectionnel réussi entre les deux VMs sur le réseau Host-Only.

**Services actifs et pilotage d'un service**
```bash
rc-status
doas rc-service sshd status
doas rc-service sshd restart
doas rc-service sshd status
```
Alpine utilise OpenRC (et non systemd) pour la gestion des services. Service piloté en exemple : `sshd`, redémarré avec succès, statut confirmé avant et après.

**Bonus : pare-feu léger avec iptables**

Alpine n'a pas de pare-feu installé par défaut, contrairement à des distributions plus complètes. Choix d'`iptables` (plutôt qu'un ufw, absent d'Alpine) pour rester simple et explicite.

```bash
doas apk add iptables
doas iptables -A INPUT -i lo -j ACCEPT
doas iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
doas iptables -A INPUT -p tcp --dport 22 -j ACCEPT
doas iptables -A INPUT -j DROP
```

Logique des règles, dans l'ordre (l'ordre est déterminant, la première règle qui correspond à un paquet s'applique) :
1. Autoriser tout le trafic sur le loopback (nécessaire au fonctionnement interne de la machine).
2. Autoriser les connexions déjà établies ou liées, pour que les réponses à mes propres requêtes sortantes (mises à jour, résolution DNS) ne soient pas bloquées en entrée.
3. Autoriser explicitement le port 22 (SSH), seul service qui doit rester accessible depuis l'extérieur.
4. Bloquer tout le reste en entrée (politique de secours après les règles ciblées).

Persistance au redémarrage assurée avec :
```bash
doas apk add iptables-openrc
doas rc-service iptables save
doas rc-update add iptables
```

Test de validation : avant activation du pare-feu, `ping 192.168.56.11` depuis Debian-UNIX1 fonctionnait. Après activation, le même ping échoue (ICMP non autorisé), alors que la connexion SSH reste fonctionnelle (port 22 explicitement ouvert). Ce test avant/après démontre que le pare-feu filtre bien le trafic non désiré tout en laissant passer le trafic légitime.

### Snapshots (mise à jour)

| Nom | VM | Description | Date |
|---|---|---|---|
| post-install-propre | Debian-UNIX1 | État juste après installation, sudo configuré, SSH fonctionnel | 31/08/2026 |
| post-install-propre | Alpine-UNIX2 | Alpine 3.24.1 installée, SSH, iptables et IP Host-Only configurés | 07/09/2026 |

### Problèmes rencontrés et solutions (suite)

**4. Interface Host-Only de Debian-UNIX1 restée sans IP depuis l'Étape 1**

En testant la communication réseau entre Alpine-UNIX2 et Debian-UNIX1, le ping échouait dans un sens. Cause : l'interface Host-Only de Debian (`enp0s8`) avait été configurée en DHCP à l'Étape 1, or l'adaptateur Host-Only de VirtualBox ne fournit pas de serveur DHCP par défaut, donc l'interface restait active mais sans aucune adresse IP. Solution : ajout d'un bloc statique dans `/etc/network/interfaces` de Debian (adresse `192.168.56.10/24`), puis `sudo systemctl restart networking`.

**5. IP résiduelle après configuration statique sur Alpine-UNIX2**

Après avoir configuré l'IP statique `192.168.56.11` sur l'interface `eth1` d'Alpine et redémarré le service réseau (`rc-service networking restart`), l'interface affichait une IP différente (`192.168.56.101`, résidu d'un état antérieur) au lieu de celle nouvellement configurée, bien que le fichier `/etc/network/interfaces` soit correct. Solution : purge explicite de l'interface avant redémarrage du service avec `doas ip addr flush dev eth1`, suivi d'un nouveau `rc-service networking restart`, qui a permis d'appliquer correctement la nouvelle IP.

### Captures d'écran à ajouter (dossier `captures/`)

- Réglages VM Alpine-UNIX2 (RAM, CPU, disque, emplacement)
- Configuration réseau Adaptateur 1 (NAT + redirection port 2223)
- Configuration réseau Adaptateur 2 (Host-Only)
- Connexion SSH réussie depuis PowerShell + mise à jour système (apk update/upgrade)
- Résultat `ip a` montrant eth0 (DHCP) et eth1 (192.168.56.11 statique)
- `ip a` de Debian-UNIX1 après correction (enp0s8 avec 192.168.56.10)
- Pings bidirectionnels réussis entre les deux VMs
- `rc-status` listant les services actifs
- Pilotage du service sshd (status, restart, status)
- Règles iptables (`iptables -L -n -v`) après configuration
- Ping échoué depuis Debian après activation du pare-feu (preuve du blocage)
- Snapshot post-install-propre créé