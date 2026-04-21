# DSGVO-Baseline — Touring Client

Dieses Dokument beschreibt die datenschutzrechtliche Grundlage für den Betrieb der Tour-Planungs-Software nach EU-DSGVO. Stand: April 2026.

---

## Executive Summary

**Rechtsgrundlage:** Art. 6 Abs. 1 lit. b DSGVO (Vertragserfüllung)  
**Betroffene:** Artists, Crew-Mitglieder, Venue-Kontaktpersonen, User selbst  
**Daten-Kategorien:** Namen, E-Mail, Telefon, Adressen, Reisedaten, Vertragsdaten (Gagen)  
**Speicherort:** EU (Frankfurt via Supabase), LLM-Verarbeitung über OpenRouter (AV-Vertrag erforderlich)  
**Retention:** 3 Jahre nach Tour-Ende, dann automatische Löschung  
**Besonderheit:** LLM-Verarbeitung von personenbezogenen Daten → besondere TOMs

---

## 1. Rechtsgrundlagen

### Art. 6 Abs. 1 lit. b DSGVO (Vertragserfüllung)

Die Verarbeitung ist erforderlich zur Erfüllung des Vertrages zwischen User (Booking Agent / Artist Manager) und den beteiligten Parteien (Artists, Venues).

**Konkret:**
- Tour-Planung für Artist → Vertragserfüllung Artist-Management-Vertrag
- Venue-Kontakte → Vertragserfüllung Booking-Verträge
- Crew-Daten (V2) → Vertragserfüllung Arbeitsverträge

### Art. 6 Abs. 1 lit. f DSGVO (berechtigtes Interesse)

Alternative/zusätzliche Grundlage für:
- Audit-Logs (Nachweis bei Streitigkeiten)
- Kosten-Tracking (wirtschaftliche Transparenz)

**Interessenabwägung:** Wirtschaftliche Interessen des Tour-Managers überwiegen, da Daten nur intern verarbeitet werden.

---

## 2. Daten-Kategorien & Zwecke

| Daten-Kategorie | Beispiele | Zweck | Rechtsgrundlage |
|-----------------|-----------|-------|------------------|
| **Tour-Stammdaten** | Artist-Name, Tour-Name, Zeitraum | Tour-Planung | Art. 6 I lit. b |
| **Venue-Daten** | Name, Adresse, Kapazität, Ansprechpartner (Name, E-Mail, Telefon) | Venue-Auswahl, Booking | Art. 6 I lit. b |
| **Vertragsdaten** | Miete, Tür-Deal, GEMA-Kosten, Gagen | Finanz-Planung, Break-Even-Berechnung | Art. 6 I lit. b |
| **Crew-Daten (V2)** | Namen, Rollen, Per-Diem-Ansprüche | Crew-Management, Abrechnung | Art. 6 I lit. b |
| **Reisedaten** | Fahrer-Namen, Fahrzeug-Kennzeichen, Hotel-Buchungen | Lenk-/Ruhezeiten-Compliance, Logistik | Art. 6 I lit. c (gesetzl. Pflicht EU 561/2006) |
| **Audit-Daten** | User-Aktionen, Zeitstempel, IP-Adressen (optional) | Nachvollziehbarkeit, Sicherheit | Art. 6 I lit. f |
| **LLM-Interaktions-Daten** | Chat-Prompts, LLM-Responses | KI-Funktionalität | Art. 6 I lit. b |

**Keine besonderen Kategorien (Art. 9 DSGVO):** Keine Gesundheitsdaten, keine biometrischen Daten.

---

## 3. Auftragsverarbeiter (Art. 28 DSGVO)

### 3.1 Supabase (Datenbank & Storage)

**Anbieter:** Supabase Inc., USA (aber EU-Hosting über AWS Frankfurt)  
**Rolle:** Auftragsverarbeiter  
**AV-Vertrag:** ✅ Supabase bietet Standard-DPA (Data Processing Agreement)  
**Download:** https://supabase.com/legal/dpa  
**Speicherort:** eu-central-1 (Frankfurt)  
**Zertifizierungen:** ISO 27001, SOC 2 Type II  
**Sub-Prozessoren:** AWS (Frankfurt)

