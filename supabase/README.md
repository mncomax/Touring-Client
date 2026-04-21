# Supabase — Touring Client

Lokales Supabase-Setup fuer Development. Produktion laeuft in der
Cloud (`eu-central-1`, Frankfurt — siehe `DSGVO_BASELINE.md`).

---

## Voraussetzungen

- **Docker Desktop** (laufend)
- **Supabase CLI** (`brew install supabase/tap/supabase` oder `npm i -g supabase`)
- Mind. **4 GB freier RAM** fuer den lokalen Stack

---

## Erster Start

```bash
# Aus dem Repo-Root:
cd supabase
supabase start              # Lokaler Stack (Postgres + Auth + Storage + Studio)
```

Beim ersten Start werden die Docker-Images gezogen (~5 min).

**Wichtige URLs:**

| Service      | URL                        |
|--------------|----------------------------|
| API          | http://127.0.0.1:54321     |
| DB           | postgresql://127.0.0.1:54322 |
| Studio       | http://127.0.0.1:54323     |
| Inbucket     | http://127.0.0.1:54324     |

Die generierten Keys (anon, service_role, JWT) werden von `supabase start`
im Terminal ausgegeben. Sie landen **nicht** in Git — ins `.env.local` kopieren.

---

## Migrationen anwenden

```bash
supabase db reset           # Drops + recreate + run migrations + seed
# oder (ohne seed):
supabase migration up
```

Fuer ein **Remote-Projekt** (Cloud):

```bash
supabase link --project-ref <PROJECT_REF>   # einmalig
supabase db push                             # applied alle migrations/*.sql
```

---

## Neue Migration erstellen

```bash
supabase migration new <name>
# legt supabase/migrations/<timestamp>_<name>.sql an
```

Datei-Konvention: `YYYYMMDDHHMMSS_<snake_case_name>.sql`,
strikt sequenziell. Vorhandene Migrationen **nicht** editieren — immer
neue Datei mit spaeterem Timestamp.

---

## Seed-Daten

`seed/seed.sql` wird automatisch bei `supabase db reset` ausgefuehrt
(konfiguriert in `config.toml` → `[db.seed]`).

Anlegen wird:
- 1 Test-User: `dev@touring-client.local` / `devpassword`
- 3 Beispiel-Venues (Berlin, Koeln, Muenchen)

**Nur fuer lokales Dev. Niemals in Produktion seeden.**

---

## Remote-Verknuepfung (Cloud)

```bash
# 1. In Supabase-Dashboard neues Projekt anlegen (Region: eu-central-1)
# 2. Project-Ref aus URL kopieren (z.B. "abcdefghijklmnopqrst")
supabase link --project-ref abcdefghijklmnopqrst

# 3. Lokale Migrationen deployen
supabase db push

# 4. Environment-Variablen in .env.local setzen:
#    NEXT_PUBLIC_SUPABASE_URL=https://<ref>.supabase.co
#    NEXT_PUBLIC_SUPABASE_ANON_KEY=<anon>
#    SUPABASE_SERVICE_ROLE_KEY=<service-role>  # nur Backend!
```

---

## Architektur-Uebersicht

- **17 Migrations-Dateien** in `migrations/` (Extensions → Tabellen → Indexes → Triggers → RLS → Storage)
- **Alle User-Daten-Tabellen** haben RLS aktiviert (Defense-in-Depth)
- **Storage-Buckets** `documents` und `exports` sind privat,
  Zugriff via signed URLs, Ownership ueber `user_id`-Prefix im Pfad
- **Audit-Log** ist append-only (User darf lesen, nicht schreiben)

Details zum Datenmodell: `../docs/DATA_MODEL.md`.
RLS-Strategie: siehe `20260421101500_rls_policies.sql`.

---

## Troubleshooting

| Problem                                | Loesung                                              |
|----------------------------------------|------------------------------------------------------|
| `supabase start` haengt                | Docker neu starten, `supabase stop --no-backup`      |
| Migration faellt wegen Extension-Fehler| Postgres-Major 15 noetig (in `config.toml` gesetzt)  |
| RLS blockiert Tests                    | Fuer Backend-Tests Service-Role-Key verwenden        |
| `pgvector` / IVFFLAT Index-Fehler      | Tabelle muss Daten haben, sonst `CREATE INDEX` ok    |

---

## Stand

- 2026-04-21 — Wave 1a: Initiales Schema, RLS, Storage-Buckets, Seed.
