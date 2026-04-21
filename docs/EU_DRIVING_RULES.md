# EU-Lenk- und Ruhezeiten (Regulation 561/2006) — Touring Client

Aktuelle Fassung inkl. Mai-2024-Update für Occasional/Charter Services. Diese Regeln sind **harte Constraints** im Solver.

---

## Rechtsgrundlage

**EU-Verordnung 561/2006** gilt für:
- Güterverkehr mit Fahrzeugen >3,5 t zulässigem Gesamtgewicht
- Personenverkehr mit Fahrzeugen für >9 Personen (inkl. Fahrer)

**Für Touring relevant:**
- **Sprinter mit 9 Sitzplätzen (8 Passagiere + 1 Fahrer):** Grenzfall, meist NICHT tachographpflichtig
- **Nightliner (12–18 Sitzplätze):** ✅ DEFINITIV tachographpflichtig
- **Equipment-LKW (>3,5 t):** ✅ DEFINITIV tachographpflichtig

**Strafe bei Verstoß:** Bis zu €30.000 (DE), Fahrtverbot, Führerscheinentzug

---

## 1. Tägliche Lenkzeit

### Regel 1.1: Maximum 9 Stunden pro Tag

**Default:** Max. **9 Stunden Lenkzeit** pro Tag (= 24-Stunden-Zeitraum ab Ende der letzten Ruhezeit)

**Ausnahme:** **2× pro Woche** darf auf **10 Stunden** verlängert werden.

**Wichtig:** "Pro Woche" = Montag 00:00 bis Sonntag 24:00 (Kalenderwoche).

**Beispiel:**
```
Mo: 9h ✅
Di: 10h ✅ (1. Verlängerung)
Mi: 9h ✅
Do: 10h ✅ (2. Verlängerung)
Fr: 9h ✅
Sa: 9h ✅ (nicht mehr verlängerbar diese Woche)
```

**Im Solver:**
```python
# Constraint
for day in tour_days:
    driving_time[day] <= 9 * 60  # 9h in Minuten
    
    # Optional: 2× pro Woche 10h
    extended_days = count_extended_days_this_week(day)
    if extended_days < 2:
        driving_time[day] <= 10 * 60  # Erlaubt, aber zählt gegen Limit
```

---

## 2. Wöchentliche Lenkzeit

### Regel 2.1: Maximum 56 Stunden pro Woche

**Pro Kalenderwoche:** Max. **56 Stunden** Lenkzeit.

### Regel 2.2: Maximum 90 Stunden in 2 aufeinanderfolgenden Wochen

**Über 14 Tage:** Max. **90 Stunden** Lenkzeit.

**Beispiel:**
```
Woche 1: 56h ✅
Woche 2: 34h ✅ (gesamt 90h)
Woche 3: 56h ✅ (neue 14-Tage-Periode mit Woche 2: 34+56=90h)
```

**Im Solver:**
```python
for week in tour_weeks:
    sum(driving_time[day] for day in week) <= 56 * 60
    
for two_week_period in tour_two_week_periods:
    sum(driving_time[day] for day in two_week_period) <= 90 * 60
```

---

## 3. Pausen

### Regel 3.1: Nach 4,5 Stunden → 45-Minuten-Pause

**Spätestens nach 4,5 Stunden Fahrt** muss eine **ununterbrochene Pause von 45 Minuten** eingelegt werden.

**Alternative (Split-Pause):**
- **15 Minuten** Pause + später **30 Minuten** Pause = gesamt 45 Minuten

**Wichtig:** Die Reihenfolge ist egal (30+15 oder 15+30), aber beide müssen innerhalb der 4,5h erfolgen.

**Beispiel:**
```
08:00 - 10:30  2,5h Fahrt
10:30 - 10:45  15 min Pause ✅
10:45 - 13:00  2h 15min Fahrt (gesamt 4,75h seit Start)
13:00 - 13:30  30 min Pause ✅
→ Regel erfüllt (15+30=45 min innerhalb 4,5h)
```

**Im Solver:**
```python
# Vereinfachung: Pausenzeit wird zu Fahrtzeit addiert
# Real: Bei jeder Fahrtstrecke >270 min → +45 min Pause
for leg in tour_legs:
    if leg.driving_time > 270:  # 4,5h
        leg.total_time = leg.driving_time + 45
```

