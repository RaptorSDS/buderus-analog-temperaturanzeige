# Analoge Temperaturanzeige für Buderus Logamatic – Ersatzskalen 85C1

Ersatzskalen (60 × 35 mm) für preiswerte analoge Drehspul-Voltmeter der Bauform **85C1**, mit denen
Fühlertemperaturen einer Buderus-Heizungsregelung (Logamatic 3xxx und Nachfolger) direkt in °C angezeigt werden.

* **0–3-V-Instrument** (ZHFU 85C1): eine Kennlinie für **Kessel-, Vorlauf-, Rücklauf- und Brauchwassertemperatur**
* **0–5-V-Instrument** (Heschen 85C1): **Außentemperatur**

Zusätzlich sind die beiden Original-Voltskalen sauber nachgezeichnet, die vermessene Bogengeometrie liegt als CSV/JSON bei.

| Skala | Vorschau |
|---|---|
| 0–3 V, °C (Kessel/Vorlauf/Rücklauf/Brauchwasser) | ![](skalen/grad_0-3V_kessel_600dpi.png) |
| 0–5 V, °C (Außen) | ![](skalen/grad_0-5V_aussen_600dpi.png) |
| 0–3 V Original, neu gezeichnet | ![](skalen/volt_0-3V_600dpi.png) |
| 0–5 V Original, neu gezeichnet | ![](skalen/volt_0-5V_600dpi.png) |

## Inhalt

| Ordner | Inhalt |
|---|---|
| `skalen/` | Fertige Skalen als PDF (A4, druckfertig) und PNG (1200 und 600 dpi) |
| `daten/` | Bogenwerte je Instrument (`bogenwerte_*.csv`), Geometrie (`geometrie_*.json`), °C-Teilungen (`teilungen_grad.json`) |
| `scans/` | Original-Scans der beiden Skalenbleche (Außenkanten = 60 × 35 mm) |
| `tools/skalen.py` | Skript: Vermessung des Scans und Erzeugung aller Skalen |

## Spannungs-Kennlinien (Stützpunkte)

Die Spannungswerte stammen aus Messungen am Gerät. Werte zwischen den Stützpunkten werden monoton kubisch (PCHIP) interpoliert.

**0–3 V – Kessel, Vorlauf, Rücklauf, Brauchwasser**

| °C | 20 | 30 | 40 | 50 | 70 | 90 |
|---|---|---|---|---|---|---|
| U [V] | 2,47 | 2,28 | 2,09 | 1,83 | 1,35 | 0,96 |

**0–5 V – Außentemperatur**

| °C | −20 | −10 | 0 | 10 | 15 | 20 | 30 |
|---|---|---|---|---|---|---|---|
| U [V] | 4,55 | 4,30 | 3,97 | 3,57 | 3,35 | 3,06 | 2,43 |

Höhere Temperatur ergibt eine niedrigere Spannung, deshalb laufen die °C-Skalen von rechts (kalt) nach links (warm).

## Bogengeometrie (aus den Scans vermessen)

| Instrument | Drehpunkt von links [mm] | Drehpunkt unter Unterkante [mm] | Radius Bogen-Innenkante [mm] | Ausschlag gesamt [°] | °/V | max. Abweichung linear [°] |
|---|---:|---:|---:|---:|---:|---:|
| ZHFU 85C1, 0–3 V | 30.45 | 6.57 | 32.98 | 87.21 | 29.069 | 0.17 |
| Heschen 85C1, 0–5 V | 30.00 | 3.34 | 29.87 | 92.14 | 18.428 | 0.08 |

Beide Instrumente sind praktisch linear. Die Skalen werden deshalb über den linearen Fit gezeichnet und um die
im Scan gemessene Verdrehung (ca. 0,6°) gerade gerichtet. Der Zeigerdrehpunkt liegt horizontal mittig.
Winkel: vom Drehpunkt aus gegen die Senkrechte, positiv = nach rechts.

### Teilung 0–3 V (°C)

