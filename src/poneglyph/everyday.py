"""Words of everyday sentences that carry the question, not its topic.

"Ich schlafe nie vor halb zwei ein" is about sleep; "nie", "vor", "halb" and "zwei" say nothing about which
skill helps. An entry that uses such a word still scores a little, but the word never names a topic, and a
long question is not marked down when an entry lacks it. Without this list a sentence counts against every
skill, because the words around its topic are rare in skills. Folded spelling: "waehrend", not "während".

Words that can be a topic of their own (night, stop, move, Seite, Kind, Platz) are left out on purpose.
"""

from __future__ import annotations

__all__ = ["FILLER_WORDS"]

_ENGLISH = """
    able absolutely actual actually afternoon afterwards allow allowed allows almost alone already although
    always among amount anybody anyhow anymore anyone anything anyway apparently appear appeared appears april
    around ask asked asking august away barely basic basically became become becomes began begin beginning
    begins believe believes besides best better big bigger biggest bit boss bring brings brother brought bunch
    came cannot case cause caused causes certain certainly clearly cm colleague colleagues come comes coming
    common completely continue continued continues couple course coworker coworkers currently dad day days
    december definitely despite different dozen dozens earlier easily eight enough entire especially everybody
    everyone everything exactly expect expected expects explain explained explains far father february feel
    feeling feels felt fifty find first five forty found four friday friend friends full fully gave gb generally
    give given gives giving goes going gone gonna good gotta gotten great guess guy guys half happen happened
    happening happens hard hardly hear heard hello herself hey hi higher highest himself hope hour hours however
    huge hundred hundreds husband idea ideas important impossible include included includes including instead
    january july june keep keeping keeps kept kg km knew know knowing known knows larger largest last lately
    later least leave leaves leaving left lets likely literally little long longer look looked looking looks lot
    lots lower lowest made mainly make makes making many matter maybe mb mean means meanwhile men mention
    mentioned merely million millions mine minute minutes ml mm mom moment monday month months mostly mother mum
    myself nearly necessary never new next nice nine nobody nothing november obviously october often oh ok okay
    old older once one ones only otherwise ourselves overall part particular particularly people perhaps pick
    picked possible pretty probably proper properly provide provided provides put puts putting question
    questions quite rather ready real recent recently regarding right said saturday saw say saying says second
    see seeing seem seems seen sense september seriously set seven several shorter similar simple simply since
    sister six sixty smaller smallest somebody somehow someone sometimes somewhere soon sooner sort sorts
    specific stay staying stays still stuff suddenly sunday supposedly sure take taken takes taking tb tell
    telling ten tend tends thank thanks themselves therefore think thinking third thirty though thought thousand
    thousands three thursday thus tips today together told tomorrow tonight took totally toward towards tried
    tries true truly try trying tuesday twenty twice two unable understand understands unless usually various
    wanna wanted wanting ways wednesday week weeks well went whatever whenever wherever whichever whole whose
    wife woman women won wonder wondering words work worked working works worse worst worth wow wrong yeah year
    years yes yesterday younger yourself
"""
_GERMAN = """
    abend abends absicht absolut achte achten aehnlich aehnliche aehnlichen aeusserst ahnung aktuell aktuelle
    aktuellen allein alleine allerdings allgemein alt alte alten alter altes andererseits anderthalb anfaengt
    anfang anfangen angeblich angefangen angenehm angucken anhand anschauen anscheinend ansehen ansonsten anzahl
    art aufeinander aufgetreten aufhoeren auftreten auftritt ausgeben ausreichend ausschliesslich ausserdem
    ausserhalb bald beachte beachten bedeuten bedeutet befinden befindet beginn beginne beginnen beginnt
    begonnen behalte behalten beide beiden beides beispiel beispiele beispielsweise bekam bekannt bekannte
    bekannten bekomme bekommen bekommst bekommt beliebt bemerke bemerken bemerkt benoetige benoetigen benoetigt
    benutze benutzen benutzt bereich bereiche bereit bereits besonders besser beste bestehen besteht besten
    bester bestes bestimmt bestimmte bestimmten betreffen betrifft bevor bezueglich bieten bietet bisher bislang
    bist bleibe bleiben bleibt bloed bloede bloss brauchen braucht brauchte brauchten bringe bringen bringt
    bruder bzw ca chef chefin circa cm dachte dadurch dagegen daher dahin damals danach daneben danke daran
    darauf daraufhin daraus darf darin darueber darum darunter dasselbe dauer davor dazu dazwischen definitiv
    deiner deines demnach denen denke denken denkt dennoch denselben deren derzeit deshalb dessen deswegen
    deutlich dezember dick dicke dicken dickes dienstag dienstags dieses diesmal ding dinge direkt donnerstag
    donnerstags doof dran drauf drei dreimal dreissig drin dringend dritte dritten drueben drueber duerfen
    duerfte dumm durchaus durfte durften dutzend dutzende ebenfalls ebenso echt echte echten echter egal eh eher
    eigen eigene eigenen eigener eigenes eigentlich eindeutig eineinhalb einerseits einige einigen einiger
    einiges einmal einverstanden einzelne einzelnen einzige einzigen einziger elf ende endlich entscheide
    entscheiden entstanden entstehen entsteht entweder erforderlich ergeben ergibt erhaelt erhalten erklaere
    erklaeren erklaert erkundigen erlaube erlauben erlaubt erneut erreiche erreichen erreicht erst erste ersten
    erster erstes erstmal erstmals erwarte erwarten erwartet erzaehle erzaehlen erzaehlt etwa euer eure eurem
    euren eures eventuell evtl ewig extra extrem faelle faellen faellt faengt fall falle falls falsch falsche
    falschen falscher falsches fand fanden fange fast februar fehlen fehlt fertig fiel finde finden findest
    findet folge folgen folgende folgenden folgendes folgt frage fragen freitag freitags freund freunde freunden
    freundin froh frueher fuehle fuehre fuehren fuehrt fuenf fuenfzig funktionieren funktioniert gab ganze
    ganzen ganzer ganzes gar gb gebe geben gebraucht gedacht geeignet gefuehl gefuehrt gefunden gegangen gegeben
    gegebenenfalls gegen gegenueber gehabt gehe gehen gehoeren gehoert gekauft gekommen gelegt gelingen gelingt
    gelten gemacht gemaess gemeinsam gemeinsame gemeinsamen genannt genau genauso genuegt genug gern gerne
    gesagt gesamt gesamte gesamten geschafft geschehen geschickt geschieht gesehen gesetzt gestellt gestern
    gewesen gewisse gewissen geworden gezeigt gezogen gibts gilt ging gingen glaube glauben gleich gleiche
    gleichen gleicher gleiches glueck gluecklich groesser groessere groesseren groesste groessten gross grosse
    grossen grosser grosses gruende grund grundsaetzlich gucken guckt gut gute guten guter gutes habt haelt
    haengt haette haetten haeufig halb halbe halben hallo halte halten haltet handelt hast hatten hauptsaechlich
    heisst helfen herauf heraus herein herum herunter hervor heute hier hierbei hierfuer hierzu hilf hilfe
    hilfreich hilft hin hinauf hinaus hinein hinten hinter hintereinander hinunter hinzu hoch hoechste hoechsten
    hoechstens hoeher hoehere hoeheren hoffe hoffen hoffentlich hohe hohen hoher hole holen holt hundert
    hunderte idee ihnen ihrem ihren ihrer ihres immerhin indem inklusive innerhalb insbesondere insgesamt
    interessant interessieren interessiert inzwischen irgendein irgendeine irgendwann irgendwas irgendwelche
    irgendwer irgendwo jaehrige jaehrigen jaehriger jahr jahre jahren jahres januar je jede jedem jeden
    jedenfalls jeder jederzeit jedes jedoch jemals jemandem jemanden jene jener jenes jeweils juli juni kam
    kamen kaum keinem keinen keiner keinerlei keines kenne kennen kennst kennt kg klappen klappt klar klein
    kleine kleinen kleiner kleinere kleineren kleines km knapp koenne koennen koennt koennte koennten koenntest
    kollege kollegen kollegin komisch komme kommen kommend kommenden kommst kommt komplett komplette kompletten
    kompletter konnte konnten kriege kriegen kriegt kuemmere kuemmern kuemmert kuenftig kumpel kurz kurze kurzen
    kurzer kurzes laenger laengst laesst laeuft lage lang lange langem langen langer lasse lassen lasst laufend
    lediglich lege legen legt leicht leichte leichter leider letzte letzten letztendlich letzter letztes
    letztlich leute leuten liebe lieben lieber lief liege liegen liegt lohnen lohnt los lust mach mache machen
    machst macht maerz mag magst mai manche manchmal mb mehrere mehreren mehrmals meines meinst meint meist
    meisten meistens menge mensch menschen merke merken merkt merkwuerdig million millionen mindestens minute
    minuten miteinander mittag mittags mitte mittels mitten mittlerweile mittwoch mittwochs ml mm modern moderne
    modernen moechten moechtest moegen moeglich moegliche moeglichen moeglicherweise moeglichkeit moeglichkeiten
    moeglichst momentan monat monate monaten monats montag montags morgen morgens muehe muesse muessen muesste
    muessten musste mussten mutter nachdem nachdenken nacheinander nachmittag nachmittags nachschauen nachsehen
    nachts naechste naechsten naechster naemlich nah nahe nahezu neben nebenan nebenbei nehme nehmen nehmt nenne
    nennen nett neue neuen neuer neues neulich nichts nie niemand niemanden nimm nimmt nirgends nirgendwo
    nochmal nochmals noetig normal normale normalen normalerweise notwendig nutze nutzen oben obgleich obwohl
    oefter offenbar offensichtlich oft oftmals ohnehin oktober oma onkel opa paar passieren passiert passierte
    per perfekt ploetzlich praktisch pro probiere probieren problem quasi raus reiche reichen reicht reihe rein
    relativ richtig richtige richtigen rum runter sache sachen sag sagen sagt sagte sah samstag samstags samt
    schade schaffe schaffen schafft schaue schauen schaut scheinen scheint schicke schicken schickt schlecht
    schlechte schlechten schlechter schliesslich schlimm schnell schnelle schnellen schneller schoen schoene
    schoenen schoener schwer schwere schweren schwester schwierig schwierige sechs sehen sei seid seien seinem
    seinen seiner seines seit seitdem sekunde sekunden selber selbst selten seltsam setze setzen setzt setzte
    sicherlich sieben siehe sieht sinn situation sitzt sobald sodass soeben sofort sogar solange solche solchen
    sollten solltest somit sonderlich sondern sonntag sonntags sonst sonstige sorgen sorgt sowas soweit sowieso
    sowohl sozusagen spaeter spaetestens speziell spezielle speziellen staendig staendige staerker stand stark
    starke starken stattdessen stecken steckt stehe stehen steht stelle stellen stellt stellte stets stueck
    stunde stunden tage tagen tante tatsaechlich tausend tausende tb teil teile teils teilweise thema themen
    tipp tipps toll tolle total trotz trotzdem tue tun tut ueberall ueberhaupt uebernehme uebernehmen uebernimmt
    uebernommen ueblicherweise uebrig uebrigens uhr unbedingt ungefaehr ungern unglaublich unmittelbar
    unmoeglich unserem unseren unserer unseres unserm unsers unten untereinander unterschiedlich
    unterschiedliche unterschiedlichen unterwegs unwahrscheinlich urspruenglich usw vater vermutlich
    verschiedene verschiedenen verstanden verstehe verstehen versteht versuch versuche versuchen versucht
    versuchte verwende verwendet viel viele vielen vieler vielleicht vier vierte vierzig voellig voll volle
    vollen voller vollkommen vollstaendig voneinander voraus vorbei vorerst vorher vorherige vorherigen
    vorheriger vorhin vorkommen vorkommt vormittag vormittags waehrend waer waeren wahrscheinlich wann waren
    weder weg wegen weise weiss weit weiter weitere weiteren weiterhin wem wen wenig wenige weniger wenigstens
    werd werde wesentlich wichtig wichtige wichtigen wichtiger wichtigsten wiederum willst wirken wirklich wirkt
    wirst wissen woanders wobei woche wochen wochenende wofuer woher wohin wohl wollt wollte wollten womit
    womoeglich woran worauf worden wovon wuensche wuenschen wuenscht wuerde wuerden wuerdest wuesste wunsch
    wurde wurden zahlreiche zahlreichen zehn zeige zeigen zeigt zeigte zieht ziemlich zog zudem zuerst zugleich
    zukuenftig zuletzt zumal zumeist zumindest zunaechst zurueck zurzeit zusaetzlich zusammen zuvor zwanzig zwar
    zweck zwei zweimal zweite zweiten zweiter zwischen zwischendurch zwoelf
"""
FILLER_WORDS = frozenset((_ENGLISH + _GERMAN).split())
