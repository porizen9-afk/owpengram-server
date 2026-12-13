package config

import "testing"

func TestRuiGramDevelopmentAuthIsLocalOnly(t *testing.T) {
	disableDefaultConfigFile(t)
	t.Setenv("TELESRV_RUIGRAM_REQUIRE_SAFE_AUTH", "true")
	t.Setenv("TELESRV_PHONE_CODE_DELIVERY_PROVIDER", "development")
	t.Setenv("TELESRV_LISTEN", "0.0.0.0:2398")
	if _, err := Load(); err == nil {
		t.Fatal("public development authentication accepted")
	}
	t.Setenv("TELESRV_LISTEN", "127.0.0.1:2398")
	if _, err := Load(); err != nil {
		t.Fatalf("local development authentication: %v", err)
	}
}

func TestRuiGramPublicAuthRequiresSignedTransport(t *testing.T) {
	disableDefaultConfigFile(t)
	t.Setenv("TELESRV_LISTEN", "0.0.0.0:2398")
	t.Setenv("TELESRV_RUIGRAM_REQUIRE_SAFE_AUTH", "false")
	t.Setenv("TELESRV_PHONE_CODE_DELIVERY_PROVIDER", "development")
	if _, err := Load(); err == nil {
		t.Fatal("public fixed codes accepted")
	}
	t.Setenv("TELESRV_PHONE_CODE_DELIVERY_PROVIDER", "webhook")
	t.Setenv("TELESRV_OTP_WEBHOOK_URL", "http://127.0.0.1:2760/v1/otp/deliveries")
	t.Setenv("TELESRV_OTP_WEBHOOK_SECRET", "short")
	if _, err := Load(); err == nil {
		t.Fatal("weak secret accepted")
	}
	t.Setenv("TELESRV_OTP_WEBHOOK_SECRET", "test-only-secret-at-least-32-chars")
	if _, err := Load(); err != nil {
		t.Fatal(err)
	}
	t.Setenv("TELESRV_OTP_WEBHOOK_URL", "http://example.test:2760")
	if _, err := Load(); err == nil {
		t.Fatal("remote plaintext accepted")
	}
}
