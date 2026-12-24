import functools
import os
import re
import tempfile
import threading
import pybase64
from typing import List, Tuple, Optional

import speech_recognition as sr
from ovos_audio.service import PlaybackService
from ovos_bus_client.message import Message, dig_for_message
from ovos_config import Configuration
from ovos_plugin_manager.microphone import OVOSMicrophoneFactory
from ovos_plugin_manager.templates.stt import STT
from ovos_plugin_manager.transformer_services import (AudioTransformersService,
                                                      UtteranceTransformersService)
from ovos_plugin_manager.templates.tts import TTS
from ovos_plugin_manager.vad import OVOSVADFactory
from ovos_plugin_manager.wakewords import OVOSWakeWordFactory
from ovos_simple_listener import ListenerCallbacks, SimpleListener
from ovos_utils.fakebus import FakeBus
from ovos_utils.log import LOG
from speech_recognition import AudioData

from hivemind_bus_client.client import BinaryDataCallbacks, HiveMessageBusClient
from hivemind_bus_client.identity import NodeIdentity
from hivemind_bus_client.message import HiveMessage, HiveMessageType
from hivemind_bus_client.serialization import HiveMindBinaryPayloadType


def get_stt_transport() -> str:
    """Which transport HiveMindSTT uses to hand audio off for STT.

    Read from this device's ``mycroft.conf`` as top-level ``stt_transport``.
    ``"b64"`` (default) sends base64-encoded headerless PCM over
    ``recognizer_loop:b64_transcribe``, with ``sample_rate`` and
    ``sample_width`` in the same message (HIVEMIND-AUDIO-1 §2).
    ``"binary"`` sends raw PCM as an ``STT_AUDIO_TRANSCRIBE`` binary HiveMessage.
    Any other value falls back to ``"b64"``.
    """
    transport = Configuration().get("stt_transport", "b64")
    return transport if transport == "binary" else "b64"


def get_tts_transport() -> str:
    """Which transport HMPlayback uses to request synthesized TTS audio.

    Read from this device's ``mycroft.conf`` as top-level ``tts_transport``.
    ``"b64"`` (default) requests ``speak:b64_audio`` and gets base64-encoded WAV back.
    ``"binary"`` requests ``speak:synth`` and receives the WAV as a ``TTS_AUDIO`` binary HiveMessage.
    Any other value falls back to ``"b64"``.
    """
    transport = Configuration().get("tts_transport", "b64")
    return transport if transport == "binary" else "b64"


def get_bus(bin_callbacks: Optional[BinaryDataCallbacks] = None) -> HiveMessageBusClient:
    # TODO - kwargs
    identity = NodeIdentity(app_name="voice-relay")
    siteid = identity.site_id or "unknown"
    host = identity.default_master
    port = 5678

    if not identity.access_key or not identity.password or not host:
        raise RuntimeError("NodeIdentity not set, please pass key/password/host or "
                           "call 'hivemind-client --app voice-relay set-identity'")

    if not host.startswith("ws://") and not host.startswith("wss://"):
        host = "ws://" + host
    if not host.startswith("ws"):
        raise ValueError(f"Invalid host, please specify a protocol: 'ws://{host}' or 'wss://{host}'")

    kwargs = {}
    if bin_callbacks is not None:
        kwargs["bin_callbacks"] = bin_callbacks
    bus = HiveMessageBusClient(key=identity.access_key,
                               password=identity.password,
                               port=port,
                               host=host,
                               useragent="VoiceRelayV1.0.0",
                               internal_bus=FakeBus(),
                               identity=identity,
                               **kwargs)
    bus.connect(site_id=siteid)
    return bus


def on_ready():
    LOG.info('HiveMind Voice Relay is ready.')


def on_started():
    LOG.info('HiveMind Voice Relay started.')


def on_alive():
    LOG.info('HiveMind Voice Relay alive.')


def on_stopping():
    LOG.info('HiveMind Voice Relay is shutting down...')


def on_error(e='Unknown'):
    LOG.error(f'HiveMind Voice Relay failed to launch ({e}).')


