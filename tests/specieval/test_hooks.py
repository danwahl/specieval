from specieval.hooks import unrecoverable_reason


def test_detects_openrouter_402():
    msg = (
        "Error code: 402 - {'error': {'message': 'This request requires more "
        "credits, or fewer max_tokens.', 'code': 402}}"
    )
    assert "402" in unrecoverable_reason(msg)


def test_ignores_other_errors():
    assert unrecoverable_reason("Error code: 429 - rate limited") is None
    assert unrecoverable_reason("Error code: 4021 - something else") is None


def test_detects_openrouter_error_in_200_body():
    assert "402" in unrecoverable_reason("Error 402 - Insufficient credits")


def test_detects_decisions_provider_402():
    msg = (
        "RuntimeError('RuntimeError(\"Client error '402 Payment Required' for "
        "url 'https://openrouter.ai/api/v1/decisions'\")')"
    )
    assert "402" in unrecoverable_reason(msg)


def test_ignores_402_in_echoed_request():
    assert (
        unrecoverable_reason("Error code: 500 - boom\nprompt said Error code: 402")
        is None
    )


def test_detects_decision_model_on_chat_endpoint():
    msg = (
        "RuntimeError('BadRequestError(\"Error code: 400 - {'error': "
        "{'message': 'liquid/d1.3-ultra is a decisions model and cannot be "
        "used with the chat/completions endpoint. Use the /api/alpha/decisions "
        "endpoint instead.', 'code': 400}}\")\n\nRequest: {...}"
    )
    assert "openrouter-decisions" in unrecoverable_reason(msg)


def test_ignores_decisions_phrase_in_echoed_request():
    msg = "Error code: 500 - boom\nprompt said this is a decisions model"
    assert unrecoverable_reason(msg) is None
