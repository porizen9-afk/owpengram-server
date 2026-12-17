package giftpack

import (
	"context"
	"os"
	"path/filepath"
	"testing"
)

// Exercise an optional, operator-supplied catalog through the same parser,
// Lottie checks and catalog writes used by the panel. No network or real DB.
func TestRuiGramCollectionArchive(t *testing.T) {
	filename := os.Getenv("RUIGRAM_TEST_COLLECTION")
	if filename == "" {
		t.Skip("set RUIGRAM_TEST_COLLECTION to a single collection ZIP")
	}
	raw, err := os.ReadFile(filename)
	if err != nil {
		t.Fatal(err)
	}
	ctx := context.Background()
	service := newTestService(t)
	library := NewLibrary(newMemLibraryStore(), service)
	pack, err := library.Save(ctx, filepath.Base(filename), raw, "local-test")
	if err != nil {
		t.Fatal(err)
	}
	manifest, assets, ok, err := library.Load(ctx, pack.PackID)
	if err != nil || !ok || len(manifest.Gifts) != 1 || manifest.Gifts[0].Upgrade == nil {
		t.Fatalf("load one upgradeable gift, found=%v count=%d err=%v", ok, len(manifest.Gifts), err)
	}
	for _, want := range []string{"created", "skipped"} {
		result, err := Import(ctx, service, manifest, assets, ImportOptions{})
		if err != nil || len(result.Gifts) != 1 || result.Gifts[0].Status != want {
			t.Fatalf("expected %s, got %+v err=%v", want, result.Gifts, err)
		}
	}
	entries, err := service.Catalog(ctx)
	if err != nil || len(entries) != 1 || entries[0].UpgradeStars != manifest.Gifts[0].Upgrade.UpgradeStars {
		t.Fatalf("incorrect price after import: %v", err)
	}
}
