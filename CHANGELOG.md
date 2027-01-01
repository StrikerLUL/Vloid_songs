# Was ist neu

Jede Version hat hier einen Abschnitt. Die App zeigt ihn einmal nach einem Update (Hilfe › Was ist neu).

## 1.17.0

Striker: „Die Lieder, die da rauskommen, sind immer noch schlecht.“ Diesmal wurde gemessen, warum: in Testsongs aller
großen Stile, Spur für Spur. Fünf Ursachen kamen heraus, jede hat jetzt eine Lösung mit eigenem Schalter.

**Die Instrumente spielten aneinander vorbei**

- Jedes Instrument hatte sein eigenes Takt-Muster und wusste nichts von den anderen. Jetzt kommen Bass, Klavier, Gitarre
  und Bläser aus einem fertigen Band-Groove, den Musiker für genau diese Besetzung geschrieben haben (27 Grooves aus der
  freien Sammlung von MMA, Musical MIDI Accompaniment). Die App nimmt den Groove, der zum Schlagzeug des Songs passt, und
  vom echten Schlagzeuger die Phrase, zu der die Band am besten spielt.
- Danach hören die Instrumente aufeinander: nur eines spielt schnelle Läufe, Flächen teilen sich die Töne des Akkords,
  einzelne verirrte Sechzehntel rücken auf den Schlag der Band. Liegt ein Ton einen Halbton neben einem anderen
  Instrument, weicht er aus: diese Reibungen sind in allen 13 Stilen um 53 bis 90 Prozent seltener.
- Schalter: Band › Lebendige Band › „Band wie aus einem Guss“.

**Die Band verstummte unter dem Gesang**

- Seit 1.9 machte die App der Stimme Platz, indem sie Töne löschte: 150 bis 1500 pro Song. Von der Gegenstimme blieben
  0 bis 8 Prozent übrig, Synths und Glocken spielten nur in den Gesangspausen, aus Akkorden fehlten Töne. Jetzt weicht
  ein Ton, der sich mit dem Gesang reibt, auf einen freien Platz im Akkord aus, und die Begleitung spielt leiser weiter.
  Es geht kein Ton mehr verloren, und die Reibung ist gleich groß oder kleiner. Refrains ohne gehaltenen Klang bekommen
  eine leise Fläche. Schalter: Band › Lebendige Band › „Band spielt unter dem Gesang weiter“.
- Der Bass spielte nur auf den Schlägen der Bassdrum. Jetzt spielt er Achtel, Synkopen oder Oktaven seines Stils und
  rastet dabei auf der Bassdrum ein. Schalter: „Bass mit eigenem Muster“.

**Refrains ohne roten Faden**

- Die Melodie suchte Ton für Ton den nächsten passenden; viele Refrains pendelten zwischen zwei, drei Tönen. Jetzt steht
  zuerst ein Motiv, zum Beispiel ein Sprung hinauf und in Stufen zurück. Es kehrt wieder und wandert mit den Akkorden.
  Schiefe Töne, die nicht zur Tonart gehören, sind seltener (City Pop: 3 statt 13 Prozent im Refrain). Schalter: Song ›
  Melodie und Akkorde › „Melodie aus einem Motiv“.

**Dumpf, zu leise, Refrain kaum größer als die Strophe**

- „Klangpolitur“ (Mix › Mix-Funktionen) gibt dumpfen Instrumenten leise Obertöne, füllt fehlende Höhen auf und begrenzt
  Spitzen vorausschauend. Bisher zog eine einzige Spitze den ganzen Song leiser, er verfehlte seine Ziel-Lautheit um bis
  zu 1 dB. Die Strophe tritt etwas zurück, dadurch ist der Refrain 1 dB deutlicher lauter als sie.

**Oberfläche**

- **Stil als Kachel:** In der einfachen Ansicht siehst du alle Stile auf einmal, mit Farbe, Tempo und ein paar Worten
  zum Klang, statt einer Klappliste.
- **Einstellung suchen:** In der Profi-Ansicht steht über den Einstellungen ein Suchfeld. „Hall“ oder „Atmer“ tippen,
  Treffer anklicken: Tab und Gruppe gehen auf, und die Stelle leuchtet kurz.
- Player und Fortschritt bleiben stehen, während du rechts durch die Einstellungen scrollst. Ohne Song steht dort, wie es
  losgeht, statt eines leeren Players. Auf dem Handy quetschen sich Überschriften und der große Knopf nicht mehr.

Alte Songs aus dem Verlauf klingen beim Wieder-Öffnen wie damals. Im Hör-Duell lassen sich alle fünf Neuerungen blind
vergleichen.

## 1.16.0

Diesmal geht es um Dinge, die still kaputt waren, um Zeit und um den Refrain. Grundlage war das Protokoll von
Strikers PC: Surge XT und Airwindows luden seit dem 16.10. bei keinem einzigen Song, der Hör-Check lief nie, und ein
Viertel der Zeit jedes Songs ging für Off-Vocal und A-cappella drauf. Jede Neuerung hat einen Schalter.

**Surge XT und Airwindows laden wirklich**

- Der Grund (auf Strikers PC nachgestellt): pedalboard nimmt unter Windows nur die Datei im VST3-Ordner an
  (`…\Contents\x86_64-win\Surge XT.vst3`), nicht den Ordner selbst. Bis 1.15 bekam es den Ordner und meldete
  „Unable to scan plugin“; der Mix lief ohne Airwindows, die Synths spielten die eigenen Klänge statt Surge XT. Jetzt
  bekommt es die Datei, für Mix, Surge-Klänge und den Editor.
- **Hilfe › System prüfen** lädt beide wirklich (in einem eigenen Prozess, ein Absturz hält die App nicht an) und nennt
  die Ursache, wenn es nicht geht: fehlende Programmdatei, unvollständiger Download, kein 64-Bit, fehlende DLLs mit
  dem Paket, das sie bringt (z. B. Visual C++ Redistributable), Windows-Fehlercode, „aus dem Internet“ blockiert.
- Wichtig: Das Hör-Duell vom 31.10. („Airwindows-Bandmaschine: gleich“) galt nicht, Airwindows lud damals nie.

**Ausfälle siehst du jetzt**

- Fällt ein Baustein aus (Airwindows, Surge XT, Hör-Check, Support-Stimme), steht unter dem Player eine gelbe Zeile
  „… geht gerade nicht“ mit dem Grund, seit wann und bei wie vielen Songs, und ein Knopf, der hilft: **Neu
  einrichten** oder **Ausschalten**. Geht er wieder, verschwindet die Zeile. Dieselben Zeilen stehen in System
  prüfen. Schalter: Pfade & App › App › „Zeigen, wenn ein Baustein ausfällt“.
- Die Warnung „Run_support_model.bat fehlt“ steht nur noch einmal im Protokoll statt bei jeder Phrase.

**Hör-Check repariert**

- PyAV 19 kennt `metadata_errors` nicht mehr, faster-whisper 1.2.1 übergibt es noch: jeder Hör-Check brach ab. Jetzt
  bereitet die App den Gesang als WAV mit 16 kHz vor, und der Hör-Check liest ihn selbst, ohne PyAV. Liest PyAV doch,
  lässt die App das Argument weg.

**Schneller: Off-Vocal und A-cappella auf Knopfdruck**

- Bisher entstanden sie bei jedem Song und kosteten so lange wie der Mix (bei Striker 47 bis 413 Sekunden, ein
  Viertel der ganzen Zeit). Jetzt macht sie der Knopf **„Off-Vocal + A-cappella“** unter „Song verwenden“, genauso
  gemischt wie früher, für den Song, der gerade in der App ist. Wie früher bei jedem Song: Mix › Zusätzliche Dateien
  (oder `--mit-offvocal`).

**Nur Geändertes neu singen**

- Änderst du Text oder Melodie eines Parts, singt NEUTRINO nur die Phrasen neu, die anders sind. Der Rest kommt aus
  der letzten Aufnahme derselben Stimme; geschnitten wird in der Mitte der Pausen, mit kurzer Blende. Ändert sich zu
  viel (mehr als 60 %), das Tempo oder die Länge, singt NEUTRINO alles wie bisher. Gilt für Hauptstimme, jede Fassung,
  zweite Stimme, Chor und Begleitstimmen. Schalter: Gesang › Gesang wie produziert › „Nur Geändertes neu singen“
  (`--ohne-teilsingen`); aus gilt eine zusammengesetzte Aufnahme nicht mehr, und NEUTRINO singt den ganzen Song.

**Jeder Refrain mit eigenem Rhythmus**

- Jeder Song würfelt für seinen Refrain eine von fünf Rhythmus-Familien, jede leicht verschoben: synkopisch, mit
  Auftakt, gehalten (lange Schlusstöne), gerade (auf den Schlag, größere Sprünge) oder fließend (Schritt für Schritt).
  Sie bestimmt, wie oft Töne vor die Eins rutschen, wie viele Phrasen mit Auftakt beginnen, welche Takt-Rhythmen
  gewählt werden, wie lang der Schlusston ist und wie gern die Melodie springt. Gemessen an 40 Songs: Synkopen 40 bis
  71 %, Phrasen mit Auftakt 4 bis 27 %, Schlusstöne im Schnitt 1,5 bis 2 Schläge, je nach Familie. Balladen halten
  öfter, Rock geht öfter gerade. Der Steckbrief unter dem Player nennt ihn. Schalter: Song › Melodie und Akkorde ›
  „Eigener Refrain-Rhythmus je Song“ (`--ohne-refrain-rhythmus`). „Melodie: nur der Refrain“ würfelt ihn neu.

**Kleinigkeiten**

- Das Feld **Tempo (BPM)** (auch in der Werkstatt) nimmt eine halb getippte Zahl nicht mehr an: wer „80“ tippte,
  schickte erst die „8“, und das Protokoll meldete einen Fehler.
- Gibt es den eingestellten **NEUTRINO-Ordner** nicht mehr und findet die App NEUTRINO im Programmordner, merkt sie
  sich diesen (bei Striker stand bei jedem Start 7-mal „P:\Vloid\NEUTRINO nicht gefunden“). Schalter: Pfade & App ›
  App › „Gefundenen NEUTRINO-Ordner merken“.
- **Hilfe › Einrichten** räumt jetzt auch den Ordner des Hör-Duells (nur die Hörproben, die Ergebnisse bleiben) und
  alte Gesangsaufnahmen auf, die kein Song mehr braucht.
- TESTLISTE und README nannten noch 1.8 (Setup-1.8.0.exe); jetzt 1.16.0, mit Teil R für diese Version.

## 1.15.0

Die **Oberfläche ist neu**: Strikers Wunsch war, dass alles moderner aussieht, übersichtlicher wird und man versteht,
was die einzelnen Sachen machen. Keine Funktion ist weggefallen, kein Schalter hat seine Bedeutung geändert, und es
entstehen dieselben Songs wie in 1.14.0.

**Aussehen**

- Ein Design für die ganze App: dunkle Karten mit runden Ecken, ein Farbverlauf von Pink nach Violett für die
  Hauptknöpfe („Song erzeugen“, „Song machen“), die Windows-Schrift Segoe UI, ruhigere Felder und Umschalter. Auch
  Werkstatt, Hör-Duell, Dialoge und die Meldungen unten haben jetzt dieselben Farben (Meldungen: dunkel, die Art zeigt
  der farbige Rand).
- Die Einstellungen stehen nicht mehr in zehn Reitern nebeneinander, sondern in einer **Leiste links** mit Symbol und
  Namen: Werkstatt, Song, Text, Band, Gesang, Mix, Video, Verlauf und **Pfade & App** (vorher „Pfade“). Auf dem Handy
  wird daraus eine Leiste zum Wischen.
