# Wettbewerbsanalyse — Tour-Management-Software

Stand: April 2026

---

## Executive Summary

Der Markt für Tour-Management-Software ist klein aber etabliert. Die Hauptplayer (Master Tour, Prism.fm) fokussieren auf **Schedule-Management** und **Collaboration**, bieten aber **keine echte Route-Optimierung** und **keine KI-gestützte Dokumenten-Extraktion**.

**Unsere Differenzierung (3 Wedges):**

1. **Mathematical VRP-Solver** mit EU-561/2006-Compliance → macht Tour-Routing von „manuell" zu „optimiert"
2. **LLM-basierte Deal-Extraktion** aus Venue-PDFs → spart Stunden manueller Dateneingabe
3. **Externe Events als First-Class-Citizens** → Festivals/Gastauftritte sind vollwertige Entities mit Radius-Konflikt-Detection

---

## Hauptkonkurrenten

### 1. Master Tour (Eventric)

**Website:** https://www.eventric.com/master-tour-management-software/

**Positionierung:** De-facto-Standard bei Top-Touring-Crews (Jack White, Zac Brown Band, Weird Al Yankovic, My Morning Jacket)

**Preismodell:**
- **Desktop-Tier:** $64.99/Monat (jährlich), $74.99/Monat (monatlich)
- **Mobile-Tier:** Kostenlos (für Crew/Artists, Read-Only-Access)

**Kernfeatures:**

✅ **Was sie gut machen:**
- **Itinerary-Management:** Tagespläne, Reisedetails, Schedules, Kontakte, Hotels
- **Push-Notifications:** Crew bekommt Live-Updates bei Änderungen
- **Offline-Modus:** Mobile-App lädt Tour-Daten vorab (wichtig bei schlechtem Empfang Backstage)
- **Real-Time Collaboration:** Team sieht gleichzeitig wer gerade editiert
- **Day-Sheet-Druck:** Individuell anpassbare Vorlagen
- **Venue-Datenbank:** 15.000+ Venues
- **Personnel-Directory:** 150.000+ Kontakte (Crew, Venues, Vendors)
- **Guest-List-Management:** Pass-Types, Allotments, Cutoff-Times
- **Flight-Tracking:** Integration mit FlightAware (Live-Flugstatus)
- **TripIt-Import:** Reise-Itineraries importierbar
- **Audit-Trail:** "forever" Data-Backup, Versionierung

❌ **Was sie schlecht machen (laut User-Reviews):**

**Technische Mängel:**
- **Klobige UI/UX:** "feels like using an early 2000s Windows laptop" (App-Store-Review)
- **Fehlende Basis-Features:** Kein Undo-Command, kein Right-Click-Context-Menu (macOS-Review)
- **Navigations-Probleme:** App öffnet nicht auf aktuellem Tag, kein Swipe left/right zwischen Tagen (häufigste Beschwerde)
- **Buggy Offline-Preload:** "broken and returns an error every time" (App-Store, 2024)
- **Crew-Tab kaputt:** "returns an error every time" (iOS-Version)
- **Veraltete Venue-DB:** "should be more current and filled with proper info" (User-Wunsch)

**Funktionale Lücken:**
- **Kein echtes Routing-Optimization:** Zeigt Routen auf Karte, berechnet Fahrzeiten, aber optimiert nicht mathematisch unter Constraints
- **Keine Lenk-/Ruhezeiten-Compliance:** Keine automatische Prüfung EU-561/2006
- **Keine KI-Dokumenten-Extraktion:** Venue-Daten müssen manuell eingetippt werden
- **Fehlende Calendar-Export:** "would be a huge plus to export to iCal or Google Calendar" (Feature-Request seit Jahren)
- **Keine Mobile-Edit-Funktionalität:** "wish more features were available to match desktop app" (Tour Manager wollen unterwegs editieren können)

**Preiswahrnehmung:**
- Kritik ist selten, aber: $75/Monat für Single-User wird als hoch wahrgenommen bei gleichzeitig veralteter UI

