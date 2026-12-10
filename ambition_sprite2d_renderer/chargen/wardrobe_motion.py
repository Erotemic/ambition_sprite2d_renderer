"""Author state-qualified clips on a shared native part rig.

The output uses only existing part opacity tracks and ordinary clip rows.
The state graph describes authored choices, not a new runtime schema. A game
controller owns the persistent state and selects the corresponding row; the
preview player below exercises that contract without changing a rig document.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, replace

from ..authoring.rigdoc import sample_channel_spec


@dataclass(frozen=True)
class WardrobeRows:
    slot: str
    states: tuple[str, ...]
    default: str
    motions: tuple[str, ...]
    # (clip name, source state, destination state)
    actions: tuple[tuple[str, str, str], ...]

    def __post_init__(self):
        if not self.slot or not self.states or len(set(self.states)) != len(self.states):
            raise ValueError('invalid wardrobe slot or states')
        if self.default not in self.states or not self.motions:
            raise ValueError('missing initial state or motions')
        if any(a == b or a not in self.states or b not in self.states
               for _, a, b in self.actions):
            raise ValueError('invalid wardrobe transition')
        names = [self.row(m, s) for s in self.states for m in self.motions]
        names += [n for n, _, _ in self.actions]
        if len(set(names)) != len(names):
            raise ValueError('colliding wardrobe clip names')
        if len({(a, b) for _, a, b in self.actions}) != len(self.actions):
            raise ValueError('ambiguous wardrobe transition')

    def row(self, motion, state):
        if motion not in self.motions or state not in self.states:
            raise ValueError(f'unknown wardrobe row: {motion}/{state}')
        # The first state has the existing public clip names, regardless of
        # the chosen initial state. Never change the meaning of a row name.
        return motion if state == self.states[0] else f'{motion}__{self.slot}_{state}'

    def record(self):
        return {'slot': self.slot, 'default': self.default,
                'rows': {s: {m: self.row(m, s) for m in self.motions}
                         for s in self.states},
                'actions': {n: {'from': a, 'to': b} for n, a, b in self.actions}}


@dataclass
class ReviewState:
    """Reference row selection for preview/testing, not game-side state."""
    layout: WardrobeRows
    state: str | None = None
    action: str | None = None

    def __post_init__(self):
        if self.state is None:
            self.state = self.layout.default
        if self.state not in self.layout.states or self.action is not None:
            raise ValueError('invalid initial wardrobe state')

    def row(self, motion):
        return self.action or self.layout.row(motion, self.state)

    def request(self, target):
        if target not in self.layout.states:
            raise ValueError(f'unknown state: {target}')
        if self.action is not None:
            raise ValueError('finish or cancel the active wardrobe action first')
        if target == self.state:
            return None
        self.action = next((n for n, a, b in self.layout.actions
                            if (a, b) == (self.state, target)), None)
        if self.action is None:
            raise ValueError(f'no action from {self.state} to {target}')
        return self.action

    def finish(self, action):
        if self.action is None or self.action != action:
            raise ValueError('completion does not match the active action')
        self.state = next(b for n, _, b in self.layout.actions if n == action)
        self.action = None

    def cancel(self):
        # Explicit policy: interrupted actions retain the source state.
        self.action = None


def bank_prefix(slot, state):
    return f'wardrobe_{slot}_{state}__'


def bank_parts(parts, slot, state, *, initial):
    """Namespace drawings and visibility channels; keep their original bones.

    An opaque drawing uses ``base_vis`` within its bank. A facial alternative
    keeps its ordinary source channel name within the bank, allowing a clip
    to drive expressions while suppressing the other wardrobe bank entirely.
    """
    prefix = bank_prefix(slot, state)
    return [replace(p, name=prefix+p.name,
                    opacity=prefix+(p.opacity or 'base_vis'),
                    opacity_default=int(initial and (p.opacity is None or bool(p.opacity_default))),
                    depth_layer='fixed') for p in parts]


def bank_bindings(parts, layout):
    """Find the actual channels used by the emitted parts, not a guessed list."""
    banks = {s: {} for s in layout.states}
    for p in parts:
        name = p.get('opacity_channel') or ''
        for state, channels in banks.items():
            prefix = bank_prefix(layout.slot, state)
            if name.startswith(prefix):
                channels[name] = name[len(prefix):]
    if any(not v for v in banks.values()):
        raise ValueError('each wardrobe state must have authored parts')
    return banks


def held_track(times, values):
    keys = []
    for t, value in zip(times, values):
        value = float(value)
        if not keys or value != keys[-1][1]:
            keys.append([float(t), value, 'hold'])
    if not keys:
        raise ValueError('empty visibility track')
    return {'const': keys[0][1]} if len(keys) == 1 else {'keys': keys}


def ordinary_tracks(clip, banks, state, *, default):
    """Retain native channel curves exactly for the selected wardrobe bank."""
    source = clip['channels']
    out = {}
    for s, bindings in banks.items():
        for dest, original in bindings.items():
            out[dest] = (deepcopy(source.get(original, {'const': default(original)}))
                         if s == state else {'const': 0.})
    return out


def action_tracks(clip, banks, times, states, *, default):
    """Gate endpoint facial channels on the same clock as the cloth swap.

    ``None`` denotes an intermediate sculpt with its own facial artwork.
    Visibility is held, not crossfaded, even between the native frame times.
    """
    if len(times) != len(states):
        raise ValueError('state samples must match the clip clock')
    source = clip['channels']
    return {dest: held_track(times, [
                sample_channel_spec(source.get(original, {'const': default(original)}), t, False)
                if current == s else 0. for t, current in zip(times, states)])
            for s, bindings in banks.items() for dest, original in bindings.items()}
