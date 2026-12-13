BEGIN;
-- Serialize initialization with legacy writers without discarding existing entries.
LOCK TABLE public.gif_catalog IN SHARE ROW EXCLUSIVE MODE;
CREATE TABLE public.gif_catalog_capacity (
    singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
    entry_count bigint NOT NULL CHECK (entry_count >= 0)
);
INSERT INTO public.gif_catalog_capacity (entry_count) SELECT count(*) FROM public.gif_catalog;

CREATE FUNCTION public.maintain_gif_catalog_capacity() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        -- Keep the capacity aligned with domain.MaxGifCatalogEntries.
        UPDATE public.gif_catalog_capacity SET entry_count = entry_count + 1
        WHERE singleton AND entry_count < 50;
        IF NOT FOUND THEN
            RAISE EXCEPTION 'gif catalog is full'
                USING ERRCODE = '23514', CONSTRAINT = 'gif_catalog_max_entries';
        END IF;
    ELSIF TG_OP = 'DELETE' THEN
        UPDATE public.gif_catalog_capacity SET entry_count = entry_count - 1 WHERE singleton;
    ELSE
        UPDATE public.gif_catalog_capacity SET entry_count = 0 WHERE singleton;
    END IF;
    RETURN NULL;
END;
$$;

CREATE TRIGGER gif_catalog_row_capacity AFTER INSERT OR DELETE ON public.gif_catalog
    FOR EACH ROW EXECUTE FUNCTION public.maintain_gif_catalog_capacity();
CREATE TRIGGER gif_catalog_clear_capacity AFTER TRUNCATE ON public.gif_catalog
    FOR EACH STATEMENT EXECUTE FUNCTION public.maintain_gif_catalog_capacity();
COMMIT;
