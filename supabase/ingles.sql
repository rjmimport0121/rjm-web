-- ============================================================
-- Textos en inglés de cada producto, para la tienda internacional (/en/).
-- Son opcionales: si están vacíos, la tienda en inglés usa los de español.
-- Las columnas heredan las reglas RLS de la tabla (público: solo publicados).
-- ============================================================
alter table public.productos add column if not exists nombre_en text;
alter table public.productos add column if not exists descripcion_en text;
alter table public.productos add column if not exists caracteristicas_en text[] not null default '{}';

alter table public.productos drop constraint if exists productos_textos_en_ok;
alter table public.productos add constraint productos_textos_en_ok
  check ((nombre_en is null or length(nombre_en) <= 140) and (descripcion_en is null or length(descripcion_en) <= 2000));