- Jede Karte links hat einen Kopf mit Symbol, Titel und einem Satz, wozu sie da ist: dein Song, Fortschritt (jetzt
  direkt unter dem Player), Song verwenden, Neu würfeln, Noten, Phrase reparieren.

**Erklärungen**

- **Unter jedem Schalter und Regler steht, was er macht**, in einem Satz in Alltagssprache (rund 150 Schalter und 20
  Regler). Bisher stand das nur im Tooltip, den erst die Maus zeigt.
- Die **Glühbirne** oben rechts blendet alle Erklärungen aus oder ein (dasselbe unter Pfade & App › App). Sind sie aus,
  erscheint die Erklärung wieder als Tooltip über dem Schalter. Die Wahl bleibt gespeichert.
- Oben in jedem Bereich eine **Einleitung**: was man dort macht und ein Tipp (z. B. im Mix: „Für YouTube und Spotify
  ist −14 LUFS richtig“).
- **Hilfe › Überblick: Was ist wo?** erklärt Kopfzeile, linke Seite, jeden Bereich und die Tastenkürzel auf einer
  Seite; auch im Fenster „Was ist neu“ gibt es den Knopf dazu.
- Jeder Neu-würfeln-Knopf sagt im Tooltip, was neu entsteht (z. B. Bass: „Eine neue Basslinie auf denselben
  Akkorden.“), und der Verlauf hat eine Legende zu seinen Symbolen.

**Übersicht**

- Die vielen Schalter stecken in **Gruppen zum Aufklappen** (z. B. Band: Spuren, Klang, Lebendige Band, Dein
  Produzentenstil, VST-Instrument). Das Wichtigste jedes Bereichs ist offen, der Rest zu. Rechts an jeder Gruppe
  steht, wie viele ihrer Schalter an sind („18 von 19 an“), auch wenn sie zu ist.
- **Einfach** zeigt den Weg in drei Schritten: 1 Stil und Stimme, 2 Text, 3 Song machen, darunter die Werkstatt für
  alle, die selbst bauen wollen. Jeder Schritt erklärt seine Felder (z. B. was Kurz, Standard und Lang enthalten).
- Neue Einstellung `show_help` (Erklärungen an, Standard an); sie gehört zur App, nicht zum Song, und landet nicht in
  Vorlagen, Bauplänen oder im Verlauf.

## 1.14.0

Die **Song-Werkstatt fragt** jetzt: Strikers Wunsch nach 1.13 war, dass sie noch viel mehr führt, mit Fragen. Jeder
Schritt beginnt mit ein paar Fragen in Alltagssprache, **eine nach der anderen**, mit großen Antwort-Knöpfen. Jede
Antwort stellt sofort etwas ein und sagt in einem grünen Satz, was („Tempo 128 BPM.“). Wer lieber schiebt, findet
alle Regler von 1.13 darunter unter **Feinschliff**, kann „gleich alle Regler“ wählen oder oben den Schalter
**Fragen** ausmachen. Ohne die Werkstatt entstehen dieselben Songs wie in 1.13.0.

**Die Fragen** (zum Song 19, in Profi 22; dazu je Part bis zu 5, in Profi 6)

- **Idee:** Worum soll dein Song gehen? (acht Themen oder in eigenen Worten: die Werkstatt erkennt das Thema, z. B.
  „Regen in Tokyo“ → Stadt bei Nacht) · Wie soll man sich danach fühlen? (stimmt Text und Musik) · Welches Wort soll
  im Refrain immer wiederkommen? · Wie soll der Song heißen? (Vorschläge zum Thema und Titelwort oder ein eigener)
- **Stil und Klang:** Wo hörst du den Song am liebsten? (als Anime-Opening, beim Tanzen, abends mit Kopfhörern …) ·
  Welcher Stil passt? (die passenden zu Ort und Gefühl, jeder mit ▶ **Hörprobe**: der Refrain in diesem Stil, bevor du
  wählst; „alle Stile zeigen“) · Wie schnell? (ruhiger, typisch, treibender, mit BPM) · Hell oder dunkel? (Dur oder
  Moll, empfohlen nach dem Gefühl) · Profi: Soll ein zweiter Stil mitmischen?
- **Aufbau:** Wie lang? (kurz, normal, lang, mit Minuten) · Wie soll er anfangen? (Intro, gleich Gesang, Refrain
  zuerst) · Was vor dem letzten Refrain? (Bridge, Solo, Drop, ein ruhiger Moment, nichts) · Wie soll er enden?
  (Outro, doppelter Refrain, kurz und knapp). Die vier Antworten wirken zusammen, in jeder Reihenfolge: wer später die
  Länge ändert, behält Anfang, Höhepunkt und Ende. Der „ruhige Moment“ ist eine fast stille Bridge (Energie 0,2),
  aus der die Spannungskurve einen Breakdown macht.
- **Part für Part:** jeder Part einzeln: Wie soll er sich anfühlen? (ganz ruhig bis volle Kraft) · Wer soll spielen?
  · Was soll gesungen werden? (Vorschlag aus dem Text-Baukasten, derselbe Text wie beim ersten Mal, oder selbst
  schreiben) · Welche Melodie gefällt dir besser? · Welche Akkorde? · Profi: Welcher Rhythmus? Nach dem letzten Part
  geht es zum Gesang.
- **Gesang:** Wer soll singen? (mit „passt zu …“ und Casting) · Wie soll die Stimme klingen? · Soll sie im Refrain
  aufdrehen? · Wie viele Stimmen im Refrain? · Profi: Atmen? Duett?
- **Mix:** Was soll man am deutlichsten hören? · Wie viel Bass und Bums? · Wo soll der Song laufen? (YouTube und
  Spotify, Apple Music, Club, Standard)

**Neu dabei**

- **Hör-Duell der Fassungen:** Bei Melodie, Akkorden und Rhythmus eines Parts entstehen drei neue Fassungen; dann
  hörst du immer zwei („jetzige Fassung“ gegen „Fassung A“) und behältst die bessere, bis eine übrig ist. Das war eine
  der Ideen aus dem 1.13-Bericht.
- **Entscheide du:** bei jeder Frage. Die Werkstatt nimmt die Antwort, die sie empfiehlt, und sagt, warum („Passt zu
  bittersüß.“, „Die Bridge macht den letzten Refrain stärker.“).
- **So klingt es jetzt:** nach Antworten, die man hört (Stil, Tempo, Aufbau, Gefühl eines Parts …), eine Skizze auf
  Knopfdruck.
- **Übersicht oben:** Name, Thema, Gefühl, Stil, Tempo, Tonart, Länge und Stimme des Songs, jeweils ein Klick zum
  Schritt; wie viele Fragen beantwortet sind und „nächste offene Frage“.
- Nach der letzten Frage eines Schritts steht da, **was feststeht**, mit „ändern“ je Antwort, Anhören und Weiter.
- Die Antworten kommen in den **Bauplan** und bleiben bei ihrem Part, wenn du den Aufbau umbaust. **Rückgängig** nimmt
  jetzt auch die Antwort zurück, nicht nur den Song. „Neu anfangen“ behält die Antworten zu Stil, Gesang und Mix.
- Die Kopfzeile der Werkstatt (Fragen, Einfach/Profi, Rückgängig, Baupläne) bricht auf schmalen Fenstern um.
- CI: Die Tests auf Windows dürfen 45 statt 30 Minuten laufen; nach dem Merge von 1.13 wurde der Lauf nach 30
  Minuten abgebrochen, obwohl alle Tests bestanden hatten.

## 1.13.0

Neu ist die **Song-Werkstatt** (eigener Tab, in der einfachen und der Profi-Ansicht): Den Song baust du selbst,
geführt in sieben Schritten und Part für Part, statt ihn auf einen Schlag würfeln zu lassen. Grundlage war Strikers
Wunsch, mehr selbst am Song zu machen, ohne dass es kompliziert wird. Der Schalter oben in der Werkstatt wechselt
zwischen **Einfach** (je Schritt das Wichtigste, mit Vorschlägen) und **Profi** (alle Regler). Die Werkstatt ändert
dieselben Einstellungen wie die Tabs; „Song machen“ erzeugt genau den Song, den du gebaut hast. Ohne die Werkstatt
entstehen dieselben Songs wie in 1.12.0.

**Die sieben Schritte**

1. **Idee:** Name des Songs (steht als „Titel: …“ über dem Text und kommt so ins Video und auf YouTube), worum es geht,
   Thema, Stimmung und Titelwort für den Text, die Stimmung der Musik. „Überrasch mich“ würfelt Stil, Tempo und Thema.
2. **Stil und Klang:** Stil mit einem Satz, was er ist; Einfach: langsamer, schneller, typisch, Dur oder Moll. Profi:
   Tempo, Tonart, Tonleiter, Takt, zweiter Stil zum Mischen, Swing. „So klingt der Refrain“ spielt sofort eine Skizze.
3. **Aufbau:** die Parts als Liste: verschieben, verdoppeln, löschen, dazunehmen, Vorlagen (Kurz, Standard, Refrain
   zuerst, Mit Solo, Mit Rap, Mit Drop, Lang), die Länge des Songs. Text, Energie, Besetzung und Notiz gehen mit ihrem
   Part mit, auch wenn aus der zweiten Strophe die erste wird. Profi: Takte je Art.
4. **Part für Part:** eine Song-Karte (jeder Part so breit, wie er lang ist, so hell, wie viel Energie er hat). Je Part:
   anhören, Energie, Akkorde (Vorschläge aus dem Stil in der Tonart des Songs, „3 andere Akkordfolgen“, Profi: eigene
   eintippen), „3 andere Melodien“ und „3 andere Schlagzeug-Rhythmen“ zum Vergleichen und Nehmen (Profi: auch jedes
   Instrument einzeln), wer spielt (Einfach: wie der Stil, volle Band, schlank, ohne Schlagzeug, nur Begleitung, nur
   Gesang; Profi: jedes Instrument einzeln), der Text des Parts mit Silben-Prüfung je Zeile und „Text für diesen Part
   bauen“ aus dem Text-Baukasten, sperren, Notiz, „Aus einem Bauplan holen“.
5. **Gesang:** Stimme mit „passt zu …“, Stimmen-Casting direkt in der Werkstatt, zweite Stimme und Chor; Profi:
   StyleShift, Strophe ruhiger und Refrain kräftiger, Duett, Gruppe, Fassungen.
6. **Mix:** Lautstärke je Spur (Einfach die wichtigsten, Profi alle mit Stumm und Solo) und Lautheit, mit Skizze.
7. **Fertig:** was noch fehlt (kein Name, Part ohne Text, Zeilen zu lang, Text, der nicht gesungen wird, sehr kurz
   oder lang) mit „hingehen“, dazu Skizze, Entwurf und Song machen.

**Neu dahinter**

- **Skizze in Sekunden** (`werkstatt.skizze`): ein Part oder der ganze Song, komponiert wie der echte, die Band aus dem
  SoundFont, die Gesangsmelodie als Synth, mit den Lautstärken aus dem Mix. Ein Refrain braucht im Test etwa 5
  Sekunden statt Minuten.
- **Varianten je Part** (`werkstatt.varianten`): drei neue Fassungen eines Teils in einer Sektionsart neben der
  jetzigen, gleich laut, damit die lautere nicht nur deshalb besser klingt. „nehmen“ übernimmt den Würfel
  (`variations`), wie „Neu würfeln“ in der Profi-Ansicht; er gilt für alle Parts dieser Art.
