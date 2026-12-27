"""
MOOD-BASED SNACK PICKER  -  Artificial Intelligence course project

You tell it your mood, cravings, the weather, your hunger, your budget and
your allergies. It also watches the clock. It suggests a snack, explains why,
warns about foods to avoid at this hour, and learns what you like.

  Part 1  Snack knowledge stored as frames           (Module 3)
  Part 2  Allergies: a semantic net of ingredients   (Module 3)
  Part 3  Fuzzy logic for hunger, budget and time    (Module 4)
  Part 4  Rules, certainty factors, forward chaining (Modules 3 and 4)
  Part 5  Backward reasoning for the "Why?" answer   (Module 3)
  Part 6  Scoring the snacks and learning from you   (Module 4)
  Part 7  The window

HOW TO RUN (Python 3.8 or newer, no extra packages needed)
  python snack_picker.py              opens the window
  python snack_picker.py --examples   prints sample results for a report

This is a class project. The ingredient lists are typical examples, so
never rely on it for a real allergy.
"""

import difflib
import json
import os
import re
import sys
from datetime import datetime

# =====================================================================
# PART 1: FRAMES (Module 3)
# A frame has slots. If a slot is missing, the value comes from the
# parent frame ("is_a"). Writing the slot again makes an EXCEPTION:
# fried snacks are warm by default, but chips are not.
# filling: 0 (very light) to 10 (a full meal).  Prices are examples.
# =====================================================================
FRAMES = {
    # general frames
    "snack": {"veg": True, "warm": False, "cold": False, "sweet": False,
              "salty": False, "sour": False, "spicy": False,
              "crunchy": False, "creamy": False, "caffeine": False,
              "filling": 4},
    "fried snack": {"is_a": "snack", "warm": True, "crunchy": True,
                    "salty": True, "filling": 5},
    "sweet snack": {"is_a": "snack", "sweet": True, "filling": 3},
    "fruit snack": {"is_a": "snack", "sweet": True, "cold": True,
                    "filling": 3},
    "drink": {"is_a": "snack", "filling": 1},
    "big snack": {"is_a": "snack", "warm": True, "salty": True,
                  "filling": 8},
    # actual snacks
    "Samosa": {"is_a": "fried snack", "spicy": True, "price": 15},
    "Pakora": {"is_a": "fried snack", "spicy": True, "price": 30},
    "Vada pav": {"is_a": "fried snack", "spicy": True, "crunchy": False,
                 "filling": 7, "price": 25},
    "Chips": {"is_a": "fried snack", "warm": False, "filling": 2,
              "price": 20},
    "Popcorn": {"is_a": "snack", "warm": True, "crunchy": True,
                "salty": True, "filling": 2, "price": 40},
    "Bhel puri": {"is_a": "snack", "spicy": True, "crunchy": True,
                  "salty": True, "sour": True, "price": 40},
    "Pani puri": {"is_a": "snack", "spicy": True, "crunchy": True,
                  "salty": True, "sour": True, "filling": 3, "price": 30},
    "Dahi puri": {"is_a": "snack", "spicy": True, "crunchy": True,
                  "sour": True, "creamy": True, "sweet": True, "price": 50},
    "Ice cream": {"is_a": "sweet snack", "cold": True, "creamy": True,
                  "price": 50},
    "Chocolate": {"is_a": "sweet snack", "caffeine": True, "creamy": True,
                  "filling": 2, "price": 40},
    "Gulab jamun": {"is_a": "sweet snack", "warm": True, "price": 40},
    "Peanut chikki": {"is_a": "sweet snack", "crunchy": True, "price": 15},
    "Banana": {"is_a": "fruit snack", "cold": False, "filling": 4,
               "price": 10},
    "Fruit chaat": {"is_a": "fruit snack", "spicy": True, "sour": True,
                    "price": 50},
    "Raw mango": {"is_a": "fruit snack", "sweet": False, "cold": False,
                  "sour": True, "salty": True, "spicy": True,
                  "crunchy": True, "filling": 2, "price": 20},
    "Masala chai": {"is_a": "drink", "warm": True, "caffeine": True,
                    "price": 15},
    "Cold coffee": {"is_a": "drink", "cold": True, "sweet": True,
                    "caffeine": True, "creamy": True, "filling": 3,
                    "price": 60},
    "Lemon soda": {"is_a": "drink", "cold": True, "sour": True,
                   "price": 25},
    "Masala noodles": {"is_a": "big snack", "spicy": True, "filling": 7,
                       "price": 40},
    "Masala dosa": {"is_a": "big snack", "spicy": True, "crunchy": True,
                    "price": 70},
    "Pizza slice": {"is_a": "big snack", "creamy": True, "filling": 7,
                    "price": 100},
    "Egg roll": {"is_a": "big snack", "veg": False, "spicy": True,
                 "price": 60},
    "Chicken sandwich": {"is_a": "big snack", "veg": False, "warm": False,
                         "price": 90},
}
SNACKS = [name for name, frame in FRAMES.items() if "price" in frame]


def slot(name, wanted):
    """Read a slot. If it is missing, look in the parent frame."""
    frame = FRAMES[name]
    if wanted in frame:
        return frame[wanted]
    return slot(frame["is_a"], wanted)


# =====================================================================
# PART 2: ALLERGIES (Module 3)
# What each snack MAY contain. These are typical recipes and they are
# not complete. If you add a snack in Part 1, list it here too.
# =====================================================================
CONTAINS = {
    "Samosa": "wheat potato peas chilli coriander",
    "Pakora": "chickpea onion potato chilli coriander",
    "Vada pav": "wheat yeast milk potato chickpea peanut garlic chilli "
                "mustard coriander",
    "Chips": "potato milk chilli",
    "Popcorn": "corn milk",
    "Bhel puri": "rice wheat chickpea peanut onion tomato potato chilli "
                 "tamarind coriander",
    "Pani puri": "wheat semolina potato chickpea tamarind chilli coriander "
                 "mint",
    "Dahi puri": "wheat semolina milk potato chickpea tamarind chilli "
                 "coriander",
    "Raw mango": "mango chilli",
    "Ice cream": "milk egg tree-nuts soy",
    "Chocolate": "cocoa milk soy tree-nuts peanut wheat",
    "Gulab jamun": "milk wheat tree-nuts cardamom",
    "Peanut chikki": "peanut sesame jaggery",
    "Banana": "banana",
    "Fruit chaat": "banana apple orange grape mango pineapple papaya lemon "
                   "chilli",
    "Masala chai": "tea milk ginger cardamom",
    "Cold coffee": "coffee milk",
    "Lemon soda": "lemon",
    "Masala noodles": "wheat soy onion garlic chilli mustard coriander",
    "Masala dosa": "rice lentil potato onion mustard chilli coconut "
                   "chickpea tree-nuts milk coriander",
    "Pizza slice": "wheat yeast milk tomato garlic onion corn soy chilli",
    "Egg roll": "egg wheat onion tomato chilli milk",
    "Chicken sandwich": "chicken wheat yeast egg milk soy mustard sesame "
                        "onion tomato garlic",
}
CONTAINS = {snack: [i.replace("-", " ") for i in items.split()]
            for snack, items in CONTAINS.items()}

