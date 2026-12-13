package langpack

import (
	"strings"
	"testing"

	"telesrv/internal/domain"
)

func TestVirtualLoginCopy(t *testing.T) {
	for _, tc := range []struct{ product, pack, code, want string }{
		{"RuiGram", "webk", "en", "virtual number from RuiGram Auth"},
		{"ruigram", "webk", "ru", "виртуальный номер из RuiGram Auth"},
		{"Other", "webk", "en", "original"},
		{"RuiGram", "android", "ru", "original"},
		{"RuiGram", "webk", "es", "original"},
	} {
		p := domain.LangPack{LangPack: tc.pack, LangCode: tc.code, Version: 55,
			Strings: []domain.LangPackString{{Key: "Login.StartText", Value: "original"}, {Key: "Login.Code.SentEmail", Value: "%s"}, {Key: "Login.Code.SentInApp", Value: "original"}}}
		applyLoginCopy(&p, tc.product)
		if !strings.Contains(p.Strings[0].Value, tc.want) || p.Strings[1].Value != "%s" {
			t.Errorf("%+v => %+v", tc, p)
		}
		if tc.want == "original" {
			if p.Version != 55 || p.Strings[2].Value != "original" {
				t.Errorf("changed an unrelated pack: %+v", p)
			}
		} else if p.Version != 56 || !strings.Contains(p.Strings[2].Value, "RuiGram Auth") {
			t.Errorf("missing newer code prompt: %+v", p)
		}
	}
}
