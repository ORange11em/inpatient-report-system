"""Unit tests for LAN HTTP mode and cookie_secure overrides in Settings."""
import os
import unittest
from unittest.mock import patch

from app.config import Settings


class ConfigLanHttpTests(unittest.TestCase):
    def test_production_without_ssl_and_without_lan_flag_still_raises(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ValueError, "DATABASE_SSL_REQUIRED must be true in production"):
                Settings(app_env="production", database_ssl_required=False)

    def test_production_defaults_preserved_when_ssl_enabled(self):
        with patch.dict(os.environ, {}, clear=True):
            settings = Settings(app_env="production", database_ssl_required=True)
            self.assertFalse(settings.allow_lan_http)
            self.assertIsNone(settings.cookie_secure)
            self.assertTrue(settings.secure_cookies)
            self.assertFalse(settings.docs_enabled)

    def test_production_with_allow_lan_http_disables_ssl_requirement_and_secure_cookie(self):
        with patch.dict(os.environ, {}, clear=True):
            settings = Settings(
                app_env="production",
                allow_lan_http=True,
                database_ssl_required=False,
            )
            self.assertFalse(settings.secure_cookies)
            self.assertFalse(settings.docs_enabled)

    def test_cookie_secure_explicit_override(self):
        with patch.dict(os.environ, {}, clear=True):
            prod_lan_force_secure = Settings(
                app_env="production",
                allow_lan_http=True,
                database_ssl_required=False,
                cookie_secure=True,
            )
            self.assertTrue(prod_lan_force_secure.secure_cookies)

            dev_force_secure = Settings(
                app_env="development",
                cookie_secure=True,
            )
            self.assertTrue(dev_force_secure.secure_cookies)

            prod_force_insecure = Settings(
                app_env="production",
                database_ssl_required=True,
                cookie_secure=False,
            )
            self.assertFalse(prod_force_insecure.secure_cookies)
