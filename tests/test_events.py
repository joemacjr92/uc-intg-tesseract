import pytest

from intg_tesseract.events import parse_event_batch


def event_batch(last=3, event_ids=(1, 2, 3)):
    return {
        "last": last,
        "state": {
            "source": "org.xbmc.kodi.fel",
            "playing": "yes",
            "hdr": "HDR10",
            "output": "2160p24hz 444,12bit",
            "aspect": "2.39",
            "dtm": "on",
            "res": "2160p",
            "fps": "23.976",
            "allm": "no",
            "paused": "no",
            "watching": "yes",
        },
        "events": [
            {"id": event_id, "type": "playing", "value": "yes"}
            for event_id in event_ids
        ],
    }


def test_event_batch_parses_snapshot_and_cursor():
    batch = parse_event_batch(event_batch())

    assert batch.last == 3
    assert batch.state.hdr == "HDR10"
    assert batch.state.aspect == "2.39"
    assert [event["id"] for event in batch.events] == [1, 2, 3]
    assert not batch.gap_detected


def test_event_batch_detects_missing_events_after_cursor():
    batch = parse_event_batch(event_batch(last=8, event_ids=(7, 8)), previous_cursor=5)

    assert batch.gap_detected
    assert batch.last == 8
    assert batch.state.playing == "yes"


def test_event_batch_accepts_contiguous_incremental_events():
    batch = parse_event_batch(event_batch(last=5, event_ids=(4, 5)), previous_cursor=3)

    assert not batch.gap_detected


def test_event_batch_detects_cursor_reset():
    batch = parse_event_batch(event_batch(last=1, event_ids=(1,)), previous_cursor=5)

    assert batch.gap_detected


@pytest.mark.parametrize(
    "payload",
    [
        None,
        [],
        {},
        {"last": True, "state": {}, "events": []},
        {"last": 0, "state": {}, "events": {}},
        {"last": 0, "state": {}, "events": [{"id": "1"}]},
        {"last": 0, "state": {}, "events": [{"id": 2}]},
        {"last": 2, "state": {}, "events": [{"id": 2}, {"id": 1}]},
    ],
)
def test_event_batch_rejects_malformed_envelopes(payload):
    with pytest.raises(ValueError):
        parse_event_batch(payload)
