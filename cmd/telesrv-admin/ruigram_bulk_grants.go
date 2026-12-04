package main

import (
    "net/http"
    "strconv"

    "telesrv/internal/domain"
)

// Only expose the IDs needed for a bounded, explicitly confirmed grant batch.
// Use a stable snapshot and exclude deleted accounts, bots and system users.
func (s *server) handleRuiGramGrantTargetsAPI(w http.ResponseWriter, r *http.Request) {
    if s.read == nil {
        writeAPIError(w, http.StatusServiceUnavailable, "read store is not configured")
        return
    }
    const maxTargets = 2000
    rows, err := s.read.pool.Query(r.Context(), `
SELECT id FROM users
WHERE NOT is_bot AND deleted_at IS NULL AND NOT (id = ANY($1::bigint[]))
ORDER BY id LIMIT $2`, domain.SystemUserIDs(), maxTargets+1)
    if err != nil {
        writeAPIError(w, http.StatusInternalServerError, "could not load grant targets")
        return
    }
    defer rows.Close()
    ids := make([]string, 0)
    for rows.Next() {
        var id int64
        if err := rows.Scan(&id); err != nil {
            writeAPIError(w, http.StatusInternalServerError, "could not load grant targets")
            return
        }
        // The existing grant endpoints accept numeric IDs. Never round a
        // larger ID in the browser or accidentally credit another account.
        if id <= 0 || id > 9007199254740991 {
            writeAPIError(w, http.StatusConflict, "a user ID cannot be represented safely in the current admin client")
            return
        }
        ids = append(ids, strconv.FormatInt(id, 10))
    }
    if rows.Err() != nil {
        writeAPIError(w, http.StatusInternalServerError, "could not read grant targets")
        return
    }
    if len(ids) > maxTargets {
        writeAPIError(w, http.StatusConflict, "more than 2000 accounts: use smaller selected batches")
        return
    }
    writeJSON(w, http.StatusOK, map[string]any{"ids": ids})
}
