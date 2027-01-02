# Testliste für Vloid Songs 1.17.0

## Noch offen aus 1.8: gezielte Reparatur und Vergleich

- [ ] Einen kurzen Song mit NEUTRINO erzeugen. Unter dem Player eine Phrase anhand von Text und Zeit auswählen,
      StyleShift ändern und „Phrase neu singen“ wählen. Die neue Fassung hören; der ursprüngliche Song bleibt im Verlauf.
- [ ] Die übrigen Gesangsphrasen und die Band mit dem Original vergleichen: keine ungewollten Änderungen.
- [ ] Während einer Reparatur abbrechen. Das Original muss weiterhin spielen; erneut reparieren muss funktionieren.
- [ ] Eine Fassung aus dem Verlauf öffnen und erneut eine einzelne Phrase reparieren.
- [ ] In der einfachen Ansicht einen Song erstellen, dann in die Profi-Ansicht wechseln: Text und Stimme bleiben.
- [ ] Ersten und letzten Refrain vergleichen. Bei einem Breakdown steigt die volle Band erst nach der Pause ein.
- [ ] Auf einem Windows ohne vorherige Installation die Setup.exe installieren, starten und deinstallieren;
      eigene Songs und Einstellungen müssen erhalten bleiben.

Etwa zwei Stunden auf deinem PC, davon viel Warten. 1.1 bis 1.7 sind noch nicht ganz getestet, deshalb stehen
ihre Punkte (A bis N) weiter hier; neu sind Teil O (die Song-Werkstatt, 1.13), Teil P (die Werkstatt fragt, 1.14),
Teil Q (die neue Oberfläche, 1.15), Teil R (Plugins, Hör-Check, Ausfälle, Teilsingen, Refrain-Rhythmus, 1.16) und
Teil S (bessere Songs, 1.17), und die sind die wichtigsten. Wenig Zeit: nur S.
Hak ab, was klappt, und schreib zu allem anderen eine Zeile, was passiert ist. Am Ende **Hilfe › Fehlerbericht speichern** und das ZIP zusammen mit der
Liste zurückschicken.

**Vergleichen:** Bei Klangfragen im Tab Song „Seed festhalten“ anhaken, den Song einmal mit und einmal mit dem
genannten Schalter aus erzeugen und im Tab Verlauf mit A und B hin- und herschalten.

## A. Installieren (5 Minuten)

- [ ] `VloidSongs-Setup-1.17.0.exe` von der Release-Seite starten, durchklicken. Am Ende startet die App von selbst.
- [ ] Im Startmenü gibt es „Vloid Songs“, und es startet die App.
- [ ] `Dokumente\Vloid Songs` gibt es, mit `Songs` und `Einstellungen.json`.
- [ ] Hattest du vorher den entpackten Ordner: In Einrichten unter „Deine Daten“ den alten Ordner wählen,
      „Übernehmen“. Deine alten Songs stehen danach im Tab Verlauf.

## B. Einrichten und System prüfen (8 Minuten, meist Warten)

- [ ] Einrichten: NEUTRINO-Ordner wählen (der mit `bin` und `model`). Darunter steht die NEUTRINO-Version.
- [ ] Die vorausgewählten Bausteine laden, dazu „Echtes Schlagzeug“ und „Echte Grooves“, falls nicht angehakt.
      Der Fortschritt läuft, am Ende steht bei jedem „eingerichtet“.
- [ ] Hilfe › System prüfen › „Prüfen“. Notiere jede Zeile mit ✗ und ihre Meldung. Zum Schluss entsteht ein kurzer
      Song; spielt er?

## C. Entwurf, Romaji und Gesang (6 Minuten)

- [ ] Tab Text: Unter `[Chorus]` eine Zeile in Romaji (`kimi no koe ga kikoeru`) und eine in Kana. Rechts stehen
      beide als Kana.
- [ ] Oben „Entwurf“: Nach etwa einer Minute spielt ein Song, die Melodie als Synth, ohne Gesang.
- [ ] „Richtig machen“: derselbe Song mit NEUTRINO. Singt er die Romaji-Zeile japanisch und richtig?
- [ ] Tab Gesang, Fassungen auf 2, „Song erzeugen“. Klingt der Gesang gleichmäßiger? (Im Protokoll steht „Phrasen
      aus den saubersten Fassungen“ und welche Fassung wie oft drankam.)

## D. Klang (4 Minuten)

- [ ] Stil Rock oder J-Pop Energy, „Song erzeugen“. Unter „Anhören“ das Schlagzeug allein: klingt es wie ein echtes
      (verschiedene Schläge, Fills am Ende der Teile)?
- [ ] Bass und Gitarre allein anhören: Ghost-Notes und Slides im Bass, die Gitarre schlägt im Refrain anders an als
      in der Strophe.
- [ ] Gesamteindruck in einem Satz: besser, gleich oder schlechter als vor 1.0.0?

## E. Abbrechen und Weitermachen (3 Minuten)

- [ ] „Song erzeugen“, während NEUTRINO singt „Abbrechen“. Es hört innerhalb weniger Sekunden auf.
- [ ] „Song erzeugen“, während NEUTRINO singt das App-Fenster schließen. Neu starten: Die App bietet „Weitermachen“
      an, und der Song wird fertig.

## F. Bibliothek und YouTube (4 Minuten)

- [ ] Tab Verlauf: einem Song mit dem Stift einen Namen und eine Notiz geben. Die Suche findet ihn über ein Wort aus
      der Notiz; ★ zeigt nur Favoriten; „Beste Note zuerst“ sortiert.
- [ ] Unter dem Player „Fertig für YouTube“. Der Ordner geht auf, darin MP3, MP4, `Titelbild.png` und
      `Beschreibung.txt`. Passt das Titelbild? Spielt das Video mit Text?

