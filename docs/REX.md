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
```text
C:\Users\s.montchon\Downloads\ETNA\TIC-VRT3\
├── VMs\          # fichiers des machines virtuelles VirtualBox
├── ISO\          # images d'installation des systèmes
├── docs\         # REX.md et documentation
├── captures\     # captures d'écran des étapes clés
├── scripts\      # scripts utilisés pendant le projet
└── containers\   # Dockerfile et docker-compose.yml (Étape 5)
```


Cet emplacement a été choisi car hors synchronisation OneDrive (contrairement à Documents/Images/Bureau qui sont synchronisés automatiquement par la politique de l'entreprise), pour éviter tout risque de corruption des fichiers `.vdi` pendant leur écriture par VirtualBox.

### Tableau récapitulatif des VMs 

| Nom VM | OS | Version | IP Host-Only | Rôle | Mode réseau |
|---|---|---|---|---|---|
| Debian-UNIX1 | Debian | 13 Trixie (64-bit) | 192.168.56.10 | UNIX #1 / hyperviseur de base | NAT (port 2222) et Host-Only |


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

| Nom | VM | Description | Date |
|---|---|---|---|
| post-install-propre | Debian-UNIX1 | État juste après installation, sudo configuré, SSH fonctionnel | 31/08/2026 |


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

### Tableau récapitulatif des VMs (mise à jour)

| Nom VM | OS | Version | IP Host-Only | Rôle | Mode réseau |
|---|---|---|---|---|---|
| Debian-UNIX1 | Debian | 13 Trixie (64-bit) | 192.168.56.10 | UNIX #1 / hyperviseur de base | NAT (port 2222) et Host-Only |
| Alpine-UNIX2 | Alpine Linux | 3.24.1 (64-bit) | 192.168.56.11 | UNIX #2 / diversité minimaliste (musl, OpenRC) | NAT (port 2223) et Host-Only |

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

### FreeBSD-UNIX3

### Tableau récapitulatif des VMs (mise à jour)

| Nom VM | OS | Version | IP Host-Only | Rôle | Mode réseau |
|---|---|---|---|---|---|
| Debian-UNIX1 | Debian | 13 Trixie (64-bit) | 192.168.56.10 | UNIX #1 / hyperviseur de base | NAT (port 2222) et Host-Only |
| Alpine-UNIX2 | Alpine Linux | 3.24.1 (64-bit) | 192.168.56.11 | UNIX #2 / diversité minimaliste (musl, OpenRC) | NAT (port 2223) et Host-Only |
| Freebsd-UNIX3 | FreeBSD |(64-bit) | 192.168.56.12 | UNIX #3 | NAT (port 2224) et Host-Only |

#### Configuration matérielle de la VM

| Paramètre | Valeur |
|---|---|
| RAM | 1024 Mo |
| CPU | 1 |
| Disque | 8-10 Go, VDI, dynamiquement alloué |
| Type OS déclaré dans VirtualBox | FreeBSD (64-bit) |
| Schéma de partition | GPT, auto (UFS) |

#### Configuration réseau

**Adaptateur 1 (NAT)**

| Nom | Protocole | Port hôte | Port invité |
|---|---|---|---|
| SSH | TCP | 2224 | 22 |

**Adaptateur 2 (Host-Only)**
- Réseau : `VirtualBox Host-Only Ethernet Adapter`
- IP statique : `192.168.56.12/24`, configurée dans `/etc/rc.conf` (interface `em1`)

#### Installation

Installation via `bsdinstall` (installeur texte à onglets, différent de `setup-alpine`) : clavier passé en `US` par défaut (les dispositions françaises proposées faisaient boucler l'écran de test clavier, contournement documenté en incident), hostname `freebsd-unix3`, partitionnement GPT/UFS automatique, création de l'utilisateur admin `sonia` avec ajout explicite au groupe `wheel`, service `sshd` activé.

#### Commandes importantes utilisées

**Installation et activation de sudo**

FreeBSD n'installe pas `sudo` par défaut (philosophie native `su` + groupe `wheel`). Installé volontairement pour rester cohérent avec le reste du parc (Debian/Alpine) :
```bash
su
pkg install sudo
visudo   # décommenter : %wheel ALL=(ALL:ALL) ALL
exit
sudo whoami   # confirme root
```

**Mise à jour du système**

Cette version de FreeBSD (15.1-RELEASE) utilise `pkgbase`, où le système de base est lui-même géré par `pkg` : `freebsd-update` renvoie une erreur d'incompatibilité et n'est pas utilisable. Mise à jour unifiée (base + paquets tiers) :
```bash
sudo pkg update
sudo pkg upgrade
```
Résultat : système déjà à jour (image récente).

**Configuration de l'IP Host-Only statique**

Contenu ajouté dans `/etc/rc.conf` :
```
ifconfig_em1="inet 192.168.56.12 netmask 255.255.255.0"
```
```bash
sudo service netif restart
ifconfig em1
```

**Test réseau inter-VM**
```bash
# Depuis FreeBSD-UNIX3
ping -c 4 192.168.56.10   # Debian, OK
ping -c 4 192.168.56.11   # Alpine, échoue (pare-feu Alpine actif, cohérent)
# Depuis Debian-UNIX1
ping -c 4 192.168.56.12   # OK
```

**Services actifs et pilotage d'un service**
```bash
service -e
sudo service sshd status
sudo service sshd restart
sudo service sshd status
```
FreeBSD utilise le système `rc.d` (scripts dans `/etc/rc.d/`), différent de systemd (Debian) et d'OpenRC (Alpine). Service piloté en exemple : `sshd`, redémarré avec succès (changement de PID confirmé).

**Bonus : pare-feu léger avec pf**

FreeBSD utilise `pf` (Packet Filter), pare-feu natif déjà présent dans le noyau (pas d'installation de paquet requise), contrairement à `iptables` sur Alpine qui nécessite `apk add iptables`.

Contenu de `/etc/pf.conf` :
```
ext_if = "em0"
hostonly_if = "em1"

set skip on lo

block in all
pass out all

pass in on $ext_if proto tcp to port 22
pass in on $hostonly_if proto tcp to port 22
```

```bash
sudo sysrc pf_enable="YES"
sudo service pf start
sudo pfctl -sr
```

Contrairement à `iptables` (où une règle explicite `ESTABLISHED,RELATED` est nécessaire), `pf` gère nativement le suivi des connexions autorisées à revenir grâce à son filtrage stateful (`keep state`, ajouté automatiquement par `pf` à chaque règle `pass`).

Test de validation : ping depuis Debian-UNIX1 vers FreeBSD-UNIX3 refusé (`100% packet loss`) après activation de `pf`, alors que la connexion SSH reste fonctionnelle. Vérification des compteurs par règle avec `sudo pfctl -vvsr` : la règle `block drop in all` comptabilise bien les paquets entrants non autorisés, les règles SSH comptabilisent le trafic légitime.

### Snapshots (mise à jour)

| Nom | VM | Description | Date |
|---|---|---|---|
| post-install-propre | Debian-UNIX1 | État juste après installation, sudo configuré, SSH fonctionnel | 31/08/2026 |
| post-install-propre | Alpine-UNIX2 | Alpine 3.24.1 installée, SSH, iptables et IP Host-Only configurés | 07/09/2026 |
| post-install-propre | FreeBSD-UNIX3 | FreeBSD 15.1-RELEASE installée, sudo, pf et IP Host-Only configurés | 24/09/2026 |

### Problèmes rencontrés et solutions (suite)

**6. Boucle infinie sur l'écran de sélection clavier français dans bsdinstall**

Lors de l'installation de FreeBSD, la sélection de n'importe quelle disposition clavier française (standard, accent keys, MacBook) faisait échouer silencieusement l'écran de test de clavier de `bsdinstall`, renvoyant en boucle au même écran. Cause probable : incompatibilité entre certaines dispositions AZERTY proposées et le clavier émulé par VirtualBox pour cette version de l'installeur. Solution : sélection de la disposition `US` (QWERTY) par défaut pour dérouler l'installation, avec vigilance accrue sur la saisie des champs texte pendant l'installateur (positions de touches différentes). Le clavier français pourra être configuré après coup via `/etc/rc.conf` (`keymap="fr.kbd"`) si nécessaire pour l'usage quotidien en console.

**7. Faux négatif de test réseau : ping testé depuis la mauvaise machine**

Après activation du pare-feu `pf`, un premier test de ping semblait indiquer que le trafic ICMP n'était pas bloqué (`0% packet loss`). Cause : le ping avait été lancé depuis FreeBSD-UNIX3 elle-même vers sa propre IP Host-Only (`192.168.56.12`), ce qui passe systématiquement par l'interface loopback (`lo0`, explicitement exemptée du filtrage par `set skip on lo`), sans jamais traverser `em1` ni être évalué par les règles `pf`. Solution : refaire le test depuis une autre VM (Debian-UNIX1), confirmant cette fois le blocage attendu (`100% packet loss`). Retenu comme point de vigilance méthodologique pour les tests réseau restants (toujours vérifier la machine source du test, pas seulement la destination).

### Captures d'écran à ajouter (dossier `captures/`)

- Réglages VM FreeBSD-UNIX3 (RAM, CPU, disque, ISO attachée)
- Configuration réseau Adaptateur 1 (NAT + redirection port 2224) et Adaptateur 2 (Host-Only)
- Écran de fin d'installation / premier login réussi
- Connexion SSH réussie depuis PowerShell
- Configuration et test de sudo (`sudo whoami` → root)
- Résultat pkg update/upgrade (système à jour)
- `ifconfig em1` montrant l'IP statique 192.168.56.12
- Tests de ping inter-VM (FreeBSD→Debian OK, FreeBSD→Alpine échoué, Debian→FreeBSD OK)
- `service -e` et pilotage de sshd (status/restart/status)
- Règles pf chargées (`pfctl -sr` ou `pfctl -vvsr`)
- Ping échoué depuis Debian après activation de pf (bon sens de test)
- Snapshot post-install-propre créé

## OpenBSD-UNIX4

### Tableau récapitulatif des VMs (mise à jour)

| Nom VM | OS | Version | IP Host-Only | Rôle | Mode réseau |
|---|---|---|---|---|---|
| Debian-UNIX1 | Debian | 13 Trixie (64-bit) | 192.168.56.10 | UNIX #1 / hyperviseur de base | NAT (port 2222) et Host-Only |
| Alpine-UNIX2 | Alpine Linux | 3.24.1 (64-bit) | 192.168.56.11 | UNIX #2 / diversité minimaliste (musl, OpenRC) | NAT (port 2223) et Host-Only |
| Freebsd-UNIX3 | FreeBSD |(64-bit) | 192.168.56.12 | UNIX #3 | NAT (port 2224) et Host-Only |
| Openbsd-UNIX4 | OpenBSD 7.9 | (amd64) | 192.168.56.13 | UNIX #4 | NAT (port 2225) et Host-Only |


### Fiche de la VM

| Élément | Valeur |
|---|---|
| Système | OpenBSD 7.9 (amd64) |
| ISO | `install79.iso` |
| Hostname | `openbsd-unix4` |
| RAM / CPU / Disque | 1536 Mo (768 Mo au départ, voir incident 4) / 1 CPU / 10 Go VDI dynamique |
| Réseau | Adaptateur 1 NAT (SSH hôte 2225 vers invité 22), Adaptateur 2 Host-Only |
| IP Host-Only | `192.168.56.13` sur `em1` (statique, posée dans l'installeur) |
| Élévation de droits | `doas` (natif OpenBSD) |
| Gestionnaire de services | rc.d, piloté avec `rcctl` |
| Pare-feu | `pf` (natif, actif par défaut) |
| Snapshot | `post-install-propre` |

### Installation

Installeur texte `install`, réponses principales :
- clavier `default` (US), hostname `openbsd-unix4`
- `em0` en `autoconf` (DHCP via le NAT), `em1` en IPv4 statique `192.168.56.13/255.255.255.0`, IPv6 désactivée (`none`) sur les deux
- `sshd` démarré par défaut, pas de X Window, login root en SSH refusé
- utilisateur `sonia` (ajouté automatiquement au groupe `wheel`)
- fuseau `Europe/Paris`
- disque `wd0`, disque entier, partitionnement automatique : `/` (a), swap (b), `/usr` (d), `/home` (e, monté en `nodev,nosuid`)
- sets depuis `cd0`, sets graphiques (`x*`) et jeux (`game*`) retirés

Choix : OpenBSD découpe le système en plusieurs partitions pour pouvoir appliquer des options de montage restrictives (ex. `nosuid` sur `/home`), là où Debian et Alpine mettent tout dans une seule partition.

### SSH et droits administrateur

```
ssh -p 2225 sonia@127.0.0.1
id                                   # sonia est dans wheel
su -
echo "permit persist :wheel" > /etc/doas.conf
exit
doas id                              # uid=0(root)
```

Choix : `doas` est l'outil natif d'OpenBSD (créé par l'équipe OpenBSD, repris ensuite par Alpine). Contrairement à FreeBSD où rien n'était fourni et où `sudo` a été installé, ici l'outil natif a été conservé. Il est présent mais sans aucune règle par défaut : il faut créer `/etc/doas.conf`.

### Mises à jour

```
doas syspatch          # correctifs du système de base (19 appliqués)
doas pkg_add -u        # paquets tiers
syspatch -l            # liste des correctifs installés
uname -a               # GENERIC#399 avant, GENERIC#11 après : noyau corrigé chargé
```

OpenBSD sépare le système de base (`syspatch`) des paquets tiers (`pkg_add`). Après `syspatch`, le noyau est ré-assemblé dans un ordre aléatoire (KARL, Kernel Address Randomized Link) : chaque machine a un noyau unique, et l'agencement change à chaque démarrage, ce qui empêche un attaquant de s'appuyer sur des adresses mémoire connues d'avance. Les bibliothèques système bénéficient du même principe (service `library_aslr`).

### Réseau

```
ifconfig em1                  # inet 192.168.56.13
cat /etc/hostname.em1         # un fichier de configuration par interface
ping -c 4 192.168.56.10       # depuis OpenBSD vers Debian-UNIX1 : OK
ping -c 4 192.168.56.13       # depuis Debian-UNIX1 vers OpenBSD : OK (avant pare-feu)
```

### Services

```
rcctl ls on                   # services activés au démarrage
doas rcctl ls started         # services lancés (nécessite root)
rcctl check sshd              # sshd(ok)
pgrep -l sshd                 # PID sshd : 5106
doas rcctl restart sshd
pgrep -l sshd                 # PID sshd : 74938, sessions sshd-session inchangées
```

Le PID de `sshd` change, preuve du redémarrage. Les processus `sshd-session` (sessions SSH ouvertes) ne changent pas : les connexions en cours survivent au redémarrage du service.

### Bonus : pare-feu `pf`

`pf` est actif dès l'installation (`pfctl -si` : `Status: Enabled`), avec des règles par défaut permissives (`block return all` puis `pass all` : dans `pf`, la dernière règle correspondante l'emporte).

```
doas pkg_add nano
doas cp /etc/pf.conf /etc/pf.conf.orig
doas nano /etc/pf.conf
```

Contenu de `/etc/pf.conf` :
```
set skip on lo
block all
pass out all
pass in on { em0 em1 } proto tcp to port 22
```

```
doas pfctl -nf /etc/pf.conf   # vérification de syntaxe sans appliquer
doas pfctl -f /etc/pf.conf    # chargement
doas pfctl -sr                # règles actives
```

Tests :

| Test | Lancé depuis | Résultat |
|---|---|---|
| `ping 192.168.56.13` | Debian-UNIX1 | Bloqué |
| `ssh -p 2225 sonia@127.0.0.1` | Windows | OK |
| `ping 192.168.56.10` | OpenBSD-UNIX4 | OK (grâce à `pass out all`, `pf` étant stateful) |

Persistance : `pf` relit `/etc/pf.conf` à chaque démarrage, vérifié après `reboot`.

### Snapshots (mise à jour)

| Nom | VM | Description | Date |
|---|---|---|---|
| post-install-propre | Debian-UNIX1 | État juste après installation, sudo configuré, SSH fonctionnel | 31/08/2026 |
| post-install-propre | Alpine-UNIX2 | Alpine 3.24.1 installée, SSH, iptables et IP Host-Only configurés | 07/09/2026 |
| post-install-propre | FreeBSD-UNIX3 | FreeBSD 15.1-RELEASE installée, sudo, pf et IP Host-Only configurés | 24/09/2026 |
| post-install-propre | OpenBSD-UNIX4 | OpenBSD 7.9 (amd64) installée, sudo, SSH et IP Host-Only configurés | 24/09/2026 |


### Problèmes rencontrés et solutions

**1. Hostname saisi par erreur**
Problème : `sonia` saisi à la question `System hostname?` (confusion avec le nom d'utilisateur).
Solution : Ctrl + C pour sortir vers le shell de l'installeur, puis `install` pour relancer l'installation avec `openbsd-unix4`.

**2. Nom du disque (`no such disk`)**
Problème : `sd0` saisi comme disque racine, refusé.
Cause : OpenBSD nomme les disques selon le contrôleur : `wd` pour IDE/SATA (émulé par VirtualBox ici), `sd` pour SCSI/USB.
Solution : sélection de `wd0`, proposé par défaut.

**3. Clavier QWERTY dans la console**
Problème : console en QWERTY, clavier physique AZERTY, impossible de taper `-` et `*` pour désélectionner les sets.
Solution : taper selon la position QWERTY (`-` sur la touche `)`, `*` avec Shift + `8`, `a` sur la touche `Q`, `m` sur la touche `,`). Clavier laissé en US volontairement pour éviter le blocage rencontré sur FreeBSD. Le problème disparaît ensuite en travaillant en SSH depuis Windows. Attention : les mots de passe créés dans l'installeur l'ont été en QWERTY.

**4. RAM insuffisante pour le relinking du noyau**
Problème : `doas syspatch` bloqué plus de 20 minutes sur `Relinking to create unique kernel...`.
Diagnostic avec `top` depuis une deuxième session SSH : processus `ld` à 78 % de CPU, swap saturée (255M/256M), 30 Mo de RAM libre, CPU majoritairement en `sys` et `intr` (la machine passe son temps à échanger entre RAM et disque).
Solution : attendre la fin sans interrompre (couper un relinking peut laisser le noyau incohérent), puis passer la VM de 768 Mo à 1536 Mo. Le relinking automatique au démarrage suivant ne prend plus qu'une à deux minutes.

**5. Horloge décalée de 2 heures**
Problème : heure affichée à 13h au lieu de 11h.
Cause : VirtualBox fournit l'heure locale, OpenBSD suppose que l'horloge matérielle est en UTC et ajoute le décalage de Paris.
Solution : Configuration > Système > Carte mère > cocher "Horloge matérielle en temps UTC".

**6. `syspatch` refusé juste après le redémarrage**
Message : `cannot apply patches while reorder_kernel is running`.
Cause : au démarrage, OpenBSD relance le relinking du noyau en arrière-plan, et `syspatch` refuse de modifier le noyau pendant cette opération.
Solution : attendre quelques minutes et relancer.

### Captures

- Réglages réseau VirtualBox (redirection 2225 et Host-Only)
- Fin d'installation (`CONGRATULATIONS!`)
- Connexion SSH, `id`, configuration et test de `doas`
- `syspatch`, `pkg_add -u`, `top` pendant le relinking
- `date`, `uname -a`, `syspatch -l`
- `ifconfig em1` et pings croisés
- `rcctl` et redémarrage de `sshd` (PID avant et après)
- `pfctl -sr` avant et après, les trois tests de pare-feu, règles après reboot
- Snapshot `post-install-propre`

## Étape 3 : Dualboot Debian / Windows

### Démarche

Deux tentatives ont été menées :

1. **VirtualBox** (VM `Dualboot-DEB-WIN`) : abandonnée après plusieurs écrans noirs (incidents 1 à 3). Sur ce PC, Hyper-V reste actif en permanence (WSL, Docker Desktop, sécurité basée sur la virtualisation), donc VirtualBox fonctionne en mode dégradé à travers Hyper-V. La VM est conservée comme preuve.
2. **Hyper-V** (VM `Dualboot-DEB-WIN-HV`) : hyperviseur natif de Windows, déjà actif sur la machine, donc sans couche intermédiaire. C'est la VM finale du dualboot.

Le changement d'approche a été validé par le formateur, à condition d'en expliquer les raisons dans ce REX.

### Fiche de la VM finale

| Élément | Valeur |
|---|---|
| Nom | `Dualboot-DEB-WIN-HV` |
| Hyperviseur | Hyper-V (Gestionnaire Hyper-V, hôte `AIGR-202605-01`) |
| Génération | 2 (UEFI) |
| RAM / CPU | 4096 Mo, mémoire dynamique désactivée / 2 CPU |
| Disque | 80 Go VHDX, dans `VMs\Dualboot-DEB-WIN-HV\` |
| Réseau | Default Switch (NAT d'Hyper-V) |
| Secure Boot / TPM | Désactivés (voir incident 6) |
| Système 1 | Windows 11 Professionnel, installé sans clé (non activé, usage de démonstration), nom `WIN11DUALBOOT`, compte local `sonia` |
| Système 2 | Debian 13.5 (noyau 6.12), hostname `debian-dualboot`, sans environnement de bureau, serveur SSH |
| Bootloader | GRUB 2.12, avec `os-prober` pour détecter Windows |
| Accès SSH | `ssh sonia@debian-dualboot.mshome.net` depuis PowerShell |
| Points de contrôle | `Windows-seul`, `avant-debian`, `dualboot-ok` |

### Notions clés

**Le bootloader** : programme lancé par le firmware au démarrage, qui choisit quel système démarrer. Windows a le sien (Windows Boot Manager), Debian a GRUB. Dans un dualboot, GRUB sert de point d'entrée unique car il détecte Windows et l'ajoute à son menu.

**Ordre d'installation** : Windows d'abord, Debian ensuite. L'installeur de Windows ignore les autres systèmes et impose son propre bootloader ; en installant Debian en dernier, GRUB est posé en dernier et propose les deux systèmes.

**BIOS / MBR contre UEFI / GPT** : en BIOS, un seul emplacement de démarrage au début du disque, qu'un système peut écraser. En UEFI, une partition système EFI (ESP) accueille le bootloader de chaque système dans son propre dossier, et le firmware lance les entrées de démarrage dans l'ordre enregistré dans la variable `BootOrder`. Windows 11 impose l'UEFI.

**TPM 2.0 et Secure Boot** : exigences de Windows 11. Le TPM est une puce de sécurité qui stocke des clés (notamment celles de BitLocker) ; le Secure Boot n'autorise que les bootloaders signés par une autorité présente dans le firmware. Debian reste compatible grâce à `shim`, un chargeur signé par l'autorité "Microsoft UEFI CA" qui lance ensuite GRUB. Dans Hyper-V, le modèle de Secure Boot doit donc être "Autorité de certification UEFI Microsoft" pour démarrer Debian ; le modèle "Microsoft Windows" n'accepte que le chargeur de Windows.

### Préparation

- ISO : `Windows11_Client_x64_fr-fr_26300_9457.iso` (téléchargement officiel Microsoft) et `debian-13.5.0-amd64-netinst.iso`
- Libération de la RAM avant chaque séance : fermeture de Docker Desktop puis `wsl --shutdown` dans PowerShell (voir incident 4)
- Création de la VM : Génération 2, mémoire dynamique désactivée (nécessaire pour la virtualisation imbriquée de l'étape 4), Default Switch

### Installation de Windows

- Langue et clavier : Français
- Clé de produit : "Je n'ai pas de clé de produit"
- Édition : Windows 11 Professionnel (accès plus simple à un compte local que l'édition Famille)
- Compte local `sonia`
- Partitionnement manuel (55 Go pour Windows, le reste laissé non alloué pour Debian)
- À la fin de l'installation, Windows a créé de lui-même une partition de récupération de 950 Mo, prise sur la fin de sa partition
- Point de contrôle `Windows-seul`

### Installation de Debian

- Point de contrôle `avant-debian` créé juste avant, pour pouvoir revenir en arrière si l'installation abîmait Windows
- Hostname `debian-dualboot` (l'installeur proposait `WIN11DUALBOOT`, le nom annoncé par Windows sur le réseau avec la même carte réseau virtuelle)
- Mot de passe root laissé vide : le compte root est désactivé et l'utilisateur `sonia` reçoit automatiquement les droits `sudo`
- Partitionnement : "Assisté - utiliser le plus grand espace disponible", "Tout dans une seule partition". Ce mode n'utilise que l'espace non alloué. Vérification avant validation : seules les nouvelles partitions (n°5, 6 et 7) étaient marquées `f` (à formater), les partitions Windows n'étaient pas touchées
- Logiciels : serveur SSH et utilitaires usuels, sans environnement de bureau (installation plus rapide avec 4 Go de RAM, la console suffit pour la démonstration)

Partitionnement final du disque (`lsblk -f`) :

| Partition | Taille | Type | Rôle |
|---|---|---|---|
| sda1 | 209,7 Mo | FAT32 | Partition EFI de Windows (`\EFI\Microsoft\Boot\bootmgfw.efi`) |
| sda2 | 16,8 Mo | MSR | Réservée à Windows |
| sda3 | 58,1 Go | BitLocker | Windows 11 (chiffré automatiquement, voir incident 7) |
| sda4 | 950 Mo | NTFS | Récupération Windows |
| sda5 | 1 Go | FAT32 | Partition EFI de Debian, montée sur `/boot/efi` (voir incident 8) |
| sda6 | 24,2 Go | ext4 | Racine `/` de Debian |
| sda7 | 1,4 Go | swap | Mémoire d'échange de Debian |

### Démonstration du dualboot

Vérifications depuis Debian (en SSH) :

```bash
lsblk -f                                      # les 7 partitions
sudo efibootmgr                               # entrées UEFI et ordre de démarrage
sudo ls /boot/efi/EFI                         # BOOT  debian
sudo grep -i windows /boot/grub/grub.cfg      # entrée "Windows Boot Manager (on /dev/sda1)"
```

Extrait de `sudo efibootmgr` :

```
BootCurrent: 0005
BootOrder: 0005,0002,0004,0000,0001
Boot0002* EFI SCSI Device ... SCSI(0,1)                       # lecteur DVD
Boot0004* Windows Boot Manager  HD(1,GPT,...)/File(\EFI\Microsoft\Boot\bootmgfw.efi)
Boot0005* debian                HD(5,GPT,...)/File(\EFI\debian\shimx64.efi)
```

Lecture : chaque système a son chargeur dans sa propre partition EFI (Windows sur sda1, Debian sur sda5), et `debian` (0005) est en tête de `BootOrder`. Le firmware lance donc `shim`, puis GRUB, qui propose les deux systèmes.

Allongement du délai du menu GRUB (voir incident 9) :

```bash
sudo nano /etc/default/grub      # GRUB_TIMEOUT=5 remplacé par GRUB_TIMEOUT=15
sudo update-grub
```

Sortie de `update-grub` : deux noyaux Linux trouvés (6.12.86 de l'ISO et 6.12.113 installé par les mises à jour de sécurité), puis `Found Windows Boot Manager on /dev/sda1@/efi/Microsoft/Boot/bootmgfw.efi` (détection par `os-prober`), et ajout de l'entrée `UEFI Firmware Settings`.

`/etc/default/grub` est la "recette" ; `update-grub` regénère le fichier réellement lu au démarrage, `/boot/grub/grub.cfg`.

Menu GRUB obtenu au démarrage :
- Debian GNU/Linux (par défaut)
- Advanced options for Debian GNU/Linux
- Windows Boot Manager (on /dev/sda1)
- UEFI Firmware Settings

Tests : Debian démarre par défaut ; en choisissant "Windows Boot Manager", Windows démarre normalement jusqu'à l'écran de connexion du compte `sonia`.

- Point de contrôle `dualboot-ok` : créé VM éteinte, après désactivation de BitLocker (voir incident 7)

### Incident bootloader et réparation (incident obligatoire)

**Symptôme** : au démarrage, plus de menu GRUB, la VM démarre directement sur l'écran de connexion de Windows. Debian semble avoir disparu.

**Cause** : Windows Boot Manager est passé devant `debian` dans l'ordre de démarrage UEFI. C'est ce qui arrive après certaines mises à jour de Windows, qui se remettent en tête de `BootOrder`. Le chargeur de Debian n'est ni effacé ni abîmé : il n'est simplement plus appelé en premier.

Incident provoqué volontairement depuis Debian, pour simuler cette mise à jour :

```bash
sudo efibootmgr -o 0004,0005,0002,0000,0001
```

**Diagnostic** : dans Hyper-V, Paramètres > Microprogramme, l'ordre de démarrage affiche `bootmgfw.efi` (Windows) au-dessus de `shimx64.efi` (Debian). C'est la même liste que celle de `efibootmgr` : Hyper-V et Debian lisent tous les deux la mémoire du firmware.

**Réparation** (méthode du support de secours) :

1. Réinsertion de l'ISO Debian dans le lecteur DVD (l'installeur l'avait éjectée en fin d'installation, le lecteur affichait "Aucun"), et lecteur DVD placé en tête dans Paramètres > Microprogramme, comme on démarrerait un vrai PC sur une clé USB de secours.
2. Démarrage sur l'ISO : Advanced options > Graphical rescue mode.
3. Racine choisie : `/dev/sda6` (la partition ext4 de Debian), puis "Exécuter un shell dans /dev/sda6". On obtient un shell root dans le Debian installé, alors que la machine a démarré sur l'ISO.
4. Commandes :

```
efibootmgr
# EFI variables are not supported on this system.
mount -t efivarfs efivarfs /sys/firmware/efi/efivars
efibootmgr
# BootOrder: 0002,0004,0005,0000,0001
efibootmgr -o 0005,0002,0004,0000,0001
exit
```

Le mode secours n'avait pas monté `/sys/firmware/efi/efivars`, la "fenêtre" vers les variables du firmware. Une fois montée, `efibootmgr` peut lire et réécrire `BootOrder`, remis exactement dans l'état sain d'origine.

5. Redémarrage : "Échec du montage" en revenant au choix de la racine, car sda6 était encore monté sur `/target`. Contournement : "Ne pas utiliser de système de fichiers racine", puis "Redémarrer le système". ISO éjectée (Média > Lecteur de DVD > Éjecter).

**Vérification** : le menu GRUB réapparaît au démarrage, avec Debian et Windows Boot Manager. Depuis Debian, `sudo efibootmgr` affiche `BootCurrent: 0005` et `BootOrder: 0005,0002,0004,0000,0001`.

**Autres réparations possibles** :
- remonter l'entrée `shimx64.efi` en tête dans Hyper-V > Paramètres > Microprogramme (équivalent du menu de configuration UEFI, touche F2 ou F12 sur un vrai PC) ;
- dans le mode secours, l'option "Réinstaller le programme de démarrage GRUB" (`grub-install` puis `update-grub`), utile si le chargeur de Debian avait réellement été effacé, et pas seulement déclassé.

### Problèmes rencontrés et solutions

**1. Écran noir indéfini au démarrage de l'installeur Windows (VirtualBox)**
Symptôme : après "Press any key to boot from CD or DVD", écran noir pendant plus de 20 minutes, alors que la VM consommait du processeur (gestionnaire des tâches).
Diagnostic : l'infobulle de l'icône du moteur d'exécution (barre d'état de la VM) indique Hyper-V. Windows garde Hyper-V actif (nécessaire à WSL et Docker Desktop sur ce PC), donc VirtualBox ne peut pas utiliser VT-x directement et passe par Hyper-V, beaucoup plus lent. L'installeur tournait, mais sans affichage.
Solution : contrôleur graphique passé de VBoxSVGA à VMSVGA (Configuration > Affichage), malgré l'avertissement "paramètre invalide" de VirtualBox. L'installeur s'affiche ensuite normalement. Désactiver Hyper-V a été écarté : cela casserait WSL et Docker Desktop, et c'est un PC d'entreprise.

**2. Partition refusée par l'installeur Windows (VirtualBox)**
Symptôme : "Windows 11 ne peut pas être installé sur le disque 0 partition 3", détail : le lecteur doit avoir au moins 52 Go.
Cause : le nouvel installeur de Windows 11 vérifie la taille de la partition d'installation (52 Go minimum), en plus des 64 Go exigés pour le disque.
Solution : suppression de la partition de 50 Go et recréation à 55 Go (56320 Mo). Il reste ~24,8 Go pour Debian. Même découpage repris ensuite dans Hyper-V.

**3. Écran noir permanent après le premier redémarrage (VirtualBox)**
Symptôme : après la copie des fichiers et le premier redémarrage de l'installation de Windows, écran noir permanent, malgré le passage en VMSVGA.
Cause : même origine que l'incident 1, VirtualBox en mode Hyper-V est trop lent et instable pour un système aussi lourd que Windows 11.
Solution : message au formateur pour exposer la situation, qui a validé un changement d'approche à condition de le documenter. Bascule vers Hyper-V, déjà actif sur la machine : l'installation de Windows y est immédiatement fluide.

**4. Mémoire insuffisante au démarrage de la VM Hyper-V**
Symptôme : refus de démarrer la VM, erreur `0x8007000E` (mémoire insuffisante).
Cause : 4 Go demandés sans mémoire dynamique, alors que Docker Desktop et la VM de WSL occupaient déjà une grande partie des 16 Go. Fermer la fenêtre de Docker ne suffit pas, il relance la VM WSL.
Solution : quitter complètement Docker Desktop, puis `wsl --shutdown` dans PowerShell. Conséquence : le dépôt Git étant dans WSL, pas de push pendant les séances Hyper-V (notes temporaires dans le Bloc-notes).

**5. "SCSI DVD : The boot loader failed"**
Symptôme : au premier démarrage, la VM affiche que le démarrage sur le lecteur DVD a échoué et passe aux entrées suivantes.
Cause : le message "Press any key to boot from CD or DVD" n'attend que quelques secondes ; sans appui sur une touche, le chargeur de l'ISO abandonne.
Solution : redémarrer la VM et appuyer immédiatement sur une touche dans la fenêtre de connexion. Lecture de l'ordre de démarrage dans Paramètres > Microprogramme pour comprendre l'enchaînement des entrées.

**6. Modèle de Secure Boot verrouillé**
Symptôme : impossible de passer le modèle de Secure Boot de "Microsoft Windows" à "Autorité de certification UEFI Microsoft". Message : "Nous ne pouvons pas modifier la propriété d'ID de modèle de démarrage sécurisé après que le module de plateforme sécurisée (TPM) virtuel a été initialisé." Le refus persiste même après avoir retiré le TPM.
Cause : la VM avait été créée avec le modèle par défaut "Microsoft Windows" et le TPM activé. Le premier démarrage de Windows a initialisé le TPM, ce qui fige le modèle. Or ce modèle n'accepte que le chargeur de Windows : `shim` (Debian) serait refusé.
Solution : garder l'installation de Windows et désactiver complètement le Secure Boot (propriété différente, acceptée par Hyper-V), TPM retiré. Preuve au démarrage : barre rouge avec cadenas ouvert au-dessus du logo Hyper-V. Compromis acceptable en laboratoire ; la bonne pratique est de choisir "Autorité de certification UEFI Microsoft" dès la création de la VM, avant le tout premier démarrage.

**7. BitLocker activé automatiquement par Windows 11**
Symptôme : `lsblk -f` sous Debian affiche la partition Windows (sda3) en type `BitLocker`.
Diagnostic : dans Windows, Paramètres > Confidentialité et sécurité > Chiffrement de l'appareil : chiffrement "Activé", avec le message "Connectez-vous avec votre compte Microsoft pour terminer le chiffrement". Avec un compte local, la clé n'est pas protégée (laissée en clair en attendant un compte Microsoft) : c'est pour cela que Windows a démarré sans demander de clé de récupération malgré le retrait du TPM. La commande `manage-bde -status C:` n'a pas pu être utilisée faute de droits administrateur effectifs sur le compte `sonia`.
Solution : désactivation du chiffrement de l'appareil avant de provoquer l'incident bootloader, pour éviter tout risque d'écran de récupération BitLocker. Ne surtout pas cliquer "Se connecter" sur cette page, ce qui activerait réellement la protection. En production, il faudrait sauvegarder la clé de récupération avant de toucher au chargeur de démarrage.

**8. Debian crée sa propre partition EFI**
Symptôme : au partitionnement assisté, l'installeur prévoit une nouvelle partition EFI de 1 Go (sda5) au lieu de réutiliser celle de Windows (sda1, 209,7 Mo).
Cause probable : l'installeur n'a pas reconnu sda1 comme partition EFI réutilisable (taille réduite ou type non identifié).
Solution : choix assumé de garder deux partitions EFI, une par système. Le firmware UEFI démarre sans problème depuis deux partitions EFI (chaque entrée de démarrage pointe vers sa partition) et `os-prober` trouve quand même Windows. Forcer la réutilisation de sda1 à la main risquait de la reformater, ce qui aurait effacé le chargeur de Windows. Microsoft déconseille ce montage en production.

**9. Menu GRUB invisible**
Symptôme : après le redémarrage, Debian démarre directement, sans que le menu GRUB soit visible.
Cause : GRUB n'attend que 5 secondes (`GRUB_TIMEOUT=5`), et la fenêtre de connexion d'Hyper-V met quelques secondes à se reconnecter après un redémarrage. Le menu passe avant d'être affiché.
Solution : `GRUB_TIMEOUT=15` dans `/etc/default/grub`, puis `sudo update-grub`. Plus confortable aussi pour la démonstration.

**10. Adresse IP de la VM changée au redémarrage**
Symptôme : après un redémarrage de Debian, `ssh sonia@172.20.168.27` ne répond plus ; `ip -4 a` montre une nouvelle adresse (`172.20.173.134`).
Cause : le Default Switch d'Hyper-V attribue les adresses par DHCP sans les garantir d'un démarrage à l'autre.
Solution : utiliser le nom DNS fourni par le Default Switch, qui suit l'adresse : `ssh sonia@debian-dualboot.mshome.net`.

### Captures

- [ ] VirtualBox : réglages Système de la VM (UEFI, TPM 2.0, Secure Boot) et écrans noirs (incidents 1 à 3)
- [ ] Hyper-V : erreur du modèle de Secure Boot verrouillé et page Sécurité avec Secure Boot désactivé
- [ ] Hyper-V : barre rouge avec cadenas ouvert au démarrage
- [ ] Partitionnement dans l'installeur Debian (partitions Windows sans `f`)
- [ ] `lsblk -f`, `sudo efibootmgr`, `sudo ls /boot/efi/EFI`, `grep` de l'entrée Windows dans `grub.cfg`
- [ ] Sortie de `update-grub` (os-prober trouve Windows)
- [ ] Menu GRUB avec les deux systèmes
- [ ] Windows démarré depuis GRUB
- [ ] Chiffrement de l'appareil avant et après désactivation
- [ ] Arbre des points de contrôle (`dualboot-ok`)
- [ ] Incident : `efibootmgr -o 0004,...`, démarrage direct sur Windows, Microprogramme avec `bootmgfw.efi` en tête
- [ ] Réparation : Advanced options > Graphical rescue mode, shell sur sda6, `mount -t efivarfs` et `efibootmgr -o 0005,...`
- [ ] Menu GRUB de retour et `efibootmgr` final (`BootCurrent: 0005`)

## Étape 4 : Proxmox en VM (virtualisation imbriquée)

### Démarche

Comme pour le dualboot, l'étape est réalisée sous **Hyper-V**, l'hyperviseur déjà actif en permanence sur ce PC (WSL, Docker Desktop, sécurité basée sur la virtualisation). VirtualBox n'est pas utilisable ici : il tourne lui-même à travers Hyper-V et ne peut pas transmettre les instructions de virtualisation à ses VMs. Ce choix a été validé par le formateur, à condition d'être justifié dans ce REX.

Principe de la **virtualisation imbriquée (nested)**, comme des poupées russes :
- le PC (Windows 11 + Hyper-V) ;
- dedans, la VM `Proxmox-HV`, qui est elle-même un hyperviseur ;
- dedans encore, une VM (`vm-alpine`) et un conteneur LXC (`ct-debian`), créés par Proxmox.

Par défaut, Hyper-V ne transmet pas les instructions de virtualisation du processeur (VT-x) à ses VMs : il faut l'activer explicitement pour la VM Proxmox.

**Contraintes de la machine** : 16 Go de RAM, mais seulement environ 4 Go libres une fois Docker Desktop et WSL arrêtés (logiciels d'entreprise, navigateur, VPN). Tout a donc été dimensionné au plus juste (voir incident 8).

### Fiche de la VM Proxmox

| Élément | Valeur |
|---|---|
| Nom | `Proxmox-HV` |
| Hyperviseur | Hyper-V (hôte `AIGR-202605-01`) |
| Génération | 1 (BIOS), voir incident 1 |
| RAM / CPU | 3072 Mo, mémoire dynamique désactivée (obligatoire pour le nested) / 2 CPU |
| Disque | 32 Go VHDX dynamique, dans `VMs\Proxmox-HV\` |
| Réseau | Switch interne `NAT-Proxmox` (192.168.100.0/24) |
| Système | Proxmox VE 9.2 (basé sur Debian 13), noyau `7.0.2-6-pve` |
| ISO | `proxmox-ve_9.2-1.iso` (amd64) |
| Hostname / IP | `pve.lab.local` / `192.168.100.10/24` |
| Interface web | `https://192.168.100.10:8006` (utilisateur `root`, Linux PAM) |
| Nested | `ExposeVirtualizationExtensions = True`, `MacAddressSpoofing = On` |
| Point de contrôle Hyper-V | `proxmox-ok` |

### Préparation

**Vérification de l'ISO**

ISO téléchargée sur le site officiel de Proxmox, version **amd64** (et non ARM64, réservée aux processeurs ARM : ce PC a un processeur Intel x86_64). Intégrité vérifiée en comparant l'empreinte SHA256 à celle publiée sur le site :

```powershell
Get-FileHash "C:\Users\s.montchon\Downloads\ETNA\TIC-VRT3\ISO\proxmox-ve_9.2-1.iso"
# SHA256 4E88FE416DF9B527624A175F24C9AA07C714D3332AFB1EE3DBF3879573EF2C6C : identique au site
```

**Réseau dédié à adresse fixe**

Proxmox est un serveur : il a besoin d'une IP fixe, utilisée ensuite dans le navigateur. Le Default Switch d'Hyper-V change de plage d'adresses (constaté à l'étape 3 : `172.20.168.x` puis `172.20.173.x`), ce qui rendrait Proxmox injoignable du jour au lendemain. Création d'un switch interne avec une plage fixe et un NAT vers Internet (PowerShell administrateur) :

```powershell
Get-NetNat                     # vide : aucun NAT existant, pas de conflit
New-VMSwitch -SwitchName "NAT-Proxmox" -SwitchType Internal
New-NetIPAddress -IPAddress 192.168.100.1 -PrefixLength 24 -InterfaceAlias "vEthernet (NAT-Proxmox)"
New-NetNat -Name "NAT-Proxmox" -InternalIPInterfaceAddressPrefix 192.168.100.0/24
```

- `New-VMSwitch` : réseau virtuel interne reliant le PC et les VMs, sans toucher à la carte Wi-Fi.
- `New-NetIPAddress` : le PC prend l'adresse `192.168.100.1` sur ce réseau et sert de passerelle.
- `New-NetNat` : traduction des adresses `192.168.100.x` vers Internet, comme une box.

Ce réseau n'a pas de serveur DHCP : toutes les adresses sont fixes.

| Machine | Adresse |
|---|---|
| PC hôte (passerelle) | 192.168.100.1 |
| Proxmox (`pve`) | 192.168.100.10 |
| VM `vm-alpine` | 192.168.100.20 |
| Conteneur `ct-debian` | 192.168.100.30 |
| DNS | 1.1.1.1 (le NAT Windows ne fait pas office de serveur DNS) |

### Création de la VM et activation du nested

VM créée dans le Gestionnaire Hyper-V (Génération 1, 3072 Mo sans mémoire dynamique, réseau `NAT-Proxmox`, disque 32 Go), puis, VM éteinte, en PowerShell administrateur :

```powershell
Set-VMProcessor -VMName "Proxmox-HV" -ExposeVirtualizationExtensions $true
Get-VMNetworkAdapter -VMName "Proxmox-HV" | Set-VMNetworkAdapter -MacAddressSpoofing On
Set-VMProcessor -VMName "Proxmox-HV" -Count 2
Get-VMProcessor -VMName "Proxmox-HV" | Select-Object ExposeVirtualizationExtensions, Count
# True    2
```

- `ExposeVirtualizationExtensions` : Hyper-V transmet VT-x à la VM, qui peut alors virtualiser à son tour. Ce réglage n'existe pas dans l'interface graphique, uniquement en PowerShell.
- `MacAddressSpoofing` : par sécurité, le switch Hyper-V ne laisse passer que l'adresse MAC qu'il a attribuée à la VM. Or la VM et le conteneur créés dans Proxmox ont leurs propres adresses MAC : sans cette option, leurs paquets seraient rejetés et ils n'auraient pas de réseau.

### Installation de Proxmox

Installeur **Terminal UI** (voir incident 5), réponses :

| Écran | Valeur |
|---|---|
| Disque cible | `/dev/sda` (32 Go), ext4 |
| Pays / fuseau / clavier | France / Europe/Paris / French |
| E-mail administrateur | `sonia@lab.local` |
| Interface de gestion | `nic0` (Proxmox 9 donne des noms fixes aux cartes réseau) |
| Hostname | `pve.lab.local` |
| IP / passerelle / DNS | `192.168.100.10/24` / `192.168.100.1` / `1.1.1.1` |

Après installation et retrait de l'ISO (voir incident 6), la console affiche `pve login:` et l'adresse de l'interface web.

**Interface web** : `https://192.168.100.10:8006`. Le navigateur affiche un avertissement, car Proxmox utilise un certificat auto-signé (normal en laboratoire). Connexion en `root`, domaine "Linux PAM standard authentication". Le message "No valid subscription" est normal : l'abonnement ne concerne que le support professionnel, Proxmox est entièrement utilisable sans.

### Vérifications

Dans le Shell du nœud `pve` :

```bash
ping -c 3 1.1.1.1                # 0 % de perte : accès Internet par le NAT
ping -c 3 download.proxmox.com   # nom résolu en 51.91.38.34 : DNS fonctionnel
ls -l /dev/kvm                   # crw-rw---- 1 root kvm 10, 232 ... /dev/kvm
```

La présence de `/dev/kvm` prouve que Proxmox a accès aux instructions de virtualisation du processeur, transmises par Hyper-V : le nested est opérationnel.

**Dépôts de mises à jour** (voir incident 7) : dans pve > Mises à jour > Dépôts, désactivation des dépôts `enterprise.proxmox.com` (réservés aux abonnés) et ajout du dépôt **No-Subscription**. Le rafraîchissement (`apt-get update`) se termine ensuite en `TASK OK`.

### Conteneur LXC `ct-debian`

**VM contre conteneur** : une VM émule une machine complète, avec son propre noyau (une maison individuelle, avec ses propres fondations). Un conteneur LXC partage le noyau de l'hôte (un appartement dans un immeuble) : il est bien plus léger et démarre en quelques secondes, mais ne peut faire tourner que du Linux. LXC repose sur les mêmes mécanismes du noyau que Docker, mais fait tourner un système complet, là où Docker fait tourner une seule application par conteneur (voir étape 5).

**Modèle** : stockage local > Modèles CT > Modèles > `debian-13-standard_13.6-1_amd64.tar.zst` (124 Mo), téléchargé par Proxmox avec vérification de la somme de contrôle (`checksum verified`, `TASK OK`).

**Création** (bouton "Créer un conteneur"), récapitulatif :

| Paramètre | Valeur |
|---|---|
| CT ID / hostname | `100` / `ct-debian` |
| Type | Non privilégié (`unprivileged=1`) |
| Modèle | `debian-13-standard_13.6-1` |
| Disque | `local-lvm`, 4 Go |
| CPU / RAM / swap | 1 cœur / 256 Mo / 256 Mo |
| Réseau | `eth0` sur le pont `vmbr0`, `192.168.100.30/24`, passerelle `192.168.100.1` |
| DNS | `1.1.1.1` |
| Fonctionnalités | `nesting=1` (voir incident 10) |

- **Non privilégié** : le root du conteneur n'est pas le vrai root de Proxmox. En cas de compromission, l'attaquant reste enfermé dans le conteneur. C'est le réglage recommandé.
- **vmbr0** : pont réseau (switch virtuel) de Proxmox, relié à sa carte `nic0`, donc au réseau `NAT-Proxmox`.

**Tests** (Console du conteneur) :

```bash
hostname          # ct-debian
ip -4 a           # eth0 : 192.168.100.30/24
ping -c 3 1.1.1.1 # 0 % de perte
uname -r          # 7.0.2-6-pve
```

`uname -r` affiche le noyau **de Proxmox** (suffixe `-pve`, identique à celui du nœud), et non un noyau Debian 13 classique (`6.12...`) : c'est la preuve qu'un conteneur n'a pas son propre noyau.

### VM `vm-alpine`

**ISO** : `alpine-standard-3.24.1-x86_64.iso` (la même qu'à l'étape 2), téléversée dans stockage local > Images ISO.

**Création** (bouton "Créer une VM") :

| Paramètre | Valeur |
|---|---|
| VM ID / nom | `101` / `vm-alpine` |
| Système | Linux 6.x, ISO Alpine, réglages système par défaut |
| Disque | `local-lvm`, 4 Go |
| CPU / RAM | 1 cœur / 512 Mo |
| Réseau | VirtIO sur le pont `vmbr0` |

Contrairement au conteneur, l'assistant fait choisir un type de système, un BIOS, un contrôleur de disque et une carte réseau virtuelle : Proxmox fabrique un ordinateur complet, d'où le poids plus important d'une VM.

Le démarrage de la VM est la preuve finale du nested : une VM (Alpine) tourne dans une VM (Proxmox), elle-même dans Hyper-V.

**Installation** avec `setup-alpine` (mode `sys` sur `sda`) : hostname `vmalpine` (voir incident 11), `eth0` en statique `192.168.100.20/24`, passerelle `192.168.100.1`, DNS `1.1.1.1`, fuseau Europe/Paris, `chrony`, `openssh`, pas d'utilisateur supplémentaire. Redémarrage sur le disque (Proxmox démarre en priorité sur le disque).

**Tests** (Console de la VM) :

```
hostname               # vmalpine
ip -4 a                # eth0 : 192.168.100.20/24
ping -c 3 1.1.1.1      # 0 % de perte
ping -c 3 192.168.100.30   # la VM joint le conteneur
uname -r               # 6.18.60-0-lts
```

| | Conteneur `ct-debian` | VM `vm-alpine` |
|---|---|---|
| `uname -r` | `7.0.2-6-pve` (noyau de Proxmox) | `6.18.60-0-lts` (noyau d'Alpine) |
| Noyau | partagé avec l'hôte | propre à la VM |
| RAM allouée | 256 Mo | 512 Mo |

### Snapshot et rollback

Démonstration sur le conteneur `ct-debian` (plus rapide et plus léger) :

1. Conteneur 100 > Instantanés > **Prendre un instantané** : `avant-test`, "État propre avant le test de rollback".
2. Dans la Console, création d'un fichier témoin :
   ```bash
   touch /root/fichier-test-avant-rollback.txt
   ls /root        # le fichier apparaît
   ```
3. Instantanés > `avant-test` > **Retour en arrière** (rollback), confirmé. Le conteneur est arrêté puis redémarré ; tâche visible dans "Historique des tâches" avec le statut `TASK OK`.
4. Vérification :
   ```bash
   ls /root        # vide : le fichier a disparu
   ```

Le conteneur est revenu exactement à l'état de l'instantané.

### Arrêt et point de contrôle

Arrêt propre depuis l'interface web (nœud `pve` > Arrêter : Proxmox éteint d'abord la VM et le conteneur), puis point de contrôle Hyper-V `proxmox-ok` sur la VM éteinte, pour pouvoir retrouver cet état le jour de la soutenance.

### Problèmes rencontrés et solutions

**1. `no device with valid ISO found` en Génération 2**
Symptôme : première VM créée en Génération 2 (UEFI, Secure Boot avec le modèle "Autorité de certification UEFI Microsoft", choisi dès la création suite à l'incident 6 de l'étape 3). Le démarrage UEFI et le Secure Boot passent (`EFI boot mode detected`), mais l'installeur cherche l'ISO 8 fois puis abandonne : `no device with valid ISO found, please check your installation medium`.
Cause probable : en Génération 2, le lecteur DVD est branché sur un contrôleur SCSI virtuel propre à Hyper-V, qui demande un pilote (`hv_storvsc`) que le petit système de démarrage de l'installeur ne charge pas à temps. Le lecteur reste invisible.
Solution : VM supprimée et recréée en **Génération 1**, où le lecteur DVD est sur un contrôleur IDE classique. L'installeur trouve alors l'ISO (`testing device '/dev/sr0' for ISO`, `found Proxmox VE ISO`). Le nested fonctionne aussi en Génération 1 ; seul le Secure Boot (propre à la Génération 2) est perdu, ce qui est acceptable en laboratoire.

**2. "Le fichier existe (0x80070050)" à la recréation de la VM**
Symptôme : l'assistant refuse de créer le disque `Proxmox-HV.vhdx`.
Cause : Hyper-V ne supprime pas les disques avec la VM, et le dossier de l'ancienne VM n'avait pas été entièrement effacé. Hyper-V refuse d'écraser un disque existant.
Solution : réutilisation de l'ancien disque, encore vide, avec l'option "Utiliser un disque dur virtuel existant".

**3. Six processeurs au lieu de deux**
Symptôme : la vérification `Get-VMProcessor` affiche `Count : 6`.
Solution : `Set-VMProcessor -VMName "Proxmox-HV" -Count 2`, VM éteinte, puis nouvelle vérification (`True`, `2`).

**4. "Boot failure" au premier démarrage**
Symptôme : `Boot failure. Reboot and select proper boot device or insert boot media`.
Cause : avec l'option "disque existant", l'assistant n'a pas inséré l'ISO dans le lecteur DVD. Le BIOS n'a trouvé aucun support démarrable (disque vide, lecteur vide).
Solution : Paramètres > Contrôleur IDE 1 > Lecteur de DVD > Fichier image, ISO Proxmox, et CD en tête de l'ordre de démarrage du BIOS.

**5. Plantage de l'installeur graphique**
Symptôme : après `found Proxmox VE ISO`, `Starting the installer GUI`, puis `Installation aborted - unable to continue` et un shell `root@proxmox:/#`.
Cause : l'affichage virtuel d'Hyper-V en Génération 1 n'est pas compatible avec l'interface graphique de l'installeur.
Solution : `exit` pour redémarrer, puis choix de **Install Proxmox VE (Terminal UI)** : mêmes écrans, en mode texte. Le message `No DHCPOFFERS received` affiché au démarrage est normal (pas de DHCP sur `NAT-Proxmox`, IP saisie à la main).

**6. Redémarrage sur l'installeur après l'installation**
Symptôme : après l'installation et le redémarrage automatique, retour sur le menu de l'installeur Proxmox.
Cause : le CD est en tête de l'ordre de démarrage du BIOS et l'ISO était toujours dans le lecteur.
Solution : Média > Lecteur de DVD > Éjecter, puis Action > Réinitialiser. Le BIOS démarre alors sur le disque (`pve login:`).

**7. Erreur de mise à jour `apt-get update`**
Symptôme : tâche "Mettre à jour la base de données des paquets" en erreur dans le tableau de bord.
Diagnostic : réseau vérifié d'abord (`ping 1.1.1.1` et `ping download.proxmox.com` OK), donc la cause n'est ni le NAT ni le DNS.
Cause : Proxmox est configuré par défaut avec le dépôt Enterprise, qui refuse les machines sans abonnement.
Solution : désactivation des dépôts Enterprise et ajout du dépôt No-Subscription (mêmes paquets, moins testés, adaptés au laboratoire). `apt-get update` : `TASK OK`.

**8. RAM limitée sur l'hôte**
Constat : environ 4 Go libres sur le PC après arrêt de Docker Desktop et WSL, alors que Proxmox recommande davantage. Donner 4 Go à la VM aurait saturé le PC.
Solution : VM Proxmox à 3 Go, VM Alpine à 512 Mo, conteneur à 256 Mo. Suffisant pour une démonstration, insuffisant pour un vrai usage.

**9. Fausse manipulation : "Supprimer le serveur" dans le Gestionnaire Hyper-V**
Symptôme : l'hôte `AIGR-202605-01` et toutes ses VMs disparaissent de la console.
Cause : l'action "Supprimer le serveur" (section de l'hôte, et non de la VM) retire seulement la connexion de la console à l'hôte. Aucune VM n'est supprimée.
Solution : clic droit sur "Gestionnaire Hyper-V" > Se connecter au serveur > Ordinateur local.

**10. Avertissement `Systemd 257 detected. You may need to enable nesting`**
Symptôme : `TASK WARNINGS: 1` à la création du conteneur.
Cause : Debian 13 utilise une version récente de systemd qui, dans un conteneur non privilégié, a besoin de l'option d'imbrication pour que certains services démarrent correctement.
Solution : conteneur 100 > Options > Fonctionnalités > **Imbrication** cochée (`nesting=1`), puis redémarrage du conteneur.

**11. Tiret impossible à taper dans la console web**
Symptôme : impossible de saisir `vm-alpine` comme hostname pendant `setup-alpine`.
Cause : la console web de Proxmox (noVNC) traduit mal certaines touches d'un clavier AZERTY.
Solution : hostname `vmalpine`. Le nom de la VM dans Proxmox reste `vm-alpine`.

### Captures

- [ ] `Get-FileHash` de l'ISO
- [ ] Création du switch, de l'adresse et du NAT (PowerShell)
- [ ] Résumé de création de la VM Hyper-V
- [ ] `Get-VMProcessor` : `True` et `2`
- [ ] Erreur `no device with valid ISO found` (Génération 2)
- [ ] Erreur `Installation aborted` (installeur graphique)
- [ ] Résumé de l'installeur Terminal UI
- [ ] Écran `pve login:` avec l'adresse de l'interface web
- [ ] Tableau de bord de l'interface web
- [ ] Pings et `ls -l /dev/kvm` dans le Shell de pve
- [ ] Dépôts et `apt-get update` en `TASK OK`
- [ ] Téléchargement du modèle Debian 13 (`checksum verified`)
- [ ] Confirmation de création du conteneur et option Imbrication
- [ ] Tests du conteneur (`hostname`, `ip -4 a`, `ping`, `uname -r`)
- [ ] Confirmation de création de la VM Alpine et premier démarrage
- [ ] Tests de la VM (`hostname`, `ip -4 a`, `ping`, `uname -r`)
- [ ] Instantané, fichier témoin, tâche de retour en arrière, `ls` après rollback
- [ ] Point de contrôle Hyper-V `proxmox-ok`


## Étape 5 : Docker et Docker Compose

### Démarche

Objectif : sur une VM Linux, déployer une application composée d'un **service web** et d'une **base de données**, décrite par un `Dockerfile` et un `docker-compose.yml`, et prouver qu'elle répond en HTTP.

**Choix de la VM : Debian-UNIX1** (VirtualBox, étape 1), plutôt que Docker Desktop de Windows ou la Debian du dualboot :
- le sujet demande Docker **dans une VM Linux**, installé et configuré à la main ;
- la VM est déjà prête (sudo, SSH sur le port 2222) et son IP Host-Only est fixe (`192.168.56.10`), ce qui simplifie la démonstration depuis le navigateur Windows ;
- contrairement aux VMs Hyper-V, elle peut tourner en même temps que WSL (où se trouve le dépôt Git), ce qui permet de documenter au fil de l'eau.

**Application** : une page web qui compte les visites. Le compteur est stocké dans PostgreSQL, pas dans Python : chaque visite écrit une ligne en base. Le compteur qui augmente prouve donc que le service web communique avec la base, et sa valeur après recréation des conteneurs prouve la persistance des données.

### Fiche technique

| Élément | Valeur |
|---|---|
| VM | Debian-UNIX1, Debian 13.6 (trixie), RAM passée de 1 Go à 2 Go (voir incident 1) |
| Docker | Docker Engine 29.9.3, Docker Compose v5.7.0 (dépôt officiel Docker) |
| Service web | Python 3.13, Flask 3.1.3, servi par gunicorn 26.2.0 (2 workers), port 5000 dans le conteneur |
| Base de données | PostgreSQL 17 (`postgres:17-alpine`) |
| Persistance | Volume nommé `etape5_donnees-db` monté sur `/var/lib/postgresql/data` |
| Réseau | Réseau Compose `etape5_default`, la base est jointe par son nom de service `db` |
| Accès | `http://192.168.56.10:8080` depuis Windows, `http://localhost:8080` depuis la VM |
| Fichiers | `containers/etape5/` dans ce dépôt |
| Instantané VirtualBox | `docker-ok` |

### Notions clés

| Notion | Définition |
|---|---|
| Image | Modèle figé, en lecture seule, construit couche par couche |
| Conteneur | Une image en cours d'exécution, isolée, jetable |
| Dockerfile | La recette qui construit **une** image |
| docker-compose.yml | Le plan qui lance **plusieurs** conteneurs ensemble, avec leur réseau et leurs volumes |
| Volume | Espace de stockage géré par Docker, indépendant du cycle de vie des conteneurs |

Docker repose sur les mêmes mécanismes du noyau Linux que les conteneurs LXC de l'étape 4 (le conteneur partage le noyau de l'hôte), mais avec un usage différent : un conteneur LXC fait tourner un système complet, un conteneur Docker fait tourner **une seule application**. Ici, un conteneur pour le web, un autre pour la base.

### Installation de Docker

Installation depuis le **dépôt officiel Docker** plutôt que le paquet `docker.io` de Debian, pour disposer d'une version à jour et du plugin `docker compose` (v2). Le dépôt est signé par une clé : apt vérifie que les paquets viennent bien de Docker et n'ont pas été modifiés.

```bash
sudo apt update
sudo apt install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc

sudo tee /etc/apt/sources.list.d/docker.sources <<EOF
Types: deb
URIs: https://download.docker.com/linux/debian
Suites: $(. /etc/os-release && echo "$VERSION_CODENAME")
Components: stable
Signed-By: /etc/apt/keyrings/docker.asc
EOF

sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

sudo usermod -aG docker sonia     # utiliser docker sans sudo (prise en compte à la reconnexion)
```

Remarque de sécurité : être membre du groupe `docker` équivaut presque à être root, car Docker peut monter n'importe quel dossier de la machine dans un conteneur. Acceptable pour un laboratoire, à éviter sur un serveur partagé.

Vérification :

```bash
docker --version          # Docker version 29.9.3
docker compose version    # Docker Compose version v5.7.0
docker run hello-world    # Hello from Docker!
```

`hello-world` décrit lui-même le circuit : le client contacte le démon Docker, qui télécharge l'image depuis Docker Hub, crée un conteneur et renvoie sa sortie.

### Les fichiers

Arborescence (`containers/etape5/`) :

```
etape5/
├── app.py               # l'application Flask
├── requirements.txt     # dépendances Python, versions figées
├── Dockerfile           # construction de l'image du service web
├── docker-compose.yml   # web + base de données, réseau et volume
├── .env.example         # modèle des variables (sans le vrai mot de passe)
└── .gitignore           # exclut le vrai .env du dépôt
```

**app.py** : à chaque visite de `/`, l'application crée la table `visites` si elle n'existe pas, ajoute une ligne, puis affiche le nombre total de lignes et le nom du conteneur qui a servi la page. La route `/health` renvoie `OK` sans toucher à la base (page de contrôle pour la supervision). Les paramètres de connexion viennent des variables d'environnement, pas du code.

**requirements.txt** : seuls `flask`, `gunicorn` et `psycopg[binary]` ont été demandés. Les versions, dépendances comprises, ont ensuite été figées à partir de l'image elle-même, pour que l'image reconstruite le jour de la soutenance soit identique :

```bash
docker run --rm etape5-web pip freeze > requirements.txt
```

| Paquet | Rôle |
|---|---|
| Flask | Framework web : associe chaque adresse (`/`, `/health`) à une fonction |
| gunicorn | Serveur web de production (le serveur intégré de Flask est réservé au développement) |
| psycopg, psycopg-binary | Pilote PostgreSQL pour Python, version précompilée |
| Werkzeug | Couche HTTP sous Flask (lecture des requêtes, fabrication des réponses) |
| Jinja2, MarkupSafe | Gabarits HTML et échappement des caractères spéciaux (protection XSS) |
| itsdangerous | Signature des données (cookies de session) |
| click, blinker | Ligne de commande `flask` et système de signaux internes |

**Dockerfile** :

```dockerfile
FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
RUN useradd --create-home appuser
USER appuser
EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "app:app"]
```

Choix :
- **`requirements.txt` copié avant `app.py`** : chaque instruction crée une couche, et Docker réutilise les couches inchangées. Une modification de `app.py` seule ne refait pas le `pip install`, l'étape la plus longue.
- **`python:3.13-slim`** : image officielle allégée.
- **`USER appuser`** : l'application ne tourne pas en root dans le conteneur. Une faille dans l'appli ne donne qu'un utilisateur sans privilège.
- **`0.0.0.0`** : gunicorn écoute sur toutes les interfaces du conteneur ; avec `127.0.0.1`, il ne serait joignable que de l'intérieur du conteneur.

Image obtenue : `etape5-web`, 228 Mo sur disque (54,7 Mo compressés), l'essentiel venant de l'image de base Python.

**docker-compose.yml** :

```yaml
services:
  db:
    image: postgres:17-alpine
    restart: unless-stopped
    env_file: .env
    volumes:
      - donnees-db:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U $${POSTGRES_USER} -d $${POSTGRES_DB}"]
      interval: 5s
      timeout: 3s
      retries: 10

  web:
    build: .
    image: etape5-web
    restart: unless-stopped
    env_file: .env
    environment:
      DB_HOST: db
    ports:
      - "8080:5000"
    depends_on:
      db:
        condition: service_healthy

volumes:
  donnees-db:
```

| Élément | Rôle |
|---|---|
| `postgres:17-alpine` | Image officielle PostgreSQL, version figée, base Alpine légère |
| `env_file: .env` | Nom de la base, utilisateur et mot de passe hors du fichier Compose ; le vrai `.env` n'est pas versionné (`.gitignore`), seul `.env.example` l'est |
| `volumes: donnees-db` | Les données de la base vivent dans un volume nommé, hors du conteneur |
| `healthcheck` (`pg_isready`) | Docker vérifie toutes les 5 s que PostgreSQL accepte réellement des connexions ; `$$` transmet le `$` au conteneur au lieu de le faire remplacer par Compose |
| `depends_on: service_healthy` | Le web ne démarre qu'une fois la base **prête**, pas seulement lancée |
| `DB_HOST: db` | Compose crée un réseau privé avec un DNS interne : le web joint la base par son nom de service |
| `ports: "8080:5000"` | Seul le web est publié (port 8080 de la VM vers 5000 du conteneur) ; la base n'a aucun port publié et reste invisible hors de Docker |
| `restart: unless-stopped` | Redémarrage automatique après un plantage ou un redémarrage de la VM |

### Lancement

```bash
cd ~/etape5
docker compose up -d --build
docker compose ps
```

```
✔ Network etape5_default   Created
✔ Volume etape5_donnees-db Created
✔ Container etape5-db-1    Healthy    6.2s
✔ Container etape5-web-1   Started    6.3s

NAME           IMAGE                STATUS                    PORTS
etape5-db-1    postgres:17-alpine   Up 12 seconds (healthy)   5432/tcp
etape5-web-1   etape5-web           Up 7 seconds              0.0.0.0:8080->5000/tcp
```

Lecture : la base passe `Healthy` avant que le web ne démarre (effet du `depends_on`). Dans la colonne PORTS, le web est publié sur `0.0.0.0:8080`, alors que la base n'affiche que `5432/tcp`, sans adresse : elle n'est pas exposée.

### Preuve HTTP

`curl` est un client HTTP en ligne de commande : il affiche la réponse brute, avec son code de statut, là où un navigateur ne montre que la page mise en forme.

Depuis la VM :

```bash
curl -i http://localhost:8080/
```
```
HTTP/1.1 200 OK
Server: gunicorn
Content-Type: text/html; charset=utf-8

<h1>TIC-VRT3 : étape 5</h1><p>Nombre de visites : 1</p><p>Page servie par le conteneur 0fb73c2e3e3a</p>
```

Second appel : `Nombre de visites : 2`. Route de contrôle : `curl http://localhost:8080/health` renvoie `OK`.

Depuis Windows, navigateur sur `http://192.168.56.10:8080` (réseau Host-Only) : `Nombre de visites : 3`.

| Test | Ce qu'il prouve |
|---|---|
| `HTTP/1.1 200 OK`, `Server: gunicorn` | L'application répond en HTTP, servie par gunicorn |
| Compteur 1 puis 2 | Chaque requête écrit en base : le web communique avec PostgreSQL |
| Navigateur Windows à 3 | Le service est joignable depuis l'extérieur de la VM, et les deux clients partagent la même base |
| `0fb73c2e3e3a` | Identifiant (et nom de machine) du conteneur web, visible dans `docker ps` |

Trajet d'une requête : client, port 8080 de la VM, port 5000 du conteneur web, gunicorn, Flask, fonction `accueil()`, conteneur `db` par le réseau interne, puis réponse.

### Persistance des données

**Test 1 : suppression des conteneurs, volume conservé**

```bash
docker compose down          # supprime les 2 conteneurs et le réseau
docker compose ps -a         # vide
docker volume ls             # etape5_donnees-db toujours présent
docker compose up -d         # recrée réseau et conteneurs, réutilise le volume
curl http://localhost:8080/
# Nombre de visites : 4, servi par le conteneur 8d756bf7adca (nouveau conteneur)
```

**Test 2 (contre-preuve) : suppression du volume**

```bash
docker compose down -v       # supprime aussi le volume
docker compose up -d         # volume recréé vide
curl http://localhost:8080/
# Nombre de visites : 1
```

| Commande | Conteneurs | Volume | Compteur |
|---|---|---|---|
| `down` puis `up` | recréés | conservé | continue (4) |
| `down -v` puis `up` | recréés | supprimé | repart à 1 |

Les conteneurs sont jetables, les données ne le sont pas : c'est le volume, et lui seul, qui porte les données de PostgreSQL.

### Versionnement

Fichiers copiés de la VM vers Windows avec `scp` (copie par SSH), puis dans le dépôt depuis WSL :

```powershell
scp -P 2222 -r sonia@127.0.0.1:etape5 C:\Users\s.montchon\Downloads\ETNA\TIC-VRT3\containers\
```
```bash
mkdir -p ~/TIC-VRT3/containers
cp -r /mnt/c/Users/s.montchon/Downloads/ETNA/TIC-VRT3/containers/etape5 ~/TIC-VRT3/containers/
git add --dry-run containers/    # .env absent de la liste : le .gitignore fonctionne
```

Pour relancer le projet ailleurs : copier `.env.example` en `.env`, y mettre un mot de passe, puis `docker compose up -d --build`.

### Problèmes rencontrés et solutions

**1. Augmentation de la RAM non prise en compte**
Symptôme : après le passage de la VM à 2048 Mo dans VirtualBox, `free -h` affiche toujours `total 967Mi`.
Cause : la VM n'était pas complètement éteinte au moment du changement ; VirtualBox ne modifie pas la mémoire d'une VM allumée ou en état sauvegardé.
Solution : `sudo poweroff`, attente de l'état "Éteinte", nouveau réglage à 2048 Mo, redémarrage. `free -h` affiche `1,9Gi`. 2 Go sont nécessaires pour faire tourner Docker, PostgreSQL et la construction de l'image sans saturer la mémoire.

**2. Versions des dépendances non figées au départ**
Constat : un `requirements.txt` sans numéros de version installe la dernière version disponible au moment du build ; une reconstruction ultérieure pourrait donner une image différente, voire cassée (problème déjà rencontré sur un projet précédent avec des versions `>=`).
Solution : versions relevées dans l'image avec `pip freeze`, écrites dans `requirements.txt`, puis image reconstruite. Le second build réutilise les couches en cache jusqu'à `COPY requirements.txt`, puis refait le `pip install` puisque le fichier a changé : démonstration du cache des couches.

**3. Mot de passe de la base dans le dépôt Git**
Risque : le fichier `.env` contient le mot de passe PostgreSQL et ne doit pas être publié.
Solution : `.gitignore` contenant `.env`, et un `.env.example` versionné avec une valeur factice. Vérification avec `git add --dry-run` : le `.env` n'apparaît pas dans la liste des fichiers ajoutés.

### Captures

- [ ] `free -h` avant (967 Mi) et après (1,9 Gi)
- [ ] Ajout du dépôt Docker (`Suites: trixie`)
- [ ] `docker --version`, `docker compose version`, `docker run hello-world`
- [ ] Build de l'image et `docker images`
- [ ] `requirements.txt` figé
- [ ] `docker compose up -d --build` et `docker compose ps` (db healthy, web up)
- [ ] `curl -i` (200 OK, compteur 1 puis 2) et `/health`
- [ ] Navigateur Windows sur `http://192.168.56.10:8080`
- [ ] `down`, `ps -a` vide, `volume ls`, `up`, compteur à 4
- [ ] `down -v`, `up`, compteur à 1
- [ ] `git add --dry-run` sans `.env`
- [ ] Instantané VirtualBox `docker-ok`