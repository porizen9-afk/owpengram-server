package main

import (
	"bytes"
	"context"
	"crypto/hmac"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"net/http"
	"net/url"
	"regexp"
	"strconv"
	"strings"
	"time"

	"github.com/jackc/pgx/v5"
	"telesrv/internal/admin"
)

var ruiTicket = regexp.MustCompile("^[A-F0-9]{16}$")
var ruiPhone = regexp.MustCompile("^1555000[0-9]{4}$")

type ruiAssignment struct {
	Ticket string `json:"ticket"`
	Phone  string `json:"phone"`
	DryRun bool   `json:"dry_run"`
}

// Only the local Auth bot can bind a ticket to a private chat. A repeat
// request for the identical pair is safe even if a previous reply was lost.
func (s *server) sendRuiAssignment(ctx context.Context, assignment ruiAssignment) error {
	u, err := url.Parse(strings.TrimSpace(s.cfg.ruiOTPURL))
	if s.cfg.ruiOTPProvider != "webhook" || err != nil || u.Scheme != "http" || u.Hostname() != "127.0.0.1" ||
		u.Port() == "" || u.Path != "/v1/otp/deliveries" || u.RawQuery != "" || u.User != nil || u.Fragment != "" || len(strings.TrimSpace(s.cfg.ruiOTPSecret)) < 32 {
		return errors.New("configure the local RuiGram Auth webhook first")
	}
	raw, err := json.Marshal(assignment)
	if err != nil {
		return err
	}
	stamp := strconv.FormatInt(time.Now().Unix(), 10)
	mac := hmac.New(sha256.New, []byte(s.cfg.ruiOTPSecret))
	mac.Write([]byte(stamp + ".ruigram-reserve-v1."))
	mac.Write(raw)
	req, err := http.NewRequestWithContext(ctx, http.MethodPost, "http://"+u.Host+"/v1/ruigram/reserve", bytes.NewReader(raw))
	if err != nil {
		return errors.New("invalid local Auth endpoint")
	}
	req.Header.Set("Content-Type", "application/json")
	req.Header.Set("X-Telesrv-Timestamp", stamp)
	req.Header.Set("X-Telesrv-Signature", "sha256="+hex.EncodeToString(mac.Sum(nil)))
	client := http.Client{Timeout: 4 * time.Second, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}
	res, err := client.Do(req)
	if err != nil {
		return errors.New("local RuiGram Auth did not confirm the reservation")
	}
	defer res.Body.Close()
	if res.StatusCode == 400 {
		return errors.New("ticket expired, invalid, or chat or number already assigned")
	}
	var reply struct {
		Accepted bool `json:"accepted"`
	}
	if res.StatusCode != 200 || json.NewDecoder(io.LimitReader(res.Body, 512)).Decode(&reply) != nil || !reply.Accepted {
		return errors.New("local RuiGram Auth rejected the reservation")
	}
	return nil
}

func (s *server) reserveRuiNumber(w http.ResponseWriter, r *http.Request) {
	var body struct {
		CommandID string `json:"command_id"`
		Confirm   bool   `json:"confirm"`
		Reason    string `json:"reason"`
		Ticket    string `json:"ticket"`
		Phone     string `json:"phone"`
	}
	if !decodeAction(w, r, &body) {
		return
	}
	meta := s.commandMetaFromAPI(r, body.CommandID, body.Reason, body.Confirm, "ruigram-reserve")
	ticket := strings.ToUpper(strings.TrimSpace(body.Ticket))
	phone := strings.TrimPrefix(strings.TrimSpace(body.Phone), "+")
	if !ruiPhone.MatchString(phone) || !ruiTicket.MatchString(ticket) {
		writeCommandResultAPI(w, admin.CommandResult{}, errors.New("invalid RuiGram ticket or number"))
		return
	}
	// Store only the ticket fingerprint. Neither the chat ID nor a login code
	// is needed by the panel. Keep dry-run and execution as distinct commands.
	result, err := s.runOperatorCommand(r.Context(), meta, "ruigram-reserve", map[string]string{"phone": phone}, ticket,
		func(ctx context.Context, tx pgx.Tx) (admin.CommandResult, error) {
			var occupied bool
			if err := tx.QueryRow(ctx, "SELECT EXISTS(SELECT 1 FROM users WHERE phone=$1)", phone).Scan(&occupied); err != nil {
				return admin.CommandResult{}, errors.New("account lookup failed")
			}
			if occupied {
				return admin.CommandResult{}, errors.New("number belongs to an existing account")
			}
			if err := s.sendRuiAssignment(ctx, ruiAssignment{ticket, phone, meta.DryRun}); err != nil {
				return admin.CommandResult{}, err
			}
			msg := "Number reserved. Ask the applicant to use /number in RuiGram Auth."
			if meta.DryRun {
				msg = "Number and request checked."
			}
			return admin.CommandResult{Message: msg}, nil
		})
	writeCommandResultAPI(w, result, err)
}