## G. Hilfe-Menü (1 Minute)

- [ ] Hilfe › Erste Schritte, Fehlerbehebung, Was ist neu und Credits gehen auf.
- [ ] Hilfe › Nach Update suchen meldet „Deine Version 1.6.0 ist die neueste.“ (oder zeigt eine neuere).

## H. Gesang 1.1 (10 Minuten)

- [ ] Einrichten: „Airwindows-Effekte“ laden. Danach steht dort „eingerichtet“.
- [ ] Tab Text: unter `[Chorus]` eine Zeile `I love you` dazuschreiben. Rechts steht アイ ラブ ユー.
- [ ] „Song erzeugen“ mit NEUTRINO. Unter dem Player steht „Gesungen von NEUTRINO …, MERROW, Grafikkarte“. Steht dort
      „Prozessor“ oder eine rote Warnung, schreib sie ab.
- [ ] Klingt die Strophe ruhiger und der Refrain heller und kräftiger? Im Protokoll steht „StyleShift pro Sektion“.
      Hast du die NEUTRINO-Ausgabe mit Tuning-Tool, steht dort stattdessen ein Hinweis; das ist richtig so.
- [ ] Refrain anhören: Die zweite Stimme ist links und rechts, im letzten Refrain gibt es Flächen und kurze Rufe.
      Klingt das wie eine Produktion oder eher störend?
- [ ] Über den Noten „Stimmen-Casting“. Jede installierte Stimme singt den Refrain; eine mit dem Herz merken.
- [ ] Doppelklick auf einen Ton in den Noten, StyleShift ändern, „Neu singen“. Nur diese Phrase klingt anders, und es
      geht schneller als ein ganzer Song.
- [ ] Über den Noten „Noten für Tuning-Tools“. Im ZIP liegen MusicXML, UST, MIDI und eine Anleitung.
- [ ] Stil Lo-Fi, „Song erzeugen“. Im Protokoll steht „Gesang swingt mit“; sitzt der Gesang im Groove?
- [ ] Gesamteindruck in einem Satz: Klingt der Gesang besser als in 1.0.2?

## I. Neu in 1.2 (15 Minuten)

- [ ] Einrichten: „Flügel, Bass und Gitarre aus Aufnahmen“ laden. Darunter unter „Speicherplatz“ stehen Songs,
      Projekte und Zwischenspeicher mit ihrer Größe, und neben jedem eingerichteten Baustein, wie viel er belegt.
- [ ] Tab Song › Song-Rezepte: „Hologram Star (wie Idol)“ laden, „Song erzeugen“. Im Tab Text steht der Beispieltext.
      Während der Song entsteht, steht beim Schritt „noch etwa … Min.“ (ab dem zweiten Song dieser Art).
- [ ] In ein anderes Fenster wechseln, bis der Song fertig ist: Windows meldet sich unten rechts.
- [ ] Im Refrain rufen mehrere Stimmen „はい！はい！“, davor „ふっふー“. Läuft VOICEVOX, spricht im Rap-Teil eine
      Sprechstimme im Takt; ohne VOICEVOX singt NEUTRINO ihn. Passt das, oder stört es?
- [ ] Rezept „Walzer im Mondlicht (3/4)“: Klingt es nach Walzer (Bum-Tschak-Tschak)? Wird es am Ende langsamer, und
      klingt der letzte Akkord aus?
- [ ] Tab Song › Takt 6/8, Stil Ballade, Tempo 60. Wiegt der Song in Dreiergruppen?
- [ ] Rezept „Sky Drop (Future Bass)“: Im Drop spielen Schnipsel der Stimme einen Riff (Vocal Chops).
- [ ] Unter dem Player „Remix als“ Rock, „Remix“: dieselbe Melodie und derselbe Text mit Rock-Band. Den alten Stil
      wählen bringt den alten Song zurück.
- [ ] Tab Text: eine sehr lange Zeile schreiben. Darunter steht sie rot („zu viele für ihre Phrase“). `[Verse 2]` mit
      eigenem Text dazuschreiben, Song erzeugen: Singt die zweite Strophe den neuen Text?
- [ ] Tab Verlauf: bei einem älteren Song „Wieder öffnen“. Er ist schneller fertig als neu, weil NEUTRINO nicht noch
      einmal singt.
- [ ] Im Songs-Ordner liegen `final_song_offvocal.mp3` (ohne Gesang) und `final_song_acappella.mp3` (nur Gesang). Die
      MP3 auf dem Handy oder im Explorer zeigt Titel und Titelbild.
- [ ] „Lyric-Video (MP4)“: 1920×1080 im Farbverlauf des Stils, der Text in der Farbe des Stils. Danach unter Pfade ein
      eigenes Hintergrundbild wählen und noch einmal: Liegt der Text gut lesbar auf dem Bild?
- [ ] Tastenkürzel: Leertaste spielt und hält an. Einen Ton in den Noten verschieben, Strg+Z: Er springt zurück.
      Strg+Enter erzeugt einen Song.
- [ ] Einrichten › „Aufräumen“: Es meldet, wie viel frei wurde.

## J. Neu in 1.3 (25 Minuten)

- [ ] Einrichten: „Surge XT“ und „Gitarren-Verstärker“ sind angehakt; „Ausgewählte einrichten“ lädt beide ohne Fehler.
- [ ] Stil Ballade, Song erzeugen. Klingen die Töne gerader und die Übergänge natürlich? Hörst du dezente
      Verzierungen (von unten in den Ton, kleiner Fall am Zeilenende)? Vergleich: Tab Gesang „Tonhöhe glätten“ und
      „Verzierungen“ auf 0. Zu viel, zu wenig, oder passt es?
