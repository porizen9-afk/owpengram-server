BEGIN;
DROP TRIGGER gif_catalog_row_capacity ON public.gif_catalog;
DROP TRIGGER gif_catalog_clear_capacity ON public.gif_catalog;
DROP FUNCTION public.maintain_gif_catalog_capacity();
DROP TABLE public.gif_catalog_capacity;
COMMIT;