- **Besetzung je Part** (neue Einstellung `part_instruments`): wer in genau diesem Vorkommen spielt, z. B. die erste
  Strophe nur mit Klavier und Bass. Ein Instrument, das der Stil dort sonst nicht einsetzt, übernimmt die Spielweise aus
  dem Refrain; was Läufe, Fills und Schlussakkord nachträglich hineinschreiben, fällt in diesem Part auch weg.
- **Sperren:** gesperrte Parts bleiben, wenn „Ungesperrtes neu würfeln“ den Rest neu macht; geänderte Töne in ihnen
  auch.
- **Rückgängig** (die letzten 30 Schritte der Werkstatt) und **Baupläne**: den ganzen Song speichern und laden (Seed,
  Ablauf, Text, Akkorde, Varianten, Besetzung, Stimme, Mix und wo du in der Werkstatt stehst; ohne Audio und Pfade),
  „Neu anfangen“, und einzelne Parts aus einem anderen Bauplan holen (Text, Energie, Besetzung, Akkorde, Melodie;
  Akkorde und Melodie werden in die Tonart des Songs gerückt, von Dur nach Moll in die Paralleltonart).
- Die Werkstatt hält den Seed fest, damit der Song zwischen zwei Skizzen derselbe bleibt (oben steht dann „Seed … fest“).
  Deshalb singt dort die gewählte Stimme, auch wenn „Stimme je Song abwechseln“ an ist.
- Einfache Ansicht: „Song selbst bauen“ führt in die Werkstatt.

## 1.12.0

Grundlage war Strikers Eindruck: alle Songs klingen sehr ähnlich, ähnliche Melodien, immer dieselben Instrumente und
dieselbe Stimme. Ein neues Messskript (`scripts/vielfalt.py`) hat das bestätigt und die Ursachen gezeigt; jede
Änderung hat einen Schalter (ab Werk an, die Glocken ab Werk aus). Mit allen Schaltern aus entstehen dieselben Noten
wie in 1.11.0 (geprüft an 78 Songs).

**Melodie**

- **Melodie-Gestalt je Song** (Tab Song): Bis 1.11 hatte jeder Refrain eines Stils dieselbe Kontur (oben anfangen,
  wellig fallen) und dieselbe Phrasenfolge, jede Strophe war ein Bogen, die Lage hing nur am Stil. Jetzt würfelt jeder
  Song eine eigene Gestalt: der Refrain fällt, steigt, wölbt sich, wellt, springt hoch oder bleibt oben; die Strophe
  erzählt, steigt, fällt oder wellt; dazu Phrasenfolge (AA'AB, AAA'B …), Lage (bis zwei Halbtöne), wie weit der
  Refrain über der Strophe liegt, Sprungfreude mit einem Lieblingsintervall und ein zweiter Rhythmus. „Melodie neu
  würfeln“ würfelt die Gestalt mit, „nur der Refrain“ nur seine Kontur.
- Die Suche nach der besten Phrase hat wieder einen kleinen Zufall je Fassung (bis 1.8 hatte ihn die Tonwahl), und
  „Beste Melodie suchen“ misst Umfang und Sprünge an der Gestalt des Songs statt an festen Idealwerten. Die
  Akkordpassung bleibt das stärkste Kriterium.

**Instrumente**

- **Klangvielfalt je Song** (Tab Band): vier bis sechs geprüfte Klangsets je Stil statt einem oder zwei, viele mit
  eigenem Bass (Fretless, Slap, Kontrabass, Synth-Bass). Synth-Stimmen, die ein Set nicht festlegt, würfelt der Song.
  Dazu je Song ein Schlagzeug-Kit (Standard, Room, Power, Jazz, Besen, 808 …), Hyperpop wechselt zwischen 808 und
  909, und alle Stile würfeln Spielweisen und Grooves, auch in Pre-Chorus und Bridge. Mit dem echten Schlagzeug
  spielen Room und Power aus den AVL-Aufnahmen, Standard und Jazz aus dem DRS Kit: so klingt nicht jeder Song mit
  demselben Schlagzeug.
- **Erkennungsklang auch für die Glocken** (Tab Band, ab Werk aus): bis 1.11 spielte der Erkennungsklang aus dem
  Produzentennamen die Glocken jedes Songs. Jetzt klingen sie, wie der Song würfelt; der Producer-Tag behält seine vier
  Töne und spielt mit den Glocken des Songs.

**Stimme**

- **Stimme je Song abwechseln** (Tab Gesang und einfache Ansicht): jeder neue Song singt mit einer installierten
  NEUTRINO-Stimme, die zu Stil und Tempo passt. Die gewählte Stimme zählt doppelt, die Stimmen der letzten Songs im
  Verlauf seltener; Männerstimmen singen in hohen Stilen (Kawaii, Idol-Pop, Future Bass, Hyperpop) nur, wenn der Stil
  zu ihnen passt. Derselbe Seed, neu gewürfelte Teile und Songs aus dem Verlauf behalten ihre Stimme. Eine
  Support-Stimme anderen Geschlechts fällt für diesen Song weg.
- **Stimmfarbe je Song** (Tab Gesang): StyleShift um bis zu eins, Vibrato um etwa ±20 % und der Hauch leicht anders,
  passend zum Stil. Deine Regler bleiben die Mitte.

**Oberfläche**

- **Festgehaltener Seed sichtbar:** neben „Song erzeugen“ steht „Seed … fest“, ein Klick gibt ihn frei. Beim
  Wechsel des Stils mit festem Seed sagt die App, dass der neue Song Melodie-Rhythmen und Ablauf übernimmt. Im Verlauf
  waren zehn Songs in fünf Stilen mit demselben Seed entstanden.
- **Steckbrief unter dem Player:** Stimme, Stimmfarbe, Klangset, Bass, Schlagzeug, Refrain-Groove und Melodie-Gestalt
  des Songs.
- **Stimmen im Vergleich** (Tab Gesang): jede installierte Stimme mit Frau/Mann, Umfang, Wohlfühltempo, Genres und ob
  sie zu Stil und Tempo passt; ein Klick wählt sie.
- **Verlauf nach Stil und Stimme filtern**, zusammen mit Suche und Favoriten; die Suche findet auch die Stimme.

**Messung** (13 Stile × 6 Seeds, je zwei Songs desselben Stils verglichen, vorher → nachher): verschiedene
Instrumentenklänge 17 % → 44 %, Spielweisen 10 % → 32 %, Grooves 26 % → 42 %, Kontur-Gleichlauf der Refrains
0,33 → 0,11 (kleiner = verschiedener), Strophen 0,33 → 0,10, Lage der Strophen 0,5 → 1,8 Halbtöne Unterschied,
Klangsets je Stil 1 bis 6 → 5 bis 6. Mit Strikers Einstellungen sangen vorher 2 Stimmen (12 von 13 Stilen MERROW),
nachher alle 5 installierten. Kaum verändert haben sich der Rhythmus des Refrains und die Anteile von Schritten und
Sprüngen; das ist der nächste Ansatzpunkt. Ob es besser klingt, entscheidet das Hören.

## 1.11.0

Grundlage war ein Lyric-Video aus 1.10.0 (Dark Vocaloid mit dem Text „Mottenlicht“): oben stand „f“ als Titel, alle
KI-Bilder zeigten dieselbe Gasse ohne Bezug zum Text, das Spektrum war eine graue Wand, der Sprechteil und der vierte
Refrain wurden still nicht gesungen, und die zweite Strophe ging unter der Band unter.

**Video**

