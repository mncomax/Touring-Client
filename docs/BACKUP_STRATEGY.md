# Backup-Strategie — Touring Client

3-2-1-konforme Backup-Strategie für Code, Datenbank und Secrets. V1-fokussiert (Single-User, lokal + GitHub).

---

## 3-2-1-Regel

**Mindestanforderung für professionelle Backups:**

- **3 Kopien** der Daten (1 Original + 2 Backups)
- **2 verschiedene Medien** (z. B. Lokal + Cloud, oder Lokal + Externes Laufwerk)
- **1 Kopie off-site** (physisch an anderem Ort oder in anderer Cloud-Region)

**Unsere Implementation (V1):**
1. **Code:** GitHub (Cloud) + lokaler Mac-Mirror (`git bundle`)
2. **Datenbank:** Supabase (Cloud) + lokale `pg_dump`-Backups
3. **Secrets:** Lokal in `.env` (gitignored), Backup via verschlüsseltes USB-Laufwerk (optional)

---

## 1. Code-Backups (Git)

### 1.1 GitHub als Primär-Backup

**Setup:**
```bash
git init
git remote add origin git@github.com:username/touring-client.git
git add .
git commit -m "feat: initial commit"
git push -u origin main
```

**Branch Protection:**
- `main`-Branch: Geschützt, nur Merges via Pull Request
- `dev`-Branch: Integration-Branch für laufende Entwicklung
- Feature-Branches: `feat/w1a-supabase-setup`, `feat/w2b-venue-crud`, ...

**Warum ausreichend?**
- GitHub hat eigene Geo-redundante Backups (Multi-Region)
- Versionskontrolle → alle Änderungen nachvollziehbar
- Kein Datenverlust außer bei GitHub-Totalausfall (extrem unwahrscheinlich)

### 1.2 Lokaler Git-Bundle-Mirror (zusätzlicher Schutz)

**Warum?**
- Falls GitHub-Account gehackt/gesperrt
- Falls lokales Repo korrupt (Festplattenfehler)
- Off-Site-Kopie auf Mac-Festplatte

**Script (`scripts/backup.sh`):**
```bash
#!/bin/bash
set -e

# Backup-Ziel
BACKUP_DIR=~/Backups/touring-client
DATE=$(date +%F)

# Verzeichnis erstellen falls nicht vorhanden
mkdir -p "$BACKUP_DIR"

# Git-Bundle erstellen (komplette Repo-History)
echo "Creating git bundle..."
git bundle create "$BACKUP_DIR/$DATE.bundle" --all

# Alte Bundles löschen (>30 Tage)
echo "Cleaning old bundles..."
find "$BACKUP_DIR" -name "*.bundle" -mtime +30 -delete

echo "Git backup completed: $BACKUP_DIR/$DATE.bundle"
```

**Cron-Setup (macOS LaunchAgent):**

Datei: `~/Library/LaunchAgents/com.touringclient.backup.plist`

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.touringclient.backup</string>
    <key>ProgramArguments</key>
    <array>
        <string>/Users/[dein-username]/Projects/Touring Client/scripts/backup.sh</string>
    </array>
    <key>StartCalendarInterval</key>
    <dict>
        <key>Hour</key>
        <integer>2</integer>
        <key>Minute</key>
        <integer>0</integer>
    </dict>
    <key>StandardOutPath</key>
    <string>/tmp/touring-client-backup.log</string>
    <key>StandardErrorPath</key>
    <string>/tmp/touring-client-backup-error.log</string>
</dict>
</plist>
```

**Aktivieren:**
```bash
launchctl load ~/Library/LaunchAgents/com.touringclient.backup.plist
```

**→ Backup läuft jetzt täglich um 2:00 Uhr nachts.**

### 1.3 Restore aus Git-Bundle

```bash
# Bundle zu neuem Repo machen
git clone ~/Backups/touring-client/2026-04-21.bundle restored-repo
cd restored-repo