def _guard_link(bus: HiveMessageBusClient):
    """Drop messages for the server while the link is down.

    The listener calls ``bus.emit()`` from its own thread, where a wait of
    10 s for a handshake delays the microphone. A dropped message returns
    False, and local handlers still get it. A lost question emits
    ``speech.recognition.unknown``. Protocol messages pass: they make the
    session.
    """
    send = bus.emit
    down = False

    def emit(message, *args, **kwargs):
        nonlocal down
        audio = isinstance(message, HiveMessage) and message.msg_type == HiveMessageType.BINARY
        if not audio and not isinstance(message, Message):
            return send(message, *args, **kwargs)
        if bus.handshake_event.is_set():
            try:
                send(message, *args, **kwargs)
                down = False
                return True
            except OSError:
                # a socket that drops under the send, or no session. The
                # event can still be set at this moment
                pass
            except (RuntimeError, ValueError):
                if bus.handshake_event.is_set():
                    raise
        elif not audio:
            bus.internal_bus.emit(message)
        if not down:
            # not the error text: it can carry the whole audio
            LOG.warning("no link to HiveMind: messages are dropped until it is back")
            down = True
        if not audio and message.msg_type == "recognizer_loop:utterance":
            bus.internal_bus.emit(Message("recognizer_loop:speech.recognition.unknown"))
        return False

    bus.emit = emit


class HMCallbacks(ListenerCallbacks):
    def __init__(self, bus: Optional[HiveMessageBusClient] = None):
        self.bus = bus or get_bus()
        # client-side utterance transformers, opt-in via this device's
        # mycroft.conf. NOTE: if the hivemind server (or the OVOS agent
        # behind it) enables the same plugin, text is processed twice —
        # enable each plugin on exactly one side.
        self.utterance_transformers = UtteranceTransformersService(
            config=Configuration().get("utterance_transformers") or {})

    def listen_callback(self):
        LOG.info("New loop state: IN_COMMAND")
        self.bus.internal_bus.emit(Message("mycroft.audio.play_sound",
                                           {"uri": "snd/start_listening.wav"}))
        self.bus.internal_bus.emit(Message("recognizer_loop:wakeword"))
        self.bus.internal_bus.emit(Message("recognizer_loop:record_begin"))

    def end_listen_callback(self):
        LOG.info("New loop state: WAITING_WAKEWORD")
        self.bus.internal_bus.emit(Message("recognizer_loop:record_end"))

    def error_callback(self, audio: sr.AudioData):
        LOG.error("STT Failure")
        self.bus.internal_bus.emit(Message("recognizer_loop:speech.recognition.unknown"))

    def text_callback(self, utterance: str, lang: str):
        LOG.info(f"STT: {utterance}")
        utterances = [utterance]
        context = {}
        if self.utterance_transformers.plugins:
            utterances, context = self.utterance_transformers.transform(
                utterances, {"lang": lang})
            if context.get("canceled"):
                LOG.info(f"utterance canceled by {context.get('cancel_by')}: "
                         f"{context.get('cancel_reason')}")
                self.bus.internal_bus.emit(Message("ovos.utterance.cancelled"))
                return
        self.bus.emit(Message("recognizer_loop:utterance",
                              {"utterances": utterances, "lang": lang},
                              context))


