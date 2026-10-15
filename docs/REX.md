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

## Fiche de la VM

| Élément | Valeur |
|---|---|
| Nom | `Dualboot-DEB-WIN` |
| Hyperviseur | VirtualBox 7.2.10 (moteur d'exécution : Hyper-V, voir incident 1) |
| RAM / CPU | 4096 Mo / 2 CPU |
| Disque | 80 Go VDI dynamique |
| Firmware | UEFI, Secure Boot activé, TPM 2.0 (simulés par VirtualBox) |
| Contrôleur graphique | VMSVGA (voir incident 1) |
| Système 1 | Windows 11 Professionnel, installé sans clé (non activé, usage de démonstration) |
| Système 2 | Debian 13 [À COMPLÉTER : version exacte, environnement de bureau éventuel] |
| Bootloader | GRUB (avec `os-prober` pour détecter Windows) |
| Snapshots | `windows-seul`, `dualboot-ok` |

## Notions clés

**Le bootloader** : programme lancé par le firmware au démarrage, qui choisit quel système démarrer. Windows a le sien (Windows Boot Manager), Debian a GRUB. Dans un dualboot, GRUB sert de point d'entrée unique car il détecte Windows et l'ajoute à son menu.

**Ordre d'installation** : Windows d'abord, Debian ensuite. L'installeur de Windows ignore les autres systèmes et impose son propre bootloader ; en installant Debian en dernier, GRUB est posé en dernier et propose les deux systèmes.

**BIOS / MBR contre UEFI / GPT** : en BIOS, un seul emplacement de démarrage au début du disque, qu'un système peut écraser. En UEFI, une partition système EFI (ESP) accueille le bootloader de chaque système dans son propre dossier, et le firmware suit un ordre de démarrage enregistré. Windows 11 impose l'UEFI.

**TPM 2.0 et Secure Boot** : exigences de Windows 11. Le TPM est une puce de sécurité qui stocke des clés ; le Secure Boot n'autorise que les bootloaders signés. VirtualBox 7 simule les deux. Debian reste compatible grâce à `shim`, un chargeur signé par Microsoft qui lance ensuite GRUB.

## Préparation

- ISO : `Windows11_Client_x64_fr-fr_26300_9457.iso` (téléchargement officiel Microsoft) et [À COMPLÉTER : ISO Debian utilisée]
- Création de la VM avec l'installation automatique (unattended) **désactivée**, pour pouvoir choisir le partitionnement à la main

## Installation de Windows

- Langue et clavier : Français
- Clé de produit : "Je n'ai pas de clé de produit"
- Édition : Windows 11 Professionnel (accès plus simple à un compte local que l'édition Famille)
- Partitionnement manuel :

| Partition | Taille | Type | Rôle |
|---|---|---|---|
| 1 | 200 Mo | Système | Partition système EFI (ESP) |
| 2 | 16 Mo | MSR | Réservée à Windows |
| 3 | 55 Go | Principale | Windows 11 |
| (non alloué) | ~24,8 Go | | Réservé à Debian |

- Compte : [À COMPLÉTER : compte local ou autre, et comment]
- Snapshot `windows-seul` : [À COMPLÉTER]

## Installation de Debian

[À COMPLÉTER : options choisies dans l'installeur, partitionnement de l'espace libre, installation de GRUB]

Partitionnement final du disque :

| Partition | Taille | Type | Rôle |
|---|---|---|---|
| [À COMPLÉTER] | | | |

## Démonstration du dualboot

[À COMPLÉTER : menu GRUB visible, démarrage sur Debian, démarrage sur Windows, commandes de vérification]

```
[À COMPLÉTER : ex. lsblk, efibootmgr, ls /boot/efi/EFI]
```

- Snapshot `dualboot-ok` : [À COMPLÉTER]

## Incident bootloader et réparation (incident obligatoire)

**Symptôme** : [À COMPLÉTER]

**Cause** : [À COMPLÉTER]

**Diagnostic** : [À COMPLÉTER]

**Réparation** :
```
[À COMPLÉTER : commandes utilisées]
```

**Vérification** : [À COMPLÉTER]

## Problèmes rencontrés et solutions

**1. Écran noir indéfini au démarrage de l'installeur Windows**
Symptôme : après "Press any key to boot from CD or DVD", écran noir pendant plus de 20 minutes, alors que la VM consommait du processeur (gestionnaire des tâches).
Diagnostic : l'infobulle de l'icône du moteur d'exécution (barre d'état de la VM) indique Hyper-V. Windows garde Hyper-V actif (nécessaire à WSL et Docker Desktop sur ce PC), donc VirtualBox ne peut pas utiliser VT-x directement et passe par Hyper-V, beaucoup plus lent. L'installeur tournait, mais sans affichage.
Solution : contrôleur graphique passé de VBoxSVGA à VMSVGA (Configuration > Affichage), malgré l'avertissement "paramètre invalide" de VirtualBox. L'installeur s'affiche ensuite normalement. Désactiver Hyper-V a été écarté : cela casserait WSL et Docker Desktop, et c'est un PC d'entreprise.

**2. Partition refusée par l'installeur Windows**
Symptôme : "Windows 11 ne peut pas être installé sur le disque 0 partition 3", détail : le lecteur doit avoir au moins 52 Go.
Cause : le nouvel installeur de Windows 11 vérifie la taille de la partition d'installation (52 Go minimum), en plus des 64 Go exigés pour le disque.
Solution : suppression de la partition de 50 Go et recréation à 55 Go (56320 Mo). Il reste ~24,8 Go pour Debian.

**3.** [À COMPLÉTER]

## Captures

- [ ] Réglages Système de la VM (UEFI, TPM 2.0, Secure Boot)
- [ ] Écran des partitions avant installation de Windows
- [ ] Fin d'installation de Windows
- [ ] Partitionnement dans l'installeur Debian
- [ ] Menu GRUB avec les deux systèmes
- [ ] Debian démarrée
- [ ] Windows démarré depuis GRUB
- [ ] Incident : démarrage direct sur Windows sans menu GRUB
- [ ] Réparation
- [ ] Menu GRUB de retour