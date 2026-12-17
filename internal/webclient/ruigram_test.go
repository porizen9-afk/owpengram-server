package webclient

import (
	"bytes"
	"encoding/binary"
	"encoding/json"
	"fmt"
	"image/png"
	"io/fs"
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

func TestRuiGramWebK(t *testing.T) {
	h := Handler()
	if got := get(t, h, http.MethodGet, "/version", nil).Body.String(); got != "2.3 (691)" {
		t.Fatalf("unexpected WebK: %q", got)
	}
	home := get(t, h, http.MethodGet, "/", nil).Body.Bytes()
	if !bytes.Contains(home, []byte("<title>RuiGram Web</title>")) || bytes.Contains(home, []byte("ruigram-gifts.js")) {
		t.Fatal("check RuiGram identity and direct WebK integration")
	}
	info := get(t, h, http.MethodGet, "/ruigram-about.html", nil).Body.Bytes()
	for _, notice := range []string{"@GiftChanges", "Telegram WebK", "OwpenGram", "COPYING.txt"} {
		if !bytes.Contains(info, []byte(notice)) {
			t.Errorf("missing credit %q", notice)
		}
	}
	// Chunk names change with each build. Check the actual shipped code,
	// independent of bundler variable names or module split points.
	root := distRoot()
	files, err := fs.Glob(root, "*.js")
	if err != nil {
		t.Fatal(err)
	}
	checks := map[string]int{
		"convert_stars>0": 3, "initial_sale_stars>0": 1, "StarGiftConvertButton": 1, "StarGiftReceivedSubtitle": 1,
		"ruigram-stars-balance": 1, "currency-balance-subtitle": 1, "ruigram-about.html": 1,
		"owpengram/server-info": 1, "owpengram/server-icon": 1, "login-copy": 1,
		"Turn this gift into a numbered RuiGram collectible.": 1,
	}
	for _, file := range files {
		data, err := fs.ReadFile(root, file)
		if err != nil {
			t.Fatal(err)
		}
		for part := range checks {
			if checks[part] > 0 {
				checks[part] -= bytes.Count(data, []byte(part))
			}
		}
		if bytes.Contains(data, []byte("@GiftChanges")) {
			t.Errorf("gift credits belong in About, found in %s", file)
		}
	}
	for part, left := range checks {
		if left > 0 {
			t.Errorf("built client missing %q (%d)", part, left)
		}
	}
}