- [ ] Tab Gesang › Gruppe: 3 Stimmen. Singen im Refrain drei Stimmen zusammen (links, Mitte, rechts) und in jeder
      Strophe eine andere allein?
- [ ] VOICEVOX starten. Im Ablauf „Sprechen“ vor den letzten Refrain setzen, im Text `[Sprechen]` und darunter eine
      Zeile. Wird sie frei gesprochen, mit Hall, während die Band leise spielt? Danach „Sprechen klingt“ auf Telefon.
- [ ] Tab Text: eine Zeile „きみは そらへ 一回だけ“ schreiben. Singt NEUTRINO „きみわ そらえ いっかい“?
- [ ] Stil J-Pop Energy: Ist der Refrain eingängiger als in 1.2? Endet der letzte Refrain auf dem höchsten Ton? Hat
      das Intro ein eigenes Riff, und kommt nach dem ersten Refrain ein kurzes Zwischenspiel?
- [ ] Tab Song › Akkord-Würze auf 1: Klingen die Akkorde bunter (wie in Anime-Songs), oder zu schräg?
- [ ] Stil Rock, Tempo 170: Hörst du im Refrain den schnellen 2-Beat, Snare-Wirbel vor dem Refrain und Stellen, an
      denen die ganze Band gemeinsam akzentuiert oder kurz aussetzt? Läuft der Bass zum nächsten Akkord?
- [ ] Rock: Im Protokoll steht „Gitarre über Marshall JCM2000“ bzw. „Peavey 6505+“. Klingen die verzerrten Gitarren
      echter als mit Tab Band › Verstärker aus? Wie viel länger hat das Rendern gedauert?
- [ ] Stil City Pop: Spielt der Bass funkige Oktaven mit abgedämpften Tönen? Beginnt die erste Strophe nur mit
      Klavier oder Gitarre, bevor Bass und Schlagzeug dazukommen?
- [ ] Stil Future Bass: Im Protokoll steht „Surge XT spielt pluck“ und „fb_chord“. Klingen Pluck und Akkorde voller
      als mit Tab Band › Surge-Klänge aus? Kawaii Chiptune: Klingt der Chip-Lead nach Gameboy?
- [ ] Tab Mix › Druck aus und an: Hat das Schlagzeug mehr Druck, klingt die Band mehr wie aus einem Guss, ohne dass es
      pumpt?

## K. Neu in 1.4: Charakter und Stimme (20 Minuten)

Hier geht es darum, ob die Songs jetzt verschieden genug klingen und die Stimme schöner ist. Für die Vergleiche
„Seed festhalten“ anhaken und im Tab Verlauf mit A und B umschalten.

- [ ] Hilfe › Einrichten: Welche NEUTRINO-Ausgabe steht dort? Ist sie älter als 3.2.2, die neue von
      studio-neutrino.com installieren (kostenlos, die Stimmen in `model` legen, in Einrichten den neuen Ordner
      wählen). Das ist der größte Schritt für eine schönere Stimme.
- [ ] Drei Songs hintereinander im selben Stil (Seed-Feld leer), z. B. J-Pop Energy. Klingen sie verschieden (andere
      Klänge, anderer Groove, anderes Intro, anderer Schluss)? Im Protokoll steht bei jedem eine Zeile „Charakter: …“.
- [ ] Je einen Song in Ballade, Rock, City Pop und Kawaii Chiptune. Erkennst du die Stile blind am Klang, an den
      Akkorden und an der Art, wie die Melodie singt (Ballade gebunden, Kawaii kurz und hüpfend, Rock gerufen, City
      Pop zurückgelehnt)?
- [ ] Ballade gegen Lo-Fi gegen Rock: Klingt der Raum verschieden (Ballade großer Hall, Lo-Fi klein und dumpf, Rock
      trocken)? Vergleich: Tab Mix „Klangbild je Stil“ aus.
- [ ] Stil Rock: Spielt die Gitarre vor dem Refrain abgedämpft und geht im Refrain mit Powerchords auf?
- [ ] Ein Song mit MERROW bei 160 BPM: Steht im Protokoll „MERROW singt laut NEUTRINO am schönsten bei 80 bis 140 BPM“
      und eine Stimme, die besser passt? Dasselbe bei 120 BPM: klingt sie sauberer?
- [ ] Stimme: einmal mit, einmal ohne „Sanfte Nachbearbeitung“ und „Weichere Gesangskette“ (Tab Gesang). Klingt sie
      mit beiden runder und weniger rau oder spitz? Ist sie noch deutlich genug zu verstehen?
- [ ] Gefällt dir ein Stil nach dem Update weniger? Dann den Schalter nennen, der es ändert (Akkorde, Melodie,
      Arrangement, Charakter, Klangbild), und was dich stört.

## L. Neu in 1.5: Video, Stile, Songs, Stimme, Charakter (30 Minuten)

Zwei Dinge konnte ich hier nicht echt ausprobieren, weil ihre Modelle von Hugging Face kommen und das bei mir gesperrt
ist: den Hör-Check und die KI-Bilder. Bitte die beiden zuerst.

- [ ] Hilfe › Einrichten › „Hör-Check für den Text“ (etwa 500 MB). Läuft es durch? Danach einen Song mit NEUTRINO:
      Steht unter dem Player „Hör-Check: …“? Passen die undeutlichen Zeilen zu dem, was du hörst? Liegt
      `hoer_check.txt` im Songordner? Wie lange hat der Hör-Check gedauert (steht im Protokoll)?