# Remote wieder hinzufügen
git remote add origin git@github.com:username/touring-client.git
git fetch origin
```

---

## 2. Datenbank-Backups (Supabase Postgres)

### 2.1 Automatische Supabase-Backups

**Was Supabase macht (automatisch):**
- **Tägliche Backups:** 7 Tage Retention (Free/Pro-Plan)
- **Point-in-Time Recovery (PITR):** 7 Tage (nur Pro-Plan)
- **Geo-Redundanz:** Automatisch (AWS-Multi-AZ)

**Restore:**
```bash
# Via Supabase-Dashboard: Settings → Database → Restore from backup
# Oder via CLI:
supabase db restore <backup-id>
```

**Problem:** Bei Account-Verlust (gehackt, gesperrt) sind Backups weg.

### 2.2 Lokale Postgres-Dumps (zusätzlicher Schutz)

**Script (erweitere `scripts/backup.sh`):**
```bash
#!/bin/bash
set -e

BACKUP_DIR=~/Backups/touring-client
DATE=$(date +%F)

# Git-Bundle (wie oben)
git bundle create "$BACKUP_DIR/$DATE.bundle" --all

# Postgres-Dump via Supabase
echo "Creating Postgres dump..."
SUPABASE_DB_URL="postgresql://postgres:[password]@[host]:5432/postgres"

pg_dump "$SUPABASE_DB_URL" | gzip > "$BACKUP_DIR/$DATE.sql.gz"

# Optional: GPG-Verschlüsselung (wenn Backup sensibel)
# gpg --encrypt --recipient max@example.com "$BACKUP_DIR/$DATE.sql.gz"
# rm "$BACKUP_DIR/$DATE.sql.gz"  # Unverschlüsselte Version löschen

# Alte Dumps löschen (>30 Tage)
find "$BACKUP_DIR" -name "*.sql.gz" -mtime +30 -delete

echo "Backup completed: $BACKUP_DIR/$DATE.sql.gz"
```

**Supabase-Connection-String bekommen:**
```bash
# Via Supabase-Dashboard: Settings → Database → Connection string
# Oder via CLI:
supabase status
```

**WICHTIG:** Connection-String enthält Passwort → NICHT in Script hardcoden!

**Besser: Aus `.env` lesen:**
```bash
source .env
pg_dump "$SUPABASE_DB_URL" | gzip > "$BACKUP_DIR/$DATE.sql.gz"
```

### 2.3 Restore aus lokalem Dump

```bash
# Entpacken
gunzip ~/Backups/touring-client/2026-04-21.sql.gz

# Restore zu Supabase
psql "$SUPABASE_DB_URL" < ~/Backups/touring-client/2026-04-21.sql
```

**WARNUNG:** Überschreibt aktuelle Daten! Vorher Snapshot machen.

---

## 3. Secrets-Backups (API-Keys, Tokens)

### 3.1 Problem

`.env`-Datei enthält kritische Secrets:
- `OPENROUTER_API_KEY`
- `SUPABASE_SERVICE_KEY`
- `STADIA_MAPS_API_KEY`
- `GITHUB_TOKEN` (falls verwendet)

**NIEMALS in Git committen** (via `.gitignore`).

**Aber:** Wenn Mac-Festplatte crasht, sind Keys weg.

### 3.2 Lösung: Verschlüsseltes USB-Laufwerk

**Setup:**
```bash
# 1. USB-Stick (z. B. 8 GB) kaufen
# 2. Formatieren mit verschlüsseltem APFS (macOS Disk Utility)
# 3. Backup-Script erweitern:

# In scripts/backup.sh ergänzen:
if [ -d "/Volumes/TouringBackup" ]; then
    echo "Copying .env to USB..."
    cp .env /Volumes/TouringBackup/.env.backup-$DATE
    echo "Secrets backed up to USB."
else
    echo "USB not mounted, skipping secrets backup."
fi
```

**→ Secrets werden nur auf USB gesichert, wenn dieser eingesteckt ist.**

### 3.3 Alternative: 1Password / Bitwarden

**Für einzelne Secrets:**
```bash
# Speichere API-Keys in 1Password
# Label: "Touring Client - OpenRouter API Key"
# Tag: "backup"

