"""Contact intent uses displayed frame cells, independent of pose sampling."""
import pytest

from ambition_sprite2d_renderer.authoring.contact_cues import (
    ContactCue, contact_frame_map, contact_frames, read_contact_cues,
)


def test_half_open_cells_do_not_claim_the_next_frame_at_an_exact_boundary():
    cue = ContactCue("thrust", 0.25, 0.5)
    assert contact_frames(cue, 8) == (2, 3)
    assert contact_frames(cue, 16) == (4, 5, 6, 7)
    assert contact_frames(ContactCue("finish", 0.75, 1.0), 4) == (3,)


def test_named_contacts_preserve_gaps_and_reject_ambiguous_frame_sampling():
    cues = (ContactCue("pin", 0.23, 0.27), ContactCue("launch", 0.32, 0.36))
    assert contact_frame_map(cues, 16) == (
        None, None, None, "pin", "pin", "launch", None, None,
        None, None, None, None, None, None, None, None,
    )
    with pytest.raises(ValueError, match="overlaps contacts"):
        contact_frame_map(cues, 4)


def test_contact_names_and_fractional_phase_survive_metadata_roundtrip():
    cues = (ContactCue("first", 0.15 / 0.656, 0.18 / 0.656),
            ContactCue("second", 0.208 / 0.656, 0.238 / 0.656))
    assert read_contact_cues([cue.to_dict() for cue in cues]) == cues
    with pytest.raises(ValueError, match="unique"):
        read_contact_cues([cues[0].to_dict(), cues[0].to_dict()])


@pytest.mark.parametrize("start,end", [(0.5, 0.5), (0.7, 0.3), (-0.1, 0.2), (0.5, 1.1), (float("nan"), 0.5)])
def test_invalid_contact_phase_is_rejected(start, end):
    with pytest.raises(ValueError):
        ContactCue("contact", start, end)
