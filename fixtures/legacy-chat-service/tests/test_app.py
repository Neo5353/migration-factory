from app import build_payload


def test_payload_uses_legacy_model():
    payload = build_payload('How do I rotate my API key?')
    assert payload['model'] == 'gpt-3.5-turbo'
    assert payload['messages'][0]['content'].startswith('You are a support copilot')
