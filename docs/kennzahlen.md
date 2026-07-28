# Erweiterte Kennzahlen-Matrix: Verbrauchs-Klassifizierung & Eigenverbrauchsquote

Hier sind Ihre drei Klassifizierungs-Modelle direkt mit der **Eigenverbrauchsquote (EVQ)** verknüpft.
Diese Struktur zeigt Ihnen genau, wie sich Ihr Verhalten, Ihre Tarife und Ihre Grundlast auf die Nutzung Ihres Solarstroms auswirken.

---

## 1. Klassifizierung nach Aktivitätsphasen
Dieses Modell verknüpft Ihren Lebensrhythmus mit dem Sonnenlauf.
Das Ziel ist es, die EVQ (Eigenverbrauchsquote) in den Phasen mit 
hoher Solarstrahlung zu maximieren.

### 🌙 Nachtruhe (23:00 – 06:00 Uhr)
* **Eigenverbrauchsquote:** **0 %** (ohne Akku) | **Hoch** (mit Akku)
* **Bedeutung:** Es gibt keine direkte Solarstrahlung.
    Ohne Speicher ist Ihre EVQ hier null. Haben Sie einen Speicher, wird dieser entladen und erhöht die EVQ über die gesamte Nacht.

### ☕ Morgenroutine (06:00 – 09:00 Uhr)
* **Eigenverbrauchsquote:** **Gering bis Mittel**
* **Bedeutung:** Die PV-Erzeugung läuft gerade erst an, während Ihr Verbrauch durch Kaffeemaschine oder Dusche stark ansteigt.
    Hier übersteigt die Last oft die Solarleistung (Netzbezug nötig).

### 💻 Arbeitszeit / Mittagszeit (09:00 – 16:00 Uhr)
* **Eigenverbrauchsquote:** **Maximales Potenzial**
* **Bedeutung:** Die PV-Anlage läuft auf Hochtouren. Wer hier Großverbraucher (Waschmaschine, Spülmaschine, E-Auto) einschaltet,
    hebt die EVQ massiv an, da der Solarstrom direkt vor Ort verbraucht wird.

### 📺 Feierabend (16:00 – 22:00 Uhr)
* **Eigenverbrauchsquote:** **Sinkend**
* **Bedeutung:** Der Verbrauch im Haushalt steigt (Kochen, TV, Licht), während die Sonne untergeht.
    Ohne Akku sinkt die EVQ in diesen Stunden gegen null, während der Netzbezug drastisch zunimmt.

---

## 2. Klassifizierung nach Tarifzeiten
Dieses Modell ist entscheidend, wenn Sie zeitvariable (HT/NT) oder dynamische Stromtarife nutzen, um finanzielle Vorteile zu berechnen.

### ☀️ Hauptzeit (HT / Peak)
* **Eigenverbrauchsquote:** **Sehr relevant (Kostenbremse)**
* **Bedeutung:** Meistens deckt sich die teure Hauptzeit des Netzes mit den Sonnenstunden des Tages.
    Eine hohe EVQ in dieser Phase spart Ihnen das meiste Geld, da Sie den teuren Zukaufstrom direkt durch Gratis-Solarstrom ersetzen.

### 🌌 Nebentarifzeit (NT / Off-Peak)
* **Eigenverbrauchsquote:** **Sekundär**
* **Bedeutung:** Diese Zeiten liegen meistens nachts oder am Wochenende.
    Da nachts der Netzstrom ohnehin günstiger ist, ist eine niedrige direkte EVQ hier finanziell weniger schmerzhaft als in der Hauptzeit.

---

## 3. Klassifizierung nach Verbrauchsniveau
Dieses Modell trennt den permanenten Grundbedarf von gezielten Gerätenutzungen.

### 🔌 Grundlast-Stunden
* **Eigenverbrauchsquote:** **Konstant, aber limitiert**
* **Bedeutung:** Die Grundlast (Standby, Kühlschrank) läuft 24 Stunden durch.
    Tagsüber sorgt sie für eine solide "Sicherheits-EVQ", da diese Mindestmenge an Solarstrom immer abgenommen wird.
    Sie reicht aber nicht aus, um Überschüsse bei starker Sonne komplett zu nutzen.

### ⚖️ Normal-Stunden
* **Eigenverbrauchsquote:** **Stabil**
* **Bedeutung:** Typischer Alltag ohne extreme Großgeräte (z. B. Laptop, Licht, Radio).
    In diesen Stunden gleicht sich der Verbrauch gut mit einer durchschnittlichen PV-Leistung aus.

### ⚡ Spitzenlast-Stunden (Peaks)
* **Eigenverbrauchsquote:** **Entscheidender Hebel**
* **Bedeutung:** Stunden, in denen Herd, Waschmaschine oder Wärmepumpe gleichzeitig laufen.
  * *Peak im Sommer/Mittag:* Drückt die EVQ stark nach oben (perfekt!).
  * *Peak im Winter/Abend:* Schießt komplett am Solarstrom vorbei und verursacht reinen Netzbezug.

Zusatzquellen: hc_hwp1, hc_pico, hc_smet, hc_heat, hc_waga, apps_v2/hc_smet/analytics