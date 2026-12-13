-- 20260713103024 renamed the user but left the username registry behind.
-- Preserve old deep links and do not claim a name owned by a different peer.
BEGIN;
WITH legacy AS (
    UPDATE public.peer_usernames p
    SET editable=false, sort_order=1, updated_at=now()
    FROM public.users u
    WHERE u.id=777000 AND lower(u.username)='owpengram'
      AND p.peer_type='user' AND p.peer_id=u.id AND p.editable
      AND p.username_lower='telesrv'
    RETURNING u.id, u.username
)
INSERT INTO public.peer_usernames (username_lower, username, peer_type, peer_id)
SELECT lower(username), username, 'user', id FROM legacy;
COMMIT;