---

## 4. Tägliche Ruhezeiten

### Regel 4.1: Standard — 11 Stunden

**Nach jedem Tag:** Mindestens **11 Stunden ununterbrochene Ruhezeit**.

**Split-Option (nur bei Fahrerwechsel):**
- **3 Stunden** + **9 Stunden** = gesamt 12 Stunden

**Wichtig:** Split-Ruhe ist nur erlaubt bei **mehreren Fahrern** (z. B. Double-Driver-Nightliner).

### Regel 4.2: Reduzierte Ruhezeit — 9 Stunden

**Maximal 3× pro Woche** darf die Ruhezeit auf **9 Stunden** reduziert werden.

**Beispiel:**
```
Mo: 11h Ruhe ✅
Di: 9h Ruhe ✅ (1. Reduzierung)
Mi: 11h Ruhe ✅
Do: 9h Ruhe ✅ (2. Reduzierung)
Fr: 9h Ruhe ✅ (3. Reduzierung)
Sa: 11h Ruhe ✅ (nicht mehr reduzierbar diese Woche)
```

**Im Solver:**
```python
for day in tour_days:
    rest_time[day] >= 11 * 60  # Default
    
    # Optional: 3× pro Woche 9h
    reduced_days_this_week = count_reduced_rest_days(day)
    if reduced_days_this_week < 3:
        rest_time[day] >= 9 * 60  # Erlaubt
```

---

## 5. Wöchentliche Ruhezeiten (KRITISCH für Tour-Planung!)

### Regel 5.1: Standard — 45 Stunden

**Nach 6 Arbeitstagen** muss eine **ununterbrochene Ruhezeit von 45 Stunden** erfolgen.

### Regel 5.2: Reduzierte wöchentliche Ruhe — 24 Stunden

**Einmal in 2 aufeinanderfolgenden Wochen** darf die Ruhezeit auf **24 Stunden** reduziert werden.

**ABER:** Die fehlenden **21 Stunden** müssen **innerhalb der nächsten 3 Wochen nachgeholt** werden (als Block an eine andere Ruhezeit angehängt).

**Beispiel:**
```
Woche 1: 45h Ruhe (Freitag-Abend bis Sonntag-Morgen) ✅
Woche 2: 24h Ruhe (Samstag-Abend bis Sonntag-Abend) ✅ (Schuld: 21h)
Woche 3: 45h + 21h = 66h Ruhe ✅ (Schuld abbezahlt)
```

### Regel 5.3: Ruhezeit NICHT im Fahrzeug (KRITISCH!)

**Seit 2020 gesetzlich vorgeschrieben (EU-Richtlinie 2020/1057):**

Regelmäßige wöchentliche Ruhezeiten (45h) **DÜRFEN NICHT IM FAHRZEUG** verbracht werden.

**Ausnahme:** Reduzierte wöchentliche Ruhe (24h) **darf im Nightliner** stattfinden.

**Konsequenz für Nightliner-Tours:**
- Nach **6 Tagen** muss ein **Hotel-Off-Day** eingeplant werden (min. 45h)
- Oder: Reduzierte Ruhe (24h im Nightliner), aber spätestens nach 12 Tagen → Hotel (45h)

**Im Solver:**
```python
for week_start in tour_weeks:
    days_since_last_weekly_rest = count_days_since_last_rest(week_start)
    
    if days_since_last_weekly_rest >= 6:
        # Erzwinge Hotel-Off-Day (45h Ruhe, NICHT im Fahrzeug)
        schedule_hotel_off_day(week_start)
```

**Das ist der Grund, warum Nightliner-Tours trotzdem Hotels brauchen!**

---

## 6. Mai-2024-Update: Occasional/Charter Services (relevant für Band-Touring!)

**Quelle:** EU-Verordnung 2024/1006 (Mai 2024)

### Was sind "Occasional Services"?

Gelegenheitsverkehr, z. B.:
- **Bandbusse für Touren** (keine Linienverkehr)
- Reisebusse für Gruppenreisen