# The semantic net: "is_a" links between ingredients.
IS_A = {
    "peanut": "nuts", "tree nuts": "nuts", "cashew": "tree nuts",
    "almond": "tree nuts", "walnut": "tree nuts", "pistachio": "tree nuts",
    "hazelnut": "tree nuts", "paneer": "milk", "cheese": "milk",
    "butter": "milk", "ghee": "milk", "curd": "milk", "cream": "milk",
    "wheat": "gluten", "barley": "gluten", "rye": "gluten",
    "bread": "wheat", "semolina": "wheat",
    "soy": "legume", "chickpea": "legume", "lentil": "legume",
    "peas": "legume",
    "orange": "citrus", "lemon": "citrus", "citrus": "fruit",
    "banana": "fruit", "apple": "fruit", "grape": "fruit",
    "mango": "fruit", "pineapple": "fruit", "papaya": "fruit",
    "strawberry": "fruit", "kiwi": "fruit",
    "chicken": "meat", "mutton": "meat", "fish": "seafood",
    "shellfish": "seafood", "prawn": "shellfish", "crab": "shellfish",
    "tofu": "soy", "tea": "caffeine", "coffee": "caffeine",
    "cocoa": "caffeine", "mushroom": "vegetable",
}
KNOWN = (set(IS_A) | set(IS_A.values())
         | {i for items in CONTAINS.values() for i in items})
OTHER_NAMES = {
    "groundnut": "peanut", "moongphali": "peanut", "nut": "nuts",
    "tree nut": "tree nuts", "kaju": "cashew", "badam": "almond",
    "dairy": "milk", "lactose": "milk", "doodh": "milk", "yogurt": "milk",
    "yoghurt": "milk", "dahi": "milk", "anda": "egg", "atta": "wheat",
    "maida": "wheat", "flour": "wheat", "suji": "semolina",
    "soya": "soy", "soybean": "soy", "soya bean": "soy", "til": "sesame",
    "besan": "chickpea", "gram flour": "chickpea", "chana": "chickpea",
    "dal": "lentil", "urad dal": "lentil", "pea": "peas", "aloo": "potato",
    "pyaz": "onion", "lehsun": "garlic", "chili": "chilli",
    "chilly": "chilli", "chile": "chilli", "mirchi": "chilli",
    "maize": "corn", "nariyal": "coconut", "chocolate": "cocoa",
    "shrimp": "prawn", "lime": "lemon", "imli": "tamarind",
    "dhania": "coriander", "adrak": "ginger", "elaichi": "cardamom",
}
SNACK_NAMES = {name.lower(): name for name in SNACKS}


def understand(word):
    """Turn what the user typed into an ingredient or a snack name.
    Returns None if the word is not known."""
    word = re.sub(r"\b(allergy|allergic|allergies|to|i am|i'm|the)\b", " ",
                  word.lower())
    word = " ".join(re.sub(r"[^\w\s]", " ", word).split())
    tries = [word]
    if word.endswith("ies"):
        tries.append(word[:-3] + "y")
    if word.endswith("es"):
        tries.append(word[:-2])
    if word.endswith("s"):
        tries.append(word[:-1])
    for t in tries:
        t = OTHER_NAMES.get(t, t)
        if t in KNOWN or t in SNACK_NAMES:
            return t
    return None


def did_you_mean(word):
    """Closest known word for a spelling mistake, or None."""
    options = list(KNOWN) + list(OTHER_NAMES) + list(SNACK_NAMES)
    close = difflib.get_close_matches(word.lower().strip(), options, 1, 0.75)
    return understand(close[0]) if close else None


SNACK_NICKNAMES = {"golgappa": "Pani puri", "gol gappa": "Pani puri",
                   "puchka": "Pani puri", "kairi": "Raw mango",
                   "tea": "Masala chai", "maggi": "Masala noodles",
                   "chikki": "Peanut chikki", "bhaji": "Pakora",
                   "pakoda": "Pakora", "crisps": "Chips",
                   "wafers": "Chips", "nimbu soda": "Lemon soda"}


def find_snacks(typed):
    """Returns (snacks, sure). "dosa" is surely Masala dosa. For spelling
    mistakes, and for longer names such as "banana bread", it is only a
    guess: the user must confirm, because the food may be different."""
    typed = " ".join(re.sub(r"[^\w\s]", " ", typed.lower()).split())
    if not typed:
        return [], False
    names = {**SNACK_NAMES, **SNACK_NICKNAMES}
    if typed in names:
        return [names[typed]], True
    part = sorted(n for n in SNACKS if len(typed) > 2 and typed in n.lower())
    if part:
        return part, len(part) == 1
    inside = sorted(n for n in SNACKS if n.lower() in typed)
    if inside:
        return inside, False
    words = {w: [n for n in SNACKS if w in n.lower().split()]
             for n in SNACKS for w in n.lower().split()}
    words.update({nick: [name] for nick, name in names.items()})
    close = difflib.get_close_matches(typed, list(words), 1, 0.75)
    return (sorted(words[close[0]]) if close else []), False


def is_kind_of(item, group):
    """Climb the is_a links: cashew -> tree nuts -> nuts."""
    while item is not None:
        if item == group:
            return True
        item = IS_A.get(item)
    return False


def allergy_hits(snack, allergies):
    """Which of the user's allergies this snack may trigger."""
    hits = []
    for word in allergies:
        item = understand(word)
        if item is None:
            continue
        # Look both ways to stay safe. "nuts" blocks peanut, and "cheese"
        # blocks anything with milk, because the milk may be cheese.
        if item == snack.lower() or any(
                is_kind_of(c, item) or is_kind_of(item, c)
                for c in CONTAINS[snack]):
            hits.append(word)
    return hits


# =====================================================================
# PART 3: FUZZY LOGIC (Module 4)
# A value can belong partly to two groups. Hunger 6 out of 10 is partly
# "medium" and partly "high".
# =====================================================================
def falling(x, a, b):
    """1 below a, 0 above b, a straight line in between."""
    return max(0.0, min(1.0, (b - x) / (b - a)))


def rising(x, a, b):
    return 1 - falling(x, a, b)


