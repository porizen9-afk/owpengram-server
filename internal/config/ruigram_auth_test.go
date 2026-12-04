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
