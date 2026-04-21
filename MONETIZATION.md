# Monetarisierung — Touring Client

Dieses Dokument skizziert die Monetarisierungs-Strategie für den SaaS-Betrieb (V2+) sowie variable Kosten-Kalkulation für V1 (Single-User).

---

## Executive Summary

**V1-Status:** Single-User-Tool (kein Pricing, keine Bezahlfunktion)  
**V2-Ziel:** SaaS mit 3 Tiers (Solo, Agency, Pro)  
**Break-Even Solo-Tier:** ~€29/Monat (variable Kosten ~€5–10, Deckungsbeitrag ~€19–24)  
**Target-Markt:** 5.000+ Tour Manager / Booking Agents in DACH, davon 500–1.000 als Early Market erreichbar

---

## Pricing-Struktur (V2-Planung)

| Tier | Preis/Monat | Zielgruppe | Limits |
|------|-------------|-----------|--------|
| **Solo** | **€29** | Freelance Booker, Solo-Manager | 1 User, 3 aktive Touren, 500 LLM-Calls/Monat, 10k Routing-Requests |
| **Agency** | **€89** | Kleine Agencies (2–5 Artists) | 5 User, unbegrenzte Touren, 2.500 LLM-Calls, 50k Routing |
| **Pro** | **€199** | Große Agencies, Label-Booking | 15 User, Multi-Artist-Dashboard, 10k LLM-Calls, API-Access, Priority-Support |

**Jährliche Zahlung:** 15% Discount (z. B. Solo €29 → €24.65/Monat bei Jahreszahlung)

**Add-Ons (optional):**
- Extra LLM-Calls: €10/500 Calls
- Extra Routing-Requests: €5/10k Requests
- White-Label (Custom-Branding): €300/Monat (nur Pro)

---

## Variable Kosten pro User/Monat (Kalkulation)

### Basis-Annahmen (Solo-Tier, durchschnittlicher Power-User):

- 3 aktive Touren
- 500 LLM-Calls/Monat (Mix: 50% Haiku, 30% Sonnet, 15% Gemini Pro, 5% Gemini Flash)
- 10.000 Routing-Requests (Matrix-API + Route-API)
- 5 GB Supabase-Storage (PDFs)
- 50 GB Supabase-DB-Traffic

### Kosten-Breakdown:

#### 1. LLM-Kosten (via OpenRouter)

**Token-Annahmen pro Call:**
- Chat/Tour-Manipulation (Haiku): 500 Input + 200 Output Tokens
- Deal-Extraction (Gemini Pro): 50.000 Input + 2.000 Output Tokens (Long-Context-PDF)
- Finance-Validation (Sonnet): 1.000 Input + 500 Output Tokens
- Geocoding (Gemini Flash): 200 Input + 50 Output Tokens

**Verteilung (500 Calls/Monat):**
- 250× Haiku (50%) = 250 × (500 × $1 + 200 × $5) / 1M = **$0.375**
- 150× Sonnet (30%) = 150 × (1000 × $3 + 500 × $15) / 1M = **$1.575**
- 75× Gemini Pro (15%) = 75 × (50000 × $1.25 + 2000 × $10) / 1M = **$6.19**
- 25× Gemini Flash (5%) = 25 × (200 × $0.30 + 50 × $2.50) / 1M = **$0.004**

**Total LLM-Kosten/Monat:** ~**€7.50** (Umrechnung $8.14 → €7.50 bei 1.085 USD/EUR)

**Kritische Annahme:** Deal-Extractions (Gemini Pro Long-Context) sind der Haupt-Kostentreiber. Falls User mehr als 15 PDFs/Monat hochladen, steigen Kosten signifikant.

#### 2. Routing-Kosten (OSRM via Stadia Maps Cloud)

**Stadia Maps Pricing (Stand 2026):**
- Basic-Plan: $56/Monat für 200k Requests
- Cost per Request: $0.00028

**User-Verbrauch:**
- 10.000 Requests/Monat = $2.80