def triangle(x, a, peak, b):
    return max(0.0, min((x - a) / (peak - a), (b - x) / (b - peak)))


def fuzzy_hunger(x):
    return {"hunger low": falling(x, 2, 5),
            "hunger medium": triangle(x, 2, 5, 8),
            "hunger high": rising(x, 5, 8)}


def fuzzy_budget(x):
    return {"budget tight": falling(x, 30, 80),
            "budget comfortable": rising(x, 30, 80)}


def fuzzy_time(hour):
    """hour is 0 to 24, so 21.5 means 9:30 pm. The hours after midnight
    count as the same night. Assumes a bedtime of about 11 pm."""
    if hour < 6:
        night = falling(hour, 4, 6)
        return {"time late in the day": night, "time near bedtime": night}
    return {"time late in the day": rising(hour, 14, 18),
            "time near bedtime": rising(hour, 20, 22)}


# =====================================================================
# PART 4: RULES WITH CERTAINTY FACTORS, FORWARD CHAINING
# (IF all these facts, THEN this fact, how sure we are from 0 to 1)
# =====================================================================
MOODS = ["happy", "sad", "stressed", "bored", "tired"]
CRAVINGS = ["sweet", "salty", "sour", "spicy", "crunchy", "creamy"]
WEATHERS = ["hot", "rainy", "cold", "pleasant"]

RULES = [
    # first find out what the person needs
    (["mood happy"], "need treat", 0.8),
    (["mood sad"], "need comfort", 0.9),
    (["mood stressed"], "need comfort", 0.7),
    (["mood bored"], "need excitement", 0.9),
    (["mood tired"], "need energy", 0.9),
    # then find out what kind of snack fits that need
    (["need treat"], "want sweet", 0.6),
    (["need treat"], "want cold", 0.4),
    (["need comfort"], "want warm", 0.7),
    (["need comfort"], "want sweet", 0.7),
    (["mood stressed"], "want crunchy", 0.7),
    (["need excitement"], "want spicy", 0.8),
    (["need excitement"], "want crunchy", 0.7),
    (["need energy"], "want caffeine", 0.8),
    (["need energy"], "want sweet", 0.4),
    (["weather hot"], "want cold", 0.9),
    (["weather rainy"], "want warm", 0.8),
    (["weather rainy", "hunger medium"], "want crunchy", 0.6),
    (["weather cold"], "want warm", 0.9),
    (["hunger high"], "want filling", 0.95),
    (["hunger medium"], "want filling", 0.4),
    (["hunger low"], "want light", 0.9),
    (["budget tight"], "want cheap", 0.8),
    # what to avoid at this hour, for better sleep and digestion
    (["time late in the day"], "avoid caffeine", 0.9),
    (["time near bedtime"], "avoid filling", 0.8),
    (["time near bedtime"], "avoid spicy", 0.7),
]
AVOID_REASONS = {
    "caffeine": "it has caffeine, which can keep you awake",
    "filling": "it is heavy, which can feel uncomfortable in bed",
    "spicy": "it is spicy, which can cause heartburn in bed",
}


def combine(a, b):
    """Join two certainty factors about the same thing (MYCIN method).
    Positive means evidence for, negative means evidence against."""
    if a >= 0 and b >= 0:
        return a + b * (1 - a)
    if a < 0 and b < 0:
        return a + b * (1 + a)
    return (a + b) / (1 - min(abs(a), abs(b)))


def starting_facts(mood, weather, hunger, budget, hour=None, cravings=()):
    """Facts with a certainty. Fuzzy values become certainties."""
    facts = {f"mood {mood}": 1.0, f"weather {weather}": 1.0}
    facts.update(fuzzy_hunger(hunger))
    facts.update(fuzzy_budget(budget))
    # The first craving counts most, the next ones a little less
    for rank, taste in enumerate(cravings):
        facts[f"craving {taste}"] = max(0.3, 1 - 0.25 * rank)
    if hour is not None:              # None = do not watch the clock
        facts.update(fuzzy_time(hour))
    return {fact: cf for fact, cf in facts.items() if cf > 0}


def forward_chain(facts):
    """Keep firing rules until nothing new can be learned.
    Each rule fires once. If many can fire, the first one written wins."""
    known, fired = dict(facts), set()
    while True:
        ready = [i for i, (conditions, _, _) in enumerate(RULES)
                 if i not in fired and all(c in known for c in conditions)]
        if not ready:
            return known
        i = ready[0]
        conditions, result, strength = RULES[i]
        # AND = the weakest condition, times how sure the rule is
        cf = min(known[c] for c in conditions) * strength
        known[result] = combine(known.get(result, 0.0), cf)
        fired.add(i)


# =====================================================================
# PART 5: BACKWARD REASONING (Module 3)
# Start from a conclusion and work back to the facts that support it.
# =====================================================================
def prove(goal, facts, depth=0):
    """Returns (certainty, lines that explain the proof)."""
    space = "   " * depth
    if goal in facts:
        note = "" if facts[goal] == 1 else f" ({facts[goal]:.0%} true)"
        return facts[goal], [f"{space}you said: {goal}{note}"]
    total, lines = 0.0, []
    for conditions, result, strength in RULES:
        if result != goal:
            continue
        proofs = [prove(c, facts, depth + 1) for c in conditions]
        if all(cf > 0 for cf, _ in proofs):
            total = combine(total, min(cf for cf, _ in proofs) * strength)
            lines.append(f"{space}rule: IF {' and '.join(conditions)} "
                         f"THEN {goal} (sure {strength:.0%})")
            for _, proof in proofs:
                lines += proof
    return total, lines


# =====================================================================
# PART 6: SCORING AND LEARNING (Module 4)
# =====================================================================
MEMORY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "snack_memory.json")
OPPOSITE = {"warm": "cold", "cold": "warm"}