**Bedingungen:**
1. Mindestens **2 Tage** Dauer
2. Reise **überschreitet mindestens eine Grenze**
3. Aufenthalt im Zielland **>24 Stunden**

**→ Fast alle internationalen Band-Touren (DACH) fallen darunter!**

### Neue Regeln ab Mai 2024:

#### 6.1: Verlängerte Pause-Optionen

**Alte Regel:** 45 min Pause nach 4,5h  
**Neu:** Bei Occasional Services können die **zwei Split-Pausen flexibler** gesetzt werden:
- **15 min + 30 min** (wie bisher)
- **ODER: 20 min + 25 min**
- **ODER: 10 min + 35 min**

**Wichtig:** Muss innerhalb der 4,5h sein.

#### 6.2: Verlängerte Arbeitszyklen (12 Tage statt 6)

**Alte Regel:** Nach 6 Arbeitstagen → wöchentliche Ruhe (45h)  
**Neu:** Bei Occasional Services darf **bis zu 12 Tage ohne wöchentliche Ruhe** gefahren werden.

**ABER:**
1. Nach den 12 Tagen **muss** eine **reguläre wöchentliche Ruhe (45h)** folgen
2. Die 12-Tage-Regel gilt nur für **grenzüberschreitende Touren >24h im Zielland**

**Konsequenz für Solver:**
```python
if tour.is_occasional_service():  # Grenzüberschreitend + >2 Tage + >24h abroad
    max_days_without_weekly_rest = 12
else:
    max_days_without_weekly_rest = 6
```

**Praktisches Beispiel (15-Tage-Tour, DACH):**
```
Tag 1-6:   Shows (tägliche Ruhe 9-11h)
Tag 7-8:   Hotel-Off-Day (45h wöchentliche Ruhe) ← bei "normaler" Regel
Tag 9-14:  Shows
Tag 15:    Tour-Ende

Mit Mai-2024-Regel:
Tag 1-12:  Shows (keine wöchentliche Ruhe nötig!)
Tag 13-14: Hotel-Off-Day (45h) ← erst nach 12 Tagen
Tag 15:    Tour-Ende
```

**Vorteil:** Weniger Off-Days nötig bei längeren Touren.

#### 6.3: Verlängerte Duty-Cycle (15h statt 13h)

**Alte Regel:** Arbeitstag max. 13 Stunden (Lenkzeit + andere Tätigkeiten)  
**Neu:** Bei Touren **>8 Tage** darf der Arbeitstag auf **15 Stunden** verlängert werden.

**Wichtig:** Das betrifft **Gesamtarbeitszeit** (Lenkzeit + Load-In + Soundcheck + Show + Load-Out), nicht nur Lenkzeit.

**Im Solver:** Weniger relevant, da wir primär Lenkzeit tracken. Aber: Bei Planung von Load-In/Show-Zeit → +2h Puffer einplanen.

---

## 7. Double-Driver-Modus (2 Fahrer)

**Bei 2 Fahrern im Wechsel:**
- Lenkzeit **verdoppelt sich** (beide Fahrer dürfen jeweils 9h fahren → gesamt 18h möglich)
- Ruhezeiten gelten **pro Fahrer** (einer fährt, anderer ruht im Nightliner)

**Constraint im Solver:**
```python
if tour.has_double_driver:
    max_daily_driving_time = 18 * 60  # 2× 9h
else:
    max_daily_driving_time = 9 * 60
```

**Kosten-Trade-Off:**
- Double-Driver: Doppelte Fahrer-Kosten (Gehalt, Per-Diems)
- Single-Driver: Mehr Off-Days (Ruhezeiten) → weniger Shows möglich

**Empfehlung im Solver:** Als **Soft-Constraint** (Kosten-Optimierung).

---

## 8. Grenzwartezeiten & Carnet ATA (Schweiz)

**Nicht Teil der EU-561/2006, aber logistisch relevant:**

### Schweiz (Carnet ATA für Equipment)

**Was ist Carnet ATA?**
Zoll-Passierschein für temporären Import von Waren (z. B. Musikinstrumente, PA-Equipment).

**Aufwand:**
- Beantragung: 2–4 Wochen Vorlaufzeit
- Kosten: ~€200–500 (IHK-Gebühren)
- An Grenze: Zollabfertigung **30–60 Minuten** (manchmal länger bei Kontrolle)

