package store

// InvalidateCollectiblePhone evicts the optional legacy overlay. Modern
// installations store the display number in the base user record instead.
func InvalidateCollectiblePhone(cache any, userID int64) {
	if c, ok := cache.(interface{ InvalidateCollectiblePhoneFact(int64) }); ok && userID != 0 {
		c.InvalidateCollectiblePhoneFact(userID)
	}
}
