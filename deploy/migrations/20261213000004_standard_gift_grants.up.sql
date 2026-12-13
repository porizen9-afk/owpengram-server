-- Standard gifts have no unique_gift_id. Keep a receipt in the same
-- transaction as their inventory, ownership and delivery records.
CREATE TABLE public.star_gift_admin_standard_grants (
    command_key text PRIMARY KEY CHECK (char_length(command_key) BETWEEN 1 AND 256),
    request_fingerprint bytea NOT NULL CHECK (octet_length(request_fingerprint) = 32),
    saved_gift_id bigint NOT NULL UNIQUE REFERENCES public.peer_star_gifts(id) ON DELETE RESTRICT,
    created_at timestamptz NOT NULL DEFAULT now()
);
