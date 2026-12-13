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
