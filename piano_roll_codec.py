"""
Piano-roll encoder/decoder: notes <-> token ids, exactly invertible.

Token layout:  [specials...] [pitch rows x duration columns] [rest row x durations]
  id = n_special + pitch_index * n_dur + dur_index   (rest = one extra pitch row)

Every (pitch, duration) pair gets its own id, so decode(encode(x)) == x.
(The browser demo's mapping used t%20 / t%4, giving only 20 distinct notes for 64 ids.)

Monophonic only. Pure Python, no dependencies.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

REST = None
Note = tuple  # (midi_pitch | None for rest, duration_in_beats)


@dataclass(frozen=True)
class PianoRollCodec:
    pitches: tuple[int, ...]
    durations: tuple[float, ...]
    specials: tuple[str, ...] = ("<pad>", "<bos>", "<eos>")
    allow_rest: bool = True

    def __post_init__(self):
        if list(self.pitches) != sorted(set(self.pitches)):
            raise ValueError("pitches must be unique and increasing")
        if list(self.durations) != sorted(set(self.durations)) or any(d <= 0 for d in self.durations):
            raise ValueError("durations must be unique, positive and increasing")

    # -- layout
    @property
    def n_special(self) -> int:
        return len(self.specials)

    @property
    def _rows(self) -> tuple:
        return self.pitches + ((REST,) if self.allow_rest else ())

    @property
    def vocab_size(self) -> int:
        return self.n_special + len(self._rows) * len(self.durations)

    def special_id(self, name: str) -> int:
        return self.specials.index(name)

    # -- single note
    def _nearest(self, vals: Sequence[float], x: float, strict: bool, what: str) -> int:
        i = min(range(len(vals)), key=lambda k: abs(vals[k] - x))
        if strict and abs(vals[i] - x) > 1e-9:
            raise ValueError(f"{what} {x} is not representable")
        return i

    def encode_note(self, pitch, dur: float, strict: bool = True) -> int:
        if pitch is REST:
            if not self.allow_rest:
                raise ValueError("rests not enabled")
            pi = len(self.pitches)
        else:
            pi = self._nearest(self.pitches, pitch, strict, "pitch")
        di = self._nearest(self.durations, dur, strict, "duration")
        return self.n_special + pi * len(self.durations) + di

    def decode_token(self, tid: int) -> Note:
        k = tid - self.n_special
        if not 0 <= k < len(self._rows) * len(self.durations):
            raise ValueError(f"token {tid} is not a note token")
        pi, di = divmod(k, len(self.durations))
        return self._rows[pi], self.durations[di]

    # -- sequences
    def encode(self, notes: Iterable[Note], *, bos: bool = True, eos: bool = True,
               strict: bool = True) -> list[int]:
        ids = [self.special_id("<bos>")] if bos and "<bos>" in self.specials else []
        ids += [self.encode_note(p, d, strict) for p, d in notes]
        if eos and "<eos>" in self.specials:
            ids.append(self.special_id("<eos>"))
        return ids

    def decode(self, ids: Iterable[int]) -> list[Note]:
        out = []
        for t in ids:
            if t < self.n_special:
                if self.specials[t] == "<eos>":
                    break
                continue  # skip <pad>/<bos>
            out.append(self.decode_token(t))
        return out

    # -- piano-roll grid (one entry per time step: MIDI pitch or None) <-> notes
    def encode_frames(self, frames: Sequence, step_beats: float = 0.25, **kw) -> list[int]:
        """Run-length encode a grid; runs longer than the longest duration are split."""
        notes, i, maxd = [], 0, self.durations[-1]
        while i < len(frames):
            j = i
            while j < len(frames) and frames[j] == frames[i]:
                j += 1
            left = (j - i) * step_beats
            while left > 1e-9:
                d = max((x for x in self.durations if x <= left + 1e-9), default=None)
                if d is None:
                    raise ValueError("run shorter than the shortest duration")
                notes.append((frames[i], d)); left -= d
            i = j
        return self.encode(notes, **kw)

    def decode_frames(self, ids: Iterable[int], step_beats: float = 0.25) -> list:
        out = []
        for p, d in self.decode(ids):
            out += [p] * round(d / step_beats)
        return out


def full_midi_codec() -> PianoRollCodec:
    """For the 2.44B model (vocab_size=32000): 128 pitches + rest, 16 durations = 2067 ids."""
    return PianoRollCodec(tuple(range(128)), tuple(k * 0.25 for k in range(1, 17)))


def demo64_codec() -> PianoRollCodec:
    """Exactly 64 ids for the browser demo: 16 pentatonic pitches x 4 durations, no specials."""
    scale = (0, 3, 5, 7, 10)
    pitches = tuple(sorted(48 + 12 * o + s for o in range(4) for s in scale))[:16]
    return PianoRollCodec(pitches, (0.25, 0.5, 0.75, 1.0), specials=(), allow_rest=False)
