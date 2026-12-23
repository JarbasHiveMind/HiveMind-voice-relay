"""The server answers ``speak:b64_audio`` with a null ``audio`` when its TTS fails.

An empty ``audio`` is a failure too.
"""
from unittest.mock import MagicMock, patch

import pytest
from ovos_bus_client.message import Message

from hivemind_voice_relay import service


@pytest.mark.parametrize("audio", [None, ""], ids=["null", "empty"])
def test_no_audio_is_logged_and_nothing_plays(audio):
    playback = MagicMock()
    response = Message("speak:b64_audio.response",
                       {"utterance": "hello", "audio": audio, "listen": True})

    with patch.object(service, "LOG") as log:
        service.HMPlayback.handle_tts_b64_response(playback, response)

    playback._queue_for_playback.assert_not_called()
    assert "hello" in log.error.call_args.args[0]