# Restore via 1Password CLI:
op item get "Touring Client - OpenRouter API Key" --fields credential
```

**Vorteil:** Cloud-basiert, verschlüsselt, Cross-Device  
**Nachteil:** Abhängigkeit von externem Service

---

## 4. Uploaded Files (Supabase Storage)

### 4.1 Was liegt in Supabase Storage?

- Hochgeladene PDFs (Venue-Verträge, Tech-Rider)
- User-generierte Dokumente
- Potentiell: Profilbilder (V2)

**Supabase-Backups:** Automatisch via S3-Bucket-Replikation (AWS).

### 4.2 Zusätzliches Backup (optional)

**Script (erweitere `scripts/backup.sh`):**
```bash
# Download aller Storage-Files via Supabase API
SUPABASE_URL="https://xyz.supabase.co"
SUPABASE_SERVICE_KEY="..."

curl -X GET "$SUPABASE_URL/storage/v1/object/list/documents" \
  -H "Authorization: Bearer $SUPABASE_SERVICE_KEY" \
  | jq -r '.[].name' \
  | while read filename; do
      curl -X GET "$SUPABASE_URL/storage/v1/object/documents/$filename" \
        -H "Authorization: Bearer $SUPABASE_SERVICE_KEY" \
        -o "$BACKUP_DIR/storage/$filename"
  done
```

**→ Nur relevant bei vielen wertvollen PDFs, sonst Overkill für V1.**

---

## 5. Backup-Retention-Policy

| Typ | Frequenz | Retention | Speicherort |
|-----|----------|-----------|-------------|
| **Git-Bundle** | Täglich (2:00 Uhr) | 30 Tage | `~/Backups/touring-client/` |
| **Postgres-Dump** | Täglich (2:00 Uhr) | 30 Tage | `~/Backups/touring-client/` |
| **Secrets (.env)** | Bei Änderung (manuell) | Permanent | Verschlüsseltes USB-Laufwerk |
| **GitHub-Repo** | Bei jedem Push | Unbegrenzt | GitHub (Cloud) |
| **Supabase-Auto-Backups** | Täglich | 7 Tage | Supabase (AWS) |

**Monatliches Long-Term-Backup (optional):**
```bash
# Am 1. jeden Monats: Kopiere Backup auf externes Laufwerk
# z. B. externe SSD, bei Eltern/Freunden gelagert (off-site)
```

---

## 6. Restore-Szenarien & Procedures

### Szenario 1: Mac-Festplatte crasht

**Betroffene Daten:**
- Lokaler Code (working directory)
- Lokale `.env`-Secrets
- Lokale Backups

**Restore:**
1. Neuen Mac aufsetzen
2. Code von GitHub klonen: `git clone git@github.com:username/touring-client.git`
3. `.env` von verschlüsseltem USB wiederherstellen
4. Dependencies installieren: `pnpm install`, `cd apps/api && uv sync`
5. Fertig — Datenbank ist in Supabase, unberührt

**Datenverlust:** Nur lokale Änderungen, die noch nicht gepusht waren (max. 1 Tag Arbeit).

---

### Szenario 2: GitHub-Account gehackt/gesperrt

**Betroffene Daten:**
- GitHub-Repo unzugänglich

**Restore:**
1. Lokales Git-Bundle wiederherstellen: `git clone ~/Backups/touring-client/latest.bundle`
2. Neues GitHub-Repo erstellen (anderer Account oder neue Org)
3. Remote ändern: `git remote set-url origin git@github.com:new-account/touring-client.git`
4. Pushen: `git push -u origin main`

**Datenverlust:** Keiner (Bundle enthält komplette History).

---

### Szenario 3: Supabase-Daten versehentlich gelöscht

**Betroffene Daten:**
- Touren, Venues, Shows in Datenbank

**Restore (wenn <7 Tage her):**
1. Supabase-Dashboard → Database → Restore from Backup
2. Backup-Datum auswählen
3. Restore

**Restore (wenn >7 Tage her, aber lokaler Dump vorhanden):**
```bash
psql "$SUPABASE_DB_URL" < ~/Backups/touring-client/2026-04-15.sql
```

**Datenverlust:** Änderungen zwischen Backup und Löschung (max. 1 Tag bei täglichen Backups).

---

### Szenario 4: Total-Disaster (Mac + GitHub + Supabase weg)

**Wahrscheinlichkeit:** Extrem niedrig (erfordert gleichzeitigen Ausfall aller 3 Systeme).

**Restore:**
- Wenn USB-Backup vorhanden: `.env` wiederherstellen
- Wenn Git-Bundle auf externem Laufwerk: Code wiederherstellen
- Wenn Postgres-Dump vorhanden: DB wiederherstellen

**→ Daher: Mindestens 1× pro Monat komplettes Backup auf externes Laufwerk (off-site lagern).**

---

## 7. Testing der Restore-Procedures

**Wichtig:** Backups sind nutzlos, wenn Restore nicht funktioniert.

**Quarterly-Test (alle 3 Monate):**
```bash
# 1. Neuen Test-Ordner erstellen
mkdir ~/test-restore && cd ~/test-restore

