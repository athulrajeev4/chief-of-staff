from chief_of_staff.vtt_parser import parse_vtt


class TestParseVtt:
    def test_removes_webvtt_header(self):
        raw = "WEBVTT\n\n1\n00:00:01.000 --> 00:00:05.000\nHello world"
        result = parse_vtt(raw)
        assert "WEBVTT" not in result

    def test_removes_timestamps(self):
        raw = "WEBVTT\n\n1\n00:00:01.000 --> 00:00:05.000\nHello world"
        result = parse_vtt(raw)
        assert "-->" not in result
        assert "00:00" not in result

    def test_removes_cue_ids(self):
        raw = (
            "WEBVTT\n\n"
            "1\n00:00:01.000 --> 00:00:05.000\nFirst line\n\n"
            "2\n00:00:06.000 --> 00:00:10.000\nSecond line"
        )
        result = parse_vtt(raw)
        lines = [l.strip() for l in result.strip().splitlines() if l.strip()]
        for line in lines:
            assert not line.isdigit(), f"Cue ID not stripped: {line!r}"

    def test_preserves_speaker_labels(self):
        raw = "WEBVTT\n\n1\n00:00:01.000 --> 00:00:05.000\nRahul: I'll send the spec."
        result = parse_vtt(raw)
        assert "Rahul:" in result
        assert "I'll send the spec." in result

    def test_preserves_all_dialogue(self, sample_vtt_text):
        result = parse_vtt(sample_vtt_text)
        assert "Rahul: I'll send the API spec tomorrow." in result
        assert "PM: We need this before Friday." in result
        assert "Eng: We're blocked until then." in result
        assert "Priya: Sure, I'll get it done by end of day Wednesday." in result

    def test_handles_empty_input(self):
        assert parse_vtt("") == ""
        assert parse_vtt("WEBVTT\n\n") == ""

    def test_handles_malformed_input(self):
        raw = "This is not a VTT file\nJust plain text\nWith multiple lines"
        result = parse_vtt(raw)
        assert "Just plain text" in result

    def test_handles_multiline_cues(self):
        raw = (
            "WEBVTT\n\n"
            "1\n00:00:01.000 --> 00:00:05.000\n"
            "First line of cue\nSecond line of cue"
        )
        result = parse_vtt(raw)
        assert "First line of cue" in result
        assert "Second line of cue" in result

    def test_concatenated_vtt_files(self):
        raw = (
            "WEBVTT\n\n1\n00:00:01.000 --> 00:00:05.000\nMeeting one dialogue\n\n"
            "WEBVTT\n\n1\n00:00:01.000 --> 00:00:05.000\nMeeting two dialogue"
        )
        result = parse_vtt(raw)
        assert "Meeting one dialogue" in result
        assert "Meeting two dialogue" in result
        assert result.count("WEBVTT") == 0
