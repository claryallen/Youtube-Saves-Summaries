"""Auto-tag watch events based on title analysis."""
import sqlite3
from pathlib import Path

DB = Path(__file__).parent / "data" / "youtube_history.db"

# Tags: mindset, motivation, productivity, personal-brand, business, ai, jung, stoicism, audiobook
TAGS: dict[int, list[str]] = {
    # Test entries — skip
    1: [], 2: [], 3: [], 4: [],

    # Carl Jung
    8:  ["jung", "mindset"],
    9:  ["jung", "mindset"],
    25: ["jung", "mindset"],
    95: ["jung", "mindset"],
    100:["jung", "mindset"],
    114:["jung", "mindset"],

    # Personal brand / marketing / audience
    10: ["personal-brand"],
    11: ["personal-brand"],
    12: ["personal-brand", "business"],
    14: ["personal-brand"],
    20: ["personal-brand"],
    31: ["personal-brand", "ai"],
    32: ["personal-brand", "ai"],
    36: ["personal-brand", "business"],
    37: ["personal-brand"],
    39: ["personal-brand"],
    40: ["personal-brand", "business"],
    48: ["personal-brand", "ai"],

    # AI
    15: ["ai"],
    16: ["ai"],
    17: ["ai"],
    18: ["ai"],
    30: ["ai"],
    44: ["business", "ai"],

    # Mindset / self-mastery / psychology
    13: ["mindset", "motivation"],
    19: ["mindset"],
    21: ["mindset"],
    22: ["mindset"],
    23: ["mindset", "stoicism"],
    24: ["mindset", "stoicism"],
    26: ["mindset"],
    28: ["mindset", "motivation"],
    29: ["mindset", "motivation"],
    34: ["mindset", "motivation"],
    35: ["mindset"],
    45: ["mindset", "stoicism"],
    46: ["mindset", "motivation"],
    54: ["mindset"],
    55: ["mindset"],
    56: ["mindset"],
    57: ["mindset"],
    58: ["mindset"],
    62: ["mindset", "productivity"],
    65: ["mindset", "motivation"],
    68: ["mindset", "audiobook"],
    70: ["mindset", "motivation"],
    73: ["mindset"],
    74: ["mindset", "motivation"],
    76: ["mindset"],
    80: ["mindset", "motivation"],
    87: ["mindset", "motivation"],
    88: ["mindset", "motivation"],
    89: ["mindset"],
    91: ["mindset", "motivation"],
    92: ["mindset"],
    93: ["mindset", "productivity"],
    94: ["mindset"],
    104:["mindset"],
    109:["mindset", "stoicism"],
    112:["mindset", "audiobook"],
    115:["mindset"],
    116:["mindset", "stoicism"],
    117:["mindset", "stoicism"],
    119:["mindset", "stoicism"],
    120:["mindset"],
    126:["mindset", "stoicism"],
    127:["mindset", "motivation"],
    128:["mindset", "motivation"],
    129:["mindset"],
    130:["mindset", "audiobook"],

    # Stoicism (primary)
    33: ["stoicism", "motivation"],

    # Motivation (primary)
    47: ["motivation"],
    60: ["motivation"],
    61: ["motivation"],
    63: ["motivation"],
    66: ["motivation", "productivity"],
    67: ["motivation"],
    69: ["motivation", "productivity"],
    72: ["motivation"],
    75: ["productivity"],
    78: ["motivation"],
    79: ["motivation"],
    81: ["motivation"],
    82: ["motivation", "productivity"],
    83: ["motivation"],
    84: ["productivity", "motivation"],
    85: ["motivation"],
    90: ["motivation"],
    96: ["motivation"],
    97: ["motivation"],
    98: ["motivation"],
    99: ["motivation"],
    101:["motivation"],
    102:["motivation"],
    103:["motivation", "productivity"],
    105:["motivation", "productivity"],
    106:["motivation"],
    107:["motivation"],
    108:["motivation"],
    110:["motivation"],
    111:["motivation", "audiobook"],
    113:["motivation", "productivity"],
    118:["motivation"],
    123:["motivation"],
    124:["motivation", "productivity"],
    125:["business"],
    131:["motivation"],

    # Productivity / time management / goals
    42: ["productivity"],
    43: ["business", "productivity"],
    59: ["productivity", "motivation"],
    64: ["productivity", "motivation"],
    71: ["productivity", "motivation"],
    77: ["productivity"],
    86: ["productivity"],
    121:["productivity"],
    122:["productivity"],

    # Business / entrepreneurship
    38: ["business"],
    41: ["business"],
    50: ["business", "audiobook"],
    51: ["business", "audiobook"],
    52: ["business", "audiobook"],
    53: ["business", "audiobook"],

    # Audiobook / book summary
    49: ["audiobook"],

    # Wellness / health
    27: ["wellness"],
}

conn = sqlite3.connect(DB)
cur = conn.cursor()

updated = 0
skipped = 0
for event_id, tags in TAGS.items():
    if not tags:
        skipped += 1
        continue
    tag_str = ",".join(sorted(set(tags)))
    cur.execute(
        "UPDATE watchevent SET tags = ? WHERE id = ?",
        (tag_str, event_id),
    )
    if cur.rowcount:
        updated += 1

conn.commit()
conn.close()

print(f"Tagged {updated} videos, skipped {skipped} (test entries).")

# Print tag summary
conn2 = sqlite3.connect(DB)
from collections import Counter
rows = conn2.execute("SELECT tags FROM watchevent WHERE tags IS NOT NULL AND tags != ''").fetchall()
counts = Counter()
for (t,) in rows:
    for tag in t.split(","):
        counts[tag.strip()] += 1
conn2.close()

print("\nTag counts:")
for tag, n in sorted(counts.items(), key=lambda x: -x[1]):
    print(f"  {tag}: {n}")
