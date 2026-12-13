// Command webicons packages the shared RuiGram artwork for the embedded Web
// client. Run go run ./scripts/webicons from the repository root after a Web
// import. Only the known application icons are touched.
package main

import (
	"bytes"
	"encoding/binary"
	"fmt"
	"image"
	"image/color"
	"image/png"
	"os"
	"path/filepath"

	"golang.org/x/image/draw"
	"telesrv/internal/branding"
)

const dir = "internal/webclient/dist/assets/img"

func must(err error) {
	if err != nil {
		panic(err)
	}
}

func rendition(src image.Image, width, height int, badge bool) []byte {
	dst := image.NewRGBA(image.Rect(0, 0, width, height))
	side := min(width, height)
	x, y := (width-side)/2, (height-side)/2
	draw.CatmullRom.Scale(dst, image.Rect(x, y, x+side, y+side), src, src.Bounds(), draw.Src, nil)
	if badge {
		// Retain a visible unread indicator in the browser's small tab icon.
		center := side * 3 / 4
		radius := max(3, side/5)
		for y := center - radius; y <= center+radius; y++ {
			for x := center - radius; x <= center+radius; x++ {
				d := (x-center)*(x-center) + (y-center)*(y-center)
				if d <= radius*radius {
					dst.Set(x, y, color.White)
				}
				if d <= (radius-1)*(radius-1) {
					dst.Set(x, y, color.RGBA{231, 48, 84, 255})
				}
			}
		}
	}
	var b bytes.Buffer
	must(png.Encode(&b, dst))
	return b.Bytes()
}

func favicon(src image.Image, badge bool) []byte {
	sizes := []int{16, 32, 48}
	out := make([]byte, 6+16*len(sizes))
	le := binary.LittleEndian
	le.PutUint16(out[2:], 1)
	le.PutUint16(out[4:], uint16(len(sizes)))
	for i, n := range sizes {
		pngData := rendition(src, n, n, badge)
		record := out[6+i*16:]
		record[0], record[1] = byte(n), byte(n)
		le.PutUint16(record[4:], 1)
		le.PutUint16(record[6:], 32)
		le.PutUint32(record[8:], uint32(len(pngData)))
		le.PutUint32(record[12:], uint32(len(out)))
		out = append(out, pngData...)
	}
	return out
}

func main() {
	src, err := png.Decode(bytes.NewReader(branding.DefaultIconPNG("RuiGram")))
	must(err)
	for _, pattern := range []string{"android-chrome-*.png", "apple-touch-icon*.png", "icon_square_*.png", "mstile-*.png", "favicon-*.png", "logo_512.png", "logo_filled_rounded.png"} {
		names, err := filepath.Glob(filepath.Join(dir, pattern))
		must(err)
		if len(names) == 0 {
			panic(fmt.Errorf("missing icon family %s", pattern))
		}
		for _, name := range names {
			data, err := os.ReadFile(name)
			must(err)
			cfg, err := png.DecodeConfig(bytes.NewReader(data))
			must(err)
			if cfg.Width > 1024 || cfg.Height > 1024 {
				panic("oversized icon")
			}
			must(os.WriteFile(name, rendition(src, cfg.Width, cfg.Height, false), 0644))
		}
	}
	must(os.WriteFile(filepath.Join(dir, "favicon.ico"), favicon(src, false), 0644))
	must(os.WriteFile(filepath.Join(dir, "favicon_unread.ico"), favicon(src, true), 0644))
}
