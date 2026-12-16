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

// Keep internal collectibles distinct from external marketplaces in login
// sessions on Web, Android and Desktop, including clients with cached packs.
func applyGiftCopy(pack *domain.LangPack, product string) {
	if !strings.EqualFold(product, "RuiGram") {
		return
	}
	ru := normalizeCode(pack.LangCode) == "ru"
	choose := func(en, localized string) string {
		if ru {
			return localized
		}
		return en
	}
	about := choose("Get a numbered collectible in RuiGram. Gift data by @GiftChanges.", "Получите коллекционный подарок с номером в RuiGram. Данные от @GiftChanges.")
	trade := choose("List your gift for RuiGram Stars inside this server. No cash or TON payouts.", "Продайте подарок за RuiGram Stars на этом сервере. Вывода в деньги или TON нет.")
	prepay := choose("%s can list the gift for RuiGram Stars.", "%s сможет продать подарок за RuiGram Stars.")
	changed := false
	for i := range pack.Strings {
		item := &pack.Strings[i]
		if item.Pluralized {
			continue
		}
		switch item.Key {
		case "StarGiftUpgradeSubtitle", "Gift2UpgradeText", "lng_gift_upgrade_about", "GiftUpgradeTextOwn", "Gift.Upgrade.Description":
			item.Value = about
		case "StarGiftUpgradeTradableText", "Gift2UpgradeFeature3Text", "Gift2UpgradeFeature3TextLearn", "GiftsFeature2Text",
			"lng_gift_upgrade_tradable_about", "GiftUpgradeTradeableDescription", "StarGiftInfoTradableSubtitle",
			"Gift.Demo.Tradable.Text", "Gift.Upgrade.Tradable.Description", "Gift.Upgrade.Tradable.IncludeDescription":
			item.Value = trade
		case "StarGiftUpgradeTradableTextPrepaid", "Gift2PrepayUpgradeFeature3Text":
			item.Value = prepay
		case "lng_gift_upgrade_tradable_about_user", "lng_gift_upgrade_tradable_about_channel":
			item.Value = strings.Replace(prepay, "%s", "{name}", 1)
		case "GiftPeerUpgradeTradeableDescription":
			item.Value = strings.Replace(prepay, "%s", "{user}", 1)
		case "Gift.Upgrade.Tradable.GiftDescription":
			item.Value = strings.Replace(prepay, "%s", "%@", 1)
		default:
			continue
		}
		changed = true
	}
	if changed && pack.Version > 0 && pack.Version < math.MaxInt32 {
		pack.Version++
	}
}