**Alternative (Self-Hosted OSRM):**
- Hetzner CX21 (2 vCPU, 4 GB RAM): €5.39/Monat
- Bei >20 User: Shared OSRM-Instanz → Cost pro User sinkt auf ~€0.25

**Annahme für Kalkulation:** Cloud-Fallback (~30% der User), Self-Host für restliche 70%  
**→ Durchschnitt:** ~**€1.50/User/Monat**

#### 3. Supabase-Kosten

**Supabase Pricing (Pro-Plan):**
- $25/Monat Basis + Usage-Based
- Inklusive: 8 GB DB, 100 GB Bandwidth, 100 GB Storage
- Danach: $0.125/GB DB, $0.09/GB Bandwidth, $0.021/GB Storage

**User-Verbrauch (Solo-Tier):**
- DB: ~500 MB (3 Touren, 50 Venues, 100 Shows, Dokumente-Metadata)
- Bandwidth: ~5 GB/Monat (API-Requests, Realtime)
- Storage: ~5 GB (PDFs, Backups)

**Bei 20 Solo-Tier-Usern:**
- DB: 10 GB (2 GB über Limit) → $0.25
- Bandwidth: 100 GB (im Limit)
- Storage: 100 GB (im Limit)
- **Total:** $25 + $0.25 = $25.25/Monat
- **Pro User:** $25.25 / 20 = **€1.16/User/Monat**

**Bei 100 Usern:** Skaleneffekt → ~**€0.50/User/Monat**

#### 4. Hetzner-Hosting (API, Redis, OSRM)

**Hetzner CX41:**
- 8 vCPU, 16 GB RAM, 160 GB SSD
- €15.30/Monat
- Kapazität: ~50–100 User (geschätzt)

**Pro User bei 50 Usern:** €15.30 / 50 = **€0.31/User/Monat**

#### 5. Sonstige Kosten

- **Monitoring (Sentry):** Free-Tier (bis 5k Errors/Monat) → €0
- **Backups (Hetzner Storage Box):** €3.81/Monat (1 TB) / 50 User = **€0.08/User/Monat**
- **Domain + TLS:** €12/Jahr / 50 User / 12 Monate = **€0.02/User/Monat**

---

### Total Variable Kosten pro User/Monat (Solo-Tier):

| Kostenart | Low-End (wenig Nutzung) | High-End (Power-User) | Durchschnitt |
|-----------|-------------------------|----------------------|--------------|
| **LLM** | €2 (200 Calls) | €15 (1000 Calls) | **€7.50** |
| **Routing** | €0.50 (Cloud 10%) | €2.80 (Cloud 100%) | **€1.50** |
| **Supabase** | €0.50 (Skaleneffekt) | €1.50 (Solo-User) | **€1.00** |
| **Hetzner** | €0.20 (100 User) | €0.50 (20 User) | **€0.30** |
| **Sonstige** | €0.10 | €0.10 | **€0.10** |
| **TOTAL** | **€3.30** | **€19.90** | **€10.40** |

**Deckungsbeitrag bei €29 Pricing:**
- Low-End-User: €25.70 (88% Marge)
- High-End-User: €9.10 (31% Marge)
- Durchschnitt: **€18.60 (64% Marge)**

---

## Break-Even-Analyse

### Fixkosten/Monat (V2-SaaS-Betrieb):

| Kostenpunkt | Monatlich |
|-------------|-----------|
| **Development (eigene Zeit)** | €0 (initial selbst gebaut) |
| **Supabase Pro-Plan** | €23 |
| **Hetzner CX41** | €15.30 |
| **Domain + E-Mail** | €1 |
| **Backup Storage** | €3.81 |
| **Stripe-Gebühren (Payment)** | Variable (2.9% + €0.25 pro Transaktion) |
| **Buchhaltung / Steuern** | €50 (Steuerberater anteilig) |
| **Marketing (initial)** | €100 (Social Ads, Community-Promo) |
| **TOTAL Fixkosten** | **€193** |