- [ ] Hilfe › Einrichten › „KI-Bilder fürs Video“ (etwa 4 GB). Läuft es durch? Dann „Video-Vorschau (10 s)“: Ist
      hinter dem Refrain ein gemaltes Bild, das zum Stil passt? Wie lange dauerte das erste Bild?
- [ ] Tab Video: „Video-Vorschau (10 s)“ in drei Stilen (z. B. J-Pop, Ballade, Kawaii). Passt die Szene zum Stil?
      Bewegt sich das Bild auf den Schlägen? Ist irgendetwas im Bild, das nicht zum Song passt?
- [ ] Text mit Kanji und einer Übersetzungszeile („> …“ unter einer Zeile) schreiben, Video bauen. Stehen Kanji,
      Romaji und Deutsch untereinander, und wird die Übersetzung nicht gesungen?
- [ ] Ein Text mit 雨 oder 星: Regnet es oder funkeln Sterne, solange die Zeile läuft?
- [ ] „Bewegung“ auf „ruhig und elegant“ und auf „viel Bewegung“: Gefallen dir beide? Blitzt nichts unangenehm?
- [ ] „Fertig für YouTube“: Stehen in der Beschreibung Kapitel („0:00 Intro …“)? Springt YouTube beim Hochladen an
      die richtigen Stellen?
- [ ] Je ein Song in Wafuu-Rock, Electro-Swing und Hyperpop. Klingt Wafuu japanisch (Shamisen, Koto, Taiko),
      swingt Electro-Swing, ist Hyperpop schrill und voll?
- [ ] Tab Song, Vorbilder: einen Lieblingssong angeben, „Ablauf und Akkorde übernehmen“. Stimmen Ablauf und Takte
      ungefähr mit dem Vorbild überein? Klingt dein Song danach im Aufbau wie das Vorbild?
- [ ] Ein Song mit „Beste Melodie suchen“: Liegt das Wort, das im Refrain am öftesten vorkommt, hoch oder lang?
      Bleibt der Refrain eher im Ohr?
- [ ] Ein Song mit drei Refrains: Ist der erste schlanker und der letzte am vollsten?
- [ ] Stimme mit und ohne „Ausdruck aus dem Text“, „Lange Töne leben“ und „Lebendige Doppelung“ (Tab Gesang): Klingt
      sie mit allen dreien lebendiger und nicht seltsam?
- [ ] J-Pop Energy und Idol-Pop hintereinander: Klingen sie jetzt deutlich verschieden (J-Pop wie eine Anison-Band
      mit Gitarren, Idol wie Tanz-Pop mit Rufen vor dem Refrain)?
- [ ] Tab Band › Dein Produzentenstil: deinen Namen eintragen, zwei Songs in verschiedenen Stilen. Hörst du am Anfang
      beider Songs dieselben vier Töne? Steht dein Name im Abspann des Videos und in der MP3 („Name feat. …“)?
- [ ] Tab Verlauf: einem Song Daumen hoch für Klang geben, einem anderen Daumen runter für Groove, dann fünf neue
      Songs im selben Stil. Kommen die Klänge des ersten öfter vor? (Im Protokoll steht „Geschmack aus dem Verlauf“
      und bei jedem Song „Charakter: …“.)
- [ ] Tab Song: „Mischen mit“ Kawaii Chiptune bei 30 %, Stil Rock. Klingt es nach Kawaii-Rock? Gefällt dir die
      Mischung bei 50 % besser oder schlechter?

## M. Neu in 1.6: einfach, Hör-Duell, Text, Spannung, Handy (30 Minuten)

Vier Dinge konnte ich hier nicht echt ausprobieren: NEUTRINO im Hör-Duell, OneDrive, ein echtes Handy mit der Windows-
Firewall und das Laden von YouTube. Bitte die vier zuerst.

- [ ] Oben steht „Einfach“. Stil, Stimmung, Stimme, Länge und Qualität „Gut“ wählen, „Song machen“. Unter der
      Qualität steht danach „zuletzt etwa … Min.“; stimmt das ungefähr? Ist „Schnell“ deutlich schneller, klingt
      „Beste“ sauberer? Oben „Profi“: sind alle Tabs und Schalter wie vorher?
- [ ] **Hör-Duell** mit NEUTRINO: drei, vier Duelle. Hörst du bei jedem einen Unterschied? Wie lange dauert das erste,
      wie lange die weiteren? Danach „Übernehmen“: Sind die Schalter, bei denen du „B besser“ gesagt hast, aus? Sind
      die mit „gleich“ aus den Tabs verschwunden (Pfade & App › App, „Aufgeräumt“)?
- [ ] **OneDrive:** Liegt `Dokumente` bei dir in OneDrive? Dann einen Song erzeugen: Steht in Hilfe › Einrichten unter
      Speicherplatz „Der Ausgabeordner … liegt in OneDrive“ mit einem Ordner in `AppData\Local\Vloid Songs`? Liegt die MP3 in OneDrive unter
      `Songs\MP3`? Sind die alten Songs im Tab Verlauf noch da? Lädt OneDrive beim Erzeugen nichts mehr hoch?
- [ ] **Handy:** Hilfe › Handy als Fernbedienung einschalten, App schließen und neu öffnen. Fragt Windows nach dem
      Netzwerk („Private Netzwerke“ erlauben)? Zeigt derselbe Eintrag jetzt QR-Code, Adresse und Code? Mit dem Handy
      scannen: geht die App auf? Einen Song erzeugen, das Handy dabei weglegen (Bildschirm aus), nach dem Song wieder
      anschalten: Ist der Song da? „MP3 aufs Handy“: landet sie in den Downloads? Schläft der PC während des Songs
      nicht ein? Ein zweites Gerät ohne Code: fragt es nach dem Code? Während am PC ein Song entsteht, am Handy
      „Song machen“: Sagt es, dass auf einem anderen Gerät gerade ein Song entsteht (1.6.1)?