# 2. Git-Bundle wiederherstellen
git clone ~/Backups/touring-client/latest.bundle .

# 3. Prüfen ob komplett
git log  # History vollständig?
ls apps/  # Dateien da?

# 4. Postgres-Dump wiederherstellen (in Test-Supabase-Projekt)
psql "$TEST_SUPABASE_DB_URL" < ~/Backups/touring-client/latest.sql.gz

# 5. Stichproben-Check
psql "$TEST_SUPABASE_DB_URL" -c "SELECT COUNT(*) FROM tours;"

# 6. Cleanup
cd ~ && rm -rf ~/test-restore
```

**→ Wenn Test erfolgreich, sind Backups valide.**

---

## 8. Backup-Kosten

| Typ | Speicherbedarf (geschätzt) | Kosten |
|-----|---------------------------|--------|
| **Git-Bundle** | ~500 MB (30 Tage × 15 MB/Tag) | €0 (lokal) |
| **Postgres-Dump** | ~200 MB (30 Tage × 5 MB/Tag) | €0 (lokal) |
| **Supabase-Auto-Backups** | Im Plan inkludiert | €0 (Teil von $25/Monat Pro-Plan) |
| **GitHub-Repo** | Unlimitiert | €0 (Free-Plan reicht) |
| **USB-Laufwerk** | 8 GB | ~€10 (einmalig) |
| **Externe SSD (optional)** | 500 GB | ~€50 (einmalig) |

**Total monatlich:** €0 (außer Supabase-Plan, der eh gebraucht wird)  
**Total einmalig:** ~€10–60

---

## 9. V2-Erweiterungen (bei Hetzner-Deployment)

**Zusätzliche Backups:**
- **Hetzner-VM-Snapshots:** Wöchentlich, 4 Wochen Retention (~€5/Monat)
- **Hetzner Storage Box:** Off-Site-Backup via rsync (~€3.81/Monat für 1 TB)

**Script für Hetzner-Backup:**
```bash
#!/bin/bash
# Auf Hetzner-Server (via Cron)
BACKUP_DIR=/backups
DATE=$(date +%F)

# Postgres-Dump
docker exec postgres pg_dumpall -U postgres | gzip > $BACKUP_DIR/$DATE.sql.gz

# Upload zu Storage Box
rsync -avz $BACKUP_DIR/*.sql.gz u12345@u12345.your-storagebox.de:touring-backups/

# Cleanup lokal (>7 Tage)
find $BACKUP_DIR -name "*.sql.gz" -mtime +7 -delete
```

---

## 10. Checkliste

**Vor Prod-Launch:**
- [ ] Git-Bundle-Backup läuft täglich (LaunchAgent aktiv)
- [ ] Postgres-Dump-Backup läuft täglich
- [ ] `.env` auf verschlüsseltem USB gesichert
- [ ] Restore-Test durchgeführt (funktioniert)
- [ ] Backup-Ordner `~/Backups/touring-client/` existiert
- [ ] Alte Backups werden automatisch gelöscht (>30 Tage)

**Quarterly:**
- [ ] Restore-Test wiederholen
- [ ] Monatliches Backup auf externes Laufwerk kopieren (off-site lagern)

---

**Letzte Aktualisierung:** 2026-04-21