class Memory:
    """Remembers likes, dislikes and allergies between runs."""
    def __init__(self, path=MEMORY_FILE):
        self.path = path
        self.taste = {}               # snack or kind: -0.8 to 0.8
        self.allergies = []           # words exactly as the user sees them
        if path and os.path.exists(path):
            try:
                with open(path, encoding="utf-8") as f:
                    data = json.load(f)
                taste = data.get("taste", data)
                self.taste = {k: max(-0.8, min(0.8, float(v)))
                              for k, v in taste.items() if k in FRAMES}
                self.allergies = [str(a) for a in data.get("allergies", [])]
            except (OSError, ValueError, TypeError, AttributeError):
                self.taste, self.allergies = {}, []   # damaged file

    def feedback(self, snack, liked):
        """Change this snack a lot and its whole kind a little."""
        sign = 1 if liked else -1
        for name, amount in ((snack, 0.3), (FRAMES[snack]["is_a"], 0.1)):
            value = self.taste.get(name, 0.0) + sign * amount
            self.taste[name] = max(-0.8, min(0.8, value))
        self.save()

    def forget_taste(self):
        self.taste = {}
        self.save()

    def add_allergy(self, word):
        """Returns the word as stored. Unknown words are kept too, so
        the user can see that they are NOT being checked."""
        word = understand(word) or " ".join(word.lower().split())
        if word and word not in self.allergies:
            self.allergies.append(word)
            self.save()
        return word

    def remove_allergy(self, word):
        if word in self.allergies:
            self.allergies.remove(word)
            self.save()

    def save(self):
        if self.path:
            try:
                with open(self.path, "w", encoding="utf-8") as f:
                    json.dump({"taste": self.taste,
                               "allergies": self.allergies}, f, indent=2)
            except OSError:
                pass                  # cannot save: still works today


def fit(snack, want, budget):
    """How well a snack matches one want: -1 (opposite) to 1 (perfect)."""
    if want == "filling":
        return rising(slot(snack, "filling"), 2, 8)
    if want == "light":
        return falling(slot(snack, "filling"), 2, 6)
    if want == "cheap":
        return falling(slot(snack, "price") / budget, 0.2, 1.0)
    if slot(snack, want):
        return 1.0
    if want in OPPOSITE and slot(snack, OPPOSITE[want]):
        return -0.6
    return 0.0


def blocked(snack, budget, allergies, veg_only):
    """Hard constraints: reasons a snack is not allowed at all."""
    reasons = []
    hits = allergy_hits(snack, allergies)
    if hits:
        reasons.append("may contain " + ", ".join(hits)
                       if hits != [snack.lower()] else "is on your list")
    if veg_only and not slot(snack, "veg"):
        reasons.append("is not vegetarian")
    if slot(snack, "price") > budget:
        reasons.append(f"costs Rs {slot(snack, 'price')}, over your budget")
    return reasons


def avoid_now(snack, known, budget):
    """Soft warning from the clock: things to avoid at this hour."""
    return [fact[6:] for fact, cf in known.items()
            if fact.startswith("avoid ")
            and cf * fit(snack, fact[6:], budget) >= 0.4]


def score(snack, known, budget, memory):
    """Join all evidence for a snack. Returns (certainty, evidence)."""
    total, evidence = 0.0, []
    for fact, cf in known.items():
        kind, _, trait = fact.partition(" ")
        if kind == "craving":         # stronger than any other wish
            part = cf * (0.9 if slot(snack, trait) else -0.7)
            evidence.append((fact, part))
            total = combine(total, part)
        weight = {"want": 0.6, "avoid": -0.8}.get(kind)
        if weight:
            part = weight * cf * fit(snack, trait, budget)
            if part:
                evidence.append((fact, part))
                total = combine(total, part)
    for name in (snack, FRAMES[snack]["is_a"]):
        value = memory.taste.get(name, 0.0)
        if value:
            evidence.append((f"your past choices ({name})", value))
            total = combine(total, value)
    evidence.sort(key=lambda e: -abs(e[1]))
    return total, evidence


def suggest(facts, budget, allergies, veg_only, memory):
    """Allowed snacks as (certainty, name, warnings), best first.
    If the user has a craving, only snacks that satisfy the first craving
    are returned. The clock then only warns, it does not hide them. If no
    allowed snack satisfies it, all allowed snacks are returned."""
    known = forward_chain(facts)
    results = [(score(s, known, budget, memory)[0], s,
                avoid_now(s, known, budget))
               for s in SNACKS
               if not blocked(s, budget, allergies, veg_only)]
    cravings = [f for f in facts if f.startswith("craving ")]
    if cravings:
        first = max(cravings, key=facts.get)[8:]
        results = [r for r in results if slot(r[1], first)] or results
    return sorted(results, key=lambda r: (bool(r[2]), -r[0], r[1]))


def explain(snack, facts, budget, allergies, veg_only, memory):
    """The answer to "Why?" as (style, text) lines."""
    reasons = blocked(snack, budget, allergies, veg_only)
    if reasons:
        return [("title", f"{snack} was left out"),
                ("bad", "It " + " and it ".join(reasons) + ".")]
    known = forward_chain(facts)
    total, evidence = score(snack, known, budget, memory)
    lines = [("title", f"{snack}: {max(total, 0):.0%} match")]
    for trait in avoid_now(snack, known, budget):
        lines.append(("bad", f"Better to avoid now: {AVOID_REASONS[trait]}."))
    if not evidence:
        lines.append(("text", "Nothing you told me points to this snack."))
    for name, value in evidence:
        if value > 0:
            lines.append(("good", f"+ {name} ({value:.0%})"))
        else:
            if name.startswith("craving "):
                note = f", but this is not {name[8:]}"
            elif name.startswith("want "):
                note = ", but this is the opposite"
            else:
                note = ""
            lines.append(("bad", f"\u2212 {name}{note} ({-value:.0%})"))
    goals = [n for n, _ in evidence if n.startswith("want ")][:1]
    goals += [n for n, _ in evidence if n.startswith("avoid ")][:1]
    for goal in goals:
        lines.append(("head", f"How I worked out \u201c{goal}\u201d"))
        lines += [("proof", line) for line in prove(goal, facts)[1]]
    return lines


def print_examples():
    cases = [("sad", "rainy", 5, 50, 16, [], []),
             ("sad", "rainy", 5, 50, 16, [], ["wheat"]),
             ("sad", "rainy", 5, 50, 16, ["sweet"], []),
             ("sad", "rainy", 5, 50, 16, ["sour", "spicy"], []),
             ("tired", "cold", 2, 40, 10, [], []),
             ("tired", "cold", 2, 40, 23, [], []),
             ("happy", "hot", 4, 100, 13, ["creamy"], ["milk"]),
             ("stressed", "pleasant", 9, 150, 13, ["salty"], [])]
    memory = Memory(path=None)        # ignore saved likes: fair results
    print(f"{'Mood':<10}{'Weather':<10}{'Hunger':>6}{'Budget':>8}"
          f"{'Hour':>6}  {'Cravings':<13}{'Allergy':<9}Top 3 suggestions")
    for mood, weather, hunger, budget, hour, cravings, allergies in cases:
        facts = starting_facts(mood, weather, hunger, budget, hour, cravings)
        top = suggest(facts, budget, allergies, False, memory)[:3]
        print(f"{mood:<10}{weather:<10}{hunger:>6}{budget:>8}{hour:>6}  "
              f"{', '.join(cravings) or '-':<13}"
              f"{', '.join(allergies) or '-':<9}"
              + ", ".join(f"{s} {max(cf, 0):.0%}" for cf, s, _ in top))