class HiveMindSTT(STT):
    def __init__(self, bus: HiveMessageBusClient, config=None):
        super().__init__(config)
        self.bus = bus
        self.transport = get_stt_transport()
        self._response = threading.Event()
        self._transcripts: List[Tuple[str, float]] = []
        # client-side audio transformers applied before audio is sent to the
        # server for STT; opt-in via this device's mycroft.conf
        self.audio_transformers = AudioTransformersService(
            config=Configuration().get("audio_transformers") or {})
        self.bus.on_mycroft("recognizer_loop:b64_transcribe.response",
                            self.handle_transcripts)
        self.bus.on_mycroft("recognizer_loop:transcribe.response",
                            self.handle_transcripts)

    def handle_transcripts(self, message: Message):
        self._transcripts = message.data["transcriptions"]
        self._response.set()

    def execute(self, audio: AudioData, language: Optional[str] = None) -> str:
        if self.audio_transformers.plugins:
            chunk, _ = self.audio_transformers.transform(audio.frame_data)
            audio = AudioData(chunk, audio.sample_rate, audio.sample_width)
        self._response.clear()
        self._transcripts = []
        if self.transport == "binary":
            hm = HiveMessage(HiveMessageType.BINARY,
                             payload=audio.frame_data,
                             bin_type=HiveMindBinaryPayloadType.STT_AUDIO_TRANSCRIBE,
                             metadata={"lang": self.lang,
                                       "sample_rate": audio.sample_rate,
                                       "sample_width": audio.sample_width})
            sent = self.bus.emit(hm, binary_type=HiveMindBinaryPayloadType.STT_AUDIO_TRANSCRIBE)
        else:
            # The b64 field carries headerless PCM: receivers build an
            # AudioData from these bytes with sample_rate and sample_width
            # taken from the message, so a container header would be
            # transcribed as audio (HIVEMIND-AUDIO-1 §2).
            b64audio = pybase64.b64encode(audio.frame_data).decode("utf-8")
            m = dig_for_message() or Message("")
            m = m.forward("recognizer_loop:b64_transcribe",
                          {"audio": b64audio, "lang": self.lang,
                           "sample_rate": audio.sample_rate,
                           "sample_width": audio.sample_width})
            sent = self.bus.emit(m)
        if sent is False:  # no link: no answer can come
            return ""
        self._response.wait(20)
        if self._response.is_set():
            if not self._transcripts:
                LOG.error("Empty STT")
                return ""
            return self._transcripts[0][0]
        else:
            LOG.error("Timeout waiting for STT transcriptions")
            return ""


@functools.cache
def _audio_dir() -> tempfile.TemporaryDirectory:
    """The audio directory of this process, removed at exit."""
    return tempfile.TemporaryDirectory(prefix="hivemind-audio-")


def _store_audio(data: bytes, file_name: Optional[str] = None) -> str:
    """Save received audio in a new file and return the path.

    Only the extension comes from ``file_name``. Each answer has its own
    file, so the playback thread can delete it.
    """
    ext = os.path.splitext(file_name or "")[1]
    if not re.fullmatch(r"\.[A-Za-z0-9]{1,5}", ext):
        ext = ".wav"
    if not os.path.isdir(_audio_dir().name):  # a tmp cleaner removed it
        _audio_dir.cache_clear()
    fd, path = tempfile.mkstemp(suffix=ext, dir=_audio_dir().name)
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    return path


def _discard_audio(path: str):
    """Delete a received file that was played or dropped."""
    if os.path.dirname(path) == _audio_dir().name:
        try:
            os.remove(path)
        except FileNotFoundError:
            pass


def _delete_after_use(thread):
    """Make the playback thread delete each file it played or dropped."""
    play, clear = thread._play, thread.clear_queue

    def _play():
        path = thread._now_playing[0]
        try:
            play()
        finally:
            _discard_audio(path)

    def clear_queue():
        for item in list(thread.queue.queue):
            _discard_audio(item[0])
        clear()

    thread._play, thread.clear_queue = _play, clear_queue


class HMPlaybackBinaryCallbacks(BinaryDataCallbacks):
    """Routes binary TTS_AUDIO HiveMessages back into HMPlayback.

    ``HiveMessageBusClient`` only dispatches binary payloads to callbacks
    handed to it at construction time (see ``get_bus``), so this is a thin
    adapter forwarding into the owning ``HMPlayback`` instance.
    """

    def __init__(self, playback: "HMPlayback"):
        self.playback = playback

    def handle_receive_tts(self, bin_data: bytes, utterance: str, lang: str, file_name: str):
        self.playback.handle_tts_binary_response(bin_data, utterance, lang, file_name)


