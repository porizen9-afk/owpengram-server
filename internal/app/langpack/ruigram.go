package langpack

import (
	"math"
	"strings"

	"telesrv/internal/domain"
)

// Only the RuiGram Web login uses these prompts. Leave email, passkeys,
// password recovery, other clients and other operators' packs untouched.
var loginCopy = map[string]map[string]string{
	"en": {
		"Login.StartText":         "Enter the virtual number from RuiGram Auth, including the country code.",
		"Login.PhoneLabel":        "RuiGram number",
		"Login.PhoneLabelInvalid": "Invalid RuiGram number",
		"Login.QR.Cancel":         "Log in by RuiGram number >",
		"Login.Code.SentInApp":    "Enter the code from RuiGram Auth or an active RuiGram session.",
		"Login.Code.SentSms":      "Enter the code from RuiGram Auth.",
	},
	"ru": {
		"Login.StartText":         "Введите виртуальный номер из RuiGram Auth вместе с кодом страны.",
		"Login.PhoneLabel":        "Номер RuiGram",
		"Login.PhoneLabelInvalid": "Неверный номер RuiGram",
		"Login.QR.Cancel":         "Войти по номеру RuiGram >",
		"Login.Code.SentInApp":    "Введите код из RuiGram Auth или сообщения в активном сеансе RuiGram.",
		"Login.Code.SentSms":      "Введите код из RuiGram Auth.",
	},
}

// WebLoginCopy returns the Web K overrides for the public pre-login module
// and the MTProto pack. Callers must treat the map as immutable.
func WebLoginCopy(product, code string) map[string]string {
	if !strings.EqualFold(product, "RuiGram") {
		return nil
	}
	return loginCopy[normalizeCode(code)]
}

func applyLoginCopy(pack *domain.LangPack, product string) {
	if pack.LangPack != "webk" {
		return
	}
	values := WebLoginCopy(product, pack.LangCode)
	if values == nil {
		return
	}
	changed := false
	for i := range pack.Strings {
		item := &pack.Strings[i]
		if value, ok := values[item.Key]; ok && !item.Pluralized {
			item.Value = value
			changed = true
		}
	}
	// The MTProto client may have the upstream pack version cached already.
	// Keep the stored source version untouched and advance only this projection.
	if changed && pack.Version > 0 && pack.Version < math.MaxInt32 {
		pack.Version++
	}
}
