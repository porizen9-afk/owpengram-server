package webhook

import (
	"bufio"
	"context"
	"os"
	"os/exec"
	"testing"
	"time"

	"telesrv/internal/otpdelivery"
)

func TestRuiGramAuthDelivery(t *testing.T) {
	py, err := exec.LookPath("python3")
	if err != nil {
		t.Skip("requires Python 3")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
	defer cancel()
	const secret = "test-only-secret-at-least-32-chars"
	cmd := exec.CommandContext(ctx, py, "-u", "-c", `
from ruigram_auth_bot import BoundedHTTPServer, Registry, handler_class
import sys
registry=Registry(sys.argv[1])
registry.reserve(123,"15550001234")
class FakeTelegram:
    def send(self,chat,text):
        assert chat==123 and "654321" in text
        print("sent")
with BoundedHTTPServer(("127.0.0.1",0),handler_class(registry, FakeTelegram(),sys.argv[2])) as server:
    print(server.server_port)
    for _ in range(3): server.handle_request()
`, t.TempDir()+"/auth.db", secret)
	cmd.Dir = "../../../tools"
	cmd.Stderr = os.Stderr
	out, err := cmd.StdoutPipe()
	if err != nil {
		t.Fatal(err)
	}
	if err = cmd.Start(); err != nil {
		t.Fatal(err)
	}
	defer func() { cancel(); _ = cmd.Wait() }()
	scan := bufio.NewScanner(out)
	if !scan.Scan() {
		t.Fatal("auth server failed")
	}
	sender, err := New(Config{URL: "http://127.0.0.1:" + scan.Text() + "/v1/otp/deliveries", Secret: secret, Timeout: 3 * time.Second})
	if err != nil {
		t.Fatal(err)
	}
	req := otpdelivery.Request{DeliveryID: "otp-registration", Purpose: otpdelivery.PurposeLoginSMS, Channel: otpdelivery.ChannelSMS, Recipient: "+15550001234", Code: "654321", ExpiresAt: time.Now().Add(time.Minute)}
	for i := 0; i < 2; i++ {
		if _, err = sender.Deliver(ctx, req); err != nil {
			t.Fatal(err)
		}
	}
	req.DeliveryID = "otp-too-fast"
	if _, err = sender.Deliver(ctx, req); err == nil {
		t.Fatal("fast repeat accepted")
	}
	if !scan.Scan() || scan.Text() != "sent" || scan.Scan() || ctx.Err() != nil {
		t.Fatal("expected exactly one delivery")
	}
}
