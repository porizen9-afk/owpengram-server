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

func TestRuiGramInternalGiftCopy(t *testing.T) {
	for _, lang := range []string{"en", "ru"} {
		p := domain.LangPack{LangPack: "webk", LangCode: lang, Version: 40,
			Strings: []domain.LangPackString{{Key: "StarGiftUpgradeSubtitle"}, {Key: "StarGiftUpgradeTradableText"}, {Key: "StarGiftUpgradeTradableTextPrepaid"}, {Key: "Other", Value: "original"}}}
		applyGiftCopy(&p, "Other")
		if p.Version != 40 || p.Strings[0].Value != "" {
			t.Fatal("changed another server")
		}
		applyGiftCopy(&p, "RuiGram")
		if p.Version != 43 || strings.Contains(p.Strings[0].Value, "@GiftChanges") || !strings.Contains(p.Strings[0].Value, "RuiGram") || !strings.Contains(p.Strings[1].Value, "RuiGram Stars") || !strings.Contains(p.Strings[2].Value, "%s") || p.Strings[3].Value != "original" {
			t.Errorf("unexpected gift text: %+v", p)
		}
	}
}

func TestWebKPriceAndSenderArgumentOrder(t *testing.T) {
	p := domain.LangPack{LangPack: "webk", LangCode: "ru", Version: 10, Strings: []domain.LangPackString{
		{Key: "StarGiftSentMessageIncoming", Pluralized: true, ManyValue: "%1$s подарил %2$d звёзд", OneValue: "%2$s подарил %1$d звезду"},
		{Key: "StarGiftSentMessagePrepaidIncoming", Pluralized: true, FewValue: "%s подарил %d звезды"},
		{Key: "Unrelated", Pluralized: true, ManyValue: "%1$s %2$d"},
	}}
	applyGiftCopy(&p, "RuiGram")
	if p.Strings[0].ManyValue != "%2$s подарил %1$d звёзд" || p.Strings[0].OneValue != "%2$s подарил %1$d звезду" ||
		p.Strings[1].FewValue != "%2$s подарил %1$d звезды" || p.Strings[2].ManyValue != "%1$s %2$d" {
		t.Fatal(p.Strings)
	}
}

func TestDesktopAboutKeepsLinks(t *testing.T) {
	p := domain.LangPack{LangPack: "tdesktop", LangCode: "ru", Version: 1, Strings: []domain.LangPackString{{Key: "lng_about_text2", Value: "{gpl_link} {github_link}"}}}
	applyGiftCopy(&p, "RuiGram")
	applyGiftCopy(&p, "RuiGram")
	if s := p.Strings[0].Value; !strings.HasPrefix(s, "{gpl_link} {github_link}") || strings.Count(s, "@GiftChanges") != 1 {
		t.Error(s)
	}
}
