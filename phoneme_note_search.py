"""
Exhaustive (Brute-Genius-style) search over phoneme->note mapping variables.
Plan first (count the Cartesian product), then score EVERY combination, rank, write JSON.
Local, zero cost. Formant values are approximate textbook averages (Peterson-Barney style).
"""
import itertools, json, math, sys

# --- 39 ARPAbet phonemes. vowels: (F1, F2, long?)  consonants: manner class
VOWELS = {"IY":(270,2290,1),"IH":(390,1990,0),"EH":(530,1840,0),"AE":(660,1720,0),"AH":(640,1190,0),
          "AA":(730,1090,1),"AO":(570,840,1),"UH":(440,1020,0),"UW":(300,870,1),"ER":(490,1350,1),
          "AW":(700,1100,1),"AY":(700,1300,1),"EY":(480,1900,1),"OW":(500,900,1),"OY":(550,950,1)}
CONS = {"P":0,"B":0,"T":0,"D":0,"K":0,"G":0, "CH":1,"JH":1, "F":2,"V":2,"TH":2,"DH":2,"S":2,"Z":2,"SH":2,"ZH":2,"HH":2,
        "M":3,"N":3,"NG":3, "L":4,"R":4, "W":5,"Y":5}
assert len(VOWELS) + len(CONS) == 39
CLASS_CONT = {2, 3, 4, 5}   # continuants get longer notes than stops/affricates
SCALES = {"pentatonic":(0,3,5,7,10), "major":(0,2,4,5,7,9,11), "chromatic":tuple(range(12))}
DURSETS = {"A":(0.25,0.5,0.75,1.0), "B":(0.25,0.5,1.0,2.0), "C":(0.125,0.25,0.5,1.0)}

SPACE = {
    "scale": list(SCALES), "n_pitches": [8, 12, 16, 24], "octave_base": [48, 60],
    "durset": list(DURSETS), "long_vowel_mult": [1.0, 1.5, 2.0], "cons_len": [0.25, 0.5],
    "f1_coef": [0, 4, 8, 12], "f2_coef": [0, 4, 8, 12], "class_step": [1, 2, 3],
}
VOCAB_LIMIT = 32_000

def pitches(scale, n, base):
    iv, out, o = SCALES[scale], [], 0
    while len(out) < n:
        out += [base + 12*o + s for s in iv]; o += 1
    return out[:n]

def snap(vals, x): return min(vals, key=lambda v: abs(v - x))

def mapping(c):
    P = pitches(c["scale"], c["n_pitches"], c["octave_base"]); D = DURSETS[c["durset"]]
    f1 = [v[0] for v in VOWELS.values()]; f2 = [v[1] for v in VOWELS.values()]
    out = {}
    for ph, (a, b, lng) in VOWELS.items():
        x = c["f1_coef"]*(a-min(f1))/(max(f1)-min(f1)) + c["f2_coef"]*(max(f2)-b)/(max(f2)-min(f2))
        out[ph] = (P[min(int(round(x)), len(P)-1)], snap(D, 0.5*(c["long_vowel_mult"] if lng else 1.0)))
    for ph, k in CONS.items():
        d = c["cons_len"] * (2 if k in CLASS_CONT else 1)
        out[ph] = (P[(k*c["class_step"]) % len(P)], snap(D, d))
    return out

def score(c):
    m = mapping(c); cells = len(set(m.values()))
    vocab = 39 * c["n_pitches"] * len(DURSETS[c["durset"]])      # full (phoneme,pitch,dur) token space
    if vocab > VOCAB_LIMIT: return None
    return {"distinct_cells": cells, "distinct_frac": round(cells/39, 4), "vocab": vocab}

def main():
    keys = list(SPACE); total = math.prod(len(v) for v in SPACE.values())
    print(f"PLAN: {total:,} combinations, local CPU, cost $0. Vocab ceiling {VOCAB_LIMIT:,}.")
    rows = []
    for vals in itertools.product(*SPACE.values()):
        c = dict(zip(keys, vals)); s = score(c)
        if s: rows.append({**c, **s})
    rows.sort(key=lambda r: (-r["distinct_cells"], r["vocab"]))
    print(f"scored {len(rows):,}  best distinct cells: {rows[0]['distinct_cells']}/39")
    json.dump({"space": SPACE, "total": total, "top100": rows[:100]}, open("search_results.json","w"), indent=1)
    for r in rows[:5]: print(r)
    # How many settings reach full injectivity (every phoneme has its own note)?
    print("settings with all 39 phonemes distinct by (pitch,dur) alone:", sum(r["distinct_cells"]==39 for r in rows))

if __name__ == "__main__": main()
