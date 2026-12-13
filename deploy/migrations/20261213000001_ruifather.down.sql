BEGIN;
DELETE FROM public.peer_usernames WHERE username_lower='ruifather' AND peer_type='user' AND peer_id=93372553;
UPDATE public.peer_usernames SET editable=true, sort_order=0, updated_at=now()
 WHERE username_lower='botfather' AND peer_type='user' AND peer_id=93372553;
UPDATE public.users SET username='BotFather', first_name='BotFather',
 bot_info_version=bot_info_version+1, updated_at=now() WHERE id=93372553;
UPDATE public.bots SET description='BotFather is the one bot to rule them all. Use it to create new bot accounts and manage your existing bots.',
 commands=(SELECT jsonb_agg(item ORDER BY ord) FROM jsonb_array_elements(commands) WITH ORDINALITY AS commands(item,ord)
 WHERE item->>'command'<>'deletebot'), updated_at=now() WHERE bot_user_id=93372553;
COMMIT;
