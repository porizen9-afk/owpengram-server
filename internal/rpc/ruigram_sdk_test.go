package rpc

import (
	"bytes"
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"os"
	"os/exec"
	"strings"
	"testing"
	"time"

	"telesrv/internal/domain"
)

// This CI test exercises the real Go signer against both SDKs. Start the
// subprocesses offline with disposable fixtures only. No account is created.
func TestRuiGramMiniAppSDKCompatibility(t *testing.T) {
	if os.Getenv("TELESRV_TEST_RUIGRAM_SDK") != "1" {
		t.Skip("set TELESRV_TEST_RUIGRAM_SDK=1 with Python 3 and Node.js available")
	}
	key := make([]byte, 32)
	if _, err := rand.Read(key); err != nil {
		t.Fatal(err)
	}
	profile := domain.BotProfile{BotUserID: 73, TokenSecret: hex.EncodeToString(key)}
	user := domain.User{ID: 42, FirstName: "Привет & + <b>", LastName: "Мария"}
	now := time.Now()
	signed := func(at time.Time) string {
		data, err := signedWebViewInitData("-9007199254740995", profile, user, "start_1", at)
		if err != nil {
			t.Fatal(err)
		}
		return data
	}
	valid := signed(now)
	invalid := []string{
		signed(now.Add(-6 * time.Minute)), signed(now.Add(2 * time.Minute)),
		strings.Replace(valid, "start_1", "start_2", 1),
		strings.Replace(valid, "%3A42", "%3A43", 1),
		valid + "&user=fake", valid + "&hash=0", valid + "&%75ser=fake",
		valid + "&x=%", valid + "&x=%0A", "not-signed", "",
	}
	input, err := json.Marshal(map[string]any{"valid": valid, "invalid": invalid})
	if err != nil {
		t.Fatal(err)
	}
	for _, tc := range []struct {
		dir, cmd string
		args     []string
	}{
		{"python", "python3", []string{"-c", `
import json, sys
from ruigram import Bot
test = json.load(sys.stdin)
b = Bot()
result = b.verify_init_data(test["valid"])
assert result["user"]["first_name"] == "Привет & + <b>"
assert result["query_id"] == "-9007199254740995" and result["start_param"] == "start_1"
for wrong in test["invalid"]:
    try: b.verify_init_data(wrong)
    except ValueError: pass
    else: raise AssertionError("accepted invalid launch")
try: Bot("73:other").verify_init_data(test["valid"])
except ValueError: pass
else: raise AssertionError("accepted launch from another bot")
`}},
		{"javascript", "node", []string{"--input-type=module", "-e", `
import { Bot } from "./ruigram.mjs";
import { miniApp } from "./miniapp.mjs";
import { once } from "node:events";
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
const test = JSON.parse(readFileSync(0,'utf8'));
const b = new Bot();
const result = b.verifyInitData(test.valid);
assert.equal(result.user.first_name, "Привет & + <b>");
assert.equal(result.query_id, "-9007199254740995");
assert.equal(result.start_param, "start_1");
for (const wrong of test.invalid) assert.throws(() => b.verifyInitData(wrong), TypeError);
assert.throws(() => new Bot("73:other").verifyInitData(test.valid), TypeError);
const web = miniApp(b).listen(0, "127.0.0.1");
await once(web, "listening");
try {
    const url = new URL("http://127.0.0.1:" + web.address().port);
    assert.equal((await fetch(url)).status, 401);
    url.searchParams.set("tgWebAppData", test.valid);
    const response = await fetch(url);
    assert.equal(response.status, 200);
    assert.equal(response.headers.get("cache-control"), "no-store");
    assert.ok((await response.text()).includes("Привет &amp; + &lt;b&gt;"));
    url.searchParams.append("tgWebAppData", test.valid);
    assert.equal((await fetch(url)).status, 401);
} finally { web.close(); }
`}},
	} {
		t.Run(tc.dir, func(t *testing.T) {
			ctx, cancel := context.WithTimeout(context.Background(), 20*time.Second)
			defer cancel()
			cmd := exec.CommandContext(ctx, tc.cmd, tc.args...)
			cmd.Dir = "../../sdk/" + tc.dir
			cmd.Env = []string{"PATH=" + os.Getenv("PATH"), "PYTHONUTF8=1", "RUIGRAM_BOT_TOKEN=" + domain.FormatBotToken(profile.BotUserID, profile.TokenSecret)}
			cmd.Stdin = bytes.NewReader(input)
			if out, err := cmd.CombinedOutput(); err != nil {
				t.Fatalf("SDK rejected valid fixture or accepted invalid data: %v\n%s", err, out)
			}
		})
	}
}