- **Name vorgeschlagen:** Die Frage „Wie heißt der Song?“ hat jetzt einen Vorschlag im Feld, markiert: Enter nimmt
  ihn, Tippen ersetzt ihn. Er kommt aus einer Zeile „Titel: …“ (oder „# …“) vor der ersten Überschrift im Text, sonst
  aus dem Hook des Refrains („くるくる くるくる“ → „くるくる“). Im Verlauf lässt sich der Name mit dem Stift ändern.
- **Bilder aus dem Text:** Laterne, Fenster, Flügel und Motten haben eigene Motive. Bis 1.10 wurden Flügel zu
  „Blättern im Wind“ und jedes Licht zu Sonnenschein, auch nachts. Jedes Bild nimmt erst das Hauptmotiv des Songs,
  dann was in seiner Sektion gesungen wird; Widersprüche (Nacht und Sonnenschein) fallen weg, die Sektionen haben
  keine Tageszeit mehr. Dadurch unterscheiden sich die Bilder der Sektionen. Wo im Text Motten oder Flügelstaub
  vorkommen, glitzert Staub durchs Bild (nicht hinter dem Text). Bereits gemalte Bilder werden einmal neu gemalt.
- **Spektrum, das sich bewegt:** wie ein Analyser im Studio in dB mit fester Neigung; Bass steht höher als die Höhen,
  Schläge und Pausen sind zu sehen, Bänder ohne Ton bleiben unten.
- **♭ und ♯ sauber:** Akkordnamen zeigen B♭maj7 und G♯7 aus einer Schrift, die die Zeichen hat (Segoe UI Symbol).
- **Weicher Rand hinter dem Text:** Die Abdunklung hinter den Zeilen läuft weich aus; vor hellem Himmel stand ihre
  Oberkante bisher als Linie quer durchs Bild.

**Text, der nicht gesungen wird**

- Steht im Text eine Sektion, die der Ablauf nicht hat ([Sprechen] ohne Sprechteil, [Chorus 4] bei drei Refrains),
  sagt die App das beim Erzeugen und im Text-Helfer. Bis 1.10 fielen diese Zeilen still weg; der Song wird trotzdem
  erzeugt, am Ablauf ändert die App nichts von selbst.

**Gesang und Band**

- **Gesang gleichmäßiger über der Band:** Das Nachführen gleicht jetzt auch ganze Passagen an (etwa sechs Sekunden):
  liegt eine ganze Strophe tiefer unter der Band als der Rest, wird sie fast vollständig angehoben (höchstens 4 dB).
  Kleine Unterschiede bleiben wie bisher stehen.
- **Die Strophe atmet nach dem Refrain:** Nach einem Refrain, Drop, Solo oder Zwischenspiel schweigen in den ersten
  zwei Takten der Strophe Flächen und Verzierungen (Streicher, Synth, Bläser, Glocken, Gegenstimme, Chor); Schlagzeug,
  Bass und das Akkordinstrument spielen weiter. Gehört zu „Aufbau in der Sektion“.
- **Alle Gesangsregler auf Vorgabe:** Ein Knopf im Tab Gesang stellt StyleShift, Strophe/Refrain, Atmung, Tonhöhe
  glätten, Verzierungen, Vibrato, Übergänge und Hauchigkeit zurück und sagt, was sich geändert hat.

## 1.10.0

- **Atmung einstellen:** Abstand der NEUTRINO-Atemzeichen und Lautstärke hörbarer Atmer lassen sich getrennt
  einstellen. Wortgrenzen und gehaltene Vokale bleiben geschützt; Standardwerte erhalten das bisherige Verhalten.
- **Gesang und Stimmenvergleich:** Das Casting erhält Stereogesang. Die Atemlautstärke und die Mix-Automatik
  erkennen auch gegenphasige Stereostimmen; das Delay bleibt bei Stille unverändert und reagiert auf kurze Einsätze.
- **Bedienung:** Die einfache Ansicht zeigt den Ablauf, der Verlauf erklärt Suchergebnisse und bietet eine
  Filterrücksetzung. Fehler und leere Ergebnisse werden im Fortschritt als solche angezeigt.
- **Refrain und Arrangement:** Refrainvorschauen beachten die Qualitätsstufe und werden nach geänderten Einstellungen
  neu angefordert. Beim schlanken Strophenbeginn pausiert das zweite Akkordinstrument bis zum Bandeinsatz.

## 1.9.0

- **Melodie und Harmonie:** Phrasen und lange Töne berücksichtigen Akkordwechsel; Spannung und Auflösung
  werden genauer geprüft. Begleitstimmen und Bass stimmen sich besser mit Gesang und Schlagzeug ab.
- **Gesang und Mix:** Atemzeichen berücksichtigen bekannte Wortgrenzen und gehaltene Vokale. Die Mixautomatik
  behandelt Stereoanteile und kurze Gesangseinsätze zuverlässiger; das Stimmen-Casting zeigt Hinweise zur Stimmlage.
- **Refrain und Vergleiche:** Refrainvorschauen werden lautheitsangepasst und gemischt angeordnet. Ein Werkzeug
  bereitet eigene WAV-Dateien für blinde Hörvergleiche vor; die persönliche Hörabnahme bleibt wichtig.

## 1.8.0

- **Phrase reparieren:** direkt unter dem Player eine Gesangsphrase mit Zeit und Text auswählen. Nur sie mit
  anderer NEUTRINO-Stimme oder anderem StyleShift neu singen; die bisherige Fassung bleibt erhalten.
- **Refrain und einfache Ansicht:** Refrain-Hooks und Steigerung gezielter erhalten; die einfache Ansicht führt
  direkt zu Text, Stimme und Song, die Detailregler bleiben in der Profi-Ansicht.
- **Vergleichssongs:** feste Stile und Seeds, optionale WAV-Vorschauen und Messwerte mit Vergleich zu einem
  gespeicherten Bericht. Das ergänzt die Hörabnahme, ersetzt sie aber nicht.
- **Installation:** Python 3.12 für den Quellcode-Start festgelegt und die Mindestversion auf 3.11 berichtigt;
  die gesperrten aktuellen Abhängigkeiten unterstützen 3.10 nicht mehr. Zusätzliche Installationsprüfungen unter Windows.

**Musikalischer Zusammenhang:**

- Ganze Phrasen suchen und Kandidaten erst nach Harmonie- und Singbarkeitskorrekturen auswählen.
- Gehaltene Töne über Akkordwechsel prüfen; Textgrenzen erhalten und kurze Texte nicht künstlich wiederholen.
- Bass aus dem Schlagzeugrhythmus entwickeln, Begleitung um den Gesang aufräumen und Klangsets gemeinsam wählen.
- Natürliche Gesangsnachbearbeitung und sichtbare Hinweise bei einfachen Ersatzklängen.
- Mehrere Songabschnitte automatisch bewerten und tatsächliche Melodieeigenschaften aus Daumen lernen.
- Refrainauswahl direkt in der einfachen Ansicht. Alte Verlaufseinträge behalten den bisherigen Modus.
- Reproduzierbarer Kompositionsvergleich und neue Regressionstests; Details in [MUSIKQUALITAET.md](MUSIKQUALITAET.md).

## 1.7.2

- **„IndexError: index … is out of bounds“ beim Lyric-Video.** Das Video misst vor dem ersten Bild den Klang des
  Songs, Bild für Bild bis kurz hinter das Ende. Hinter dem Ende lag aber zu wenig Stille, und je nach Länge des Songs
  (bei etwa jedem dritten, seit 1.5.0) las das letzte Bild darüber hinaus: Video, Video-Vorschau und das Video im
  YouTube-Paket brachen sofort ab. Jetzt reicht die Stille immer bis zum letzten Bild; am Bild des Songs selbst ändert
  sich nichts. Die KI-Bilder, die schon gemalt sind, nimmt das nächste Video wieder.

## 1.7.1

Die Videos gingen in 1.7.0 oft gar nicht los. Diese Version repariert das; an deinen Songs und Einstellungen ändert
sich nichts.

- **Video aus dem Verlauf.** Ein Video ging nur vom Song, der gerade in der App geladen war. Nach einem Neustart, etwa
  nach dem Update, war keiner geladen, und „Lyric-Video“ sagte nur „Erst einen Song erzeugen“; einen Song aus dem
  Verlauf konnte man nur über „Wieder öffnen“ holen, und das baut ihn neu. Jetzt hat jeder Song im Verlauf ein
  Film-Symbol: Es macht sein Video, ohne ihn neu zu erzeugen. Ist kein Song geladen, nehmen „Lyric-Video“,
  „Video-Vorschau“ und „Fertig für YouTube“ den neuesten aus dem Verlauf. Für Songs ab 1.7.1 liegen die Zeiten der
  Silben und die Songkarte dafür im Verlauf (ein paar KB). Ältere Songs schreibt die App mit ihrem Seed noch einmal
  in Noten, ohne die Schalter, die es damals noch nicht gab, und nimmt sie nur, wenn sie genau zum aufgehobenen Gesang
  passen; sonst sagt sie, dass es nur über „Wieder öffnen“ geht.
- **Video-Knöpfe in der einfachen Ansicht.** Lyric-Video, Video-Vorschau und „Fertig für YouTube“ lagen in der Karte
  „Neu würfeln“, und die blendet die einfache Ansicht (ab Werk an) aus. Jetzt stehen sie in einer eigenen Karte unter
  dem Player, in beiden Ansichten.
- **Video-Vorschau ausgegraut.** Der Knopf hieß im Code wie „Vorschau“ der geänderten Töne und war deshalb immer
  ausgegraut, solange keine Töne geändert waren. Jetzt geht er nach jedem Song.
- **Fehler sichtbar.** Ging beim Video etwas anderes schief als ein fehlendes ffmpeg, verschwand der Fehler im
  Hintergrund, und unter dem Fortschritt stand „Fertig“. Jetzt steht er auf dem Schirm (bleibt stehen, bis du OK
  klickst), mit allen Einzelheiten im Protokoll, und der Fortschritt sagt „Video ging nicht“. Beim YouTube-Paket
  entstehen MP3, Titelbild und Beschreibung trotzdem.
- **Der Tab Video gilt sofort.** Ein Schalter im Tab Video (etwa „Ruhiges, aufgeräumtes Video“) galt erst für den
  nächsten neuen Song, das Video des geladenen Songs blieb wie beim Erzeugen eingestellt. Jetzt nimmt jedes Video das
  Aussehen, das gerade im Tab steht; am Song selbst ändert das nichts.
- **„Wie heißt der Song?“** Ein Klick neben das Fenster schloss es, und das Video startete still nicht. Jetzt geht es
  nur über seine Knöpfe zu: „Weiter“ (oder Enter), „Ohne Namen“ oder „Abbrechen“, und Abbrechen sagt es.
- **Romaji:** Die Partikel って stand als „xtsute“ unter der Zeile, jetzt „tte“.
- **KI-Bilder in 1024×576:** Reichte der Grafikspeicher dafür nicht, fielen alle KI-Bilder weg. Jetzt malt die App sie
  dann in 640×360 wie bis 1.6.

## 1.7.0

Diese Version macht gerade, was am Lyric-Video, am Gesang und an der Melodie krumm und schief war. Grundlage war ein
Video aus 1.6.1 (Ballade in G): die Silben liefen im Refrain auseinander, die Romaji waren Kauderwelsch, oben stand
„Ballade“ statt des Namens, die Tonart stimmte nicht, unten links lag alles übereinander, das Spektrum hatte Lücken und
die Stimme ging im Refrain unter. Fehler sind immer behoben; alles, was den Klang oder das Bild ändert, hat einen
Schalter (ab Werk an) und lässt sich einzeln ausschalten.

**Text im Video** (immer)

- **Silben im Takt:** Ein langer Vokal (ー wie in パスワード) zählte als eigene Silbe, die Karaoke-Zeilen aber nicht.
  Danach lief jede Zeile eine Silbe weiter auseinander, im Refrain sichtbar falsch. Jetzt zählt ー zur Silbe davor und
  verlängert sie. Alte Videos desselben Songs reparieren sich beim nächsten Mal von selbst (karaoke.json Version 2).
- **Romaji lesbar:** Die Romaji folgen den Wörtern, ー wird zum langen Vokal, Vorsilben und Katakana-Wörter stehen
  am Stück: „pasuwaado pasuwaado ima kagayaite“ statt „pasuwadopa suwadoima kaga yaitekie“.
- **Der Songname statt des Stils:** Oben stand der Stil, wenn der Song im Verlauf keinen Namen hatte. Jetzt sucht die
  App den Namen über den Seed in der Songkarte. Fehlt er, fragt sie einmal „Wie heißt der Song?“ und schreibt ihn in den
  Verlauf. Ohne Namen gibt es keine Titelkarte, statt „Ballade“ groß in der Mitte.
- **Die Tonart, die man hört:** Video und YouTube-Beschreibung nahmen die Tonart aus den Einstellungen. Spielten
  eigene Akkorde oder eine Vorlage etwas anderes (etwa g-Moll-Akkorde bei der Einstellung G-Dur), stand dort das
  Falsche. Jetzt misst die App die Tonart aus den Akkorden und der Melodie des fertigen Songs und bleibt bei der
  Einstellung, wenn beide fast gleich gut passen.
- **B statt A#:** Akkorde in b-Tonarten (F, B♭, E♭, g-Moll …) heißen jetzt B♭, E♭ und A♭; nach einer Rückung gilt die
  neue Tonart.
- **Warnung bei fremdem Ordner:** Liegt im Ausgabeordner schon ein anderer Song, sagt die App das, bevor sie ein Video
  daraus macht.

**Bild** (Fehler immer, Rest mit Schalter)

- **Unten links frei:** Der Titel unten links ist weg (er steht in der Titelkarte), die Beat-Punkte stehen oben neben
  der Ablaufleiste. Akkord, Titel und Punkte lagen bisher übereinander.
- **Spektrum ohne Lücken:** Die tiefsten Bänder waren schmaler als die Auflösung und blieben immer leer, und jedes Band
  wurde für sich auf voll gezogen, das gab eine Wand. Jetzt ist jedes Band mindestens so breit wie ein Messpunkt (60 Hz
  bis 12 kHz), und alle Bänder werden gemeinsam gemessen, mit einem Ausgleich für die Höhen.
- **Ruhiges, aufgeräumtes Video** (Schalter, Tab Video): eine Schrift für Text und Romaji, die Zeile blendet weich
  ein und aus, die Bilder blenden beim Sektionswechsel über, Funkeln und Teilchen lassen das Textband frei, Chat-Blasen
  zeigen Wörter aus der Zeile statt leerer Striche. In ruhigen Szenen (Ballade, Lo-Fi, City Pop) fallen Notenlinie und
  Ablaufleiste weg, das Spektrum ist halb so hoch und blasser.
- **Schärferes Video** (Schalter, Tab Video): KI-Bilder in 1024×576 statt 640×360, Lanczos beim Vergrößern und etwa
  die doppelte Bitrate. Das Video braucht etwas länger; schon gemalte kleine Bilder werden einmal neu gemalt.

**Gesang und Melodie** (Schalter)

- **Platz für die Stimme im Refrain** (Tab Gesang): Im Refrain steht die Stimme 1,5 dB lauter, gesungene Flächen und
  der Chor leiser, die Band nimmt in den Mitten etwas mehr Platz weg, Hall und Breite der Stimme sind schmaler. Die
  Gegenstimme spielt eine Oktave tiefer und kreuzt die Melodie nicht mehr. In Ballade und Lo-Fi fällt der Keyboard-Chor
  im Refrain weg. Gemessen lag die Stimme im Refrain nur 2 dB über der Band, in der Strophe 6 dB.
- **Vibrato auf langen Tönen** (Tab Gesang): Ein Ton ab 0,6 s, den die Stimme kerzengerade singt, bekommt nach einer
  Viertelsekunde ein sanftes Vibrato, das langsam kommt; in Ballade und Lo-Fi etwas mehr. Bisher kam Vibrato nur
  dazu, wenn der Regler über 1 stand.
- **Lage je Sektion** (Tab Song): Die Strophe liegt tiefer, der Refrain im Schnitt 3 bis 5 Halbtöne höher und hat
  den höchsten Ton des Songs, die Bridge beginnt tief und ruhig und steigt zum letzten Refrain, mit weniger
  Tonwiederholungen. Bisher lag der Refrain im Schnitt nur einen Halbton über der Strophe. Neue Songs klingen damit
  anders als derselbe Seed in 1.6.
- **Leisere Ersatz-Atmer** (Tab Gesang): Liegen im Ordner Atmer keine Aufnahmen, atmet die Stimme mit gefiltertem
  Rauschen. Das ist jetzt 6 dB leiser und dunkler statt eines hellen, breiten Rauschens. Einrichten › System prüfen
  zeigt neu, ob Atmer-Aufnahmen da sind.

**Mix** (Schalter)

- **Lautstärke-Bogen** (Tab Mix): Ballade und Lo-Fi fangen leise an (Intro 5 dB, erste Strophe 3 dB, erster
  Pre-Chorus 1,5 dB leiser), der letzte Refrain ist in jedem Stil 1,5 dB größer als die anderen, und ein Ende, das
  ausklingen soll, wird über das ganze Outro 10 dB leiser. Eine Ballade und ein Lo-Fi-Song klingen jetzt meist aus,
  statt hart aufzuhören. Was du in der Spannungskurve gezeichnet hast, bleibt so, wie du es gezeichnet hast.

**Kommandozeile:** `--ohne-ruhiges-video`, `--ohne-scharfes-video`, `--ohne-platz-fuer-die-stimme`,
`--ohne-vibrato-auf-langen-toenen`, `--ohne-lage-je-sektion`, `--ohne-leise-ersatz-atmer` und
`--ohne-lautstaerke-bogen` schalten die Neuerungen einzeln ab.

## 1.6.1

Fehler behoben, die beim Durchsehen des ganzen Projekts nach 1.6.0 aufgefallen sind. Neue Funktionen gibt es keine, an
deinen Einstellungen ändert sich nichts.

- **Handy und PC erzeugten gleichzeitig.** Mit dem Handy als Fernbedienung (oder zwei offenen Fenstern) ließ sich auf
  jedem Gerät ein Song starten, während der andere noch lief. Beide schrieben in denselben Ausgabeordner, also
  überschrieben sie sich die Spuren, und „Abbrechen“ auf einem Gerät brach beide ab. Jetzt entsteht immer nur ein Song
  auf einmal; das andere Gerät sagt „Auf einem anderen Gerät … entsteht gerade ein Song“. Das gilt für Song, Album,
  Hooks, Stimmen-Casting, Remix, Video, YouTube-Paket, Wieder öffnen und das Hör-Duell.
- **Zugangscode fürs Handy sicherer:** Nach acht falschen Codes wartete ein Gerät immer nur eine Minute; wer im WLAN
  lange genug probierte, hätte die sechs Ziffern in ein paar Wochen gefunden. Jetzt dauert jede weitere Sperre doppelt
  so lange (2, 4, 8 … Minuten, höchstens eine Stunde). Der richtige Code setzt das zurück.
- **Musikvideo schneller:** Für die Wellenform maß jedes Bild den lautesten Moment des ganzen Songs neu. Bei einem Song
  von vier Minuten kostete das etwa eine Minute pro Video; jetzt wird er einmal gemessen.
- **KI-Bilder gehören zu ihrem Song:** Alle Songs teilen sich den Ausgabeordner, und ein neuer Song im selben Stil (mit
  denselben Bildern im Text) bekam die Bilder des vorigen. Jetzt malt jeder Song seine eigenen; ein zweites Video
  desselben Songs nimmt weiter die schon gemalten.
- **Nach einem Update** ergänzt die Setup.exe jetzt auch die KI-Bilder um neue Pakete, wie schon die Bewertung.
- **Video-Link messen:** Scheiterte die Messung mit einem Fehler ohne Text, blieb die Meldung aus.

## 1.6.0

Diese Version macht die App einfacher und fragt mehr dein Ohr: eine einfache Ansicht mit drei Qualitätsstufen, ein
Hör-Duell, das blind vergleicht, ein Text-Baukasten ohne KI, eine Spannungskurve für den Ablauf, Video-Links als
Vorbild und das Handy als Fernbedienung. Dazu arbeitet die App nicht mehr in OneDrive. Ohne Zeichnung, mit der
Stimmung in der Mitte und in der Profi-Ansicht klingt jeder Song wie in 1.5.

**Einfach anfangen** (oben „Einfach“ und „Profi“)

- **Einfache Ansicht** (ab Werk an): Stil, Stimmung (ruhig bis wild), Stimme, Länge, Qualität, Text und „Song
  machen“. Alles andere bleibt, wie es in der Profi-Ansicht (den Tabs) steht.
- **Qualität:** Schnell (ohne Melodiesuche, Verstärker-Modelle und Hör-Check), Gut (alles, was an ist, die Stimme
  singt einmal) oder Beste (die Stimme singt zweimal, aus jeder Phrase zählt die sauberste Fassung). Eine Stufe schaltet
  nur ab, nie etwas ein, das du ausgeschaltet hast. Unter der Stufe steht, wie lange der letzte Song damit dauerte.
- **Was steckt in diesem Song?** (Tab Verlauf, ⓘ bei jedem Song): Stil, Tempo, Tonart, Stimme, gewürfelter Charakter,
  Akkorde, welche Schalter an und aus waren und was anders ist als jetzt.

**Hör-Duell** (unter dem Player und in der einfachen Ansicht)

- Der Refrain deines Songs entsteht zweimal, einmal mit und einmal ohne eine Funktion, gleich laut und blind (A und B
  werden ausgelost). Du sagst „A besser“, „B besser“ oder „gleich“; am Ende übernimmt die App die Gewinner. 40
  Funktionen aus Stimme, Melodie, Klang und Mix stehen zur Wahl.
- **Aufgeräumt** (Pfade › App, „Schalter ausblenden, die im Hör-Duell keinen Unterschied machten“): was im Duell
  „gleich“ klang, ist aus und verschwindet aus den Tabs.

**Text-Baukasten** (Tab Text „Text-Baukasten“, in der einfachen Ansicht „Text bauen“)

- Setzt einen japanischen Liedtext aus 600 von Hand geschriebenen Bausteinen zusammen, ohne KI: acht Themen (Liebe,
  Abschied, Sommer, Nacht, Traum, Online, Kampf, Winter), drei Stimmungen und ein Titelwort aus der Liste oder ein
  eigenes.
- Passend zu Ablauf und Tempo: so viele Zeilen, wie die Melodie Phrasen singt, so viele Silben, wie bequem
  hineinpassen, Reime am Zeilenende, das Titelwort am Anfang und Ende des Refrains, eigener Text für die zweite
  Strophe und unter jeder Zeile die deutsche Übersetzung fürs Video. Jede Zeile lässt sich einzeln tauschen.
- Jede Zeile ist geprüft: die App singt sie so, wie sie gemeint ist, mit und ohne „Partikel erkennen“.

**Spannungskurve** (Tab Song, unter dem Ablauf, `--ohne-spannungskurve`)

- Ein Regler pro Sektion, auch pro Wiederholung (der zweite Refrain anders als der erste). Höher: kräftigeres
  Schlagzeug, mehr Fills und Becken, die Band voller und im Mix lauter. Tiefer: weicher, Bläser, Glocken, Gegenstimme
  und Percussion setzen aus, im Mix leiser; ganz unten spielt die erste Hälfte als Breakdown ohne Schlagzeug.
- Die **Stimmung** der einfachen Ansicht verschiebt alle Sektionen, die du nicht gezogen hast.

**Video-Link als Vorbild** (Tab Song, bei den Vorbildern, ab Werk aus)

- Statt einer Datei ein Link (YouTube, Niconico, SoundCloud, Bilibili …): die App lädt nur den Ton in einen
  temporären Ordner, misst Tempo, Tonart, Stil, Ablauf und Akkorde und löscht ihn wieder. Drei Knöpfe übernehmen
  Tempo und Tonart, den Stil oder Ablauf und Akkorde für deinen Song. Mastering nach Vorbild braucht weiter die Datei.
- YouTube erlaubt das Herunterladen nur, wo es selbst einen Knopf dafür anbietet: gedacht für eigene Videos und solche,
  deren Rechteinhaber zustimmt.

**Speicher**

- **Nicht mehr in OneDrive** (Pfade › App, `--arbeit-im-ausgabeordner` schaltet es ab): liegt der Ausgabeordner in
  OneDrive, arbeitet die App in `%LOCALAPPDATA%\Vloid Songs` (Spuren, Gesang zum Wiederverwenden, Verlauf, Projekte).
  Der alte Verlauf bleibt sichtbar, jede fertige MP3 kommt zusätzlich in den Unterordner `MP3` im OneDrive-Ordner.
- **Warnung bei wenig Platz:** unter 5 GB frei warnt die App vor dem Erzeugen und im Systemcheck.

**Handy als Fernbedienung** (Hilfe › Handy als Fernbedienung, ab Werk aus)

- Die App ist im WLAN erreichbar (Port 8090). Handy oder Tablet scannen den QR-Code und bedienen sie im Browser: Text
  tippen, Song erzeugen, anhören, mit „MP3 aufs Handy“ herunterladen. Dateien (Vorbilder, Summen, eigene Gesangsspur)
  lädt man hoch. Die Seite steht auf dem Handy untereinander, erst die Einstellungen, darunter der Player.
- Jedes andere Gerät als der PC braucht einen sechsstelligen Zugangscode (im QR-Code schon drin; der Browser merkt
  sich den Zugang 30 Tage). Nach acht falschen Codes wartet ein Gerät eine Minute. „Neuen Code würfeln“ sperrt alle
  Geräte wieder aus.
- Solange ein Song entsteht, schläft der PC nicht ein (auch beim Album über Nacht); der Bildschirm darf ausgehen.

**Behoben**

- README nennt die aktuelle Version, Anleitung und Testliste keine alte Setup-Datei und kein altes Update mehr.

## 1.5.0

Diese Version macht aus dem Lyric-Video ein Musikvideo, das dem Song folgt, bringt drei neue Stile, bessere Melodien
und Abläufe, eine Stimme, die mit dem Text atmet, und einen eigenen Produzentenstil. Jede Neuerung hat einen Schalter
und eine Option auf der Kommandozeile; alles aus klingt und sieht aus wie in 1.4.

**Musikvideo** (neuer Tab Video, `--ohne-musikvideo`)

- **Das Bild folgt dem Song:** jede Sektion ist ein eigener Akt (Strophe ruhig, Refrain hell und voll, Bridge
  anders), Bewegung auf Kick und Snare, dazu was gerade passiert. Die App schreibt dafür eine Songkarte
  (`songkarte.json`) mit Sektionen, Schlägen, Akkorden, Schlagzeug und Melodie.
- **Eine Szene pro Stil:** Anime-Opening (J-Pop), Glitch (Dark), Textkunst aus Zeichen wie ein altes Spiel (Kawaii),
  Bühne (Rock), Fenster bei Nacht (Ballade), 80er (City Pop), Kreis (Future Bass), Tunnel (Drum and Bass), Zimmer
  (Lo-Fi), Bühne mit Leuchtstäben (Idol), Wafuu, Art déco, Hyperpop. Jede Szene lässt sich für jeden Stil wählen.
- **Bewegung:** „wie der Stil“, „ruhig und elegant“ oder „viel Bewegung“ (`--video-bewegung`). Blitze nie öfter als
  dreimal pro Sekunde und nie grell.
- **Text:** wie du ihn geschrieben hast, mit Kanji und Wort für Wort eingefärbt, darunter die Romaji und deine
  Übersetzung. Die Übersetzung schreibst du im Tab Text in eine eigene Zeile mit „>“ davor unter die japanische; sie
  wird nicht gesungen.
- **Was im Bild ist:** Akkord mit dem nächsten, die Gesangsmelodie als Notenlinie, das Spektrum des Mixes, eine
  Ablaufleiste, Titelkarte und Abspann, und Bilder aus deinem Text (Regen bei 雨, Sterne bei 星, Chat-Blasen bei 既読):
  nur was im Text steht, damit nichts Unpassendes im Bild ist. Jedes davon mit eigenem Schalter.
- **Eigene Figur** (optional): ein PNG, das im Takt hüpft und den Mund öffnet, solange gesungen wird.
- **KI-Bild pro Sektion** (optional, Hilfe › Einrichten › KI-Bilder fürs Video, etwa 4 GB): LCM Dreamshaper malt für
  jede Sektion ein Bild passend zu Stil und Text.
- **Video-Vorschau (10 s)** ab dem ersten Refrain, in Sekunden statt Minuten. **YouTube-Kapitel** in der Beschreibung.

**Neue Stile**

- **Wafuu-Rock:** Rockband mit Shamisen, Koto und Shakuhachi, Taiko-Toms, Melodie in der japanischen Fünftonleiter.
- **Electro-Swing:** Walking Bass, Swing, Bläser und Four-on-the-Floor.
- **Hyperpop:** 808, wirbelnde Hi-Hats, Chip-Leads, Reese-Bass und große Sprünge.

**Songs**

- **Wie dieser Song** (Tab Song bei den Vorbildern, `--ohne-vorbild-ablauf`): die App misst das wichtigste Vorbild
  ganz durch, mit Tempo, Tonart, Ablauf (Intro, Strophe, Pre-Chorus, Refrain …), Takten und Akkorden als Stufen.
  „Ablauf und Akkorde übernehmen“ setzt sie für deinen Song; `--vom-vorbild` übernimmt sie mit.
- **Wichtige Wörter betonen** (`--ohne-schluesselwoerter`): „Beste Melodie suchen“ legt das Kernwort des Refrains
  hoch oder lang auf die betonte Zeit und gibt Gefühlswörtern wie 好き, 涙 und さよなら lange Töne.
- **Ohrwurm-Wertung** (`--ohne-ohrwurm`): im Refrain gewinnt die Fassung, deren erste Phrase leicht verändert
  wiederkommt und deren Anfangsmotiv zurückkehrt.
- **Refrains steigern sich** (`--ohne-refrain-steigerung`): der erste Refrain ist schlanker, der letzte spielt mit
  allem.

**Stimme** (Tab Gesang)

- **Ausdruck aus dem Text** (`--ohne-text-ausdruck`): Zeilen mit traurigen Wörtern singt sie leiser und dunkler,
  Zeilen mit lauten Wörtern kräftiger und heller.
- **Lange Töne leben** (`--ohne-schwellen`): gehaltene Töne mitten in der Phrase schwellen an.
- **Lebendige Doppelung** (`--ohne-lebendige-doppelung`): die Doppelung im Refrain wandert wie ein zweiter Take.
- **Hör-Check** (optional, Hilfe › Einrichten › Hör-Check, etwa 500 MB, `--ohne-hoercheck`): nach dem Singen hört eine
  japanische Spracherkennung ab, ob man jede Zeile versteht. Unter dem Player steht, welche Zeilen undeutlich sind und
  welche Wörter die App vielleicht falsch liest; Einzelheiten in `hoer_check.txt` im Songordner.
- Für die Stimme bringt weiter eine aktuelle NEUTRINO-Ausgabe am meisten (ab 3.2.2); Hilfe › Einrichten zeigt, welche
  du hast.

**Charakter**

- **J-Pop und Idol getrennt** (Tab Band, `--ohne-jpop-idol-trennung`): J-Pop Energy ist jetzt eine Anison-Band mit
  Gitarrenriff, Powerchords, Lead-Gitarre und Rock-Grooves und spielt keine „Royal Road“ mehr, sondern vi–IV–V–I,
  I–V–vi–IV und den Anlauf bVI–bVII vor dem Refrain. Idol-Pop bleibt Tanz-Pop mit Royal Road, jetzt mit
  Synth-Bläsern, Disco-Oktaven im Bass und Rufen wie aus dem Publikum vor dem Refrain.
- **Dein Produzentenstil** (Tab Band, `--produzent NAME`, `--ohne-produzent`): dein Name steht im Abspann, in der
  YouTube-Beschreibung und als Künstler der MP3 („Name feat. MERROW“). Jeder Song beginnt mit deinem Producer-Tag,
  vier Tönen aus deinem Namen (`--ohne-producer-tag`), im Erkennungsklang, der auch die Glocken spielt
  (`--erkennungsklang`). Deine typische Akkordwendung (`--akkordwendung`) spielt der Refrain in zwei von drei Songs.
  Die Lieblingsstimme für alle Stile wählst du im Tab Gesang.
- **Geschmack lernen** (Tab Verlauf, `--ohne-geschmack`): jeder Song im Verlauf hat einen Daumen für Klang, Melodie,
  Stimme und Groove. Die App würfelt danach öfter, was dir gefiel, und seltener, was nicht. Ein Song merkt sich den
  Geschmack, mit dem er entstand, damit derselbe Seed derselbe Song bleibt.
- **Stile mischen** (Tab Song, `--mische STIL --mischanteil 0.3`, `--ohne-stil-mischung`): ein zweiter Stil mit
  Anteil, etwa Rock mit 30 % Kawaii Chiptune. Ein Teil der Instrumente, Grooves und Akkordfolgen kommt aus ihm.

## 1.4.0

Diese Version gibt jedem Stil und jedem Song seinen eigenen Charakter und macht die Stimme schöner. Bis 1.3 teilten
sich alle Stile dieselben Akkordfolgen, dieselben Regeln für die Melodie und denselben Hall, und zwei Songs eines
Stils hatten dieselben Klänge und Grooves; deshalb klang so vieles ähnlich. Jede Neuerung hat einen Schalter und eine
Option auf der Kommandozeile; alles aus klingt wie in 1.3.

**Charakter je Stil**

- **Akkorde je Stil** (Tab Song, `--ohne-stil-akkorde`): eigene Akkordfolgen für Strophe, Pre-Chorus, Refrain und
  Bridge und eigene Kadenzen in den Refrain und zum Schluss. Rock mit bVII und bVI–bVII–I, Dark Vocaloid in Moll mit
  bII und harmonischer Dominante, City Pop und Lo-Fi mit Septakkorden und ii7–V7–Imaj7, die Ballade mit dem Kanon,
  laufendem Bass und Vsus4–V vor dem Refrain, Idol-Pop mit der „Royal Road“ IV–V–iii–vi.
- **Melodie-Charakter je Stil** (Tab Song, `--ohne-melodie-charakter`): Kawaii und Idol-Pop singen kurz, abgesetzt
  und hüpfend, die Ballade gebunden in Schritten mit weiten Bögen, Rock gerufen mit Quarten, Quinten und Synkopen, City
  Pop und Lo-Fi zurückgelehnt nach dem Schlag, Lo-Fi eng und tief, Dark Vocaloid dicht und dramatisch. „Beste Melodie
  suchen“ bewertet nach dem Stil.
- **Arrangement je Stil** (Tab Band, `--ohne-stil-arrangement`): Rock abgedämpft vor dem Refrain und mit Gitarrensolo
  über Powerchords in der Bridge, die Ballade im Refrain ohne Gitarre und Synth, Dark Vocaloid mit Staccato-Streichern,
  Kawaii mit Glitzer-Glocken und Antwort-Melodie, City Pop mit Bläsern und Congas.
- **Klangbild je Stil** (Tab Mix, `--ohne-klangbild`): eigener Hall (Größe, Dämpfung, Vorverzögerung), eigenes Delay
  auf dem Gesang, eigene Klangfarbe des Masters, Stereobreite und Sättigung der Band. Die Ballade weit und weich, Lo-Fi
  klein, warm und dumpf, Rock trocken und nach vorn, Future Bass riesig und breit, City Pop glänzend.

**Charakter pro Song**

- **Charakter pro Song** (Tab Band, `--ohne-song-charakter`): jeder Song würfelt aus seinem Seed, was zum Stil passt:
  die Klänge von Klavier, Gitarre, Lead, Glocken, Bläsern und Gegenstimme, die Synth-Stimmen, die Grooves von Strophe
  und Refrain, die Spielweisen von Bass, Klavier und Gitarre, das Intro (volle Band, leise, Schlagzeug und Bass, nur
  die Hook) und den Schluss (klingt aus, harter Stopp, wird leiser). Im Protokoll steht „Charakter: …“.

**Stimme** (Tab Gesang)

- **Wohlfühlbereich der Stimme** (`--ohne-wohlfuehlbereich`): jede NEUTRINO-Stimme singt laut studio-neutrino.com in
  einem Tempobereich am schönsten (MERROW etwa 80 bis 140 BPM). Liegt der Song weit daneben, nennt das Protokoll
  installierte Stimmen, die dort schöner singen. Kennt die NEUTRINO-Ausgabe keinen StyleShift (vor 3.2.2), singt
  NEUTRINO den Song am Stück statt in Teilen, die dort nur Zeit und Schnitte kosteten.
- **Sanfte Nachbearbeitung** (`--ohne-sanfte-nachbearbeitung`): Vibrato, Übergänge und Verzierungen werden nur dort neu
  gerechnet, wo sich die Tonhöhe hörbar ändert; der Rest bleibt, wie NEUTRINO ihn gesungen hat. Kaum hörbare
  Formant-Verschiebungen (Idol ×1,04, Dark ×0,95) fallen weg, weil sie die Stimme nur aufrauen.
- **Weichere Gesangskette** (`--ohne-weiche-gesangskette`): der erste Kompressor greift mit höchstens 3:1 und 6 ms
  statt 6:1 in 1 ms zu und lässt Silbeneinsätze stehen; die Präsenz ist breiter und sitzt höher, der Glanz bei 12 kHz.

Für die Stimme bringt eine neue NEUTRINO-Ausgabe am meisten: seit 3.2.2 mit neuem Vocoder deutlich sauberer, und erst
dann klingen Strophe und Refrain verschieden. Hilfe › Einrichten zeigt, welche Ausgabe du hast.

## 1.3.1

Fehler behoben, die beim Durchsehen des ganzen Codes aufgefallen sind. Neue Funktionen gibt es keine, an deinen
Einstellungen ändert sich nichts.

- **Mehrere Fassungen: der Player spielte nicht die beste.** Mit automatischer Bewertung stand „Geladen ist die
  beste“, zu hören (und in Noten, Text und Export) war aber die zuletzt erzeugte: alle Fassungen schreiben
  nacheinander in denselben Ordner. Jetzt entsteht die beste am Ende dort noch einmal; ihr Gesang bleibt, nur Band und
  Mix werden neu gerechnet. Dasselbe beim Album über Nacht für den ersten Song des Albums.
- **„Beste Note zuerst“ sortierte nicht** (Tab Verlauf und `--verlauf --sortieren bewertung`): die Note stand beim
  Song, beim Sortieren wurde sie aber nie gefunden.
- **Wieder öffnen sang Songs mit Rap- oder Sprech-Teil neu**, obwohl ihr Gesang aufgehoben war.
- **Einstellungen sicherer gespeichert:** Stürzte die App genau beim Speichern ab, blieb eine halbe Datei, und beim
  nächsten Start stand alles auf Standard. Jetzt bleibt die alte Datei ganz, bis die neue fertig ist.
- **Alte MP3 in einem Player offen:** Hatte ein anderes Programm `final_song.mp3` offen, scheiterte der ganze Song kurz
  vor Schluss. Jetzt bleibt er als WAV, mit einem Hinweis im Protokoll.
- **Hilfe › Einrichten** zeigt jetzt auch bei Surge XT und den Gitarren-Verstärkern, wie viel Platz sie belegen, und
  kann sie entfernen.
- **Downloads:** „Bessere Klänge“ lädt nach einem Verbindungsabbruch noch einmal, statt die Datei aufzugeben. Eine beim
  Update nur halb geladene Setup.exe wird nicht mehr gestartet.
- **NEUTRINO:** Steht der Aufruf in der `Run.bat` in Anführungszeichen, singt NEUTRINO trotzdem (vorher sang dann
  VOICEVOX oder die Vorschau-Stimme).
- **`datenordner.txt`** klappt auch, wenn der Windows-Editor ein unsichtbares Zeichen an den Anfang schreibt, und mit
  einem Ordner ohne Laufwerk (er liegt dann im Programmordner).
- **Kommandozeile:** Ein Wert außerhalb des Bereichs, z. B. `--bpm 300`, gibt eine Meldung statt eines Absturzes.

## 1.3.0

Diese Version macht Gesang, Melodie und Band besser. Jede Neuerung hat einen Schalter (oder Regler) und eine Option
auf der Kommandozeile; ausgeschaltet klingt alles wie in 1.2.

**Gesang** (Tab Gesang)

- **Tonhöhe glätten** (Regler, `--ohne-tonhoehe-glaetten`): schiefe Töne werden sanft zur Note gezogen, Vibrato und
  Übergänge bleiben.
- **Härte zähmen** (`--ohne-haerte-zaehmen`): wie das Plugin soothe2 werden nur die Frequenzen leiser, die bei hohen,
  lauten Tönen gerade schrill herausstechen.
- **Verzierungen** (Regler, `--ohne-verzierungen`): dezent wie in J-Pop und Vocaloid: Shakuri (von unten in den Ton),
  Fall am Phrasenende und Kobushi (ein kleiner Schlenker in langen Tönen). Am deutlichsten in der Ballade, im Kawaii
  Chiptune gar nicht.
- **Gesang im Groove** (`--ohne-gesang-im-groove`): je Stil singt die Stimme ein paar Millisekunden hinter dem Schlag
  (Ballade, City Pop, Lo-Fi) oder davor (Rock, Drum and Bass).
- **Gruppe** (Auswahl Gruppe, `--gruppe 3` oder `4`): drei oder vier deiner NEUTRINO-Stimmen singen den Refrain
  zusammen, im Panorama verteilt; jede Strophe und die Bridge singt reihum eine von ihnen allein.
- **Partikel erkennen** (Tab Text, `--ohne-partikel`): は, へ und を werden auch in reinen Kana richtig gesungen,
  Zahlwörter wie 一回 als „いっかい“; eigene Lesungen in `Lesungen.txt` im Datenordner („Wort=Lesung“).
- **Sektion „Sprechen“** (`[Sprechen]` im Text): eine Zeile wird frei gesprochen, nicht im Takt, mit Hall, wie am
  Telefon oder trocken (Auswahl „Sprechen klingt“, `--sprechen-klang`). Braucht VOICEVOX.
- **DiffSinger-Ausdruck** (`--ohne-diffsinger-ausdruck`): hauchiger in der Strophe, mehr Spannung im Refrain und auf
  hohen Tönen, lange Töne werden zum Ende hin hauchiger.

**Melodie** (Tab Song)

- **Beste Melodie suchen** (`--ohne-beste-melodie`): jede Sektion wird 30-mal geschrieben, es singt die Fassung mit
  den meisten Punkten (klarer Höhepunkt, Schritte und Sprünge gemischt, wiederkehrende Motive).
- **Auftakte und Synkopen** (`--ohne-auftakte`): Phrasen beginnen vor dem Takt, betonte Töne kommen eine Achtel früher.
- **Spannungstöne** (`--ohne-spannungstoene`): Vorhalte, die sich auflösen, und lange Refrain-Töne auf None und Sexte.
- **Höhepunkt im letzten Refrain** (`--ohne-hoehepunkt`): der letzte Refrain endet auf dem höchsten Ton des Songs.
- **Triolen** (`--ohne-triolen`): Achteltriolen und punktierte Achtel, als echte Triolen für NEUTRINO.
- **Akkord-Würze** (Regler, `--ohne-akkord-wuerze`): Zwischendominanten, Leihakkorde, verminderte Durchgänge, sus4 und
  die Marusa-Folge im Refrain.
- **KI-Melodie (Versuch, ab Werk aus)** (Tab Pfade, `--ki-melodie`): das Modell der KI-Begleitung schlägt vier
  Refrain-Melodien vor; singt eine besser als die komponierte, singen alle Refrains sie. Braucht die eingerichtete
  KI-Begleitung.

**Band** (Tab Band)

- **Eigenes Intro-Riff** (Tab Song, `--ohne-intro-riff`): Intro, Zwischenspiel nach dem ersten Refrain und Outro
  bekommen ein eigenes Riff statt der Refrain-Melodie.
- **Kime, Stopps und Fills** (`--ohne-kime`): die ganze Band spielt dieselben Akzente, setzt kurz aus und spielt am
  Ende der Phrasen kleine Läufe.
- **Band im Groove** (`--ohne-band-groove`): Bass, Gitarre und Klavier spielen im Timing des Schlagzeugers.
- **Bass-Läufe** (`--ohne-bass-laeufe`): Läufe zum nächsten Akkord, Fills, Oktaven im Refrain, im City Pop Funk mit
  abgedämpften Tönen.
- **Läufe** (`--ohne-laeufe`): Klavierläufe, ein Glissando vor dem Refrain, Streicher, die in den Refrain laufen, die
  Hook vom Klavier in Oktaven.
- **Anison-Grooves** (`--ohne-anison-grooves`): in schnellen Songs 2-Beat im Refrain, Disco-Hi-Hats, Tom-Groove,
  Snare-Wirbel und Becken-Stopps.
- **Aufbau in der Sektion** (`--ohne-aufbau`): die erste Strophe beginnt nur mit Klavier oder Gitarre, jeder Refrain
  bekommt in der zweiten Hälfte eine Schicht mehr.
- **Surge-Klänge** (Einrichten › Surge XT, etwa 50 MB; `--ohne-surge-klaenge`): Supersaw, Pluck, Chip-Lead,
  Future-Bass-Akkorde und Reese-Bass spielen Werks-Klänge des kostenlosen Synthesizers Surge XT.
- **Verstärker** (Einrichten › Gitarren-Verstärker, etwa 1 MB; `--ohne-verstaerker-modelle`): verzerrte E-Gitarren
  spielen über Modelle echter Verstärker (Neural Amp Modeler): Marshall JCM2000 für Overdrive, Peavey 6505+ für
  Distortion. Das Rendern dauert damit etwas länger.

**Mix** (Tab Mix)

- **Druck** (`--ohne-druck`): Parallelkompression auf dem Schlagzeug, ein Bus-Kompressor, der die Band zusammenhält,
  und ein Mehrband-Kompressor im Master.

**Behoben**

- Ein unter „Klänge aus dem VST-Instrument“ gespeicherter Klang verlor die Töne ganz am Anfang der Spur.

## 1.2.2

Fehler aus dem Test von 1.2.1 behoben.

- **Automatische Bewertung lief immer noch nicht** („[Errno 22] Invalid argument“ bei `config.json`): Das Modell lag
  als Verknüpfungen im Ordner, und manche Windows-PCs öffnen solche Verknüpfungen nicht (wie damals bei uv). Jetzt
  liegen echte Dateien dort; was schon geladen war, wird beim nächsten Bewerten umgestellt, ohne es neu zu laden.
  Dasselbe gilt für die KI-Begleitung und den Klang-Veredler.

## 1.2.1

Fehler aus dem ersten Test von 1.2.0 behoben.

- **Automatische Bewertung lief nicht** („No module named 'requests'“): Audiobox braucht das Paket requests, bringt
  es aber nicht mit. Die Setup.exe lädt es jetzt in eine schon eingerichtete Bewertung nach, du musst nichts tun.
  Fehlt der Bewertung einmal ein Paket, sagt System prüfen welches, und Hilfe › Einrichten bietet sie wieder an
  (lädt nur das Fehlende).
- **System prüfen lief doppelt:** „Prüfen“ in einem zweiten Fenster „System prüfen“ startete eine zweite Prüfung
  daneben. Beide sangen den Probesong in denselben Ordner und löschten sich gegenseitig die Gesangsdateien, daher die
  Fehler bei Chor, Flächen und „Ganzer Song“. Jetzt läuft immer nur eine; jedes Fenster zeigt sie an.
- Das eigene Fenster hat wieder sein Symbol, und die SyntaxWarnings von pydub im schwarzen Fenster sind weg.

## 1.2.0

Diese Version bringt neue Arten von Songs, mehr Ausgaben und mehr Hilfe beim Schreiben. Jede Neuerung hat einen
Schalter und eine Option auf der Kommandozeile; ausgeschaltet klingt alles wie in 1.1.

**Neue Songs**

- **3/4- und 6/8-Takt** (Tab Song › Takt, `--takt`): Walzer mit Bum-Tschak-Tschak oder wiegender 6/8-Takt. Im
  6/8-Takt zählt das Tempo die punktierten Viertel.
- **Rap-Teil** (Sektion „Rap“, `[Rap]` im Text): ein dichter Rhythmus fast auf einem Ton, gesprochen von einer
  VOICEVOX-Sprechstimme (Tab Gesang › Rap-Teil). Ohne VOICEVOX singt die Gesangsstimme ihn.
- **Eigener Text für Wiederholungen:** `[Verse 2]` oder `[Chorus 3]` geben diesem Vorkommen seinen eigenen Text auf
  dieselbe Melodie.
- **Idol-Rufe:** „はい！はい！“ (bei Rock „おい！“) in den Pausen der Hauptstimme und „ふっふー“ vor dem Refrain,
  von mehreren Stimmen gerufen.
- **Vocal Chops:** Schnipsel der Hauptstimme spielen im Drop einen Riff (Future Bass auch im Intro).
- **Ritardando:** Eine Ballade mit Outro wird zum Schluss langsamer, der letzte Akkord klingt aus.
- **Remix** (Knopf am fertigen Song, `--remix STIL`): derselbe Song mit Band, Tempo und Klang eines anderen Stils.
- **Song-Rezepte** (Tab Song, `--rezept`): neun fertige Ausgangspunkte mit eigenem Beispieltext, z. B. „Hologram
  Star (wie Idol)“ mit Rap-Teil und Rufen oder „Walzer im Mondlicht (3/4)“.

**Besserer Klang**

- **Flügel, E-Bass und E-Gitarre aus echten Aufnahmen** (Einrichten › „Flügel, Bass und Gitarre aus Aufnahmen“,
  etwa 550 MB).
- **Echte Grooves** spielen auch beim leichten Grund-Swing (bis 0,2).
- **Off-Vocal und A-cappella** als eigene MP3, so laut wie im Song.
- **True Peak:** Der Limiter hält auch die Spitzen zwischen den Samples unter -1 dBTP.

**Ausgaben**

- **MP3-Tags:** Titel, Stimme, Stil, Tempo, Tonart, Liedtext und ein Titelbild in jeder MP3.
- **Lyric-Video in 1080p** im Farbverlauf des Stils, Text und Wellenform in seinen Farben; oder ein eigenes
  Hintergrundbild (Tab Pfade, `--video-hintergrund`).
- **Projekte:** Der Gesang jedes Songs bleibt im Verlauf liegen. „Wieder öffnen“ baut Band und Mix neu, ohne dass
  NEUTRINO noch einmal singt.

**Bedienung**

- **Text-Helfer** im Tab Text: pro Zeile die Silben gegen den Platz in ihrer Phrase (rot = zu viele), der Endvokal
  als Reimbuchstabe und wie Kanji gelesen werden.
- **Restzeit** aus früheren Läufen derselben Art und eine **Windows-Meldung**, wenn ein längerer Lauf fertig ist.
- **Tastenkürzel:** Leertaste spielt, Strg+Enter erzeugt, Strg+Z nimmt die letzte Änderung an den Noten zurück.
- **Speicherplatz** im Einrichten-Assistenten: wie viel jeder Baustein, die Songs und die Projekte belegen, mit
  „Entfernen“, „Projekte löschen (Songs bleiben)“ und „Aufräumen“.

**Unter der Haube**

- Ein Test prüft für jeden Schalter, dass er wirklich etwas ändert. Gefunden: Hauchigkeit und Schimmer der
  Vorschau-Stimme sangen nicht neu.
- pipeline.py ist in Gesang, Spuren und Mix aufgeteilt.

## 1.1.0

Diese Version macht den Gesang besser. Jede Neuerung hat einen Schalter im Tab Gesang (oder bei den Vorbildern) und
auf der Kommandozeile.

**Noten, die NEUTRINO gut singen kann**

- Lange Vokale und Melismen schreibt die App als Haltezeichen ー statt als neue Silbe (タワー statt たわあ).
- **Atemzeichen:** Nach spätestens zwei Takten Gesang wird in einer kurzen Pause geatmet; eine Zeile ganz ohne Pause
  bekommt nach vier Takten ein Atemzeichen. NEUTRINO trennt dort die Phrasen.
- **Schnelle Stellen:** Zwei sehr kurze Töne mit Doppelvokal (か + い) singt NEUTRINO auf einem Ton.
- **Englisch als Katakana:** love → ラブ, I love you → アイ ラブ ユー (eigene Liste, dann alkana, dann e2k).
- **Singbare Melodie:** keine Sprünge über eine Quinte auf kurzen Silben, kein Spitzenton nur eine Sechzehntel lang,
  spätestens nach 8 Sekunden eine Atempause. Eingebaute Melodien ändert das selten, eigene Motive öfter.
- **Gesang swingt mit:** Swingt die Band (Lo-Fi oder Swing ab 0,2), setzen die Töne auf der zweiten Sechzehntel
  genauso später ein.

**NEUTRINO**

- **StyleShift pro Sektion:** Strophen tiefer und ruhiger, Refrains heller und kräftiger. NEUTRINO singt dafür
  zweimal, geschnitten wird in den Pausen. Die Ausgabe mit Tuning-Tool (.ex) kennt keinen StyleShift; dann singt
  NEUTRINO alles gleich, mit einem Hinweis im Protokoll.
- **Fassungen ohne Farbsprung:** Alle Fassungen haben denselben StyleShift und werden nur nach groben Fehlern
  gewertet, damit die Farbe nicht von Phrase zu Phrase springt.
- **Stimmen-Casting** (Knopf über den Noten): Jede installierte Stimme singt den Refrain, du hörst sie nebeneinander
  und merkst dir eine Lieblingsstimme je Stil.
- **Support-Stimme (Versuch):** Eine zweite NEUTRINO-Stimme gibt der Hauptstimme eine andere Nuance, z. B. MERROW
  mit SOMA. Braucht eine NEUTRINO-Ausgabe mit `Run_support_model.bat`, ab Werk aus.
- **Gesangs-Check** unter dem Player: „Gesungen von NEUTRINO 3.2.2, MERROW, Grafikkarte“, oder eine rote Warnung,
  wenn die Vorschau-Stimme gesungen hat. Einrichten rät bei NEUTRINO älter als 3.2.2 zum Update.
- **Vibrato und Übergänge mit Praat-PSOLA** statt WORLD: Die Stimme behält ihren Klang, statt rau zu werden.

**Begleitstimmen**

- Die zweite Stimme wechselt von Refrain zu Refrain: nur auf Phrasenenden, Terz darunter, darüber und Oktave.
- Jede Harmonie ist gedoppelt, links und rechts.
- **Gesungene Flächen** („Uuh“, „Aah“) im Refrain statt des Keyboard-Chors.
- **Ad-libs** im letzten Refrain: kurze Rufe und Echo-Antworten in den Lücken.

**Klang und Mix**

- **Die Band macht dem Gesang Platz:** Wie das Plugin Trackspacer senkt die App in der Band genau die Frequenzen ab,
  in denen gerade gesungen wird (bis 3 dB).
- **Der Gesang reitet auf der Band:** Er steht immer gleich weit über der Band (bis 4 dB).
- **Gesangsklang wie im Vorbild:** die Klangkurve des Vorbild-Gesangs in Terzbändern, höchstens 4 dB (braucht Demucs).
- **Platte aus Impulsantwort** statt des einfachen Halls; eigene Räume als WAV im Ordner `Hall`. Das Delay wird
  leiser, solange gesungen wird.
- **Lautstärke pro Silbe:** Betonte Silben etwas lauter, weicher Einsatz am Phrasenanfang.
- **Echte Atmer:** Liegen Atem-Aufnahmen im Ordner `Atmer`, nimmt die App sie statt des Rauschens.
- **Kette pro Stimme und Stil:** eigene Klangeinstellungen für helle und tiefe Stimmen, Ballade weicher, Rock mit mehr
  Sättigung.
- **Airwindows-Effekte** (Einrichten, etwa 15 MB): Bandsättigung ToTape9 auf dem Gesang und ein analoges Mischpult
  (Console7) über alle Spuren.
- **Stil-Effekte:** Telefon in der ersten Zeile, Stottern vor dem Refrain, harter Tune im Refrain, verschobene
  Formanten. Jeder Stil nimmt, was zu ihm passt.

**Selbst Hand anlegen**

- **Eigene Gesangsspur:** Eine WAV, die du woanders gesungen oder bearbeitet hast, ersetzt die Hauptstimme und wird an
  den Noten ausgerichtet. Die Begleitstimmen singt weiter die Engine.
- **Noten für Tuning-Tools** (Knopf über den Noten): MusicXML, UST und MIDI mit einer kurzen Anleitung als ZIP.
- **Eine Phrase neu singen:** Doppelklick auf einen Ton in der Piano-Roll, dann mit anderem StyleShift oder anderer
  Stimme. NEUTRINO singt nur diese Phrase, der Rest bleibt.

**Weitere Engines**

- **VOICEVOX singt laut und leise selbst:** Lautstärke pro Silbe und Ausdruck pro Phrase gehen direkt in den Gesang.
- **DiffSinger (Versuch):** singt mit Stimmen für OpenUtau (Ordner mit `dsconfig.yaml`). Die App findet sie in
  OpenUtau oder im Ordner `DiffSinger`. Läuft auf dem Prozessor, etwa doppelt so lang wie der Song. Jede Stimme hat
  ihre eigene Lizenz.

## 1.0.2

- Beim Installieren zeigt ein schwarzes Fenster, welche Bibliotheken gerade laden. Geht etwas schief, bleibt es mit
  der Meldung offen. Vorher stand die Setup.exe ohne Hinweis bei „Lade die Bibliotheken“.
- uv lädt ein Paket nach dem anderen. Mehrere große gleichzeitig blieben auf manchen PCs mitten im Download stehen
  (scipy und llvmlite bei 1,19 MB). Das gilt auch für Einrichten, z. B. für PyTorch.

## 1.0.1

- Die Setup.exe bringt ihr eigenes Python mit. Vorher brach der Start auf manchen PCs ab mit „Failed to inspect Python
  interpreter … os error 448“, weil Windows die Python-Verknüpfungen von uv in AppData gesperrt hat.
- Die Setup.exe lädt beim Installieren kein Python mehr herunter, nur noch die Bibliotheken.

## 1.0.0

**Installieren und Einrichten**

- **Setup.exe** ohne Adminrechte, mit Eintrag im Startmenü. Updates findet die App selbst („Update da“ oben) und
  installiert sie mit einem Klick; deine Daten bleiben.
- Einstellungen, Songs, Vorlagen, Vorbilder und Motive liegen jetzt in **Dokumente\Vloid Songs**. Beim ersten Start
  zieht die App alles aus dem Programmordner dorthin um.
- **Einrichten** lädt Klänge und Modelle aus der App heraus, mit Platzbedarf, Fortschritt und Abbrechen. Die
  einzelnen setup_….py-Skripte braucht es dafür nicht mehr.
- **Hilfe-Menü** (Fragezeichen oben rechts): Erste Schritte, Fehlerbehebung, Einrichten, System prüfen,
  Fehlerbericht speichern, Updates, Was ist neu, Credits.
- **System prüfen** probiert jeden Baustein kurz echt aus und zeigt, was läuft und was fehlt.

**Stabil**

- **Abbrechen** beendet einen Song sofort, auch mitten in NEUTRINO oder ACE-Step.
- Stürzt die App mitten in einem Song ab, bietet sie beim nächsten Start an, **weiterzumachen**.
- Hat sich am Gesang nichts geändert, singt NEUTRINO nicht neu (z. B. wenn du nur den Mix änderst).
- Ein **Protokoll** liegt unter Protokolle\vloid_songs.log; **Fehlerbericht speichern** packt es mit Einstellungen und
  Systeminfo in ein ZIP.

**Gesang**

- **Comping:** Bei mehreren Fassungen kommt jede Phrase aus der saubersten.
- **Studio-Kette:** leichte Bandsättigung, Hall und Delay je Sektion und eine echte Doppelung im Refrain.
- **Ausdruck pro Phrase:** Jede Zeile wird zu ihrem höchsten Ton hin lauter und heller.
- **Romaji:** `kimi no koe` wird japanisch gesungen, auch gemischt mit Kana und Kanji.

**Band**

- **Echtes Schlagzeug** aus dem DRS Kit, im Studio aufgenommen, mit mehreren Anschlag-Schichten.
- **Grooves und Fills echter Schlagzeuger** aus dem Groove MIDI Dataset.
- Der Bass spielt Ghost-Notes und Slides, die Gitarre schlägt je nach Teil anders an.
- **Mix pro Instrument wie die Vorbilder:** Demucs zerlegt deine Vorbild-Songs in Gesang, Schlagzeug, Bass und Rest,
  und der Mix bringt diese Gruppen deines Songs auf dieselben Abstände und dieselbe Helligkeit.
- **KI-Begleitung (Versuch):** Der Anticipatory Music Transformer schreibt Klavier, Gitarre, Streicher, Synths und
  Bläser zu Melodie, Bass und Schlagzeug. Ab Werk aus, einschalten unter Pfade.

**Alltag**

- **Entwurf:** ein Song in etwa einer Minute ohne NEUTRINO; „Richtig machen“ macht ihn dann mit Gesang.
- **Song-Bibliothek:** Suche, Favoriten, Sortieren nach Note oder Name, eigene Namen und Notizen. Favoriten und Songs
  mit Namen bleiben immer.
- **Album über Nacht:** bis zu 30 Songs am Stück, morgens nach Note sortiert, mit Wiedergabeliste.
- **Fertig für YouTube:** MP3, Video, Titelbild und Beschreibung in einem eigenen Ordner.
- Das Mischen ist schneller.

Jede neue Funktion hat einen Schalter; welcher wo steht, zeigt Hilfe › Erste Schritte.