| °C | U [V] | Winkel [°] | Quelle |
|---:|---:|---:|---|
| 20 | 2.470 | 28.20 | Vorgabe |
| 25 | 2.375 | 25.43 | interpoliert |
| 30 | 2.280 | 22.67 | Vorgabe |
| 35 | 2.189 | 20.02 | interpoliert |
| 40 | 2.090 | 17.15 | Vorgabe |
| 45 | 1.964 | 13.48 | interpoliert |
| 50 | 1.830 | 9.59 | Vorgabe |
| 55 | 1.705 | 5.95 | interpoliert |
| 60 | 1.581 | 2.36 | interpoliert |
| 65 | 1.462 | -1.10 | interpoliert |
| 70 | 1.350 | -4.36 | Vorgabe |
| 75 | 1.247 | -7.36 | interpoliert |
| 80 | 1.150 | -10.18 | interpoliert |
| 85 | 1.056 | -12.92 | interpoliert |
| 90 | 0.960 | -15.70 | Vorgabe |

### Teilung 0–5 V (°C, Außen)

| °C | U [V] | Winkel [°] | Quelle |
|---:|---:|---:|---|
| -20 | 4.550 | 37.78 | Vorgabe |
| -15 | 4.429 | 35.55 | interpoliert |
| -10 | 4.300 | 33.17 | Vorgabe |
| -5 | 4.145 | 30.31 | interpoliert |
| 0 | 3.970 | 27.09 | Vorgabe |
| 5 | 3.777 | 23.54 | interpoliert |
| 10 | 3.570 | 19.72 | Vorgabe |
| 15 | 3.350 | 15.66 | Vorgabe |
| 20 | 3.060 | 10.32 | Vorgabe |
| 25 | 2.749 | 4.58 | interpoliert |
| 30 | 2.430 | -1.29 | Vorgabe |

## Drucken und Einbauen

1. PDF aus `skalen/` öffnen (z. B. Foxit oder Adobe Reader, nicht aus dem Browser) und mit **„Tatsächliche Größe“ / 100 %** drucken.
2. Mit dem **Kontrollmaß 50 mm** auf dem Blatt prüfen, ob maßstabsgetreu gedruckt wurde.
3. An der **Außenkante des Rahmens** ausschneiden. Die Ecken- und Mittenmarken helfen beim Schneiden und Zentrieren,
   die Fadenkreuze zeigen die Lage der beiden Befestigungsbohrungen.
4. Auf das Original-Skalenblech kleben.

## Selbst erzeugen

```
pip install numpy pillow
python3 tools/skalen.py
```

Neue Kennlinien oder Beschriftungen werden oben in `tools/skalen.py` in `SKALEN` eingetragen.

## Hinweis

Keine offizielle Buderus-Unterlage. Die Kennlinien gelten für die Schaltung des Autors; vor dem Einsatz an
der eigenen Anlage mit einem Multimeter nachprüfen. Herstellerbezeichnungen auf den Skalen stammen von den Original-Skalenblechen.

## Lizenz

* **Skript** (`tools/`): [PolyForm Noncommercial 1.0.0](LICENSE.md) – Nutzung und Weitergabe nur nicht-kommerziell
  und mit Nennung des Erstellers (`Required Notice` in [LICENSE.md](LICENSE.md) erhalten)
* **Skalen, Daten und Bilder** (`skalen/`, `daten/`, `scans/`): [CC BY-NC 4.0](LICENSE-CC-BY-NC-4.0.md) –
  Teilen und Bearbeiten mit Namensnennung erlaubt, **kommerzielle Nutzung und Verkauf verboten**,
  auch das Einstellen gegen Geld auf anderen Websites oder Plattformen.

Alle Skalen tragen eine **Mikroschrift** (ca. 0,45 mm Schrifthöhe) mit Urheber, Projekt-Link und Lizenzhinweis:
innen entlang des Skalenbogens und an der Oberkante. Mit einer Lupe ist sie lesbar.