**TOMs (Technical and Organizational Measures):**
- Verschlüsselung at-rest (AES-256)
- Verschlüsselung in-transit (TLS 1.3)
- Row-Level Security (RLS) aktiviert
- Backup täglich (30 Tage Retention)

**Maßnahmen unsererseits:**
- Supabase-Projekt in **eu-central-1** erstellt
- RLS-Policies aktiviert (auch wenn Single-User, für V2 vorbereitet)
- Keine Daten außerhalb EU

### 3.2 OpenRouter (LLM-Gateway)

**Anbieter:** OpenRouter.ai, USA  
**Rolle:** Auftragsverarbeiter (vermittelt Zugang zu Anthropic, Google)  
**AV-Vertrag:** ⚠️ **Muss aktiv abgeschlossen werden**  
**Kontakt:** Über OpenRouter-Support DPA anfordern  
**Speicherung:** Laut OpenRouter-Policy: Prompts werden NICHT gespeichert (Zero Data Retention bei aktiviertem Privacy-Mode)

**Upstream-Prozessoren:**
- **Anthropic (Claude):** US-Firma, bietet DPA, speichert Prompts nur 30 Tage für Abuse-Prevention (dann Löschung)
- **Google (Gemini):** US-Firma, bietet DPA, speichert Prompts gemäß Cloud-Region-Konfiguration

**Risiko-Bewertung:**
- **Schrems II:** US-Auftragsverarbeiter sind problematisch seit EuGH-Urteil (2020)
- **Mitigation:**
  - OpenRouter-Privacy-Mode aktivieren (keine Prompt-Speicherung)
  - Anthropic/Google DPAs abschließen
  - In Datenschutzerklärung transparent kommunizieren
  - Alternative: EU-gehostete LLMs prüfen (z. B. Aleph Alpha, Mistral via Cloud-Anbieter in EU)

**V2-Option:** Migration auf EU-LLM-Provider (Mistral via Scaleway Paris, Aleph Alpha Frankfurt)

### 3.3 Stadia Maps (OSRM-Cloud-API)

**Anbieter:** Stadia Maps, USA (aber EU-Endpoints verfügbar)  
**Rolle:** Auftragsverarbeiter  
**AV-Vertrag:** ⚠️ Über Support anfragen  
**Speicherort:** EU-Region wählbar  
**Daten:** Nur Geo-Koordinaten (keine personenbezogenen Daten), aber: Venue-Adressen können indirekt auf Personen schließbar sein

**Mitigation:**
- Primär: OSRM lokal self-hosted (dann kein Drittanbieter)
- Fallback: Stadia Maps mit EU-Endpoint
- Nie Artist-Namen oder Kontakte in Routing-Requests (nur lat/lng)

### 3.4 Open-Meteo (Wetter-API)

**Anbieter:** Open-Meteo, Deutschland  
**Rolle:** Auftragsverarbeiter (faktisch nicht, da API komplett öffentlich ohne Account)  
**Daten:** Nur Geo-Koordinaten, keine personenbezogenen Daten  
**AV-Vertrag:** Nicht erforderlich (öffentliche API, keine User-Daten)

---

## 4. Technische & Organisatorische Maßnahmen (TOMs)

### 4.1 Zugangs-Kontrolle

| Maßnahme | Implementation |
|----------|---------------|
| **Authentifizierung** | Supabase Auth (JWT-basiert) |
| **Passwort-Policy** | Min. 12 Zeichen, Zahlen + Sonderzeichen (Supabase-Standard) |
| **2FA** | Optional aktivierbar (Supabase TOTP) |
| **Session-Timeout** | 7 Tage, dann Re-Login |
| **IP-Whitelisting (V2)** | Optional für Hetzner-Prod-Deployment |

### 4.2 Zugriffs-Kontrolle

| Maßnahme | Implementation |
|----------|---------------|
| **Row-Level Security (RLS)** | Supabase RLS-Policies (User sieht nur eigene Touren) |
| **Rollen-Konzept (V2)** | Admin, Tour-Manager, Read-Only (Crew) |
| **Audit-Log** | Alle Schreib-Operationen geloggt (User, Timestamp, Diff) |