# =====================================================================
# PART 7: WINDOW
# =====================================================================
INK, MUTED, WHITE, LINE = "#221c33", "#5d566e", "#ffffff", "#d9d5e3"
RED, RED_SOFT, GREEN = "#a8231c", "#fbe3e0", "#1b6b45"
AMBER, AMBER_SOFT = "#7a4b00", "#ffe9bf"
# mood: (soft background, strong colour, face colour, headline)
THEMES = {
    "happy": ("#fff0c9", "#9a5200", "#ffcf4d", "Feeling happy?"),
    "sad": ("#d8e9fb", "#1f5c9c", "#8fbcec", "Feeling low?"),
    "stressed": ("#fddcd6", "#ab3528", "#f5937d", "Feeling stressed?"),
    "bored": ("#e7def8", "#643a9c", "#b9a2e6", "Feeling bored?"),
    "tired": ("#d6efe2", "#1c6b4a", "#8ccfae", "Feeling tired?"),
}
COMMON = ["peanut", "tree nuts", "milk", "egg", "wheat", "soy", "sesame"]


def clock_text(hour):
    minutes = int(round(hour * 60)) % 1440
    h, m = divmod(minutes, 60)
    return f"{h % 12 or 12}:{m:02d} {'am' if h < 12 else 'pm'}"


