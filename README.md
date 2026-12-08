# phoneme-roll

Turn text into music: each speech sound becomes a note. The result can be stored as invertible token IDs
(handy as a tokenizer vocabulary) or shown as an animated piano roll.

> **Provenance:** written with AI assistance (Claude, Anthropic) at the direction of the repo owner.
> The transformer scaffolding that inspired the project follows Turner, *An Introduction to Transformers* (arXiv:2304.10557).

```bash
python phoneme_roll.py "put some love on me" --html roll.html --bpm 100
```

Prints the token IDs and the decoded text, then writes a self-contained viewer (`examples/roll.html` is a sample).

## How it works

1. **Words become sounds.** Pronunciation lookup uses a built-in list of about 65 words, or the full
   [CMU Pronouncing Dictionary](http://www.speech.cs.cmu.edu/cgi-bin/cmudict) via `--cmudict path`.
   Unknown words get a rough spelling-based guess, marked `approx` (and `*` in the viewer).
   `love` -> `L AH1 V` (the 1 marks stress).
2. **Sounds become syllables** (onset, vowel, ending). Consonants between vowels are split so the next syllable
   starts with a cluster English allows ("str" in *straight*, never "ng"). Medial "s + stop" splits before the stop (*mus-tard*).
3. **Syllables become notes.**
   - *Pitch:* a melody walks a 24-note minor pentatonic scale from C3 (MIDI 48), kept between steps 4 and 18.
     Stressed syllables move 1-3 steps, **up unless the melody is already near the top (step 15+), then down**.
     Unstressed ones drift. The `--seed` makes it repeatable.
   - *Length:* stressed vowel = 1 beat, secondary stress = 3/4, other vowels = 1/2, consonants = 1/4.
   - *Groove:* rests are added so a stressed first vowel lands on beat 2 or 4 (`--no-groove` turns this off).
   - Words are separated by a 1/2-beat rest; punctuation adds a 1-beat rest.
4. **Notes become token IDs.** Every (sound, pitch, length) has its own ID:
   `id = 3 + (phoneme_idx * 24 + pitch_idx) * 4 + dur_idx` (0-2 = `<pad>`, `<bos>`, `<eos>`).
   40 sounds (39 phonemes + pause) x 24 x 4 + 3 = **3,843 IDs**, well under a 32k LLM vocabulary.
5. **Decoding reverses it.** Sounds always round-trip exactly. Words are recovered by looking the sounds up
   backwards in the dictionary; unknown words come back as raw sounds like `<Z AA R P>` (stress is not stored).
6. **The viewer** draws labeled note blocks (height = pitch, width = length) with words underneath, plays
   triangle-wave vowels, square-wave consonants and a swung synth drum beat (swing slider, drums toggle), and has
   a "Say it" button using the browser's speech voice (some devices fetch that voice online).

## Other pieces

| File | What it does |
|------|--------------|
| `piano_roll_codec.py` | General invertible note <-> token codec (pitch x duration, optional rests/specials); `demo64_codec()` gives exactly 64 ids |
| `phoneme_note_search.py` | Exhaustive search (20,736 settings, local CPU) over scale, pitch count, durations and formant coefficients |
| `results/search_results.json` | Output of that search: no setting separates all 39 phonemes by pitch and length alone (best 21/39), which is why the token stores the phoneme itself |

## Develop

```bash
pip install pytest
python -m pytest -q
```

## Known limits

- With only the built-in list most words are guessed; load CMUdict for real coverage.
- The melody is a seeded random walk, unrelated to meaning.
- Homophones (to/two) decode to whichever spelling the dictionary lists first.
- Monophonic only; playback uses plain synth tones, not a singing voice.
- Formant values in the search script are approximate textbook averages.

## License

MIT (see `LICENSE`). Change the copyright line to your preferred name or entity before publishing.