### 4.3 Verschlüsselung

| Maßnahme | Implementation |
|----------|---------------|
| **In-Transit** | TLS 1.3 für alle HTTP-Verbindungen (Caddy Reverse-Proxy) |
| **At-Rest (DB)** | AES-256 (Supabase-Standard, AWS EBS-Encryption) |
| **At-Rest (Storage)** | AES-256 (Supabase Storage, AWS S3-Encryption) |
| **Backups** | Verschlüsselt via `pg_dump` + GPG (für lokale Backups) |

### 4.4 Pseudonymisierung & Anonymisierung

- **Audit-Logs:** User-IDs statt Namen (Pseudonymisierung)
- **LLM-Calls:** Keine Artist-Namen in Prompts wo nicht zwingend nötig (z. B. Geocoding: nur Stadt, nicht "Tour Blonde Chaya")
- **Retention:** Nach 3 Jahren werden Tour-Namen anonymisiert ("Tour-2026-05-#123"), aber Struktur-Daten bleiben für Statistik

### 4.5 Lösch-Konzept

| Trigger | Aktion | Umsetzung |
|---------|--------|-----------|
| **Tour-Ende + 3 Jahre** | Automatische Löschung | Cron-Job prüft täglich `tours` mit `end_date < NOW() - 3 years`, löscht kaskadierend |
| **User-Anfrage (Art. 17)** | Manuelle Löschung | Admin-Endpoint `/admin/delete-user-data/{user_id}`, löscht alle verknüpften Daten |
| **Account-Löschung** | Sofortige Löschung | Supabase Auth-Trigger → Cascade-Delete auf alle `user_id` FK |

### 4.6 Backup & Wiederherstellung

- **Supabase-Backups:** Täglich automatisch, 30 Tage Retention
- **Lokale Backups (Mac):** Nightly `pg_dump` + `git bundle` → `~/Backups/touring-client/`
- **Hetzner-Prod (V2):** Snapshot-Backups der Hetzner-VM (wöchentlich, 4 Wochen)

**Wiederherstellungszeit (RTO):** <4 Stunden (via Supabase-Restore oder lokales Backup)  
**Wiederherstellungspunkt (RPO):** <24 Stunden (tägliche Backups)

---

## 5. LLM-spezifische Datenschutz-Maßnahmen

### 5.1 Prompt-Engineering (Data Minimization)

**Prinzip:** Nur so viele personenbezogene Daten im Prompt wie absolut nötig.

**Beispiele:**

❌ **Schlecht:**
```
"Extrahiere aus diesem PDF alle Daten für die Tour von Blonde Chaya, gemanagt von Max Franke."
```

✅ **Gut:**
```
"Extrahiere aus diesem Venue-PDF: Miete, Tür-Deal, Curfew, Load-In-Zeit, Ansprechpartner (Name + E-Mail)."
```

### 5.2 Structured Output (Halluzinations-Reduktion)

- Alle Deal-Extractions nutzen JSON-Schema mit strikter Validierung
- Confidence-Score pro Feld → bei <0.8 wird Human-Review erzwungen
- Source-Snippet aus PDF mitloggen (Nachvollziehbarkeit)

### 5.3 Propose-then-Confirm (Datenschutz-by-Design)

- LLM schreibt NIE direkt in Datenbank
- Alle Änderungen gehen durch `ProposedChange`-Tabelle
- User muss explizit bestätigen
- Bei Ablehnung: Prompt + Response werden in `rejected_proposals` geloggt (für LLM-Fine-Tuning V2)

### 5.4 Kosten-Tracking & Anomalie-Detection

- Alle LLM-Calls in `llm_calls` Tabelle
- Alert bei ungewöhnlich hohen Token-Counts (möglicher Prompt-Injection-Angriff)
- Max. 100 LLM-Calls/User/Stunde (Rate-Limiting)

---

## 6. Betroffenenrechte (Art. 15–22 DSGVO)