- [ ] **Video-Link:** Tab Song, „Video-Links als Vorbild“ einschalten, einen Link zu einem Song auf YouTube oder
      Niconico, „Messen“. Wie lange dauert es? Stimmen Tempo, Tonart und Ablauf ungefähr? „Ablauf und Akkorde
      übernehmen“ und einen Song erzeugen.
- [ ] **Text-Baukasten:** „Text bauen“, Thema Sommer, Stimmung hell, Titelwort 花火. Klingt der Text natürlich
      (bitte jemanden fragen, der Japanisch kann, wenn möglich)? Singt die App jede Zeile richtig? Zwei Zeilen tauschen,
      übernehmen, Song erzeugen: Passen die Zeilen in die Melodie, steht die Übersetzung im Video?
- [ ] **Spannungskurve:** Tab Song, unter dem Ablauf „Spannungskurve“ aufklappen. Den zweiten Refrain ganz nach oben,
      die Bridge ganz nach unten ziehen, „Seed festhalten“, Song erzeugen, dann „Wie der Stil“ und noch einmal. Hörst
      du im Verlauf mit A und B: Bridge ohne Schlagzeug am Anfang, zweiter Refrain kräftiger?
- [ ] **Stimmung:** in der einfachen Ansicht einmal ganz ruhig, einmal ganz wild (gleicher Seed). Klingt ruhig weicher
      und wild kräftiger, ohne seltsam zu werden?
- [ ] Tab Verlauf, ⓘ bei einem älteren Song: Stimmen Stil, Stimme und „Anders als jetzt“?

## N. Neu in 1.7: Video, Gesang und Melodie gerade gerückt (30 Minuten)

Drei Dinge konnte ich hier nicht echt ausprobieren: NEUTRINO mit dem neuen Vibrato, die KI-Bilder in 1024×576 und die
Schriften unter Windows. Bitte die drei zuerst. Für den Vergleich mit 1.6 gibt es zu jedem Schalter unten einen
`--ohne-…`-Schalter in der Kommandozeile (Anleitung › Kommandozeile).

- [ ] **Dieselbe Ballade wie in „lyric_video 3“:** im Tab Verlauf beim Song auf das Film-Symbol klicken (1.7.1).
      Fragt die App nach dem Namen, wenn er im Verlauf fehlt? Steht der Name dann oben und in der Titelkarte statt
      „Ballade“? Kommt stattdessen eine Meldung, schreib sie ab.
- [ ] **Video bis zum Ende (1.7.2):** Beim Lo-Fi-Song von heute (Seed 3848532) im Verlauf auf das Film-Symbol
      klicken. Entsteht das Video jetzt ohne „IndexError“, und läuft es bis zum letzten Ton?
- [ ] **Video-Knöpfe (1.7.1):** Die App neu starten und gleich „Lyric-Video (MP4)“ drücken: Nimmt sie den neuesten
      Song aus dem Verlauf? In der einfachen Ansicht: Stehen Lyric-Video, Video-Vorschau und „Fertig für YouTube“
      unter dem Player? Ist die Video-Vorschau nach einem Song anklickbar? Im Tab Video „Ruhiges, aufgeräumtes Video“
      aus, wieder ein Video: Ist es jetzt wie in 1.6?
- [ ] Im Refrain mit パスワード: Leuchten die Silben genau dann, wenn sie gesungen werden, bis zum Ende der Zeile? Sind
      die Romaji lesbar („pasuwaado pasuwaado ima kagayaite“)?
- [ ] Stehen die Akkorde mit ♭ (B♭, E♭), wenn der Song in g-Moll klingt? Steht im YouTube-Paket in der Beschreibung
      die Tonart, die man hört?
- [ ] Unten links: liegt nichts mehr übereinander? Die Beat-Punkte sind oben neben der Ablaufleiste. Hat das Spektrum
      unten keine Lücken mehr, und bewegt es sich mit dem Bass?
- [ ] **Ruhiges, aufgeräumtes Video:** eine Schrift für Text und Romaji, Zeilen blenden weich, Bilder blenden beim
      Sektionswechsel über, in den Chat-Blasen stehen Wörter aus der Zeile, das Funkeln lässt den Text frei. In der
      Ballade keine Notenlinie. Wirkt es ruhiger, oder fehlt dir etwas?
- [ ] **Schärferes Video** mit KI-Bildern: Sind die Bilder schärfer? Wie viel länger dauert das Video als vorher?
- [ ] **Platz für die Stimme im Refrain:** eine neue Ballade mit „Seed festhalten“, einmal mit und einmal ohne den
      Schalter (Tab Gesang). Hörst du die Stimme im Refrain besser, ohne dass die Band dünn klingt?
- [ ] **Vibrato auf langen Tönen** (NEUTRINO): Schwingen lange Töne am Ende einer Zeile sanft, statt gerade zu
      bleiben? Zu viel, zu wenig, zu früh?
- [ ] **Lage je Sektion:** Liegt der Refrain hörbar höher als die Strophe? Ist er für die Stimme zu hoch (quietschig)?
      Steigt die Bridge zum letzten Refrain?
- [ ] **Atmer:** Hilfe › System prüfen, Zeile „Atmer“: Was steht da? Stören die Atmer zwischen den Zeilen noch?
- [ ] **Lautstärke-Bogen:** Fängt die Ballade leiser an, ist der letzte Refrain am größten? Klingt sie am Ende aus,
      statt hart aufzuhören?

## R. Neu in 1.16: Plugins, Hör-Check, Ausfälle, Teilsingen, Refrain-Rhythmus (25 Minuten)

