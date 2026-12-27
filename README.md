# Mood-Based Snack Picker

An Artificial Intelligence course project in Python. You enter your mood, cravings, the weather, hunger, budget and allergies. The program suggests a snack and explains why.

![Screenshot of the snack picker](screenshot.png)

## How to run

You need Python 3.8 or newer. There are no extra packages to install.

```
python snack_picker.py
```

On Linux you may also need to install `python3-tk`.

To print sample results:

```
python snack_picker.py --examples
```

## Features

- Suggests from 23 snacks, with a match percentage for each
- Shows only snacks that satisfy your first craving, if any are allowed
- Removes snacks that may contain something you are allergic to
- Warns about caffeine late in the day, and heavy or spicy food near bedtime
- Explains every suggestion
- Learns from "I like this" and "Not for me"

## AI topics used

| Topic | Where it is used |
|---|---|
| Frames, defaults and exceptions | Storing the snacks |
| Semantic net | Linking ingredients, such as cashew > tree nuts > nuts |
| Fuzzy logic | Hunger, budget and time of day |
| Forward chaining | Working out what kind of snack you want |
| Backward chaining | Explaining each suggestion |
| Certainty factors | The match percentages |
| Learning from feedback | The like and dislike buttons |

## How it decides

1. **Hard constraints** remove a snack: allergies, budget and vegetarian.
2. **The first craving** filters the snacks that are left.
3. **Soft preferences** change the score: mood, weather, hunger, time and other cravings.

## Limitations

The rules, prices and ingredient lists are examples written for this project. Recipes differ, so do not rely on it for a real allergy.

The program saves your likes and allergies in `snack_memory.json` on your own computer.