**Break-Even-Berechnung (Solo-Tier €29):**

Bei Deckungsbeitrag €18.60/User (Durchschnitt):
- Break-Even: €193 / €18.60 = **11 Paying-User**

**Bei Mix (5 Solo, 2 Agency, 1 Pro):**
- Solo: 5 × €18.60 = €93
- Agency: 2 × (€89 - €30 variable Kosten) = 2 × €59 = €118
- Pro: 1 × (€199 - €80 variable Kosten) = €119
- **Total:** €330 Deckungsbeitrag
- **→ Break-Even bei ~5 Solo + 2 Agency + 1 Pro**

---

## Markt-Sizing (DACH)

### Total Addressable Market (TAM):

- **Tour Manager in DACH:** ~2.000–3.000 (geschätzt, basierend auf Venues × durchschnittliche Touren)
- **Booking Agents in DACH:** ~1.000–1.500 (Labels, Agencies, Freelancer)
- **Artist Manager (die selbst touren):** ~1.500–2.000
- **TOTAL TAM:** ~**5.000 potenzielle User**

### Serviceable Available Market (SAM):

- User, die **aktiv digitale Tools** nutzen (nicht mehr Excel/Paper): ~60% = **3.000 User**
- Davon erreichbar über Social Media / Community: ~30% = **900 User**

### Serviceable Obtainable Market (SOM, Jahr 1):

- Early Adopters (eigenes Netzwerk): 10 User (kostenlos Beta)
- Paid Conversions (erste 6 Monate): 50 User (Mix: 40 Solo, 8 Agency, 2 Pro)
- **→ Jahr 1 Ziel: 50 Paying-User**

**Revenue-Projektion Jahr 1:**
- 40 Solo × €29 = €1.160
- 8 Agency × €89 = €712
- 2 Pro × €199 = €398
- **TOTAL: €2.270/Monat = €27.240/Jahr**

**Variable Kosten:** ~€520/Monat = €6.240/Jahr  
**Fixkosten:** ~€2.300/Jahr  
**→ Profit Jahr 1: €18.700** (bei 50 Usern)

---

## Pricing-Strategie & Positionierung

### Gegen Master Tour ($75/Monat):

**Unser Vorteil:**
- **€29 statt $75** → 60% günstiger
- Transparentes Pricing (kein "Contact Sales")
- Moderne UI, KI-Features

**Trade-Off:**
- Weniger Features (V1: kein Mobile, kein Day-Sheet-PDF)
- Weniger etabliert (kein Social Proof)

**Strategie:** "Master Tour für die Planungs-Phase" → später (V2) "bessere Master-Tour-Alternative"

### Gegen Prism.fm ($200+/Monat, geschätzt):

**Unser Vorteil:**
- Viel günstiger (€29 vs. $200)
- Solo-Booker-fokussiert (nicht Agency-CRM)

**Trade-Off:**
- Kein Multi-Artist-Dashboard (V1)
- Keine Settlement-Sheets (V1)

**Strategie:** "Indie-Tool für Freelancer und kleine Agencies"

---

## Wachstums-Strategie (3 Jahre)

### Jahr 1 (V1 → V1.5):
- **Ziel:** 50 Paying-User (40 Solo, 8 Agency, 2 Pro)
- **Marketing:** Eigenes Netzwerk, Reddit, Facebook-Gruppen
- **Revenue:** €27k/Jahr
- **Features:** V1-Core + Day-Sheet-Export + Crew-Basic

### Jahr 2 (V2.0):
- **Ziel:** 200 Paying-User (120 Solo, 60 Agency, 20 Pro)
- **Marketing:** Content-Marketing (Blog: "How to plan a tour"), Partnerships mit kleinen Labels
- **Revenue:** €150k/Jahr
- **Features:** Mobile-PWA, Settlement-Sheets, Multi-Tenancy