Den Plugin-Fehler habe ich auf deinem PC nachgestellt (Surge XT und Airwindows luden seit dem 16.10. bei keinem
einzigen Song) und den Grund gefunden: pedalboard nimmt unter Windows nur die Datei im VST3-Ordner an. Gehört habe ich
die beiden in einem Song unter Windows noch nicht. Auch nicht ausprobiert: der Hör-Check mit dem echten
faster-whisper, NEUTRINO beim Teilsingen (hier sang eine Attrappe) und wie die neuen Refrains klingen. Bitte die zuerst.

- [ ] **Surge XT und Airwindows:** Hilfe › System prüfen › Prüfen. Steht bei „Airwindows-Effekte“ und „Surge XT“ jeweils
      „lädt“? Dann einen Future-Bass-Song: klingen Supersaw und Bass anders (voller) als in 1.15? Das Hör-Duell vom
      31.10. („Airwindows-Bandmaschine: gleich“) galt nicht, weil Airwindows nie lud; wenn du magst, das Duell
      „Mix“ noch einmal machen.
- [ ] **Hör-Check:** einen Song mit NEUTRINO. Steht unter dem Player eine Zeile „Hör-Check: …“ mit einem Ergebnis
      statt eines Fehlers?
- [ ] **Ausfälle:** Steht unter dem Player eine gelbe Zeile „… geht gerade nicht“? Was steht darin, und hilft der
      Knopf daneben? Dieselben Zeilen zeigt Hilfe › System prüfen.
- [ ] **Off-Vocal per Knopf:** Ist ein Song spürbar schneller fertig als in 1.15 (Zeit steht unten beim Fortschritt)?
      Dann unter „Song verwenden“ „Off-Vocal + A-cappella“: entstehen beide MP3s im Ausgabeordner, und spielen sie im
      Player unter „Anhören“? Immer wie früher: Mix › Zusätzliche Dateien.
- [ ] **Nur Geändertes neu singen:** „Seed festhalten“, einen NEUTRINO-Song mit eigenem Text für Strophe 2
      („[Verse 2]“) machen. Dann ein Wort in Strophe 2 ändern und noch einmal erzeugen. Geht das Singen deutlich
      schneller, und steht im Protokoll „Nur Geändertes neu gesungen: … Phrasen“? Hörst du an den Schnitten (kurz vor
      und nach der geänderten Zeile) ein Knacken, einen Sprung in der Stimme oder einen abgeschnittenen Atmer?
      Aus: Tab Gesang › Gesang wie produziert › „Nur Geändertes neu singen“.
- [ ] **Refrain-Rhythmus:** drei Songs im selben Stil mit verschiedenen Seeds. Laufen die Refrains rhythmisch
      verschieden (Auftakte, Synkopen, lange Töne)? Der Steckbrief unter dem Player nennt den Rhythmus. Klingt einer
      davon schlechter als in 1.15? Zum Vergleich: Tab Song › Melodie und Akkorde › „Eigener Refrain-Rhythmus je
      Song“ aus, gleicher Seed.
- [ ] **Tempo-Feld:** im Tab Song „80“ ins Tempo tippen. Steht danach kein Fehler im Protokoll?
- [ ] **NEUTRINO-Ordner:** App zweimal starten. Steht beim zweiten Mal „P:\Vloid\NEUTRINO nicht gefunden“ nicht mehr
      im Protokoll? Unter Pfade & App steht jetzt der Ordner im Programmordner.
- [ ] **Aufräumen:** Hilfe › Einrichten, unten bei Speicher: Zeigen „Hör-Duell“ und „Alte Gesangsaufnahmen“ eine
      Größe? „Löschen“: bleiben deine Songs und die Ergebnisse der Hör-Duelle?

## S. Neu in 1.17: bessere Songs, Stil-Kacheln, Suche (20 Minuten)

Gemessen habe ich die Songs, gehört hast nur du sie. NEUTRINO hat die neuen Melodien noch nicht gesungen.

- [ ] **Drei neue Songs** in deinen Lieblingsstilen. Bleibt ein Refrain hängen? Klingt die Band voller?
- [ ] **Spielen die Instrumente zusammen?** Achte im Refrain auf Bassdrum, Bass und Klavier oder Gitarre. Zum
      Vergleich: Band › Lebendige Band › „Band wie aus einem Guss“ aus, gleicher Seed.
- [ ] **Gesang verständlich?** Die Band spielt jetzt unter der Stimme weiter. Verdeckt sie den Text? Dann Band ›
      Lebendige Band › „Band spielt unter dem Gesang weiter“ aus, gleicher Seed, und schreib, was besser ist.
- [ ] **Höhen:** Klingt der Mix heller, oder zischt er? Zum Vergleich: Mix › Mix-Funktionen › „Klangpolitur“ aus.
- [ ] **Hör-Duell:** „Melodie aus einem Motiv“, „Band wie aus einem Guss“, „Band spielt unter dem Gesang weiter“, „Bass mit eigenem Muster“ und
      „Klangpolitur“. Welche wählst du blind?
- [ ] **Oberfläche:** Stil per Kachel wählen; in der Profi-Ansicht „Hall“ suchen und einen Treffer anklicken.

## Q. Neu in 1.15: die neue Oberfläche (15 Minuten)

Hier lief die App im Browser des Containers (Chromium unter Linux, ohne Segoe UI, ohne japanische Schrift und mit
Schalterstellungen ab Werk). Nicht gesehen: wie sie im App-Fenster unter Windows aussieht, auf deinem Bildschirm und
mit deinen Einstellungen, auf einem echten Handy, und wie sich die Erklärungen beim Arbeiten anfühlen. Bitte das zuerst.

