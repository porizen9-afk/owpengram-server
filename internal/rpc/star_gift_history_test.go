package rpc

import (
	"context"
	"testing"

	"github.com/owpengram/owpengram-td/tg"
	"telesrv/internal/domain"
)

type giftAvailabilityFixture struct {
	GiftsService
	calls int
}

func (f *giftAvailabilityFixture) CollectibleAvailability(ctx context.Context, ids []int64) (map[int64]domain.StarGiftCollectibleAvailability, error) {
	f.calls++
	if len(ids) != 2 || ids[0] != 7 || ids[1] != 8 {
		panic("expected one deduplicated batch")
	}
	return map[int64]domain.StarGiftCollectibleAvailability{
		7: {UpgradeStars: 25, SupplyTotal: 1}, 8: {UpgradeStars: 25, SupplyTotal: 1, Issued: 1},
	}, nil
}

func TestGiftUpgradeHistoryReceiverOnly(t *testing.T) {
	store := &giftAvailabilityFixture{}
	r := &Router{deps: Deps{Gifts: store}}
	msg := func(id int64) *tg.MessageService {
		return &tg.MessageService{Action: &tg.MessageActionStarGift{Gift: &tg.StarGift{ID: id, Stars: 500}, ToID: &tg.PeerUser{UserID: 1}}}
	}
	first, second, exhausted, converted, used, other, prepaid, wrongOwner := msg(7), msg(7), msg(8), msg(9), msg(10), msg(11), msg(12), msg(13)
	converted.Action.(*tg.MessageActionStarGift).Converted = true
	used.Action.(*tg.MessageActionStarGift).UpgradeMsgID = 5
	other.Action.(*tg.MessageActionStarGift).ToID = &tg.PeerUser{UserID: 2}
	prepaid.Action.(*tg.MessageActionStarGift).PrepaidUpgrade = true
	wrongOwner.Action.(*tg.MessageActionStarGift).Peer = &tg.PeerChannel{ChannelID: 1}
	messages := []tg.MessageClass{first, second, exhausted, converted, used, other, prepaid, wrongOwner}
	r.applyGiftUpgrades(context.Background(), 3, messages)
	if store.calls != 0 {
		t.Fatal("unrelated viewer triggered catalog lookup")
	}
	r.applyGiftUpgrades(context.Background(), 1, messages)
	if store.calls != 1 {
		t.Fatal("expected one catalog lookup")
	}
	for i, m := range messages {
		a := m.(*tg.MessageService).Action.(*tg.MessageActionStarGift)
		g := a.Gift.(*tg.StarGift)
		price, ok := g.GetUpgradeStars()
		want := i < 2
		if a.CanUpgrade != want || ok != want || want && price != 25 || g.Stars != 500 {
			t.Fatalf("message %d upgrade %v, price %d", i, a.CanUpgrade, price)
		}
	}
}
