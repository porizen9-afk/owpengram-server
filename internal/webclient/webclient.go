// Package webclient serves the OwpenGram web client (the tweb fork in
// owpengram-web-client) out of the server binary, on the same port as MTProto.
//
// What is embedded is dist/, produced by `owpengram-web-client`'s
// `node scripts/owpengram-web.mjs embed`: the embed build of the client plus
// its static files. It is too big to commit (tens of MB), so a checkout
// without a build embeds only the placeholder and Available reports false --
// the server then simply does not serve a web client.
package webclient

import (
	"bytes"
	"compress/gzip"
	"crypto/sha1"
	"embed"
	"encoding/hex"
	"encoding/json"
	"io/fs"
	"mime"
	"net/http"
	"path"
	"regexp"
	"strconv"
	"strings"
	"sync"
)

//go:embed all:dist
var embedded embed.FS

// indexFile is the entry point and also what tells a real build from the
// placeholder-only checkout.
const indexFile = "index.html"

// Available reports whether a web client build is embedded in this binary.
func Available() bool {
	return available(distRoot())
}

// Handler serves the embedded web client, or nil when none is embedded.
func Handler() http.Handler {
	return HandlerForServer("RuiGram", "", true, nil)
}

// HandlerForServer primes the first render with the same public display
// metadata used by server-info. The worker always fetches keys separately.
func HandlerForServer(name, description string, hasIcon bool, loginCopy map[string]string) http.Handler {
	root := distRoot()
	if !available(root) {
		return nil
	}
	h := newHandler(root)
	// Marshal escapes HTML-sensitive characters, including the '<' in
	// </script>. Never embed the complete settings or identity store here.
	h.display, _ = json.Marshal(struct {
		Name        string `json:"name"`
		Description string `json:"description"`
		HasIcon     bool   `json:"hasIcon"`
	}{name, description, hasIcon})
	if len(loginCopy) > 0 {
		h.loginCopy, _ = json.Marshal(loginCopy)
	}
	return h
}

func distRoot() fs.FS {
	root, err := fs.Sub(embedded, "dist")
	if err != nil {
		// Unreachable: "dist" is a literal embed pattern, so it always exists.
		panic(err)
	}
	return root
}

func available(root fs.FS) bool {
	info, err := fs.Stat(root, indexFile)
	return err == nil && !info.IsDir()
}

// hashedName matches the content-hashed names Vite gives its output
// (index-O3QQwxZT.css, sw-DqajiDi8.js): a name that changes with the content
// can be cached forever, anything else has to be revalidated.
var hashedName = regexp.MustCompile(`-[A-Za-z0-9_-]{8}\.[A-Za-z0-9.]+$`)

// contentTypes is consulted before the mime package on purpose: on Windows
// that reads the registry, where .js is often text/plain -- which a browser
// refuses for a module or worker script.
var contentTypes = map[string]string{
	".html":        "text/html; charset=utf-8",
	".js":          "text/javascript; charset=utf-8",
	".mjs":         "text/javascript; charset=utf-8",
	".css":         "text/css; charset=utf-8",
	".json":        "application/json; charset=utf-8",
	".webmanifest": "application/manifest+json; charset=utf-8",
	".xml":         "application/xml; charset=utf-8",
	".md":          "text/markdown; charset=utf-8",
	".txt":         "text/plain; charset=utf-8",
	".svg":         "image/svg+xml",
	".wasm":        "application/wasm",
	".woff":        "font/woff",
	".woff2":       "font/woff2",
	".ttf":         "font/ttf",
	".png":         "image/png",
	".jpg":         "image/jpeg",
	".jpeg":        "image/jpeg",
	".webp":        "image/webp",
	".gif":         "image/gif",
	".ico":         "image/x-icon",
	".mp3":         "audio/mpeg",
	".ogg":         "audio/ogg",
	".mp4":         "video/mp4",
	".webm":        "video/webm",
}

// compressible lists what is worth gzipping; the rest (images, fonts, wasm
// already carry their own compression or do not shrink).
var compressible = map[string]bool{
	".html": true, ".js": true, ".mjs": true, ".css": true, ".json": true,
	".webmanifest": true, ".xml": true, ".md": true, ".txt": true, ".svg": true,
	".wasm": true, ".ttf": true,
}

type entry struct {
	body []byte
	gz   []byte // nil when not compressible or not smaller
	etag string
	typ  string
	ext  string
	name string
}

// slot is one file's place in the cache. Each file has its own, so reading and
// compressing one never makes a request for another wait.
type slot struct {
	once  sync.Once
	entry *entry
}

type handler struct {
	root      fs.FS
	display   []byte
	loginCopy []byte

	mu    sync.Mutex
	slots map[string]*slot
}

func newHandler(root fs.FS) *handler {
	return &handler{root: root, slots: map[string]*slot{}}
}

func (h *handler) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodGet && r.Method != http.MethodHead {
		w.Header().Set("Allow", "GET, HEAD")
		http.Error(w, "method not allowed", http.StatusMethodNotAllowed)
		return
	}

	name := strings.TrimPrefix(path.Clean("/"+r.URL.Path), "/")
	if name == "" {
		name = indexFile
	}
	e := h.load(name)
	if e == nil {
		http.NotFound(w, r)
		return
	}

	hdr := w.Header()
	hdr.Set("Content-Type", e.typ)
	hdr.Set("X-Content-Type-Options", "nosniff")
	hdr.Set("ETag", e.etag)
	if hashedName.MatchString(e.name) {
		hdr.Set("Cache-Control", "public, max-age=31536000, immutable")
	} else {
		// Same-named files change between builds (index.html, manifests,
		// the icons): always ask, and let the ETag answer.
		hdr.Set("Cache-Control", "no-cache")
	}
	if e.gz != nil {
		hdr.Add("Vary", "Accept-Encoding")
	}
	if match := r.Header.Get("If-None-Match"); match != "" && etagMatches(match, e.etag) {
		w.WriteHeader(http.StatusNotModified)
		return
	}

	body := e.body
	if e.gz != nil && acceptsGzip(r) {
		body = e.gz
		hdr.Set("Content-Encoding", "gzip")
	}
	// Explicit length: keeps net/http from chunk-encoding, and the HEAD
	// response reports the same size the GET would.
	hdr.Set("Content-Length", strconv.Itoa(len(body)))
	w.WriteHeader(http.StatusOK)
	if r.Method != http.MethodHead {
		_, _ = w.Write(body)
	}
}