- [ ] **Erster Eindruck:** App starten. Sieht sie modern und aufgeräumt aus? Ist die Schrift gut lesbar (Segoe UI),
      auch die japanischen Zeichen im Text? Passt alles ins Fenster, ohne waagerecht zu scrollen?
- [ ] **Verständlich?** In jedem Bereich der Leiste links (Song, Text, Band, Gesang, Mix, Video, Pfade & App) ein paar
      Erklärungen unter den Schaltern lesen. Verstehst du, was die Schalter machen? Welche Erklärung ist unklar, falsch
      oder zu lang? Schreib den Schalter dazu.
- [ ] **Glühbirne:** oben rechts klicken. Verschwinden alle Erklärungen? Zeigt die Maus auf einem Schalter die
      Erklärung dann als Tooltip? App schließen und neu starten: bleiben sie aus? Wieder einschalten.
- [ ] **Gruppen:** im Tab Band „Lebendige Band“ zu- und aufklappen, einen Schalter darin umlegen. Ändert sich rechts
      „x von y an“? Findest du jeden Schalter, den du kennst, wieder (im Zweifel: Hilfe › Überblick)?
- [ ] **Leiste links:** bleibt sie beim Herunterscrollen im Tab Gesang sichtbar? Fehlt dir der alte Tab-Streifen?
- [ ] **Einfach:** oben „Einfach“. Sind die drei Schritte klar (Stil und Stimme, Text, Song machen)? Einen Song machen.
- [ ] **Überblick:** Hilfe › „Überblick: Was ist wo?“. Hilft die Seite, wenn man die App nicht kennt?
- [ ] **Werkstatt, Hör-Duell, Dialoge:** sehen sie aus wie der Rest (dunkle Karten, keine grauen Kästen mehr)?
- [ ] **Handy:** Hilfe › Handy als Fernbedienung, auf dem Handy öffnen. Lässt sich die Leiste der Bereiche wischen,
      und ist alles bedienbar?
- [ ] **Schneller oder langsamer?** Öffnet die App, wechselt sie die Bereiche und reagiert sie so schnell wie in 1.14?

## P. Neu in 1.14: die Werkstatt fragt (20 Minuten)

Hier lief alles im Browser des Containers, mit Skizzen aus dem eingebauten SoundFont-Spieler. Nicht ausprobiert:
wie sich die Fragen bei dir anfühlen, das Hör-Duell mit FluidSynth unter Windows, und ein ganzer Song mit NEUTRINO aus
lauter Antworten. Bitte diese drei zuerst.

- [ ] **Einmal ganz durch, nur mit Antworten:** Tab Werkstatt, alle Fragen beantworten (gern auch mal „Entscheide
      du“), bis „Fertig“, dann „Song machen“. Passt der Song zu dem, was du geantwortet hast (Gefühl, Stil, Länge,
      Stimme)? Wie lange hat es gedauert?
- [ ] **Verständlich?** Sind die Fragen und Antworten klar? Welche Frage fehlt dir, welche ist überflüssig? Sagt der
      grüne Satz nach jeder Antwort, was passiert ist?
- [ ] **Eigene Idee:** bei „Worum soll dein Song gehen?“ unten in eigenen Worten schreiben (z. B. „Erster Schnee im
      Dezember“). Erkennt die Werkstatt das Thema (Winter)?
- [ ] **Hörprobe:** bei „Welcher Stil passt?“ auf ▶ neben zwei Stilen. Klingt der Refrain jeweils in diesem Stil? Bleibt
      der Stil des Songs, bis du einen anklickst?
- [ ] **Hör-Duell:** in Part für Part bei der Strophe „Fassungen vergleichen“. Wie lange dauert es, bis Runde 1 kommt?
      Klingen die beiden Fassungen verschieden? Am Ende: spielt „Anhören“ die Gewinnerin?
- [ ] **Aufbau:** „kurz“, „mit dem Refrain“, „ein ruhiger Moment“, „mit einem doppelten Refrain“, dann bei „ändern“
      die Länge auf „normal“. Beginnt der Song noch mit dem Refrain, ist vor dem Schluss die stille Bridge?
- [ ] **Zurück und Rückgängig:** eine Antwort ändern (in der Übersicht „ändern“) und danach Rückgängig. Ist die alte
      Antwort wieder da?
- [ ] **Feinschliff:** unter einer Frage „Feinschliff“ aufklappen. Sind die Regler von 1.13 alle da? Oben „Fragen“
      ausschalten: sieht die Werkstatt aus wie in 1.13?

## O. Neu in 1.13: die Song-Werkstatt (30 Minuten)

Drei Dinge konnte ich hier nicht echt ausprobieren: die Skizzen mit FluidSynth unter Windows (hier lief der
eingebaute SoundFont-Spieler), einen Song mit NEUTRINO, der in der Werkstatt gebaut wurde, und wie sich die Werkstatt
mit Maus und auf deinem Bildschirm anfühlt. Bitte die drei zuerst.

- [ ] **Skizze:** Tab Werkstatt, Schritt 2, „So klingt der Refrain“. Kommt nach wenigen Sekunden eine Skizze in den
      Player? Wie lange hat es gedauert (steht unten beim Fortschritt)? Sind Band und Synth-Melodie gleich laut genug?
- [ ] **Ganz durch, Einfach:** Schritt 1 einen Namen eintippen, Thema wählen; Schritt 3 die Vorlage „Mit Solo“; Schritt
      4 jeden Part mit Gesang anklicken und „Text für diesen Part bauen“; Schritt 7 „Song machen“. Singt NEUTRINO den
      gebauten Text, Part für Part? Steht der Name im Verlauf und im Video?
