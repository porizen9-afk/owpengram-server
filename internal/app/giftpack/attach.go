package giftpack

import (
	"context"
	"encoding/json"
	"fmt"
	"reflect"

	"telesrv/internal/domain"
)

type UpgradePublisher interface {
	Preparer
	Catalog(context.Context) ([]domain.StarGift, error)
	AnimationJSON(context.Context, int64) ([]byte, bool, error)
	CreateCollectibleRevision(context.Context, domain.StarGiftCollectibleWrite) (domain.StarGiftCollectibleRevision, error)
}

// AttachUpgrade only adds the first collectible pool. Previously issued gifts
// still refer to the same catalog revision, price, message and owner.
func AttachUpgrade(ctx context.Context, svc UpgradePublisher, pack Manifest, assets AssetResolver, title, actor, commandID string, dryRun bool) (GiftImportOutcome, error) {
	out := GiftImportOutcome{Title: title}
	var spec GiftSpec
	for _, item := range pack.Gifts {
		if item.Title == title {
			spec = item
			break
		}
	}
	if spec.Upgrade == nil {
		return out, fmt.Errorf("select one upgradeable gift from the pack")
	}
	gifts, err := svc.Catalog(ctx)
	if err != nil {
		return out, err
	}
	var target domain.StarGift
	for _, g := range gifts {
		if g.Title != title {
			continue
		}
		if target.ID != 0 {
			return out, fmt.Errorf("more than one active gift has this title")
		}
		target = g
	}
	if target.ID == 0 || target.RevisionID <= 0 {
		return out, domain.ErrStarGiftNotFound
	}
	out.GiftID = target.ID
	if target.UpgradeStars != 0 || target.UpgradeTotal != 0 {
		out.Status = "skipped"
		return out, nil
	}
	bundle, err := buildBundle(svc, spec, assets)
	if err != nil {
		return out, err
	}
	raw, ok, err := svc.AnimationJSON(ctx, target.ID)
	if err != nil {
		return out, err
	}
	var current, incoming any
	if !ok || json.Unmarshal(raw, &current) != nil || json.Unmarshal(bundle.Catalog.Animation.JSON, &incoming) != nil || !reflect.DeepEqual(current, incoming) {
		return out, fmt.Errorf("base animation differs from the active gift")
	}
	write := bundle.Collectible
	write.GiftID, write.Actor, write.CommandID = target.ID, actor, commandID
	write.ExpectedBaseRevision = target.RevisionID
	if err := domain.ValidateStarGiftCollectibleDraft(*write); err != nil {
		return out, err
	}
	out.Status = "would_attach"
	if dryRun {
		return out, nil
	}
	if _, err := svc.CreateCollectibleRevision(ctx, *write); err != nil {
		return out, err
	}
	out.Status = "attached"
	return out, nil
}