**Im Solver:**
```python
if route.crosses_swiss_border and tour.has_equipment:
    # Addiere Wartezeit zur Fahrtzeit
    route.total_time += 45  # 45 min Puffer für Zollabfertigung
```

### UK (Post-Brexit, falls relevant V2+)

- Carnet ATA auch für UK nötig
- Wartezeiten: 60–120 Minuten an Grenze
- Visa für Crew (90-Tage-Regel)

---

## 9. Implementation im Solver (Pseudocode)

```python
class EU561Constraints:
    """EU-Lenk-/Ruhezeiten als OR-Tools-Constraints."""
    
    def __init__(self, tour: Tour, model: cp_model.CpModel):
        self.tour = tour
        self.model = model
    
    def add_daily_driving_time_constraints(self):
        """Max. 9h/Tag (2× 10h/Woche erlaubt)."""
        for day in self.tour.days:
            driving_time_today = sum_driving_time_on_day(day)
            
            # Default: 9h
            self.model.Add(driving_time_today <= 9 * 60)
            
            # Optional: 10h (max 2× pro Woche)
            extended_days_this_week = count_extended_in_week(day)
            if extended_days_this_week < 2:
                # Erlaubt, aber Solver entscheidet ob sinnvoll
                self.model.Add(driving_time_today <= 10 * 60)
    
    def add_weekly_rest_constraints(self):
        """Nach 6 Tagen (oder 12 bei Occasional) → 45h Ruhe im Hotel."""
        max_days = 12 if self.tour.is_occasional_service else 6
        
        for week_start in self.tour.weeks:
            days_since_last_rest = count_days_since_rest(week_start)
            
            if days_since_last_rest >= max_days:
                # Erzwinge Off-Day mit Hotel
                self.model.Add(has_hotel_off_day[week_start] == 1)
                self.model.Add(rest_duration[week_start] >= 45 * 60)
    
    def add_pause_constraints(self):
        """Nach 4,5h Fahrt → 45 min Pause."""
        for leg in self.tour.legs:
            if leg.driving_time > 270:  # 4,5h
                leg.total_time += 45  # Pause hinzufügen
```

---

## 10. Quellen & Weiterführende Ressourcen

- **EU-Verordnung 561/2006 (Volltext):** https://eur-lex.europa.eu/legal-content/DE/TXT/?uri=CELEX:32006R0561
- **Mai-2024-Update (2024/1006):** https://eur-lex.europa.eu/legal-content/DE/TXT/?uri=CELEX:32024R1006
- **EU-Kommission Guidance (Driving Times):** https://transport.ec.europa.eu/transport-modes/road/social-provisions/driving-time-and-rest-periods_en
- **BfDI (Deutschland): Tachograph-Pflicht:** https://www.bast.de/DE/Verkehrstechnik/Fachthemen/v2-tachograph/v2-tachograph.html
- **Schweiz: Carnet ATA (IHK):** https://www.ihk.de/carnet

---

## 11. Checkliste für Solver-Implementierung

- [ ] Tägliche Lenkzeit: Max. 9h (2×/Woche 10h)
- [ ] Wöchentliche Lenkzeit: Max. 56h
- [ ] 14-Tage-Lenkzeit: Max. 90h
- [ ] Pausen: 45 min nach 4,5h Fahrt
- [ ] Tägliche Ruhe: Min. 11h (3×/Woche 9h erlaubt)
- [ ] Wöchentliche Ruhe: Min. 45h nach 6 Tagen (bei Occasional: 12 Tage)
- [ ] **Hotel-Pflicht:** Wöchentliche Ruhe NICHT im Fahrzeug
- [ ] Double-Driver-Modus: 2× Lenkzeit
- [ ] Grenzwartezeiten: +45 min Schweiz, +60 min UK
- [ ] Occasional-Service-Erkennung: >2 Tage, grenzüberschreitend, >24h abroad

---

**Letzte Aktualisierung:** 2026-04-21 (inkl. Mai-2024-Update)  
**Disclaimer:** Diese Zusammenfassung ist keine Rechtsberatung. Bei Unsicherheit Anwalt oder Fahrschul-Experten konsultieren.