### Jahr 3 (V2.5):
- **Ziel:** 500 Paying-User (250 Solo, 180 Agency, 70 Pro)
- **Marketing:** Paid Ads (Google, Meta), Conference-Sponsoring (c/o pop, Reeperbahn Festival)
- **Revenue:** €450k/Jahr
- **Features:** Ticketing-API-Integration, White-Label für große Agencies

---

## Risiken & Mitigations

| Risiko | Wahrscheinlichkeit | Impact | Mitigation |
|--------|-------------------|--------|-----------|
| **LLM-Kosten explodieren** (User machen 5.000 Calls/Monat) | Mittel | Hoch | Hard-Limits pro Tier, Upgrade-Prompt bei 80% |
| **Master Tour kopiert KI-Features** | Niedrig | Mittel | Solver-Differenzierung bleibt, schneller sein (First-Mover) |
| **User zahlen nicht (Churn hoch)** | Mittel | Hoch | 14-Tage-Free-Trial, klare Value-Proposition, Onboarding-Support |
| **DACH-Markt zu klein** | Niedrig | Hoch | UK-Expansion (V3), aber: DACH allein reicht für €500k ARR |
| **Stripe/Payment-Probleme** | Niedrig | Mittel | Alternative: Paddle (Merchant of Record, einfacher für EU-Tax) |

---

## Payment-Setup (V2)

**Provider:** Stripe (oder Paddle für EU-Tax-Handling)  
**Flow:**
1. User wählt Tier (Solo/Agency/Pro)
2. 14-Tage-Free-Trial (keine Kreditkarte erforderlich)
3. Nach Trial: Payment-Method-Input
4. Subscription aktiv, monatliche/jährliche Abrechnung
5. Bei Zahlungsausfall: 7-Tage-Grace-Period, dann Account-Freeze (Read-Only)

**Steuern:**
- **Umsatzsteuer (DE):** 19% (bei B2C), Reverse-Charge bei B2B innerhalb EU
- **Stripe Tax:** Automatische Berechnung je nach User-Land

**Rechnungsstellung:**
- Automatisch via Stripe (PDF-Rechnung per E-Mail)

---

## V1-Kosten (Single-User, kein SaaS)

Da V1 nur du selbst nutzt:

**Monatliche Kosten:**
- Supabase Free-Tier: €0 (bis 500 MB DB, 2 GB Bandwidth, 1 GB Storage → reicht für Solo)
- Hetzner CX21 (für OSRM + API optional): €5.39 (oder lokal auf Mac → €0)
- OpenRouter-Credits: Pay-as-you-go, geschätzt **€5–15/Monat** je nach Nutzung
- **TOTAL V1-Kosten: €5–20/Monat**

**Bei intensiver Nutzung (50 Deal-Extractions/Monat):**
- 50 × Gemini Pro (50k Tokens Input, 2k Output) = 50 × $0.075 = **$3.75**
- 200 × Haiku (Chat) = 200 × $0.0012 = **$0.24**
- **TOTAL: ~$4/Monat = €3.70**

**→ V1-Betrieb ist extrem günstig bei Single-User.**

---

## Appendix: API-Kosten-Limits (Tabelle für User-UI)

| Tier | LLM-Calls/Monat | Routing-Requests/Monat | Storage | Geschätzter API-Cost (für uns) |
|------|-----------------|------------------------|---------|-------------------------------|
| **Solo** | 500 | 10.000 | 5 GB | €10 |
| **Agency** | 2.500 | 50.000 | 25 GB | €40 |
| **Pro** | 10.000 | 200.000 | 100 GB | €150 |

**User sieht in Dashboard:**
- "Du hast 347 / 500 LLM-Calls diesen Monat genutzt" (Progress-Bar)
- Bei 80%: "Fast am Limit – upgrade auf Agency oder warte bis nächsten Monat"
- Bei 100%: "Limit erreicht – LLM-Features pausiert bis [Datum]"

---

**Letzte Aktualisierung:** 2026-04-21  
**Status:** Draft (V2-Planung)