class HMPlayback(PlaybackService):
    def __init__(self, bus: HiveMessageBusClient, ready_hook=on_ready, error_hook=on_error,
                 stopping_hook=on_stopping, alive_hook=on_alive,
                 started_hook=on_started, watchdog=lambda: None):
        super().__init__(ready_hook, error_hook, stopping_hook, alive_hook, started_hook, watchdog=watchdog,
                         bus=bus, validate_source=False,
                         disable_fallback=True)
        _delete_after_use(self.playback_thread)
        self.transport = get_tts_transport()
        self.bus.on("speak:b64_audio.response", self.handle_tts_b64_response)
        if self.transport == "binary":
            self.bus.bin_callbacks = HMPlaybackBinaryCallbacks(self)
        self.start()

    def execute_tts(self, utterance, ident, listen=False,
                    message: Optional[Message] = None):
        """Mute mic and start speaking the utterance using selected tts backend.

        Args:
            utterance:  The sentence to be spoken
            ident:      Ident tying the utterance to the source query
            listen:     True if a user response is expected
        """
        LOG.info("Speak: " + utterance)
        # request synth in HM master side
        target = "speak:synth" if self.transport == "binary" else "speak:b64_audio"
        self.bus.emit(message.forward(target,
                                      {"utterance": utterance, "listen": listen}))

    def handle_tts_b64_response(self, message: Message):
        LOG.debug("Received TTS audio")
        b64data = message.data["audio"]
        listen = message.data.get("listen", False)
        utt = message.data["utterance"]
        tts_id = message.data.get("tts_id", "b64TTS")
        if not b64data:
            LOG.error(f"The server could not synthesize: {utt}")
            return
        audio_file = _store_audio(pybase64.b64decode(b64data))
        self._queue_for_playback(audio_file, utt, listen, tts_id, message)

    def handle_tts_binary_response(self, bin_data: bytes, utterance: str, lang: str, file_name: str):
        LOG.debug("Received binary TTS audio")
        audio_file = _store_audio(bin_data, file_name)
        message = dig_for_message() or Message("speak:synth", {"utterance": utterance, "lang": lang})
        self._queue_for_playback(audio_file, utterance, message.data.get("listen", False),
                                 "binaryTTS", message)

    def _queue_for_playback(self, audio_file, utterance, listen, tts_id, message):
        # the playback thread runs the tts_transformers of this device
        if message.data.get("lang"):
            message.context["lang"] = message.data["lang"]
        # queue audio for playback
        TTS.queue.put(
            (audio_file, None, listen, tts_id, message)
        )

    def handle_b64_audio(self, message):
        # HACK: dont get in a infinite loop, this message is meant for master
        # because of how HiveMindTTS is implemented we need to do this
        pass


class HiveMindVoiceRelay(SimpleListener):
    def __init__(self, bus: Optional[HiveMessageBusClient] = None):
        self.bus = bus or get_bus()
        _guard_link(self.bus)
        self._denied = set()
        self.bus.on_mycroft("hive.policy.denied", self.handle_policy_denied)
        self.audio = HMPlayback(bus=self.bus)
        ww = Configuration().get("listener", {}).get("wake_word", "hey_mycroft")
        super().__init__(
            mic=OVOSMicrophoneFactory.create(),
            vad=OVOSVADFactory.create(),
            wakeword=OVOSWakeWordFactory.create_hotword(ww),
            stt=HiveMindSTT(self.bus),
            callbacks=HMCallbacks(self.bus)
        )

    def handle_policy_denied(self, message: Message):
        """Log each kind of refusal by the server one time."""
        data = message.data or {}
        denied_type = data.get("denied_type") or "unknown"
        code = data.get("code") or "unknown"
        if (denied_type, code) in self._denied:
            return
        self._denied.add((denied_type, code))
        hint = ""
        if code == "acl_disallowed_type" and denied_type == "binary":
            hint = (". The server takes no audio from a client with no allowed message type. "
                    "Allow the types of this client with: hivemind-core allow-msg <type> <node id>")
        elif code == "acl_disallowed_type":
            hint = f". Allow it on the server with: hivemind-core allow-msg {denied_type} <node id>"
        LOG.warning(f"hivemind-core denied '{denied_type}' (code={code}): "
                    f"{data.get('reason') or 'no reason given'}{hint}")



def main():
    t = HiveMindVoiceRelay()
    t.run()


if __name__ == "__main__":
    main()
