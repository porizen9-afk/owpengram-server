package webclient

import (
	"bytes"
	"encoding/binary"
	"encoding/json"
	"fmt"
	"image/png"
	"net/http"
	"testing"
)

func TestRuiGramInstalledIcons(t *testing.T) {
	h := Handler()
	if h == nil {
		t.Fatal("missing embedded Web client")
	}
	for _, name := range []string{"site.webmanifest", "site_apple.webmanifest"} {
		var manifest struct {
			Name  string
			Icons []struct{ Src, Sizes string }
		}
		res := get(t, h, http.MethodGet, "/"+name, nil)
		if err := json.Unmarshal(res.Body.Bytes(), &manifest); err != nil {
			t.Fatal(err)
		}
		if manifest.Name != "RuiGram Web" || len(manifest.Icons) == 0 {
			t.Fatalf("%s identity or icons missing", name)
		}
		for _, icon := range manifest.Icons {
			res := get(t, h, http.MethodGet, "/"+icon.Src, nil)
			cfg, err := png.DecodeConfig(res.Body)
			if err != nil || fmt.Sprintf("%dx%d", cfg.Width, cfg.Height) != icon.Sizes {
				t.Errorf("%s is not %s: %v", icon.Src, icon.Sizes, err)
			}
		}
	}
	var previous []byte
	for _, name := range []string{"favicon.ico", "favicon_unread.ico"} {
		data := get(t, h, http.MethodGet, "/assets/img/"+name, nil).Body.Bytes()
		if len(data) < 54 || binary.LittleEndian.Uint16(data[4:]) != 3 || bytes.Equal(data, previous) {
			t.Fatalf("invalid or duplicate %s", name)
		}
		for i, n := range []int{16, 32, 48} {
			rec := data[6+16*i:]
			start := int(binary.LittleEndian.Uint32(rec[12:]))
			size := int(binary.LittleEndian.Uint32(rec[8:]))
			if start < 54 || start+size > len(data) {
				t.Fatal("bad ICO directory")
			}
			img, err := png.Decode(bytes.NewReader(data[start : start+size]))
			if err != nil || img.Bounds().Dx() != n || img.Bounds().Dy() != n {
				t.Fatalf("unreadable %s/%d", name, n)
			}
		}
		previous = data
	}
}

func TestFirstLoadPublicIdentity(t *testing.T) {
	const unsafe = "</script><script>unexpected()</script>"
	handler := HandlerForServer("Example & Co", unsafe, false, map[string]string{"Login.StartText": unsafe})
	resp := get(t, handler, http.MethodGet, "/", nil)
	if !bytes.Contains(resp.Body.Bytes(), []byte(`"Login.StartText":`)) {
		t.Fatal("missing pre-login strings")
	}
	if bytes.Contains(resp.Body.Bytes(), []byte(unsafe)) {
		t.Fatal("server description closed the script element")
	}
	const prefix = "const initial = "
	_, tail, ok := bytes.Cut(resp.Body.Bytes(), []byte(prefix))
	if !ok {
		t.Fatal("missing server identity")
	}
	var info struct {
		Name, Description string
		HasIcon           bool
	}
	if err := json.NewDecoder(bytes.NewReader(tail)).Decode(&info); err != nil || info.Name != "Example & Co" || info.Description != unsafe || info.HasIcon {
		t.Fatalf("public identity did not round-trip: %+v, %v", info, err)
	}
	defaultPage := get(t, Handler(), http.MethodGet, "/", nil)
	if resp.Header().Get("ETag") == defaultPage.Header().Get("ETag") ||
		!bytes.Contains(defaultPage.Body.Bytes(), []byte(`"name":"RuiGram","description":"","hasIcon":true`)) {
		t.Fatal("index cache does not reflect server identity")
	}
}

func TestRuiGramWebGiftConversionEligibility(t *testing.T) {
	h := Handler()
	home := get(t, h, http.MethodGet, "/", nil)
	link := fmt.Sprintf(`"./%s":"./%s"`, giftModule, giftAlias)
	if !bytes.Contains(home.Body.Bytes(), []byte(link)) {
		t.Fatal("missing Web gift module mapping")
	}
	upstream := get(t, h, http.MethodGet, "/"+giftModule, nil)
	current := get(t, h, http.MethodGet, "/"+giftAlias, nil)
	if current.Code != http.StatusOK || current.Header().Get("Cache-Control") != "no-cache" ||
		current.Header().Get("ETag") == upstream.Header().Get("ETag") {
		t.Fatal("expected a separately cached gift module")
	}
	for _, part := range []string{
		"e.gift.raw.convert_stars>0&&!e.gift.isUpgraded",
		"r=f?.convert_stars>0&&_&&!v",
		"_&&!v&&f?.convert_stars>0&&P(Y.Subtitle",
	} {
		if bytes.Count(current.Body.Bytes(), []byte(part)) != 1 {
			t.Errorf("gift module changed, review conversion eligibility at %s", part)
		}
	}
	for _, part := range []string{"StarGiftConvertButton", "StarGiftDefaultMessageConvertable", "StarGiftReceivedSubtitle"} {
		if !bytes.Contains(current.Body.Bytes(), []byte(part)) {
			t.Errorf("missing UI for convertible gifts: %s", part)
		}
	}
}

func TestRuiGramGiftPriceAndEstimate(t *testing.T) {
	h := Handler()
	module := get(t, h, http.MethodGet, "/"+giftAlias, nil)
	for _, fragment := range []string{
		"from './ruigram-value.js'",
		"ruiGramGiftPrice(e.value,q(e.value.value,e.value.currency))",
		"return ruiGramEstimateNote()",
	} {
		if bytes.Count(module.Body.Bytes(), []byte(fragment)) != 1 {
			t.Errorf("missing or ambiguous price component %q", fragment)
		}
	}
	js := get(t, h, http.MethodGet, "/ruigram-value.js", nil)
	if js.Code != http.StatusOK || js.Header().Get("Cache-Control") != "no-cache" {
		t.Fatal("expected a revalidated gift price module")
	}
	for _, fragment := range []string{"initial_sale_stars", "RuiGram Stars", "≈", "нельзя обменять", "cannot be redeemed"} {
		if !bytes.Contains(js.Body.Bytes(), []byte(fragment)) {
			t.Errorf("missing price or disclosure %q", fragment)
		}
	}
}