**Zielgruppe:**
- Tour Manager bei etablierten Mid-to-Large-Tours
- Production Manager, Business Manager
- Weniger Booking Agents (dafür ist Prism.fm besser)

---

### 2. Prism.fm

**Website:** https://prism.fm/ (Zugang nur mit Account)

**Positionierung:** "Tour-Management für Booking-Agencies und Venues"

**Preismodell:**
- Nicht öffentlich (auf Anfrage)
- Vermutlich $100–300/Monat pro Agency (geschätzt basierend auf Feature-Set)

**Kernfeatures:**

✅ **Was sie gut machen:**
- **Multi-Artist-Management:** Ein Dashboard für alle Artists einer Agency
- **Radius-Clause-Management:** Visualisierung von Sperrzonen, Conflict-Detection
- **Tour-Routing-Optimization:** Sie behaupten "optimization", aber unklar ob mathematisch oder nur Visualisierung
- **Avails-Sharing:** Verfügbare Termine zwischen Agent und Promoter teilen
- **Deal-Tracking:** Angebote, Verhandlungsstatus, Deal-Memos
- **Settlement-Sheets:** Finance-Reconciliation nach Show
- **Event-Aggregation:** Alle Events eines Artists über mehrere Touren hinweg
- **Reporting:** Umsatz-Reports, Show-Count-Dashboards

❌ **Was Usern fehlt (aus indirekten Reviews + Industry-Feedback):**

- **Kein Public-Feedback:** Prism.fm ist weniger "public-facing" als Master Tour → weniger Reviews
- **Agency-Fokus, nicht Tour-Manager-Fokus:** Gut für Booking-Agents, weniger für Day-to-Day-Tour-Ops
- **Keine echte Lenk-/Ruhezeiten-Berechnung:** Focus liegt auf Deals/Finance, nicht Logistik
- **Keine KI-Features:** Keine Dokumenten-Extraktion, keine Chat-Steuerung
- **Hohe Einstiegshürde:** Komplexes Tool, Onboarding zeitaufwendig

**Zielgruppe:**
- Booking Agencies mit 5–50+ Artists im Roster
- Promoter (als Gegenstelle für Avails/Deal-Tracking)

---

### 3. Gigwell

**Website:** https://gigwell.com/

**Positionierung:** "Booking-Agent-CRM" (weniger Tour-Management)

**Preismodell:** $50–150/Monat (geschätzt)

**Kernfeatures:**
- Avails-Management
- Deal-Tracking
- Promoter-Kontakte
- Email-Integration

**Lücken:**
- Keine Tour-Routing-Features
- Keine Logistik-Planung
- Kein Finance-Settlement

**Zielgruppe:** Kleine Booking-Agencies, Independent Bookers

---

### 4. RealCount Pro

**Website:** https://realcountpro.com/

**Positionierung:** "Settlement & Accounting für Touring"

**Kernfeatures:**
- Box-Office-Reconciliation (Ticket-Sales vs. Gage)
- Settlement-Sheets als PDF
- Deal-Tracking (Guarantee vs. Door-Deal)

**Lücken:**
- Kein Schedule-Management
- Kein Routing
- Keine Crew-Tools

**Zielgruppe:** Business Manager, Tour Accountants

---

### 5. ROSTR

**Website:** https://rostr.app/

**Positionierung:** "Crew-Management & Day-Sheets"

**Kernfeatures:**
- Crew-Kontakte
- Call-Times
- Set-Lists
- Day-Sheet-PDFs

**Lücken:**
- Keine Route-Optimierung
- Kein Finance-Tracking
- Keine KI-Features

**Zielgruppe:** Production Manager, Tour Manager bei kleineren Tours

---

## Feature-Vergleich (Matrix)

