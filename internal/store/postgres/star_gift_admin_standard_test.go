package postgres

import (
	"context"
	"errors"
	"testing"
	"time"

	"telesrv/internal/app/giftpack"
	"telesrv/internal/app/giftpack/giftpacktest"
	"telesrv/internal/app/stargifts"
	"telesrv/internal/domain"
)

func TestAdminStandardGiftChannel(t *testing.T) {
	pool := testPool(t)
	ctx := context.Background()
	suffix := randomSuffix(t)
	now := int(time.Now().Unix())
	owner, err := NewUserStore(pool).Create(ctx, domain.User{AccessHash: 775, Phone: "+1778" + suffix + "79", FirstName: "ChannelOwner"})
	if err != nil {
		t.Fatal(err)
	}
	created, err := NewChannelStore(pool).CreateChannel(ctx, domain.CreateChannelRequest{
		CreatorUserID: owner.ID, Title: "Grant " + suffix, Broadcast: true, Date: now})
	if err != nil {
		t.Fatal(err)
	}
	gifts := NewStarGiftStore(pool)
	svc := stargifts.NewService(gifts, &upgradeTestBlobs{store: map[string][]byte{}}, 2)
	manifest, assets, err := giftpacktest.PhonePack()
	if err != nil {
		t.Fatal(err)
	}
	for _, spec := range manifest.Gifts {
		if spec.IDSlug == "phone" {
			spec.Title += " standard " + suffix
			spec.Upgrade = nil
			spec.Limited = true
			spec.AvailabilityTotal = 1
			spec.LimitedPerUser = false
			spec.PerUserTotal = 0
			manifest.Gifts = []giftpack.GiftSpec{spec}
			break
		}
	}
	imported, err := giftpack.Import(ctx, svc, manifest, assets, giftpack.ImportOptions{})
	if err != nil || len(imported.Gifts) != 1 || imported.Gifts[0].Status != "created" {
		t.Fatalf("import failed: %v, %v", imported.Gifts, err)
	}
	grant := domain.AdminStarGiftGrant{SenderID: domain.OfficialSystemUserID,
		Recipient: domain.Peer{Type: domain.PeerTypeChannel, ID: created.Channel.ID},
		GiftID:    imported.Gifts[0].GiftID, CommandKey: "admin-gift:" + suffix, Date: now, Message: "Hello"}
	store := NewStarGiftLifecycleStore(pool, NewMessageStore(pool), 0)
	wrong := grant
	wrong.SenderID = owner.ID
	if err := store.GrantStandardStarGift(ctx, wrong); !errors.Is(err, domain.ErrStarGiftInvalid) {
		t.Fatalf("wrong sender: %v", err)
	}
	wrong = grant
	wrong.Recipient.ID = 9223372036854775800
	if err := store.GrantStandardStarGift(ctx, wrong); !errors.Is(err, domain.ErrStarGiftRecipientUnavailable) {
		t.Fatalf("missing channel: %v", err)
	}
	done := make(chan error, 4)
	for range 4 {
		go func() { done <- store.GrantStandardStarGift(ctx, grant) }()
	}
	for range 4 {
		if err := <-done; err != nil {
			t.Errorf("concurrent delivery: %v", err)
		}
	}
	page, err := gifts.ListByOwner(ctx, grant.Recipient, false, "", 5)
	if err != nil || len(page.Gifts) != 1 || page.Gifts[0].SavedID <= 0 || page.Gifts[0].Message != grant.Message || page.Gifts[0].ConvertStars != 0 {
		t.Fatalf("standard channel gift: count=%d, err=%v", len(page.Gifts), err)
	}
	ref := domain.SavedStarGiftRef{Owner: grant.Recipient, SavedID: page.Gifts[0].SavedID}
	if _, err := store.ConvertStarGift(ctx, domain.StarGiftConvertRequest{ActorUserID: owner.ID, Ref: ref, Date: now}); !errors.Is(err, domain.ErrStarGiftUnavailable) {
		t.Fatalf("zero-value conversion: %v", err)
	}
	if _, err := gifts.MarkConverted(ctx, ref); !errors.Is(err, domain.ErrStarGiftUnavailable) {
		t.Fatalf("direct conversion: %v", err)
	}
	after, err := gifts.ListByOwner(ctx, grant.Recipient, false, "", 5)
	if err != nil || len(after.Gifts) != 1 || after.Gifts[0].Converted || after.Gifts[0].SavedID != ref.SavedID || after.Gifts[0].Unsaved != page.Gifts[0].Unsaved {
		t.Fatalf("gift changed during rejected conversion: %+v, %v", after, err)
	}
	wrong = grant
	wrong.Message = "different delivery"
	if err := store.GrantStandardStarGift(ctx, wrong); !errors.Is(err, domain.ErrStarGiftInvalid) {
		t.Fatalf("altered replay: %v", err)
	}
	wrong = grant
	wrong.CommandKey += "-extra"
	if err := store.GrantStandardStarGift(ctx, wrong); !errors.Is(err, domain.ErrStarGiftUnavailable) {
		t.Fatalf("should be sold out: %v", err)
	}
}