def run_window():
    import tkinter as tk
    import tkinter.font as tkfont
    from tkinter import ttk

    root = tk.Tk()
    family = next((f for f in ("Segoe UI", "Helvetica Neue", "DejaVu Sans")
                   if f in tkfont.families()), "Arial")

    def font(size, bold=False):
        return (family, size, "bold" if bold else "normal")

    def round_box(cv, x0, y0, x1, y1, r, **style):
        r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
        points = [x0 + r, y0, x0 + r, y0, x1 - r, y0, x1 - r, y0, x1, y0,
                  x1, y0 + r, x1, y0 + r, x1, y1 - r, x1, y1 - r, x1, y1,
                  x1 - r, y1, x1 - r, y1, x0 + r, y1, x0 + r, y1, x0, y1,
                  x0, y1 - r, x0, y1 - r, x0, y0 + r, x0, y0 + r, x0, y0]
        return cv.create_polygon(points, smooth=True, **style)

    class Chips(tk.Canvas):
        """A row of round buttons that wraps to the next line.
        Mouse: click. Keyboard: Tab, arrow keys, Enter."""
        def __init__(self, parent, width):
            super().__init__(parent, width=width, height=30, bg=WHITE,
                             highlightthickness=0, takefocus=1)
            self.chips, self.at, self.space = [], 0, width
            self.font = tkfont.Font(font=font(10))
            self.bind("<Left>", lambda e: self.move(-1))
            self.bind("<Right>", lambda e: self.move(1))
            self.bind("<Return>", lambda e: self.press())
            self.bind("<space>", lambda e: self.press())
            self.bind("<FocusIn>", lambda e: self.paint())
            self.bind("<FocusOut>", lambda e: self.paint())

        def show(self, chips):
            """chips: list of (text, background, text colour, action)"""
            self.chips = chips
            self.at = min(self.at, max(0, len(chips) - 1))
            self.paint()

        def move(self, step):
            if self.chips:
                self.at = (self.at + step) % len(self.chips)
                self.paint()

        def press(self):
            if self.chips:
                self.chips[self.at][3]()

        def paint(self):
            self.delete("all")
            focused = self.focus_get() is self
            x, y = 1, 1
            for i, (text, back, front, action) in enumerate(self.chips):
                w = self.font.measure(text) + 22
                if x > 1 and x + w > self.space - 2:
                    x, y = 1, y + 33
                ring = INK if focused and i == self.at else (
                    LINE if back == WHITE else back)
                tag = f"chip{i}"
                round_box(self, x, y, x + w, y + 27, 13, fill=back,
                          outline=ring, tags=tag,
                          width=3 if ring == INK else 1)
                self.create_text(x + w / 2, y + 13.5, text=text, fill=front,
                                 font=self.font, tags=tag)
                self.tag_bind(tag, "<Button-1>", lambda e, a=action: a())
                x += w + 6
            self.config(height=y + 30)

    class Slider(tk.Canvas):
        def __init__(self, parent, width, low, high, step, value, changed):
            super().__init__(parent, width=width, height=26, bg=WHITE,
                             highlightthickness=0, takefocus=1)
            self.low, self.high, self.step = low, high, step
            self.value, self.space, self.changed = value, width, changed
            self.colour = INK
            for event in ("<Button-1>", "<B1-Motion>"):
                self.bind(event, self.drag)
            self.bind("<Left>", lambda e: self.set(self.value - step))
            self.bind("<Right>", lambda e: self.set(self.value + step))
            self.bind("<FocusIn>", lambda e: self.paint())
            self.bind("<FocusOut>", lambda e: self.paint())

        def drag(self, event):
            self.focus_set()
            part = (event.x - 11) / (self.space - 22)
            self.set(self.low + part * (self.high - self.low))

        def set(self, value):
            value = round(value / self.step) * self.step
            value = max(self.low, min(self.high, value))
            if value != self.value:
                self.value = value
                self.changed(self)

        def paint(self):
            self.delete("all")
            end = self.space - 11
            x = 11 + (end - 11) * (self.value - self.low) / (
                self.high - self.low)
            line = dict(width=7, capstyle="round")
            self.create_line(11, 13, end, 13, fill="#e6e3ee", **line)
            self.create_line(11, 13, x, 13, fill=self.colour, **line)
            ring = INK if self.focus_get() is self else self.colour
            self.create_oval(x - 9, 4, x + 9, 22, fill=WHITE, outline=ring,
                             width=4 if ring == INK else 3)

    class App:
        def __init__(self):
            root.title("Mood-Based Snack Picker")
            root.resizable(False, False)
            self.memory = Memory()
            self.mood, self.weather = "happy", "pleasant"
            self.veg_only, self.watch_clock = False, True
            self.cravings = []        # in order of importance
            self.my_time = None       # None = use the real clock
            self.selected, self.view = None, "why"
            self.note = ("", MUTED)
            self.suggestion = None
            self.question, self.found = "", []

            self.header = tk.Canvas(root, width=1120, height=86,
                                    highlightthickness=0)
            self.header.pack()
            self.body = tk.Frame(root)
            self.body.pack(fill="both", expand=True)
            left = tk.Frame(self.body, bg=WHITE, padx=16, pady=8)
            left.pack(side="left", padx=(16, 8), pady=(0, 14), fill="y")
            right = tk.Frame(self.body, bg=WHITE, padx=16, pady=8)
            right.pack(side="left", padx=(8, 16), pady=(0, 14),
                       fill="both", expand=True)

            # ----- left side: what you tell it -----
            wide = 440
            self.heading(left, "How do you feel?")
            self.mood_chips = Chips(left, wide)
            self.mood_chips.pack(anchor="w")
            self.heading(left, "Cravings (click the most important first)")
            self.craving_chips = Chips(left, wide)
            self.craving_chips.pack(anchor="w")
            self.heading(left, "Weather")
            self.weather_chips = Chips(left, wide)
            self.weather_chips.pack(anchor="w")
            row = tk.Frame(left, bg=WHITE)
            row.pack(anchor="w", pady=(4, 0))
            self.sliders = {}
            for i, (name, low, high, step, value) in enumerate((
                    ("Hunger", 0, 10, 1, 5), ("Budget", 10, 150, 5, 60),
                    ("Time", 0, 23.5, 0.5, 12))):
                box = tk.Frame(row, bg=WHITE)
                box.grid(row=0, column=i, padx=(0, 10))
                label = tk.Label(box, bg=WHITE, fg=INK, anchor="w",
                                 font=font(10, True))
                label.pack(fill="x")
                slider = Slider(box, 136, low, high, step, value,
                                self.slider_moved)
                slider.pack()
                self.sliders[name] = (slider, label)
            self.clock_chips = Chips(left, wide)
            self.clock_chips.pack(anchor="w", pady=(6, 0))

            self.heading(left, "My allergies (type any, then press Enter)")
            row = tk.Frame(left, bg=WHITE)
            row.pack(fill="x", pady=(3, 6))
            self.entry = tk.Entry(
                row, font=font(11), fg=INK, bg="#f5f3f9", relief="flat",
                insertbackground=INK, highlightthickness=2,
                highlightbackground=LINE, highlightcolor=INK)
            self.entry.pack(side="left", fill="x", expand=True, ipady=4)
            self.entry.bind("<Return>", self.add_typed)
            self.add_button = tk.Button(
                row, text="Add", command=self.add_typed, relief="flat",
                fg=WHITE, activeforeground=WHITE, font=font(10, True),
                padx=16, borderwidth=0, cursor="hand2")
            self.add_button.pack(side="left", padx=(6, 0), fill="y")
            self.allergy_chips = Chips(left, wide)
            self.allergy_chips.pack(anchor="w")
            self.note_label = tk.Label(left, bg=WHITE, font=font(9),
                                       justify="left", anchor="nw",
                                       wraplength=wide, height=2)
            self.note_label.pack(fill="x", pady=(3, 0))
            tk.Label(left, text="Class demo only. Recipes differ, so always "
                                "check the real\ningredients if you have an "
                                "allergy.", bg=WHITE, fg=MUTED,
                     font=font(9), justify="left", anchor="w").pack(fill="x")

            # ----- right side: the answers -----
            self.heading(right, "Your best matches")
            self.bars = tk.Canvas(right, width=590, height=184, bg=WHITE,
                                  highlightthickness=0)
            self.bars.pack(anchor="w")
            self.bars.bind("<Button-1>", self.click_bar)
            self.action_chips = Chips(right, 590)
            self.action_chips.pack(anchor="w", pady=(4, 4))
            row = tk.Frame(right, bg=WHITE)
            row.pack(fill="x")
            tk.Label(row, text="Type or pick a snack:", bg=WHITE, fg=INK,
                     font=font(10)).pack(side="left")
            self.ask = ttk.Combobox(row, values=sorted(SNACKS), width=22,
                                    font=font(10))
            self.ask.pack(side="left", padx=6)
            self.ask.bind("<<ComboboxSelected>>", self.asked)
            self.ask.bind("<Return>", self.asked)
            self.ask_button = tk.Button(
                row, text="Ask", command=self.asked, relief="flat",
                fg=WHITE, activeforeground=WHITE, font=font(9, True),
                padx=14, pady=1, borderwidth=0, cursor="hand2")
            self.ask_button.pack(side="left")
            panel = tk.Frame(right, bg=WHITE)
            panel.pack(fill="both", expand=True, pady=(8, 4))
            bar = ttk.Scrollbar(panel)
            bar.pack(side="right", fill="y")
            self.text = tk.Text(panel, width=10, height=8, wrap="word",
                                bg="#f7f6fa", fg=INK, relief="flat",
                                font=font(10), padx=14, pady=8, spacing1=1,
                                highlightthickness=0, cursor="arrow")
            self.text.pack(side="left", fill="both", expand=True)
            self.text.config(yscrollcommand=bar.set)
            bar.config(command=self.text.yview)
            self.text.tag_config("title", font=font(13, True), spacing3=3)
            self.text.tag_config("head", font=font(10, True), spacing1=8)
            self.text.tag_config("good", foreground=GREEN)
            self.text.tag_config("bad", foreground=RED)
            self.text.tag_config("proof", foreground=MUTED)
            self.text.tag_config("link", foreground="#1f5c9c", underline=True)
            self.changed()
            self.tick()

        def heading(self, parent, text):
            tk.Label(parent, text=text, bg=WHITE, fg=INK, anchor="w",
                     font=font(11, True)).pack(fill="x", pady=(6, 3))

        # ----- things the user does ----------------------------------
        def hour(self):
            if self.my_time is not None:
                return self.my_time
            now = datetime.now()
            return now.hour + now.minute / 60

        def tick(self):
            """Look at the clock again every 20 seconds."""
            if self.my_time is None:
                self.changed(keep=True)
            root.after(20000, self.tick)

        def choose(self, name, value):
            setattr(self, name, value)
            self.changed()

        def toggle_craving(self, taste):
            if taste in self.cravings:
                self.cravings.remove(taste)
            else:
                self.cravings.append(taste)
            self.changed()

        def slider_moved(self, slider):
            if slider is self.sliders["Time"][0]:
                self.my_time = slider.value
            self.changed()

        def add_typed(self, event=None):
            words = re.split(r",|;|&|\band\b", self.entry.get())
            self.entry.delete(0, "end")
            for word in words:
                if word.strip():
                    self.add_allergy(word)

        def add_allergy(self, word, replaces=None):
            if replaces:
                self.memory.remove_allergy(replaces)
            word = self.memory.add_allergy(word)
            self.suggestion = None
            if understand(word) is None:
                guess = did_you_mean(word)
                if guess:
                    self.suggestion = (word, guess)
                self.note = (f"I don't know \u201c{word}\u201d, so it is NOT "
                             "being checked. Try the main ingredient.", RED)
            else:
                count = sum(bool(allergy_hits(s, [word])) for s in SNACKS)
                self.note = ((f"{word}: {count} of {len(SNACKS)} snacks "
                              "removed.", GREEN) if count else
                             (f"{word}: none of these snacks has it in my "
                              "ingredient list.", MUTED))
            self.changed()

        def drop_allergy(self, word):
            self.memory.remove_allergy(word)
            self.suggestion = None
            self.note = (f"{word} taken off your allergy list.", MUTED)
            self.changed()

        def feedback(self, liked):
            if self.selected:
                self.memory.feedback(self.selected, liked)
                self.changed(keep=True)

        def forget(self):
            self.memory.forget_taste()
            self.changed(keep=True)

        def show(self, view):
            self.view = view
            self.draw()

        def click_bar(self, event):
            i = (event.y - 2) // 36
            if 0 <= i < min(5, len(self.results)):
                self.selected, self.view = self.results[i][1], "why"
                self.ask.set("")
                self.draw()

        def asked(self, event=None):
            self.question = self.ask.get().strip()
            if not self.question:
                return
            self.found, sure = find_snacks(self.question)
            if sure:
                self.pick(self.found[0])
            else:
                self.show("ask")      # none or several: say so

        def pick(self, snack):
            self.selected, self.view = snack, "why"
            self.ask.set(snack)
            self.draw()

        # ----- thinking ----------------------------------------------
        def settings(self):
            return (self.sliders["Budget"][0].value, self.memory.allergies,
                    self.veg_only, self.memory)

        def changed(self, keep=False):
            hour = self.hour()
            self.facts = starting_facts(
                self.mood, self.weather, self.sliders["Hunger"][0].value,
                self.sliders["Budget"][0].value,
                hour if self.watch_clock else None, self.cravings)
            self.results = suggest(self.facts, *self.settings())
            if not keep or self.selected is None:
                self.ask.set("")
                self.selected = self.results[0][1] if self.results else None
                if self.view == "why" or not keep:
                    self.view = "why"
            self.draw()

        # ----- drawing -----------------------------------------------
        def draw(self):
            soft, strong, _, _ = THEMES[self.mood]
            root.configure(bg=soft)
            self.body.configure(bg=soft)
            self.add_button.config(bg=strong, activebackground=strong)
            self.ask_button.config(bg=strong, activebackground=strong)

            def chip(text, on, action):
                return (text, strong if on else WHITE,
                        WHITE if on else INK, action)

            self.mood_chips.show([
                chip(m, m == self.mood, lambda m=m: self.choose("mood", m))
                for m in MOODS])
            self.craving_chips.show([
                chip(f"{self.cravings.index(c) + 1}  {c}"
                     if c in self.cravings else c, c in self.cravings,
                     lambda c=c: self.toggle_craving(c))
                for c in CRAVINGS])
            self.weather_chips.show([
                chip(w, w == self.weather,
                     lambda w=w: self.choose("weather", w))
                for w in WEATHERS])
            self.clock_chips.show([
                chip("Watch the clock: " + ("on" if self.watch_clock
                                            else "off"), self.watch_clock,
                     lambda: self.choose("watch_clock",
                                         not self.watch_clock)),
                chip("Use real time", self.my_time is None,
                     lambda: self.choose("my_time", None)),
                chip("Vegetarian only", self.veg_only,
                     lambda: self.choose("veg_only", not self.veg_only))])
            hour = self.hour()
            self.sliders["Time"][0].value = min(23.5, hour)
            labels = {"Hunger": f"Hunger: {self.sliders['Hunger'][0].value}"
                                " / 10",
                      "Budget": f"Budget: Rs {self.sliders['Budget'][0].value}",
                      "Time": f"Time: {clock_text(hour)}"}
            for name, (slider, label) in self.sliders.items():
                label.config(text=labels[name])
                slider.colour = strong
                slider.paint()

            # allergies: common ones first, then what the user typed
            mine, chips = self.memory.allergies, []
            for word in COMMON + [a for a in mine if a not in COMMON]:
                if word not in mine:
                    chips.append((f"+ {word}", WHITE, INK,
                                  lambda w=word: self.add_allergy(w)))
                elif understand(word) is None:
                    chips.append((f"{word} (not checked)  \u00d7",
                                  AMBER_SOFT, AMBER,
                                  lambda w=word: self.drop_allergy(w)))
                else:
                    chips.append((f"{word}  \u00d7", RED, WHITE,
                                  lambda w=word: self.drop_allergy(w)))
            if self.suggestion:
                wrong, guess = self.suggestion
                chips.append((f"Did you mean {guess}?", INK, WHITE,
                              lambda: self.add_allergy(guess, wrong)))
            self.allergy_chips.show(chips)
            self.note_label.config(text=self.note[0], fg=self.note[1])

            known = forward_chain(self.facts)
            late = [s for s in SNACKS if avoid_now(s, known, 1)]
            out = [s for s in SNACKS if blocked(s, *self.settings()[:3])]
            self.action_chips.show([
                chip("I like this", False, lambda: self.feedback(True)),
                chip("Not for me", False, lambda: self.feedback(False)),
                chip("Forget my likes", False, self.forget),
                chip(f"Avoid now ({len(late)})", self.view == "avoid",
                     lambda: self.show("avoid")),
                chip(f"Left out ({len(out)})", self.view == "out",
                     lambda: self.show("out"))])
            self.draw_header(hour, late)
            self.draw_bars(strong)
            self.draw_text(late, out, known, hour)

        def draw_header(self, hour, late):
            cv = self.header
            soft, strong, _, words = THEMES[self.mood]
            cv.delete("all")
            cv.config(bg=soft)
            self.draw_face(58, 43, 35)
            best = self.results[0] if self.results else None
            if best is None:
                line = "Nothing fits. Try a bigger budget."
            elif self.cravings and not slot(best[1], self.cravings[0]):
                line = f"No {self.cravings[0]} snack fits. Try {best[1]}."
            elif best[2]:
                line = f"Try {best[1]}, but read the warning."
            else:
                line = f"Try {best[1]}."
            if self.cravings:
                words = f"Craving something {self.cravings[0]}?"
            cv.create_text(112, 25, text=words, anchor="w", fill=strong,
                           font=font(13, True))
            cv.create_text(112, 56, text=line, anchor="w", fill=INK,
                           font=font(20, True))
            cv.create_text(1100, 28, text=clock_text(hour), anchor="e",
                           fill=INK, font=font(20, True))
            if not self.watch_clock:
                tip = "The clock is not being used"
            elif late:
                tip = f"{len(late)} snacks to avoid at this hour"
            else:
                tip = "Nothing to avoid at this hour"
            cv.create_text(1100, 58, text=tip, anchor="e", fill=strong,
                           font=font(11))

        def draw_face(self, x, y, r):
            cv, k = self.header, r / 58
            cv.create_oval(x - r, y - r, x + r, y + r, outline=INK, width=3,
                           fill=THEMES[self.mood][2])
            line = dict(fill=INK, width=3, capstyle="round")

            def stroke(*points, **more):
                cv.create_line(*[(x if i % 2 == 0 else y) + p * k
                                 for i, p in enumerate(points)],
                               **line, **more)
            for side in (-22, 22):
                if self.mood == "tired":
                    stroke(side - 9, -12, side + 9, -12)
                else:
                    cv.create_oval(x + (side - 5) * k, y - 19 * k,
                                   x + (side + 5) * k, y - 7 * k, fill=INK)
            if self.mood == "stressed":
                stroke(-34, -34, -12, -27)
                stroke(34, -34, 12, -27)
                stroke(-27, 21, -18, 33, -9, 21, 0, 33, 9, 21, 18, 33, 27, 21)
            else:
                bend = {"happy": 22, "sad": -20, "bored": 0,
                        "tired": -6}[self.mood]
                stroke(-26, 24 - bend / 3, 0, 24 + bend, 26, 24 - bend / 3,
                       smooth=True)

        def draw_icon(self, snack, x, y):
            """A small picture for each kind of snack."""
            cv, kind = self.bars, FRAMES[snack]["is_a"]
            thin = dict(outline=INK, width=2)
            if kind == "fried snack":
                cv.create_polygon(x, y - 11, x + 13, y + 10, x - 13, y + 10,
                                  fill="#eda63a", **thin)
            elif kind == "sweet snack":
                cv.create_oval(x - 11, y - 11, x + 11, y + 11,
                               fill="#ee86ab", **thin)
                cv.create_oval(x - 4, y - 4, x + 4, y + 4, fill=WHITE, **thin)
            elif kind == "fruit snack":
                cv.create_oval(x - 11, y - 8, x + 11, y + 12,
                               fill="#f4cf3f", **thin)
                cv.create_line(x, y - 7, x + 4, y - 13, fill=INK, width=3)
            elif kind == "drink":
                cv.create_polygon(x - 10, y - 10, x + 10, y - 10, x + 7,
                                  y + 11, x - 7, y + 11, fill="#79c4d8",
                                  **thin)
                cv.create_line(x + 2, y - 4, x + 7, y - 15, fill=INK, width=2)
            elif kind == "big snack":
                cv.create_oval(x - 14, y - 9, x + 14, y + 11, fill=WHITE,
                               **thin)
                cv.create_oval(x - 8, y - 5, x + 8, y + 6, fill="#e2694b",
                               **thin)
            else:
                cv.create_arc(x - 13, y - 14, x + 13, y + 12, start=180,
                              extent=180, fill="#9cc56b", style="chord",
                              **thin)

        def draw_bars(self, strong):
            cv = self.bars
            cv.delete("all")
            for i, (cf, snack, warnings) in enumerate(self.results[:5]):
                y = 2 + i * 36
                if snack == self.selected and self.view == "why":
                    round_box(cv, 1, y, 588, y + 35, 12, fill="#f1eff6",
                              outline="")
                self.draw_icon(snack, 24, y + 18)
                cv.create_text(48, y + 18, text=snack, anchor="w", fill=INK,
                               font=font(11, True))
                part = max(cf, 0)
                cv.create_line(200, y + 18, 370, y + 18, fill="#e2dfeb",
                               width=12, capstyle="round")
                if part > 0.01:
                    cv.create_line(200, y + 18, 200 + 170 * part, y + 18,
                                   fill=strong, width=12, capstyle="round")
                cv.create_text(386, y + 18, text=f"{part:.0%}", anchor="w",
                               fill=INK, font=font(11, True))
                cv.create_text(430, y + 18, anchor="w", fill=MUTED,
                               text=f"Rs {slot(snack, 'price')}",
                               font=font(10))
                if warnings:
                    round_box(cv, 484, y + 6, 582, y + 30, 12,
                              fill=RED_SOFT, outline="")
                    cv.create_text(533, y + 18, text="Avoid now", fill=RED,
                                   font=font(9, True))
            if not self.results:
                cv.create_text(6, 24, anchor="w", fill=INK, font=font(11),
                               text="No snack fits. Look at \u201cLeft out\u201d "
                                    "to see why.")

        def draw_text(self, late, out, known, hour):
            if self.view == "avoid":
                lines = [("title", f"Better to avoid at {clock_text(hour)}")]
                if not self.watch_clock:
                    lines.append(("text", "Turn on \u201cWatch the clock\u201d "
                                          "to use this."))
                elif not late:
                    lines.append(("good", "Nothing. All snacks are fine at "
                                          "this hour."))
                for snack in late:
                    reasons = [AVOID_REASONS[t]
                               for t in avoid_now(snack, known, 1)]
                    lines.append(("bad", f"{snack}: " + "; ".join(reasons)))
            elif self.view == "out":
                lines = [("title", "Snacks left out")]
                if not out:
                    lines.append(("good", "None. Every snack is allowed."))
                for snack in out:
                    lines.append(("bad", f"{snack} " + " and ".join(
                        blocked(snack, *self.settings()[:3]))))
            elif self.view == "ask" and self.found:
                lines = [("title", "Did you mean one of these?"),
                         ("text", f"\u201c{self.question}\u201d is not exactly "
                                  "on my list. Click the right snack, but only "
                                  "if it is really the same food:")]
                lines += [("link", name) for name in self.found]
            elif self.view == "ask":
                lines = [("title", f"I don't know \u201c{self.question}\u201d"),
                         ("text", "I can't tell you if it suits you or if it "
                                  "is safe for your allergies. I only know "
                                  "these snacks. Click one:")]
                lines += [("link", name) for name in sorted(SNACKS)]
            elif self.selected:
                lines = explain(self.selected, self.facts, *self.settings())
            else:
                lines = [("text", "No snack to explain.")]
            self.text.config(state="normal")
            self.text.delete("1.0", "end")
            for style, line in lines:
                if style == "link":
                    tag = "pick " + line
                    self.text.tag_bind(tag, "<Button-1>",
                                       lambda e, n=line: self.pick(n))
                    style = ("link", tag)
                self.text.insert("end", line + "\n", style)
            self.text.config(state="disabled")

    return root, App()


if __name__ == "__main__":
    if "--examples" in sys.argv:
        print_examples()
    else:
        window, _ = run_window()
        window.mainloop()
