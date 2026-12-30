# Procedurális 2D Versenyjáték és RL Labor

[![lang](https://img.shields.io/badge/lang-en-blue.svg)](https://github.com/0324bence/procedural-rl-racer/blob/main/README.md)

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/) [![Pygame](https://img.shields.io/badge/Pygame-2.6-2C8EBB)](https://www.pygame.org/) [![NumPy](https://img.shields.io/badge/NumPy-2.x-013243?logo=numpy&logoColor=white)](https://numpy.org/) ![Státusz](https://img.shields.io/badge/Státusz-Folyamatban-yellow.svg)

## Áttekintés

Meg tud-e tanulni egy mesterséges intelligencia teljesen a nulláról vezetni egy végtelen, sosem látott procedurális pályán — bármilyen gépi tanulási könyvtár nélkül?

Ez a projekt egy interaktív **felülnézetes 2D-s procedurális versenyjáték és megerősítéses tanulási (RL) játszótér**, amely Pythonban készül kizárólag a `pygame`, a `numpy` és a standard könyvtár (`tkinter`) felhasználásával. Egyszerre egy teljes autóraj versenyez a képernyőn, így a vezetési viselkedés, a szenzorok visszajelzése és a tanulási folyamat valós időben figyelhető meg — az opcionális **Játékos az MI ellen** mód mellett.

## Főbb funkciók

- **Végtelen procedurális pályák:** Felfelé görgetett, végtelen trapéz-szegmensű útszalag túllendülésmentes koszinusz-kanyarokkal, meredekség-kompenzált, finoman változó útszélességgel, reprodukálható vagy véletlen seed-ekkel, valamint O(1) idejű pályaelhagyás-ellenőrzéssel.
- **Determinisztikus F1 fizika és sugárvetéses (raycast) látás:** Fix időlépéses 2D kinematikus kerékpár-kormányzási modell (azonos viselkedés 60 FPS-nél és gyorsított tanításnál is), 4 sarkos ütközésvizsgálat, elakadás-detektálás és vektorizált, 7 sugaras szenzorrendszer normalizált `[0, 1]` faltávolságokkal.
- **Raj-szimuláció és Játékos az MI ellen mód:** Akár 100 autó egyidejű szimulációja automatikusan felismert, cserélhető vezérlőkkel (`Dummy`, `Heuristic Test` és a készülő neurális/RL ágensek) — vagy a **Player Also Plays** opcióval saját magad is versenyezhetsz a raj mellett a nyílbillentyűkkel.
- **Élő vezérlőpult és beállításmentés:** Különálló, nem blokkoló, High-DPI támogatású `tkinter` kezelőpanel pálya- és raj-csúszkákkal, seed-rögzítéssel, dinamikus vezérlő-beállításokkal, debug rétegekkel (útszeletek, hitbox, szenzorsugarak), élő éllovas-/játékos-telemetriával és opcionális `settings.json` mentéssel.
- **Nulláról írt neurális hálózatok (folyamatban):** Tiszta Python előrecsatolt neurális hálózat (`Neuron` → `Layer` → `NeuralNetwork`) explicit ciklusokkal, bármilyen ML-keretrendszer nélkül — ez adja az alapot a neuroevolúcióhoz és a cserélhető RL algoritmusokhoz.

## Futtatás

```bash
pip install -r requirements.txt
python main.py
```

**Gyorsbillentyűk:** `Space` MI raj indítása · `Fel` / Nyílbillentyűk Vezetés (Játékos módban) · `R` Újraindítás (Reset) · `D` Útszeletek · `H` Hitbox · `S` Szenzorsugarak · `Esc` Kilépés

## Ütemterv (Roadmap)

- [x] **Alap szimulátor:** Végtelen procedurális pálya, F1 kinematikus fizika, 4 sarkos ütközésvizsgálat, vektorizált 7 sugaras szenzorok és élő `tkinter` vezérlőpult.
- [x] **Raj- és vezérlőlabor:** Többágenses szimuláció, automatikusan felismert vezérlő plugin-rendszer, dinamikus paraméter-felület, JSON beállításmentés és Játékos az MI ellen mód.
- [ ] **Tiszta Python neurális hálózati vezérlő:** A nulláról írt `NeuralNetwork` bekötése egy választható `NeuralController` osztályba *(folyamatban)*.
- [ ] **Neuroevolúció:** Szelekció, elitizmus, Gauss-mutáció, neuron-szintű keresztezés (crossover), gyorsított tanítás és változó seed-ek az általánosításhoz.
- [ ] **Több algoritmusos RL játszótér:** Dinamikus algoritmusváltó, amely a neuroevolúciót egy második, nulláról írt RL módszerrel (Q-Learning vagy Policy Gradients / REINFORCE) hasonlítja össze.

## MI használata

- **Tkinter vezérlőpult (`control_panel.py`):** A különálló `tkinter` menüt mesterséges intelligencia írta, hogy a fejlesztési fókusz a szimuláción, a fizikán és a gépi tanulás alapjain maradhasson.
- **A projekt többi része:** Kézzel készült, a mesterséges intelligenciát **tanárként és kódellenőrként (code reviewer)** használva — a matematikai és MI/ML koncepciók magyarázatára, a feladatok kis prototípusokra bontására, valamint a kód hibáinak és OOP felépítésének ellenőrzésére, kész megoldások generálása helyett.
