-- Keep the existing service id, conversations, tokens and old deep links.
-- An occupied handle is a conflict. Never silently take it from its owner.
BEGIN;
UPDATE public.peer_usernames SET editable=false, sort_order=1, updated_at=now()
 WHERE username_lower='botfather' AND peer_type='user' AND peer_id=93372553;
INSERT INTO public.peer_usernames (username_lower,username,peer_type,peer_id)
 VALUES ('ruifather','RuiFather','user',93372553);
UPDATE public.users SET username='RuiFather', first_name='RuiFather',
 bot_info_version=bot_info_version+1, updated_at=now() WHERE id=93372553;
UPDATE public.bots SET description='Create and manage bots on this RuiGram server.',
 commands=commands || '[{"command":"deletebot","description":"delete one of your bots after confirmation"}]'::jsonb,
 updated_at=now() WHERE bot_user_id=93372553;
COMMIT;