| Recht | Umsetzung |
|-------|-----------|
| **Auskunft (Art. 15)** | User kann in UI alle eigenen Daten einsehen + als JSON exportieren (`GET /api/me/data-export`) |
| **Berichtigung (Art. 16)** | Alle Daten über UI editierbar, Audit-Log trackt Änderungen |
| **Löschung (Art. 17)** | "Account löschen"-Button in Settings → löscht kaskadierend alle Daten (unumkehrbar) |
| **Einschränkung (Art. 18)** | Account-Freeze möglich (Status `restricted`, Read-Only-Modus) |
| **Datenübertragbarkeit (Art. 20)** | JSON-Export aller Daten in strukturiertem Format |
| **Widerspruch (Art. 21)** | Für Art. 6 I lit. f (Audit-Logs): User kann Widerspruch einlegen → Logs werden pseudonymisiert |

**Fristen:** Auskunft/Löschung innerhalb 30 Tage (gesetzlich: "unverzüglich")

---

## 7. Verzeichnis von Verarbeitungstätigkeiten (Art. 30 DSGVO)

### Verarbeitungstätigkeit 1: Tour-Planung & -Management

**Verantwortlicher:** [Dein Name / New October]  
**Kontaktdaten:** [E-Mail, Adresse]  
**Zweck:** Planung und Organisation von Musik-Touren für Artists  
**Kategorien betroffener Personen:** Artists, Venue-Kontakte, Crew (V2)  
**Kategorien personenbezogener Daten:** Namen, E-Mail, Telefon, Adressen, Vertragsdaten (Gagen)  
**Empfänger:** Keine (Daten nur intern), außer:
  - Supabase (Hosting)
  - OpenRouter/Anthropic/Google (LLM-Verarbeitung)
  - Stadia Maps (Routing, nur Geo-Koordinaten)  
**Drittlandtransfer:** USA (Supabase-Parent, OpenRouter), aber: EU-Hosting bzw. Privacy-Mode  
**Löschfristen:** 3 Jahre nach Tour-Ende  
**TOMs:** Siehe Abschnitt 4

### Verarbeitungstätigkeit 2: LLM-gestützte Dokumenten-Extraktion

**Verantwortlicher:** [wie oben]  
**Zweck:** Automatische Extraktion von Venue-Daten aus PDFs  
**Kategorien betroffener Personen:** Venue-Ansprechpartner  
**Kategorien personenbezogener Daten:** Namen, E-Mail, Telefon (aus PDFs extrahiert)  
**Empfänger:** OpenRouter, Anthropic, Google (Auftragsverarbeiter)  
**Besonderheit:** LLM-Verarbeitung, daher zusätzliche TOMs (Prompt-Minimierung, Human-Review)  
**Drittlandtransfer:** USA (OpenRouter), aber: Zero Data Retention Policy aktiviert  
**Löschfristen:** PDF-Rohdaten nach Deal-Confirm, extrahierte Daten nach 3 Jahren  
**TOMs:** Structured Output, Confidence-Threshold, Human-in-the-Loop

---

## 8. Datenschutzerklärung (Template)

**Hinweis:** Vor Prod-Launch muss eine öffentliche Datenschutzerklärung verfügbar sein (Link im Footer).

**Inhalte (Pflicht nach Art. 13 DSGVO):**

1. **Name & Kontakt Verantwortlicher**
2. **Zweck der Verarbeitung** (siehe Abschnitt 2)
3. **Rechtsgrundlagen** (siehe Abschnitt 1)
4. **Empfänger / Auftragsverarbeiter** (siehe Abschnitt 3)
5. **Drittlandtransfer** (USA via OpenRouter/Supabase-Parent, aber EU-Hosting)
6. **Speicherdauer** (3 Jahre nach Tour-Ende)
7. **Betroffenenrechte** (siehe Abschnitt 6)
8. **Widerrufsrecht** (bei Einwilligung, hier nicht relevant da Art. 6 I lit. b)
9. **Beschwerderecht** (bei Aufsichtsbehörde, z. B. BfDI Deutschland)
10. **Automatisierte Entscheidungen** (LLM-Vorschläge, aber immer Human-in-the-Loop)

**Generator-Empfehlung:** https://www.datenschutz-generator.de/ (kostenlos, DSGVO-konform)

