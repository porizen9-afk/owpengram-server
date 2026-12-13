package postgres

import (
	"bytes"
	"context"
	"errors"
	"strings"

	"github.com/jackc/pgx/v5"

	"telesrv/internal/domain"
	"telesrv/internal/store/postgres/sqlcgen"
)

// GrantStandardStarGift is the administrator's no-charge delivery path. It
// never accepts a purchase form or a caller-selected sender, conversion
// credit, price or upgrade. Ordinary purchases always require a paid form.
func (s *StarGiftLifecycleStore) GrantStandardStarGift(ctx context.Context, req domain.AdminStarGiftGrant) error {
	req.CommandKey = strings.TrimSpace(req.CommandKey)
	req.Message = strings.TrimSpace(req.Message)
	if s == nil || s.db == nil || req.SenderID != domain.OfficialSystemUserID || req.Upgrade ||
		!validLifecyclePeer(req.Recipient) || req.Recipient.ID <= 0 || req.GiftID <= 0 ||
		req.CommandKey == "" || len(req.CommandKey) > 256 || req.Date <= 0 || len([]rune(req.Message)) > 128 ||
		req.ModelAttributeID != 0 || req.PatternAttributeID != 0 || req.BackdropAttributeID != 0 {
		return domain.ErrStarGiftInvalid
	}
	fingerprint := adminStarGiftGrantFingerprint(req)
	replayed := func(db sqlcgen.DBTX) (bool, error) {
		var stored []byte
		err := db.QueryRow(ctx, `SELECT request_fingerprint FROM star_gift_admin_standard_grants WHERE command_key=$1`, req.CommandKey).Scan(&stored)
		if errors.Is(err, pgx.ErrNoRows) {
			return false, nil
		}
		if err != nil {
			return false, err
		}
		if !bytes.Equal(stored, fingerprint[:]) {
			return false, domain.ErrStarGiftInvalid
		}
		return true, nil
	}
	if found, err := replayed(s.db); err != nil || found {
		return err
	}

	var saved domain.SavedStarGift
	var action domain.MessageStarGiftAction
	prepare := func(tx pgx.Tx) error {
		if err := validateAdminGiftRecipient(ctx, tx, req.Recipient); err != nil {
			return err
		}
		var revisionID int64
		var remains int
		err := tx.QueryRow(ctx, `SELECT active_revision_id,availability_remains FROM star_gift_catalog
WHERE gift_id=$1 AND enabled FOR UPDATE`, req.GiftID).Scan(&revisionID, &remains)
		if errors.Is(err, pgx.ErrNoRows) {
			return domain.ErrStarGiftNotFound
		}
		if err != nil {
			return err
		}
		gift, found, err := NewStarGiftStore(tx).CatalogRevision(ctx, revisionID)
		if err != nil {
			return err
		}
		if !found || gift.ID != req.GiftID || gift.SoldOut || gift.Auction || gift.LockedUntilDate > req.Date ||
			gift.Limited && remains <= 0 {
			return domain.ErrStarGiftUnavailable
		}
		if gift.Limited {
			if _, err := tx.Exec(ctx, `UPDATE star_gift_catalog SET availability_remains=availability_remains-1,updated_at=now() WHERE gift_id=$1`, gift.ID); err != nil {
				return err
			}
			if remains == 1 {
				if err := s.markCatalogSoldOutTx(ctx, tx, gift.ID); err != nil {
					return err
				}
			}
		}
		saved = domain.SavedStarGift{Owner: req.Recipient, FromUserID: req.SenderID, GiftID: gift.ID, RevisionID: gift.RevisionID,
			Date: req.Date, NameHidden: req.HideName, Message: req.Message, Unsaved: req.RecipientUnsaved}
		action = domain.MessageStarGiftAction{GiftID: gift.ID, Stars: gift.Stars, Title: gift.Title, Sticker: &gift.Sticker,
			Message: req.Message, FromUserID: req.SenderID, To: req.Recipient, NameHidden: req.HideName, Saved: true,
			CanUpgrade: gift.UpgradeStars > 0, UpgradePriceStars: gift.UpgradeStars}
		return nil
	}
	save := func(tx pgx.Tx) error {
		id, err := NewStarGiftStore(tx).Create(ctx, saved)
		if err != nil {
			return err
		}
		saved.ID = id
		_, err = tx.Exec(ctx, `INSERT INTO star_gift_admin_standard_grants(command_key,request_fingerprint,saved_gift_id)
VALUES($1,$2,$3)`, req.CommandKey, fingerprint[:], id)
		return err
	}

	if req.Recipient.Type == domain.PeerTypeChannel {
		err := withTx(ctx, s.db, "grant standard gift to channel", func(tx pgx.Tx) error {
			if _, err := tx.Exec(ctx, `SELECT pg_advisory_xact_lock(hashtextextended($1, 0))`, "grant:"+req.CommandKey); err != nil {
				return err
			}
			if found, err := replayed(tx); err != nil || found {
				return err
			}
			if err := prepare(tx); err != nil {
				return err
			}
			if err := save(tx); err != nil {
				return err
			}
			action.PeerChannelID, action.SavedID = req.Recipient.ID, saved.ID
			event := domain.ChannelMessageAction{Type: domain.ChannelActionStarGift, StarGift: &action}
			if err := NewChannelStore(tx).appendStarGiftAdminLogTx(ctx, tx, req.Recipient.ID, req.SenderID, saved.ID, req.Date, event); err != nil {
				return err
			}
			return enqueueChannelStarGiftNotifications(ctx, tx, saved.ID, req.Recipient.ID, req.Date, &action)
		})
		if err == nil && saved.ID != 0 {
			_, _ = s.dispatchChannelStarGiftNotifications(ctx, req.Date, maxChannelStarGiftNotificationRecipients, saved.ID)
		}
		return err
	}
	if req.Recipient.Type != domain.PeerTypeUser || s.messages == nil {
		return domain.ErrStarGiftInvalid
	}
	send := domain.SendPrivateTextRequest{SenderUserID: req.SenderID, RecipientUserID: req.Recipient.ID, Date: req.Date,
		RandomID:     lifecycleCommandRandomID("admin-standard-grant", req.Recipient.ID, req.CommandKey),
		OriginUserID: req.SenderID, RecipientBlocked: req.RecipientBlocked, IdempotencyFingerprint: fingerprint[:],
		Media: &domain.MessageMedia{Kind: domain.MessageMediaKindService, ServiceAction: &domain.MessageServiceAction{
			Kind: domain.MessageServiceActionStarGift, StarGift: &domain.MessageStarGiftAction{Saved: true}}}}
	sent, err := s.messages.sendPrivateTextWithHooks(ctx, send, privateSendTxHooks{
		before: func(_ context.Context, tx pgx.Tx, send *domain.SendPrivateTextRequest) error {
			if err := prepare(tx); err != nil {
				return err
			}
			action.PeerUserID = req.Recipient.ID
			send.Media.ServiceAction.StarGift = &action
			return nil
		},
		projectMedia: projectPrivateStarGiftPurchase,
		after: func(_ context.Context, tx pgx.Tx, sent domain.SendPrivateTextResult) error {
			saved.MsgID = sent.RecipientMessage.ID
			if saved.MsgID <= 0 {
				saved.MsgID = sent.SenderMessage.ID
			}
			return save(tx)
		},
	})
	if (err == nil && sent.Duplicate) || isUniqueViolation(err) {
		if found, replayErr := replayed(s.db); found || replayErr != nil {
			return replayErr
		}
		if err == nil {
			return domain.ErrStarGiftInvalid
		}
	}
	return err
}

func validateAdminGiftRecipient(ctx context.Context, tx pgx.Tx, recipient domain.Peer) error {
	query := `SELECT 1 FROM users WHERE id=$1 AND deleted_at IS NULL FOR SHARE`
	if recipient.Type == domain.PeerTypeChannel {
		query = `SELECT 1 FROM channels WHERE id=$1 AND NOT deleted FOR SHARE`
	}
	var exists int
	if err := tx.QueryRow(ctx, query, recipient.ID).Scan(&exists); err != nil {
		if errors.Is(err, pgx.ErrNoRows) {
			return domain.ErrStarGiftRecipientUnavailable
		}
		return err
	}
	return validateStarGiftPurchaseRecipient(ctx, tx, recipient)
}
