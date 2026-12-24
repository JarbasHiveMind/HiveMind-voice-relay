"""Audio that the relay receives: where it goes and who transforms it."""
import glob
import os
import uuid
from queue import Queue
from unittest.mock import MagicMock, patch

import ovos_audio.playback
import ovos_audio.transformers
import pybase64
import pytest
from ovos_bus_client.message import Message
from ovos_plugin_manager.transformer_services import TTSTransformersService as OPMTransformers
from ovos_utils.fakebus import FakeBus
from ovos_audio.service import PlaybackService
from ovos_plugin_manager.templates.tts import TTS

from hivemind_voice_relay import service


@pytest.fixture
def transforms(monkeypatch):
    """A stand-in TTS transformer plugin, configured for every consumer."""
    calls = []

    class StandIn:
        name = "stand-in"
        priority = 50

        def __init__(self, *args, **kwargs):
            pass

        def bind(self, bus=None):
            pass

        def transform(self, wav_file, context=None):
            calls.append((wav_file, (context or {}).get("lang")))
            return wav_file, context or {}

        def shutdown(self):
            pass

    finder = lambda: {"stand-in": StandIn}
    config = lambda: {"tts_transformers": {"stand-in": {}}}
    monkeypatch.setattr(ovos_audio.transformers, "find_tts_transformer_plugins", finder)
    monkeypatch.setattr(ovos_audio.transformers, "Configuration", config)
    monkeypatch.setattr(OPMTransformers, "plugin_finder", staticmethod(finder))
    monkeypatch.setattr(service, "Configuration", config)
    return calls


def _play(thread, queue):
    thread._now_playing = queue.get(timeout=5)
    with patch.object(ovos_audio.playback, "play_audio"):
        thread._play()


def _check_stored(path, sent_name, data, extension):
    assert os.path.dirname(path) not in ("/tmp", "")
    assert os.path.basename(path) != sent_name
    assert os.path.splitext(path)[1] == extension
    assert os.stat(os.path.dirname(path)).st_mode & 0o077 == 0
    with open(path, "rb") as f:
        assert f.read() == data


@pytest.fixture
def sent_name():
    name = f"answer-{uuid.uuid4().hex}"
    yield name
    for leftover in glob.glob(f"/tmp/{name}*"):
        os.remove(leftover)


def _relay_playback(monkeypatch):
    """``HMPlayback`` without the OVOS audio service, and its playback thread."""
    monkeypatch.setattr(TTS, "queue", Queue())

    def init(self, *args, **kwargs):
        self.bus = kwargs["bus"]

    with patch.object(PlaybackService, "__init__", init), \
         patch.object(service.HMPlayback, "start", lambda self: None):
        relay = service.HMPlayback(bus=MagicMock())
    return relay, ovos_audio.playback.PlaybackThread(TTS.queue, FakeBus())


@pytest.mark.parametrize("suffix, extension", [
    (".ogg", ".ogg"), ("", ".wav"), (".not-an-extension", ".wav")])
def test_received_audio_is_stored_in_a_temporary_file_of_the_satellite(
        transforms, sent_name, monkeypatch, suffix, extension):
    relay, _ = _relay_playback(monkeypatch)

    relay.handle_tts_binary_response(b"binary audio", "hello", "en-US", sent_name + suffix)

    _check_stored(TTS.queue.get(timeout=5)[0], sent_name + suffix, b"binary audio", extension)


def _b64_answer():
    return Message("speak:b64_audio.response", {
        "audio": pybase64.b64encode(b"b64 audio").decode(),
        "utterance": "hello", "lang": "pt-PT"})


def test_b64_audio_is_stored_in_a_temporary_file_of_the_satellite(transforms, sent_name, monkeypatch):
    relay, _ = _relay_playback(monkeypatch)

    relay.handle_tts_b64_response(_b64_answer())

    _check_stored(TTS.queue.get(timeout=5)[0], sent_name, b"b64 audio", ".wav")


@pytest.mark.parametrize("transport", ["binary", "b64"])
def test_a_tts_transformer_runs_once_for_each_answer(transforms, sent_name, monkeypatch, transport):
    relay, playback = _relay_playback(monkeypatch)

    if transport == "binary":
        answer = Message("speak:synth", {"utterance": "hello", "lang": "pt-PT"})
        with patch.object(service, "dig_for_message", return_value=answer):
            relay.handle_tts_binary_response(b"binary audio", "hello", "pt-PT",
                                             sent_name + ".wav")
    else:
        relay.handle_tts_b64_response(_b64_answer())
    _play(playback, TTS.queue)

    assert [lang for _, lang in transforms] == ["pt-PT"]
