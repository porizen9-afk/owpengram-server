package giftpack

import (
    "context"
    "os"
    "testing"
)

func TestRuiGramOriginalsImport(t *testing.T) {
    filename := os.Getenv("RUIGRAM_GIFT_PACK")
    if filename == "" {
        t.Skip("set RUIGRAM_GIFT_PACK to the exported originals archive")
    }
    data, err := os.ReadFile(filename)
    if err != nil { t.Fatal(err) }
    resolver, err := NewZipAssetResolver(data)
    if err != nil { t.Fatal(err) }
    raw, err := resolver.Manifest()
    if err != nil { t.Fatal(err) }
    m, err := ParseManifest(raw)
    if err != nil { t.Fatal(err) }
    if len(m.Gifts) != 12 { t.Fatalf("got %d gifts, want 12", len(m.Gifts)) }
    svc := newTestService(t)
    ctx := context.Background()
    result, err := Import(ctx, svc, m, resolver, ImportOptions{})
    if err != nil { t.Fatal(err) }
    if len(result.Gifts) != len(m.Gifts) { t.Fatalf("got %d import results", len(result.Gifts)) }
    upgraded := 0
    for i, g := range result.Gifts {
        if g.Status != "created" || g.GiftID == 0 { t.Errorf("gift %q: status=%q error=%q", g.Title, g.Status, g.Error); continue }
        if m.Gifts[i].Upgrade != nil {
            preview, found, err := svc.CollectiblePreview(ctx, g.GiftID)
            if err != nil || !found || preview.SlugPrefix != m.Gifts[i].Upgrade.SlugPrefix {
                t.Errorf("gift %q: collectible pool missing or incorrect: %v", g.Title, err)
            }
            upgraded++
        }
    }
    if upgraded != 8 { t.Fatalf("got %d collectible pools, want 8", upgraded) }
    again, err := Import(ctx, svc, m, resolver, ImportOptions{})
    if err != nil { t.Fatal(err) }
    if len(again.Gifts) != 12 { t.Fatalf("second import got %d entries", len(again.Gifts)) }
    catalog, err := svc.Catalog(ctx)
    if err != nil || len(catalog) != 12 { t.Fatalf("reimport catalog len=%d error=%v", len(catalog), err) }
}