- [ ] **Varianten:** In Schritt 4 beim Refrain „3 andere Melodien“. Kommen vier Knöpfe (jetzt, A, B, C)? Klingen A, B
      und C verschieden und gleich laut? Eine „nehmen“ und „Anhören“: ist es die genommene?
- [ ] **Wer spielt hier:** die erste Strophe auf „nur Begleitung“, dann „Anhören“. Spielt nur noch ein Instrument?
      Klingen die anderen Strophen wie vorher? Im fertigen Song auch?
- [ ] **Profi:** oben auf „Profi“. Bei der Bridge einzelne Instrumente an- und ausklicken, „Chor“ dazunehmen: singt der
      Chor jetzt in der Bridge mit? Eigene Akkorde eintippen (z. B. „F G Em Am“): spielt die Skizze sie?
- [ ] **Aufbau:** in Schritt 3 die zweite Strophe nach oben schieben und eine löschen. Bleibt der Text beim richtigen
      Part (Schritt 4, Feld Text)? Rückgängig (Pfeil oben rechts): ist alles wieder da?
- [ ] **Sperren:** den Refrain sperren, „Ungesperrtes neu würfeln“, ganzen Song anhören. Ist der Refrain gleich
      geblieben, der Rest neu?
- [ ] **Baupläne:** Ordner-Symbol oben rechts, „Bauplan speichern …“. „Neu anfangen“, dann „Bauplan laden …“: ist der
      Song wieder da, auch Text, Besetzung und der Schritt, in dem du warst? Die App neu starten: steht die Werkstatt
      wieder dort?
- [ ] **Aus einem Bauplan holen:** in einem neuen Song beim Refrain „Aus einem Bauplan holen …“, Text und Melodie
      vom Refrain des gespeicherten. Singt der neue Song diese Melodie (auch wenn er in einer anderen Tonart steht)?
- [ ] **Gefühl:** Ist die Werkstatt verständlich, ohne die Anleitung zu lesen? Wo hast du gesucht? Was fehlt dir zuerst?

## Wenn du mehr Zeit hast

- [ ] **DiffSinger (Versuch):** eine freie DiffSinger-Stimme in OpenUtau installieren (oder in
      `Dokumente\Vloid Songs\DiffSinger` entpacken), Tab Gesang „Gesang mit“ DiffSinger, Song erzeugen. Der
      Gesangs-Check nennt die Stimme. Wie klingt sie neben NEUTRINO, und wie lange hat es gedauert?
- [ ] **Support-Stimme (Versuch):** Hat deine NEUTRINO-Ausgabe eine `Run_support_model.bat`, im Tab Gesang eine
      Support-Stimme wählen (z. B. SOMA zu MERROW). Klingt die Hauptstimme anders?
- [ ] **Eigene Gesangsspur:** eine WAV (z. B. aus dem NEUTRINO-Tuning-Tool) im Tab Gesang unter „Eigene
      Gesangsspur“ wählen. Sitzt sie auf den Noten?

- [ ] **Album über Nacht:** „Album“, 3 Songs, zwei Stile, starten und weggehen. Danach liegt in `Songs\Alben` ein
      Ordner mit drei nummerierten MP3s, `Album.m3u8` und `Titelliste.txt`.
- [ ] **Mix pro Instrument:** In Einrichten „Mix wie die Vorbilder“ laden, im Tab Song einen Lieblingssong als
      Vorbild angeben, Song erzeugen. Klingt das Verhältnis von Gesang, Schlagzeug und Bass mehr wie im Vorbild? Im
      Protokoll steht eine Zeile „Mix wie die Vorbilder“.
- [ ] **KI-Begleitung (Versuch):** In Einrichten laden, unter Pfade & App einschalten. Einen Song mit „Seed festhalten“
      einmal mit und einmal ohne KI-Begleitung erzeugen und im Verlauf mit A und B vergleichen. Welche Begleitung
      gefällt dir besser, und wie lange hat es gedauert?
- [ ] **Klang-Veredler:** einschalten, Song erzeugen, im Player „Veredelt“ anhören.
- [ ] **KI-Melodie (Versuch, 1.3):** mit eingerichteter KI-Begleitung unter Pfade „KI-Melodie“ einschalten. Im
      Protokoll steht, wie viele Punkte jede KI-Fassung bekam und ob sie im Refrain singt. Gefällt dir ihr Refrain?
- [ ] **DiffSinger-Ausdruck (1.3):** mit DiffSinger einen Song einmal mit und einmal ohne „DiffSinger-Ausdruck“ (Tab
      Gesang): Klingt die Strophe hauchiger und der Refrain kräftiger?

## Zurückschicken

1. Hilfe › Fehlerbericht speichern (das ZIP liegt in `Dokumente\Vloid Songs\Fehlerberichte`).
2. Diese Liste mit deinen Haken und Notizen, oder einfach die Punkte, die nicht geklappt haben.
3. Ein Satz zum Klang: Schlagzeug, Gesang, Idol-Rufe und Rap-Teil und, wenn ausprobiert, DiffSinger, KI-Begleitung und
   Mix pro Instrument. Für 1.4: Klingen die Songs jetzt verschieden genug, und was stört dich an der Stimme noch am
   meisten (rau, nasal, verwaschen, zu leise, zu spitz)? Am besten mit einem kurzen Ausschnitt von `vocals.wav`.
   Für 1.5: Passt das Video zum Song, und welche Szene gefällt dir am wenigsten? Für 1.6: Welche Funktionen hast du
   im Hör-Duell abgewählt, und benutzt du lieber die einfache Ansicht oder die Profi-Ansicht? Für 1.7: Ist das Video
   jetzt noch irgendwo krumm und schief, und klingen Strophe und Refrain verschieden genug?
