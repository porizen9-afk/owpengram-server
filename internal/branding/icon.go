package branding

import (
	_ "embed"
	"strings"
)

// Original 256px PNG entry of Telegram/Resources/winrc/ruigram.ico in the
// companion Desktop repository. Treat these bytes as read-only.
//
//go:embed ruigram.png
var ruiGramPNG []byte

// DefaultIconPNG returns the bundled icon only for the RuiGram identity.
// An operator-provided logo always takes precedence at the call site.
func DefaultIconPNG(name string) []byte {
	if name == "" {
		name = ProductName()
	}
	if strings.EqualFold(strings.TrimSpace(name), "RuiGram") {
		return ruiGramPNG
	}
	return nil
}