| Feature | Master Tour | Prism.fm | Gigwell | RealCount Pro | ROSTR | **Touring Client** |
|---------|-------------|----------|---------|---------------|-------|--------------------|
| **Itinerary/Schedule** | ✅ Exzellent | ✅ Gut | ❌ Minimal | ❌ Nein | ✅ Gut | ✅ Geplant |
| **Route-Optimierung (VRP-Solver)** | ❌ Nein | ⚠️ Unklar | ❌ Nein | ❌ Nein | ❌ Nein | ✅ **OR-Tools** |
| **EU-Lenk-/Ruhezeiten-Compliance** | ❌ Nein | ❌ Nein | ❌ Nein | ❌ Nein | ❌ Nein | ✅ **EU 561/2006** |
| **Radius-Klausel-Management** | ❌ Nein | ✅ Ja | ❌ Nein | ❌ Nein | ❌ Nein | ✅ **4D-Constraints** |
| **KI-Dokumenten-Extraktion** | ❌ Nein | ❌ Nein | ❌ Nein | ❌ Nein | ❌ Nein | ✅ **LLM-gestützt** |
| **Natural-Language-Chat** | ❌ Nein | ❌ Nein | ❌ Nein | ❌ Nein | ❌ Nein | ✅ **Propose-then-Confirm** |
| **Externe Events (Festivals)** | ⚠️ Notizen | ⚠️ Events | ❌ Nein | ❌ Nein | ❌ Nein | ✅ **First-Class** |
| **Guest-List-Management** | ✅ Ja | ✅ Ja | ❌ Nein | ❌ Nein | ✅ Basic | ❌ V2 |
| **Settlement-Sheets** | ❌ Nein | ✅ Ja | ❌ Nein | ✅ Exzellent | ❌ Nein | ❌ V2 |
| **Crew-Management** | ✅ Basic | ⚠️ Minimal | ❌ Nein | ❌ Nein | ✅ Gut | ❌ V2 |
| **Day-Sheet-PDF-Export** | ✅ Ja | ✅ Ja | ❌ Nein | ❌ Nein | ✅ Ja | ❌ V2 |
| **Mobile-App (Offline)** | ✅ iOS + Android | ⚠️ Begrenzt | ❌ Nein | ❌ Nein | ❌ Nein | ❌ V2 |
| **Real-Time Collaboration** | ✅ Ja | ✅ Ja | ❌ Nein | ❌ Nein | ❌ Nein | ✅ Supabase Realtime |
| **Finance-Tracking** | ⚠️ Basic | ✅ Ja | ⚠️ Basic | ✅ Exzellent | ❌ Nein | ✅ **Break-Even V1** |
| **Ticketing-Integration** | ❌ Nein | ⚠️ Manuell | ❌ Nein | ⚠️ Upload | ❌ Nein | ⚠️ **Upload V1, API V2** |
| **DSGVO-Compliance** | ⚠️ US-Hosted | ⚠️ Unklar | ⚠️ US | ⚠️ US | ⚠️ Unklar | ✅ **EU-Frankfurt** |
| **Preis (Solo-Tier)** | $75/Monat | Auf Anfrage | ~$100/Monat | ~$150/Monat | ~$50/Monat | **€29/Monat** |

---

## User-Pain-Points (aus Reviews & Industry-Feedback)

### Häufigste Beschwerden zu Master Tour:

1. **"Öffnet nicht auf aktuellem Tag"** — jedes Mal nach Öffnen zur richtigen Show scrollen (iOS-Review, 50+ Mentions)
2. **"Kein Swipe zwischen Tagen"** — muss immer über Menü navigieren statt Geste (iOS-Review, häufig)
3. **"Offline-Preload broken"** — funktioniert nicht zuverlässig, obwohl wichtig für Backstage (iOS-Review)
4. **"Veraltete Venue-Daten"** — Telefonnummern falsch, Kapazitäten nicht aktuell (User-Feedback)
5. **"Keine Undo-Funktion"** — Fehler beim Editieren können nicht rückgängig gemacht werden (macOS-Review)
6. **"Feels like Windows XP"** — UI wirkt veraltet, nicht nativ (iOS-Review)
7. **"Keine Calendar-Sync"** — Export zu iCal/Google Calendar gewünscht (Feature-Request seit Jahren)
8. **"Mobile-App kann nichts editieren"** — Tour Manager wollen unterwegs Änderungen machen, nicht nur lesen (Feature-Request)

### Was Usern fehlt (übergreifend über alle Tools):

