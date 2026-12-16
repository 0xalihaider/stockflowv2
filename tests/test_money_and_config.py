import base64
import json
from decimal import Decimal

import pytest

from stockflow.config import AppConfig, AppPaths, ConfigError, assert_client_safe_key
from stockflow.domain.errors import ValidationError
from stockflow.domain.money import display, to_decimal


def test_float_money_is_refused():
    with pytest.raises(ValidationError):
        to_decimal(0.1)
    assert to_decimal("1,250.50") == Decimal("1250.50")
    assert display(Decimal("1234.565")) == "1,234.57"


def _jwt(role: str) -> str:
    def enc(obj):
        return base64.urlsafe_b64encode(json.dumps(obj).encode()).decode().rstrip("=")

    return f"{enc({'alg': 'HS256'})}.{enc({'role': role})}.sig"


@pytest.mark.parametrize("key", ["sb_secret_abc123", _jwt("service_role")])
def test_secret_keys_are_refused(key):
    with pytest.raises(ConfigError):
        assert_client_safe_key(key)


@pytest.mark.parametrize("key", ["sb_publishable_abc123", _jwt("anon")])
def test_publishable_keys_are_accepted(key):
    assert_client_safe_key(key)


def test_config_from_env(monkeypatch):
    monkeypatch.setenv("STOCKFLOW_SUPABASE_URL", "https://x.supabase.co/")
    monkeypatch.setenv("STOCKFLOW_SUPABASE_PUBLISHABLE_KEY", "sb_publishable_x")
    cfg = AppConfig.load(AppPaths.default())
    assert cfg.online_configured and cfg.supabase_url == "https://x.supabase.co"


def test_config_refuses_service_role_from_env(monkeypatch):
    monkeypatch.setenv("STOCKFLOW_SUPABASE_PUBLISHABLE_KEY", "sb_secret_x")
    with pytest.raises(ConfigError):
        AppConfig.load(AppPaths.default())
