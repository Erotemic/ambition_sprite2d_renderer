"""Bound books, folios and ledgers; stacks disassemble into complete volumes."""
from functools import partial

from ._incidental_prop_art import PropArt, targets
from ._incidental_batch3_art import book, open_book, paper, part


def closed(size, x, y, angle, length, thickness, color, seed, **kw):
    return part(size,(x,y),angle,book,length,thickness,color,seed,**kw)


def tall(size):
    return (closed(size,38,59,-1,61,15,'#80533f',31),
            closed(size,40,44,3,53,13,'#516d75',32,spine=True,gilt=True),
            closed(size,34,30,-5,48,13,'#936f41',33),
            closed(size,39,18,6,44,10,'#69454e',34,spine=True))


def lean(size):
    return (closed(size,32,56,-2,51,15,'#6a4e3e',41,spine=True,gilt=True),
            closed(size,31,42,6,43,12,'#47725f',42),
            closed(size,29,29,-7,39,11,'#946943',43),
            closed(size,62,40,-66,43,13,'#785262',44,spine=True,gilt=True))


def ledger(size):
    return (closed(size,42,52,1,63,15,'#685044',51,gilt=True),
            closed(size,37,37,-5,50,12,'#426477',52),
            part(size,(43,22),-4,open_book,65,26,'#85543e'))


def folio(size):
    # Loose sheaves sit between two covers rather than being inked into one slab.
    return (closed(size,41,50,1,58,13,'#6d5340',61,clasp=True),
            part(size,(37,36),-9,paper,52,19,62),
            part(size,(43,28),6,paper,49,25,63,seal=True),
            closed(size,34,18,-6,40,10,'#55756d',64,spine=True,gilt=True))


SPECS={
    'incidental_book_stack_tall':((76,72),tall),
    'incidental_book_stack_lean':((82,70),lean),
    'incidental_open_ledger_pile':((84,66),ledger),
    'incidental_folio_bundle':((80,62),folio),
}
ART={name:PropArt(size,partial(paint,size),'paper',True) for name,(size,paint) in SPECS.items()}
TARGETS=targets(ART)
