package rpc

import (
	"context"

	"github.com/owpengram/owpengram-td/tg"
)

// An admin can publish a collection after ordinary gifts have already been
// delivered. Project the price into the recipient's response, leaving stored
// messages, the sender's view and the original purchase ledger unchanged.
// The upgrade RPC independently locks the saved gift and verifies the price.
func (r *Router) applyGiftUpgrades(ctx context.Context, viewer int64, messages []tg.MessageClass) {
	if r.deps.Gifts == nil || viewer <= 0 {
		return
	}
	var ids []int64
	var pending map[int64][]*tg.MessageActionStarGift
	for _, raw := range messages {
		service, ok := raw.(*tg.MessageService)
		if !ok {
			continue
		}
		action, ok := service.Action.(*tg.MessageActionStarGift)
		if !ok || action.Converted || action.UpgradeMsgID != 0 || action.UpgradeSeparate || action.PrepaidUpgrade || action.PrepaidUpgradeHash != "" {
			continue
		}
		recipient, ok := action.ToID.(*tg.PeerUser)
		if !ok || recipient.UserID != viewer {
			continue
		}
		if action.Peer != nil {
			if owner, ok := action.Peer.(*tg.PeerUser); !ok || owner.UserID != viewer {
				continue
			}
		}
		gift, ok := action.Gift.(*tg.StarGift)
		if !ok || gift.ID <= 0 || gift.UpgradeStars != 0 || action.CanUpgrade {
			continue
		}
		if pending == nil {
			pending = make(map[int64][]*tg.MessageActionStarGift)
		}
		if len(pending[gift.ID]) == 0 {
			ids = append(ids, gift.ID)
		}
		pending[gift.ID] = append(pending[gift.ID], action)
	}
	if len(ids) == 0 {
		return
	}
	available, err := r.deps.Gifts.CollectibleAvailability(ctx, ids)
	if err != nil {
		return
	} // Never prevent loading history if a catalog lookup fails.
	for id, actions := range pending {
		a := available[id]
		if a.UpgradeStars <= 0 || a.Issued >= a.SupplyTotal {
			continue
		}
		for _, action := range actions {
			action.CanUpgrade = true
			action.Gift.(*tg.StarGift).SetUpgradeStars(a.UpgradeStars)
		}
	}
}
