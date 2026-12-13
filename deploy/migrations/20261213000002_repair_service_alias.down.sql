BEGIN;
DELETE FROM public.peer_usernames
 WHERE peer_type='user' AND peer_id=777000 AND username_lower='owpengram' AND editable
   AND EXISTS (SELECT 1 FROM public.peer_usernames
               WHERE peer_type='user' AND peer_id=777000 AND username_lower='telesrv' AND NOT editable);
UPDATE public.peer_usernames SET editable=true, sort_order=0, updated_at=now()
 WHERE peer_type='user' AND peer_id=777000 AND username_lower='telesrv' AND NOT editable
   AND NOT EXISTS (SELECT 1 FROM public.peer_usernames WHERE peer_type='user' AND peer_id=777000 AND editable);
COMMIT;