---

## 9. Datenschutz-Folgenabschätzung (DSFA, Art. 35 DSGVO)

**Erforderlich?** Vermutlich **NEIN**, da:
- Keine systematische umfangreiche Verarbeitung besonderer Kategorien (Art. 9)
- Keine systematische umfangreiche Überwachung
- Kein Profiling mit Rechtswirkung

**Aber:** LLM-Verarbeitung personenbezogener Daten ist neuartiges Risiko → **freiwillige Risiko-Bewertung** empfohlen.

**Risiken & Maßnahmen:**

| Risiko | Eintrittswahrscheinlichkeit | Schaden | Maßnahme |
|--------|---------------------------|---------|----------|
| **LLM halluziniert falsche Gagen** | Mittel | Hoch (finanzieller Schaden) | Confidence-Threshold + Human-Review |
| **Prompt-Injection-Angriff** | Niedrig | Mittel (Daten-Leak) | Input-Sanitization, Rate-Limiting |
| **Daten-Leak bei OpenRouter** | Sehr niedrig | Hoch | Privacy-Mode, keine sensiblen Daten in Prompts |
| **Versehentliche Secret-Commits** | Mittel | Mittel | Gitleaks Pre-Commit-Hook |

**Fazit:** Risiken durch TOMs auf akzeptables Niveau reduziert.

---

## 10. Meldepflicht Datenpannen (Art. 33/34 DSGVO)

**Bei Datenpanne (z. B. Hack, Daten-Leak):**

1. **72-Stunden-Frist:** Meldung an Aufsichtsbehörde (BfDI) innerhalb 72h nach Bekanntwerden
2. **Betroffenen-Benachrichtigung:** Wenn hohes Risiko für Betroffene (z. B. Gagen-Daten geleakt)
3. **Dokumentation:** Intern alle Pannen dokumentieren (auch wenn nicht meldepflichtig)

**Kontakt BfDI:** poststelle@bfdi.bund.de

---

## 11. Checkliste vor Prod-Launch

- [ ] Supabase DPA unterschrieben & archiviert
- [ ] OpenRouter DPA angefordert & unterschrieben
- [ ] Anthropic/Google DPA via OpenRouter bestätigt
- [ ] Stadia Maps DPA angefordert (falls Cloud-OSRM genutzt)
- [ ] Datenschutzerklärung im Footer verlinkt
- [ ] Impressum vorhanden (Pflicht nach TMG, aber kein DSGVO-Thema)
- [ ] Cookie-Banner (falls Tracking-Cookies, sonst: nicht erforderlich bei nur funktionalen Cookies)
- [ ] Verzeichnis von Verarbeitungstätigkeiten ausgefüllt & intern dokumentiert
- [ ] Lösch-Cron-Job (3 Jahre) getestet
- [ ] Account-Lösch-Funktion getestet (kaskadierendes Delete funktioniert)
- [ ] Data-Export-API getestet (JSON-Download funktioniert)
- [ ] Gitleaks Pre-Commit-Hook aktiviert
- [ ] Team-Schulung Datenschutz (falls mehr als ein Dev)

---

## 12. Weiterführende Ressourcen

- **DSGVO-Volltext:** https://dsgvo-gesetz.de/
- **BfDI (Bundesbeauftragter für Datenschutz):** https://www.bfdi.bund.de/
- **Orientierungshilfe KI & DSGVO:** https://www.bfdi.bund.de/SharedDocs/Downloads/DE/Konsultationsverfahren/KI-Orientierungshilfe.pdf
- **Schrems II & US-Transfers:** https://noyb.eu/en/privacy-shield-20
- **Supabase DPA:** https://supabase.com/legal/dpa
- **Datenschutz-Generator:** https://www.datenschutz-generator.de/

---

## 13. Änderungshistorie

| Datum | Änderung | Autor |
|-------|----------|-------|
| 2026-04-21 | Initial Draft | [Name] |

---

**Status:** 🚧 **Draft** — vor Prod-Launch Review durch Datenschutz-Beauftragten oder Anwalt empfohlen.

**Letzte Aktualisierung:** 2026-04-21