// load reads a file once and keeps it (and its gzip form) for the life of the
// process: the content is immutable, being part of the binary.
func (h *handler) load(name string) *entry {
	h.mu.Lock()
	s, ok := h.slots[name]
	if !ok {
		s = &slot{}
		h.slots[name] = s
	}
	h.mu.Unlock()

	// A page asks for hundreds of files at once on a cold start. The map lock
	// above is held only to find the slot; the work happens here, per file.
	s.once.Do(func() {
		s.entry = h.read(name)
		// Untrusted paths have unbounded cardinality. Retain only real assets.
		if s.entry == nil {
			h.mu.Lock()
			delete(h.slots, name)
			h.mu.Unlock()
		}
	})
	return s.entry
}

// Keep the immutable upstream payment module intact for older clients. The
// import map loads a revalidated copy with RuiGram prices and conversion
// eligibility. Verify these selectors on every Web update.
const giftModule = "payment-C5eE2wb3.js"
const giftAlias = "ruigram-gifts.js"

var giftCopy = strings.NewReplacer(
	"(()=>{var t=fc();return t.firstChild,R(t,()=>q(e.value.value,e.value.currency),null),t})()",
	"ruiGramGiftPrice(e.value,q(e.value.value,e.value.currency))",
	"return P(G,{get key(){return V(()=>!!r.pFlags.value_is_average)()?`StarGiftValueAboutAverage`:r.pFlags.last_sale_on_fragment?`StarGiftValueAboutLastFragment`:`StarGiftValueAboutLastTelegram`},get args(){return[i.title]}})",
	"return ruiGramEstimateNote()",
	"e.gift.raw.convert_stars!==void 0&&!e.gift.isUpgraded", "e.gift.raw.convert_stars>0&&!e.gift.isUpgraded",
	"r=f?.convert_stars&&_&&!v", "r=f?.convert_stars>0&&_&&!v",
	"_&&!v&&P(Y.Subtitle,{get children(){return[V(()=>a(`StarGiftReceivedSubtitle`",
	"_&&!v&&f?.convert_stars>0&&P(Y.Subtitle,{get children(){return[V(()=>a(`StarGiftReceivedSubtitle`",
)

func (h *handler) read(name string) *entry {
	if !fs.ValidPath(name) {
		return nil
	}
	source := name
	if name == giftAlias {
		source = giftModule
	}
	info, err := fs.Stat(h.root, source)
	if err != nil || info.IsDir() {
		return nil
	}
	body, err := fs.ReadFile(h.root, source)
	if err != nil {
		return nil
	}
	if name == giftAlias {
		const valueImport = "import {ruiGramGiftPrice, ruiGramEstimateNote} from './ruigram-value.js';\n"
		body = []byte(valueImport + giftCopy.Replace(string(body)))
	}
	if name == indexFile && len(h.display) > 0 {
		body = bytes.Replace(body, []byte("/* SERVER_IDENTITY */ null"), h.display, 1)
		if len(h.loginCopy) > 0 {
			const prefix = `<script id="login-copy" type="application/json">`
			body = bytes.Replace(body, []byte(prefix+"{}"), append([]byte(prefix), h.loginCopy...), 1)
		}
	}
	ext := strings.ToLower(path.Ext(name))
	typ := contentTypes[ext]
	if typ == "" {
		typ = mime.TypeByExtension(ext)
	}
	if typ == "" {
		typ = "application/octet-stream"
	}
	sum := sha1.Sum(body)
	e := &entry{
		body: body,
		etag: `"` + hex.EncodeToString(sum[:8]) + `"`,
		typ:  typ,
		ext:  ext,
		name: name,
	}
	if compressible[ext] && len(body) > 512 {
		var buf bytes.Buffer
		zw, _ := gzip.NewWriterLevel(&buf, gzip.DefaultCompression)
		_, _ = zw.Write(body)
		if zw.Close() == nil && buf.Len() < len(body) {
			e.gz = buf.Bytes()
		}
	}
	return e
}

func acceptsGzip(r *http.Request) bool {
	for _, part := range strings.Split(r.Header.Get("Accept-Encoding"), ",") {
		token, params, _ := strings.Cut(strings.TrimSpace(part), ";")
		if !strings.EqualFold(strings.TrimSpace(token), "gzip") {
			continue
		}
		params = strings.ReplaceAll(params, " ", "")
		if value, ok := strings.CutPrefix(strings.ToLower(params), "q="); ok {
			q, err := strconv.ParseFloat(value, 64)
			return err != nil || q > 0
		}
		return true
	}
	return false
}

func etagMatches(header, etag string) bool {
	for _, candidate := range strings.Split(header, ",") {
		candidate = strings.TrimSpace(candidate)
		if candidate == "*" || strings.TrimPrefix(candidate, "W/") == etag {
			return true
		}
	}
	return false
}