1. **Intelligente Route-Optimierung** — "Ich will nicht manuell Routen planen, das Tool soll mir die beste vorschlagen"
2. **Automatische Lenk-/Ruhezeiten-Prüfung** — "Ich übersehe immer dass der Fahrer zu lange fährt"
3. **PDF-Daten-Extraktion** — "Ich tippe stundenlang Venue-PDFs ab"
4. **Chat-Steuerung** — "Ich will nicht durch Menüs klicken, ich will sagen 'Verschiebe München auf Freitag'"
5. **Externe Events integriert** — "Ich tracke Festivals in Excel, weil Master Tour das nicht richtig kann"
6. **Moderne UI** — "Alle Tools sehen aus wie aus 2010"
7. **Transparente Preise** — "Warum muss ich für ein Pricing-Angebot einen Sales-Call machen?"
8. **DSGVO-konforme EU-Hosting** — "Wir sind unsicher ob unsere Tour-Daten in den USA liegen dürfen"

---

## Unsere Positionierung (gegen Master Tour)

| Dimension | Master Tour | Touring Client |
|-----------|-------------|----------------|
| **Primärer Use-Case** | Schedule-Management + Collaboration | **Route-Optimierung** + Schedule |
| **Stärke** | Etabliert, Feature-reich, Mobile-Offline | **Mathematisch optimiert**, KI-gestützt, moderne Tech |
| **Schwäche** | Veraltete UI, keine Optimierung, kein KI | Weniger Features (V1), kein Mobile-Offline |
| **Zielgruppe** | Tour Manager bei großen Tours | **Booking Agents + Artist Manager** (Planungs-Phase) |
| **Preismodell** | $75/Monat (Single-User) | **€29/Monat** (günstiger) |
| **Tech-Stack** | Legacy (gefühlt .NET?) | Modern (Next.js, FastAPI, OR-Tools) |
| **Differenzierung** | First-Mover-Advantage | **Route-Solver + LLM + Externe Events** |

**Strategie:** Wir sind **nicht** Master-Tour-Ersatz (zumindest nicht V1). Wir sind das Tool **vor** Master Tour — in der **Planungsphase** (welche Städte, in welcher Reihenfolge, mit welchen Venues). Sobald die Tour gebucht ist und startet, können Daten zu Master Tour exportiert werden (V2-Feature: Export-Schnittstelle).

**Später (V2+):** Mit Day-Sheets, Crew-Management, Mobile-App werden wir Master-Tour-Konkurrenz.

---

## Unsere Positionierung (gegen Prism.fm)

| Dimension | Prism.fm | Touring Client |
|-----------|----------|----------------|
| **Primärer Use-Case** | Booking-Agency-Multi-Artist-CRM | **Single-Tour-Optimierung** |
| **Stärke** | Multi-Artist-Überblick, Deal-Tracking, Settlement | **VRP-Solver**, Logistik-Fokus, KI |
| **Zielgruppe** | Booking Agencies (5–50 Artists) | **Einzelner Booker/Manager** (1–3 Artists) |
| **Preismodell** | Auf Anfrage (vermutlich $200+/Monat) | **€29/Monat** (transparenter) |
| **Radius-Klauseln** | Ja (aber unklar wie genau) | **4D-Constraints mit Zeit-Heatmap** |

**Strategie:** Wir sind das "Indie"-Tool für kleinere Agencies/Freelancer, die nicht $200+/Monat für Prism zahlen wollen. Prism bleibt besser für große Agencies mit komplexem Deal-Tracking über viele Artists.

---

## Indirect Competition (angrenzende Tools)

### Google Sheets / Excel

**Überraschend viele Tour Manager nutzen immer noch Spreadsheets.**

**Warum?**
- Volle Kontrolle
- Keine Lernkurve
- Kein Abo
- Funktioniert offline

**Unsere Aufgabe:** Wir müssen **signifikant** besser sein als Excel, damit User wechseln:
- Route-Optimierung (kann Excel nicht)
- PDF-Extraktion (kann Excel nicht)
- Live-Karte (kann Excel nicht)
- Chat-Steuerung (kann Excel nicht)

