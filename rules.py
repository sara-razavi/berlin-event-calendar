# finds more details in the german text of an event, these are only guesses
import re
import html

HARD = ["boxen", "karate", "judo", "aikido", "selbstverteidigung", "fußball", "basketball", "volleyball", "badminton", "tennis",
        "jogging", "zumba", "aerobic", "krafttraining", "klettern", "schwimmen "]
MEDIUM = ["yoga", "pilates", "tanz", "tango", "salsa", "ballett", "gymnastik", "fitness", "rücken", "wander", "radtour"]
TOUR = ["stadtführung", "spaziergang", "rundgang", "wanderung", "radtour", "exkursion"]

BRING = ["mitbringen", "mitzubringen", "bringen sie", "benötigen sie", "bequeme kleidung", "sportkleidung"]
EXTRA = ["materialkosten", "materialgeld", "zusatzkosten", "zzgl", "zuzüglich", "leihgebühr", "nicht enthalten", "lehrbuch", "lehrwerk", "kursbuch"]

# many events have no good type, but the title says it
TITLE_TYPES = {
    "film": ["film"],
    "books": ["lesung", "buchclub", "book club", "literatur", "vorlese",
              "schreibwerkstatt", "schreibgruppe", "schreibclub", "schreibcafé", "kreatives schreiben", "biografisches schreiben"],
    "games": ["spielenachmittag", "spieleabend", "brettspiel", "schach", "gaming", "bingo"],
    "tour": TOUR + ["-tour", " führung:", " führung durch", "führungen"],
    "market": ["flohmarkt", "trödel", "tauschbörse", "kleidertausch", "weihnachtsmarkt", "festival", "sommerfest"],
    "sport": ["fitness", "gymnastik", "pilates", "schwimmen ", "tischtennis"],
    "wellness": ["yoga", "qigong", "qi gong", "meditation", "entspannung"],
    "creative": ["bastel", "stricken", "häkel", "handarbeit", "keramik", "zeichnen", "upcycling"],
    "food": ["kochen", "kochkurs", "frühstück"],
    "christmas": ["weihnacht", "advent", "silvester", "neujahr"],
    "computer": ["computer", "smartphone", "coding"],
    "work": ["bewerbung", "ausbildung", "karriere"],
    "kids": ["kinder", "eltern", "krabbel", "bilderbuch"],
    "awareness": ["awareness", "aufklärung", "klima", "umwelt", "nachhaltig", "rassismus", "antisemit", "holocaust",
                  "gedenk", "demokratie", "feminis", "häusliche gewalt", "queer", "selbsthilfe", "demenz"]
}

LANGUAGES = {
    "en": "englisch",
    "fa": "persisch",
    "ar": "arabisch",
    "tr": "türkisch",
    "ru": "russisch",
    "uk": "ukrainisch",
    "fr": "französisch",
    "es": "spanisch",
    "pt": "portugiesisch",
    "it": "italienisch",
    "pl": "polnisch",
    "el": "griechisch",
    "sv": "schwedisch", "no": "norwegisch", "da": "dänisch", "nl": "niederländisch",
    "ja": "japanisch", "zh": "chinesisch", "ko": "koreanisch",
    "he": "hebräisch",
    "sign": "gebärden"
}

FACILITIES = {
    "wheelchair": ["barrierefrei", "rollstuhl", "behindertengerecht"],
    "lift": ["aufzug", "fahrstuhl"],
    "food": ["getränke", "speisen", "buffet", "imbiss", "kaffee", "kuchen", "snacks"]
}


def has_word(text, words):
    for w in words:
        if w in text:
            return True
    return False


def clean_text(text):
    text = re.sub("<br ?/?>|</p>|</li>", "\n", text)
    text = re.sub("<[^>]+>", "", text)
    return html.unescape(text).strip()


def find_sentence(text, words):
    for s in text.replace(". ", ".\n").split("\n"):
        if has_word(s.lower(), words):
            return s.strip()[:200]
    return ""


# 0 nothing, 1 a little, 2 medium, 3 a lot
def guess_activity(types, title, source):
    if source == "berlin.de/tickets":
        # with a ticket you only watch, but not at a party
        if "party" in types:
            return 2
        return 0
    if "sport" in types or "dance" in types or "wellness" in types:
        if has_word(title, HARD):
            return 3
        if has_word(title, MEDIUM) or "sport" in types or "dance" in types:
            return 2
        return 1
    if "tour" in types or "market" in types or source == "Berlin police":
        return 1
    return 0


def guess_where(title, text):
    if "online" in title or "webinar" in title:
        return "online"
    if has_word(title, TOUR):
        return "outdoor"
    if has_word(text, ["im freien", "draußen", "outdoor", "open air"]):
        return "outdoor"
    return "indoor"


def guess_languages(types, title, text, source):
    # you don't need a language for a concert
    if source == "berlin.de/tickets" and ("music" in types or "party" in types or "sport" in types):
        return ["any"]

    languages = ["de"]
    # some texts are only in english
    if text.count(" the ") + text.count(" and ") > text.count(" der ") + text.count(" und "):
        languages = ["en"]
    for code in LANGUAGES:
        name = LANGUAGES[code]
        if code in languages:
            continue
        if "language" in types and name in title:
            languages.append(code)
        elif "auf " + name in text or name + "er sprache" in text:
            languages.append(code)
    return languages


def get_minutes(event):
    start = event["time"]
    end = event["end_time"]
    if start == "" or end == "":
        return None
    minutes = int(end[:2]) * 60 + int(end[3:5]) - int(start[:2]) * 60 - int(start[3:5])
    # some parties end on the next day
    if minutes < 0:
        minutes += 24 * 60
    return minutes


def add_details(event):
    event["title"] = clean_text(event["title"])
    full_text = clean_text(event["text"])
    title = event["title"].lower()
    text = full_text.lower()
    types = event["types"]
    source = event["source"]

    if source != "berlin.de/tickets" and "language" not in types:
        for name in TITLE_TYPES:
            if name not in types and has_word(title, TITLE_TYPES[name]):
                types.append(name)
    if len(types) == 0:
        types.append("other")

    # demonstrations and online courses already have it
    if "where" not in event:
        event["where"] = guess_where(title, text)
    if event["price"] == None and has_word(text, ["eintritt frei", "kostenlos", "kostenfrei"]):
        event["price"] = 0

    event["activity"] = guess_activity(types, title, source)
    event["languages"] = guess_languages(types, title, text, source)
    event["minutes"] = get_minutes(event)
    event["bring"] = find_sentence(full_text, BRING)
    event["extra_cost"] = find_sentence(full_text, EXTRA)
    if "facilities" not in event:
        event["facilities"] = []
    for name in FACILITIES:
        if name not in event["facilities"] and has_word(text, FACILITIES[name]) and "nicht barrierefrei" not in text:
            event["facilities"].append(name)
    # the police uses the word for lift also for marches
    if source == "Berlin police":
        event["facilities"] = []
    event["text"] = full_text[:300]
