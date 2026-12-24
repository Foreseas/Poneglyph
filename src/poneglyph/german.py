"""German verb forms: from the form in a sentence to the infinitive a glossary lists.

"Mein Laptop stürzt ab" has to meet "abstürzen", "der Akku lädt nicht mehr" has to meet "laden". The
light stemmer in index_search cannot do that: cutting a final "t" would also cut English words, and a
split-off prefix stands at the other end of the sentence. So this module only proposes infinitives, by rule
for regular verbs and from a short table for common irregular ones, and the caller keeps those that the
glossary knows. Words are folded: "stuerzt", not "stürzt". Standard library only, no word lists fetched.
"""

from __future__ import annotations

import functools
import re

__all__ = ["PREFIXES", "infinitives", "split_prefixes"]

# Prefixes that a main clause splits off and puts at its end ("schaltet ... aus").
PREFIXES = ("ab", "an", "auf", "aus", "bei", "dazu", "durch", "ein", "fest", "frei", "her", "heraus", "herunter",
            "hin", "hinein", "hinzu", "hoch", "los", "mit", "nach", "runter", "um", "unter", "vor", "vorbei", "weg",
            "weiter", "wieder", "zu", "zurueck", "zusammen")
_BY_LENGTH = tuple(sorted(PREFIXES, key=len, reverse=True))
_CLAUSE_END = re.compile(r"[,.;:!?()\n]|\b(?:und|oder|aber|sondern|denn|weil|wenn|dass|ob|obwohl|sobald|damit|bevor|nachdem)\b")
_LETTERS = re.compile(r"[a-z0-9]+")

# Forms that no rule finds: vowel changes in the present tense and strong participles.
_IRREGULAR = dict(pair.split(":") for pair in """
    baeckt:backen befiehlt:befehlen beisst:beissen blaest:blasen braet:braten bricht:brechen empfaengt:empfangen
    empfiehlt:empfehlen erschrickt:erschrecken faehrt:fahren faellt:fallen faengt:fangen friert:frieren
    frisst:fressen gibt:geben graebt:graben haelt:halten haengt:haengen hilft:helfen isst:essen laedt:laden
    laesst:lassen laeuft:laufen liest:lesen misst:messen nimmt:nehmen raet:raten schlaeft:schlafen
    schlaegt:schlagen schmilzt:schmelzen sieht:sehen spricht:sprechen springt:springen sticht:stechen
    stiehlt:stehlen stirbt:sterben stoesst:stossen traegt:tragen trifft:treffen tritt:treten vergisst:vergessen
    waechst:wachsen waescht:waschen wirft:werfen
    gebacken:backen gebeten:bitten gebissen:beissen geblasen:blasen geblieben:bleiben gebogen:biegen
    geboten:bieten gebraten:braten gebrochen:brechen gebunden:binden gefahren:fahren gefallen:fallen
    gefangen:fangen geflogen:fliegen geflossen:fliessen gefroren:frieren gefunden:finden gegeben:geben
    gegessen:essen gegossen:giessen gegraben:graben gehoben:heben geholfen:helfen geladen:laden
    gelassen:lassen gelaufen:laufen gelegen:liegen gelesen:lesen geliehen:leihen gemessen:messen
    genommen:nehmen gerieben:reiben gerissen:reissen gerufen:rufen geschlafen:schlafen geschlagen:schlagen
    geschlossen:schliessen geschmolzen:schmelzen geschnitten:schneiden geschoben:schieben
    geschrieben:schreiben geschwollen:schwellen gesehen:sehen gesprochen:sprechen gesprungen:springen
    gestiegen:steigen gestochen:stechen gestohlen:stehlen gestorben:sterben gestossen:stossen
    gestrichen:streichen getragen:tragen getreten:treten getroffen:treffen getrunken:trinken
    gewachsen:wachsen gewaschen:waschen geworfen:werfen gewonnen:gewinnen gezogen:ziehen
    gebracht:bringen gedacht:denken gegangen:gehen gestanden:stehen gebrannt:brennen gekannt:kennen
    genannt:nennen gerannt:rennen gesandt:senden gewandt:wenden
    verbogen:verbiegen verboten:verbieten vergeben:vergeben verliehen:verleihen verloren:verlieren
    verschoben:verschieben verschwunden:verschwinden verstanden:verstehen vertragen:vertragen
    verbrannt:verbrennen zerbrochen:zerbrechen zerrissen:zerreissen entschieden:entscheiden
    unterschrieben:unterschreiben
    brach:brechen fiel:fallen flog:fliegen gab:geben ging:gehen hielt:halten hing:haengen kam:kommen lief:laufen
    liess:lassen nahm:nehmen riss:reissen schlief:schlafen schlug:schlagen schrieb:schreiben sprang:springen
    stand:stehen traf:treffen trug:tragen verlor:verlieren zog:ziehen
""".split())

_ADJECTIVE = re.compile(r"(?:e|en|er|es|em)$")


def split_prefixes(folded: str) -> dict[str, str]:
    """Each word of a clause that ends with a split-off prefix -> that prefix: "mein Laptop stuerzt ab" gives
    "ab" for "stuerzt". Elsewhere in a clause these words are prepositions ("an der Versicherung")."""
    found: dict[str, str] = {}
    for clause in _CLAUSE_END.split(folded):
        run = _LETTERS.findall(clause)
        if len(run) > 1 and run[-1] in PREFIXES:
            found.update((word, run[-1]) for word in run[:-1])
    return found


def _plain(token: str) -> list[str]:
    """Infinitives of one form without a prefix."""
    if token in _IRREGULAR:
        return [_IRREGULAR[token]]
    found = []
    for core in (token[2:], token) if token.startswith("ge") and len(token) > 5 else (token,):
        for ending in ("eten", "etest", "ete", "et", "test", "ten", "te", "st", "t"):
            base = core[:-len(ending)]
            if core.endswith(ending) and len(base) >= 3:
                found += [base + "en", base + "n"]  # zahlt: zahlen; wechselt: wechseln
    return found


@functools.lru_cache(maxsize=4096)
def _forms(token: str) -> tuple[str, ...]:
    """Infinitives of one word on its own, a prefix inside it included ("abgemeldet", "abzumelden")."""
    found = _plain(token)
    bare = _ADJECTIVE.sub("", token)
    if bare != token and (bare.endswith("t") or bare in _IRREGULAR or token[:-1] in _IRREGULAR):
        # a participle used as an adjective: "der gekaufte Drucker", "die zerrissene Hose"
        found += _plain(bare) + _plain(token[:-1])
    for prefix in _BY_LENGTH:
        rest = token[len(prefix):]
        if not token.startswith(prefix) or len(rest) < 4:
            continue
        if rest.startswith("zu") and rest.endswith("n") and len(rest) > 5:  # "abzumelden"
            found.append(prefix + rest[2:])
        found += [prefix + verb for verb in _forms(rest)]
        break
    return tuple(dict.fromkeys(found))


def infinitives(token: str, prefix: str = "") -> list[str]:
    """Infinitives that this folded word may be a form of; most of them do not exist, so check each one.

    prefix: the one split off from it. With "ab" the verb behind "stuerzt" may be "abstuerzen" as well as
    "stuerzen"; the full verb comes first."""
    alone = _forms(token)
    verbs = (token, *alone) if token.endswith("n") else (token + "n", *alone) if token.endswith("e") else alone
    return list(dict.fromkeys([prefix + verb for verb in verbs if prefix] + list(alone)))
