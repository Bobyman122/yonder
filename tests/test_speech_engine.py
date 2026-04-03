import queue
from unittest.mock import patch, MagicMock
from speech_engine import SpeechEngine


def test_poll_returns_none_when_queue_empty():
    engine = SpeechEngine.__new__(SpeechEngine)
    engine._queue = queue.Queue()
    engine._api_key = None
    assert engine.poll() is None


def test_available_false_when_no_api_key():
    engine = SpeechEngine.__new__(SpeechEngine)
    engine._api_key = None
    assert engine.available is False


def test_available_true_when_api_key_set():
    engine = SpeechEngine.__new__(SpeechEngine)
    engine._api_key = "sk-test-123"
    assert engine.available is True


def test_speak_does_nothing_when_no_api_key():
    engine = SpeechEngine.__new__(SpeechEngine)
    engine._api_key = None
    engine._queue = queue.Queue()
    engine.speak("bumped into Finder")
    assert engine.poll() is None


def test_fetch_puts_result_in_queue():
    engine = SpeechEngine.__new__(SpeechEngine)
    engine._queue = queue.Queue()
    engine._api_key = "sk-test"

    mock_message = MagicMock()
    mock_message.content = [MagicMock(text="  Ugh, Finder again!  ")]

    with patch("speech_engine.anthropic") as mock_anthropic:
        mock_client = MagicMock()
        mock_anthropic.Anthropic.return_value = mock_client
        mock_client.messages.create.return_value = mock_message
        engine._fetch("bumped into Finder")

    result = engine.poll()
    assert result == "Ugh, Finder again!"


def test_fetch_uses_correct_model_and_situation():
    engine = SpeechEngine.__new__(SpeechEngine)
    engine._queue = queue.Queue()
    engine._api_key = "sk-test"

    mock_message = MagicMock()
    mock_message.content = [MagicMock(text="How rude!")]

    with patch("speech_engine.anthropic") as mock_anthropic:
        mock_client = MagicMock()
        mock_anthropic.Anthropic.return_value = mock_client
        mock_client.messages.create.return_value = mock_message
        engine._fetch("forced to walk through Chrome")

    call_kwargs = mock_client.messages.create.call_args
    assert call_kwargs.kwargs["model"] == "claude-haiku-4-5-20251001"
    assert "forced to walk through Chrome" in call_kwargs.kwargs["messages"][0]["content"]


def test_fetch_silently_drops_api_errors():
    engine = SpeechEngine.__new__(SpeechEngine)
    engine._queue = queue.Queue()
    engine._api_key = "sk-test"

    with patch("speech_engine.anthropic") as mock_anthropic:
        mock_anthropic.Anthropic.side_effect = Exception("network error")
        engine._fetch("bumped into Safari")

    assert engine.poll() is None