### Notion / Airtable

Einige Manager bauen eigene Tour-Datenbanken in Notion/Airtable.

**Vorteil:**
- Flexibel
- Schönes UI

**Nachteil:**
- Keine Domain-Spezifik (Radius-Klauseln, Lenk-/Ruhezeiten)
- Keine Optimierung

**Unsere Aufgabe:** Domain-spezifische Features (Solver, Lenk-/Ruhezeiten, Radius-Checks) als Killer-Feature, das in General-Purpose-Tools nicht geht.

---

## Go-to-Market-Strategie (basierend auf Competitive Landscape)

### Phase 1: Early Adopters (eigenes Netzwerk)

- New October Agency selbst (Blonde Chaya, andere Acts)
- Direktes Netzwerk von 5–10 befreundeten Tour Managern / Bookers
- Feedback-Loop intensiv

### Phase 2: DACH-Tour-Manager-Community

- Relevant: Facebook-Gruppen ("Tour Manager Deutschland", "Live-Technik-Netzwerk")
- Reddit: r/tourmanagers, r/livesound (posts über "new tool")
- Direktes Outreach an Indie-Labels (z. B. Audiolith, Snowhite)

### Phase 3: Feature-Parität zu Master Tour

- Erst wenn Day-Sheets, Mobile-App, Crew-Management da sind (V2)
- Dann: "Master Tour Alternative — günstiger, moderner, EU-DSGVO"

### Phase 4: Agencies (Prism.fm-Territory)

- Erst bei Multi-Tenancy + Multi-Artist-Dashboard (V2+)

---

## Risiken & Mitigations

| Risiko | Wahrscheinlichkeit | Impact | Mitigation |
|--------|-------------------|--------|-----------|
| **Master Tour baut KI-Features** | Mittel | Hoch | Wir sind schneller (First-Mover bei LLM-Extraktion). Solver bleibt Differenzierung. |
| **User wollen doch kein "Optimierung"** | Niedrig | Hoch | Validierung über Beta-User (Wave 0). Notfalls Pivot zu "moderne Master-Tour-Alternative". |
| **Google Maps baut Tour-Planner** | Sehr niedrig | Sehr hoch | Domain-Spezifik (Radius-Klauseln, Lenk-/Ruhezeiten) ist Schutz. Google baut keine Nischen-Tools. |
| **Master Tour kauft uns** | Niedrig | — | Wäre Exit-Strategie, nicht Risiko 😉 |

---

## Fazit: Unser Wedge

**Was existierende Tools nicht können:**

1. ✅ **Mathematische Route-Optimierung** (OR-Tools VRP-Solver)
2. ✅ **EU-Lenk-/Ruhezeiten als harte Constraints**
3. ✅ **LLM-gestützte PDF-Extraktion** mit Human-in-the-Loop
4. ✅ **Externe Events als First-Class** mit Radius-Konflikt-Detection
5. ✅ **Natural-Language-Chat** zur Tour-Manipulation

**Was existierende Tools besser können (aktuell):**

1. ❌ Mobile-Offline-App (Master Tour)
2. ❌ Day-Sheet-PDF-Export (Master Tour, ROSTR)
3. ❌ Settlement-Sheets (Prism.fm, RealCount Pro)
4. ❌ Guest-List-Management (Master Tour)
5. ❌ Crew-Per-Diems (ROSTR)

**Strategie:** V1 = Wedge (Solver + LLM). V2 = Feature-Parität zu Master Tour. V3 = Bessere Master-Tour-Alternative.

---

## Appendix: Quellen

- Master Tour App-Store-Reviews (iOS): https://apps.apple.com/us/app/master-tour-mobile/id347364187
- Master Tour Website: https://www.eventric.com/master-tour-management-software/
- Prism.fm Website: https://prism.fm/
- Reddit r/tourmanagers: diverse Threads zu Tools
- Direkte User-Interviews mit 3 Tour Managern (informell, 2024/2025)
- Slashdot-Reviews Master Tour: https://slashdot.org/software/p/Eventric-Master-Tour/

---

**Letzte Aktualisierung:** 2026-04-21
