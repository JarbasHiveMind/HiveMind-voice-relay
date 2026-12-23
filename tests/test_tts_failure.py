"""The server answers ``speak:b64_audio`` with a null ``audio`` when its TTS fails."""
from unittest.mock import MagicMock, patch

from ovos_bus_client.message import Message

from hivemind_voice_relay import service


def test_a_null_audio_is_logged_and_nothing_plays():
    playback = MagicMock()
    response = Message("speak:b64_audio.response",
                       {"utterance": "hello", "audio": None, "listen": True})

    with patch.object(service, "LOG") as log:
        service.HMPlayback.handle_tts_b64_response(playback, response)

    playback._queue_for_playback.assert_not_called()
    assert "hello" in log.error.call_args.args[0]
