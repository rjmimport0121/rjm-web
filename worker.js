// Worker de Cloudflare para que Google y las redes vean cada producto.
//
// La tienda (index.html) es estática y abre las fichas dentro de la misma
// página (#producto=…), algo que los buscadores no indexan. Cloudflare sirve
// directo los archivos del repositorio y solo llama a este Worker cuando la
// dirección no es un archivo. Atiende dos rutas; el resto responde 404:
//
//   /producto/<nombre>/<id>  Página propia del producto, generada al momento
//                            con los datos de Supabase: título, precio, foto,
//                            datos estructurados (schema.org/Product) y vista
//                            previa para WhatsApp/Facebook.
//   /en/product/<name>/<id> La misma página en inglés, con el precio en dólares
//                            aproximados (tipo de cambio de js/config.js).
//   /sitemap.xml             Lista de páginas para Google en los dos idiomas,
//                            siempre al día con lo publicado desde el panel o la app.
//
// Lee solo productos publicados, con la clave pública "anon" (las reglas RLS de
// supabase/schema.sql ya limitan qué puede ver). Nunca uses aquí la service_role.

const SITIO = 'https://www.rjmimport.com';
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const CAMPOS = 'id,sku,nombre,nombre_en,categoria,marca,descripcion,descripcion_en,caracteristicas,caracteristicas_en,precio,moneda,precio_incluye_igv,foto_url,fotos_extra,video_url,destacado,actualizado_en';
const CACHE_SEG = 300;

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    if (request.method !== 'GET' && request.method !== 'HEAD') return env.ASSETS.fetch(request);
    try {
      if (url.pathname === '/sitemap.xml') return await conCache(request, ctx, () => sitemap(env));
      if (url.pathname.startsWith('/producto/')) return await conCache(request, ctx, () => paginaProducto(url, env, 'es'));
      if (url.pathname.startsWith('/en/product/')) return await conCache(request, ctx, () => paginaProducto(url, env, 'en'));
    } catch (err) {
      console.error(err);
      return errorTemporal(url.pathname.startsWith('/en/') ? 'en' : 'es');
    }
    return env.ASSETS.fetch(request);
  }
};

// ---------- Utilidades ----------
function slug(texto) {
  const s = String(texto || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase()
    .replace(/&/g, ' y ').replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 80).replace(/-+$/, '');
  return s || 'producto';
}
// Dirección de la página de un producto en cada idioma (igual que en js/sitio.js).
const rutaProducto = (p, lang = 'es') => lang === 'en'
  ? `/en/product/${slug(p.nombre_en || p.nombre)}/${p.id}`
  : `/producto/${slug(p.nombre)}/${p.id}`;
const texto = lang => (es, en) => (lang === 'en' ? en : es);
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const xml = v => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&apos;' }[c]));
function dinero(n, moneda) {
  const [ent, dec] = Number(n).toFixed(2).split('.');
  return (moneda === 'USD' ? 'US$ ' : 'S/ ') + ent.replace(/\B(?=(\d{3})+(?!\d))/g, ',') + '.' + dec;
}
function recortar(texto, max) {
  const t = String(texto || '').replace(/\s+/g, ' ').trim();
  if (t.length <= max) return t;
  const corte = t.slice(0, max - 1);
  return corte.slice(0, Math.max(corte.lastIndexOf(' '), max - 20)).replace(/[\s,.;:]+$/, '') + '…';
}
// Tipo de cambio, precio de exportación y nombres de categorías en inglés: se leen
// de js/config.js y js/categorias.js (los mismos que usa la tienda) y se guardan
// 5 minutos. Si no se pueden leer, la página en inglés muestra "Price on request".
let ajustesCache = null, ajustesHasta = 0;
async function ajustes(env) {
  if (ajustesCache && Date.now() < ajustesHasta) return ajustesCache;
  const leer = async ruta => {
    try { const r = await env.ASSETS.fetch(new Request(SITIO + ruta)); return r.ok ? await r.text() : ''; } catch (_) { return ''; }
  };
  const [config, cats] = await Promise.all([leer('/js/config.js'), leer('/js/categorias.js')]);
  const tc = Number((config.match(/TIPO_CAMBIO:\s*([\d.]+)/) || [])[1]);
  const bloque = (cats.split('RJM_CATEGORIAS_EN')[1] || '');
  const catEn = {};
  for (const m of bloque.matchAll(/'([^'\n]+)':\s*'([^'\n]+)'/g)) catEn[m[1]] = m[2];
  ajustesCache = { tc: tc > 0 ? tc : null, sinIgv: !/EXPORT_SIN_IGV:\s*false/.test(config), catEn };
  ajustesHasta = Date.now() + 5 * 60 * 1000;
  return ajustesCache;
}
// Precio para el cliente extranjero: sin IGV (la exportación no está afecta) y en dólares.
function precioExport(p, aj) {
  if (p.precio == null) return null;
  let soles = Number(p.precio);
  if (aj.sinIgv && p.precio_incluye_igv !== false) soles /= 1.18;
  if (p.moneda === 'USD') return { usd: Math.round(soles * 100) / 100, soles: null };
  if (!aj.tc) return null;
  return { usd: Math.round(soles / aj.tc * 100) / 100, soles: Math.round(soles * 100) / 100 };
}

// JSON dentro de <script>: evita que un texto cierre la etiqueta.
const jsonLd = obj => JSON.stringify(obj).replace(/</g, '\\u003c');

// Todas las fotos del producto: la principal y las extra (máx. 4).
const fotosDe = p => [p.foto_url, ...(Array.isArray(p.fotos_extra) ? p.fotos_extra.map(f => f && f.url) : [])]
  .filter(u => typeof u === 'string' && u.startsWith('https://')).slice(0, 4);

// Enlace de video de YouTube, TikTok o Facebook. Igual que RJM.video() en js/comun.js.
function videoDe(url) {
  let u; try { u = new URL(String(url || '').trim()); } catch (_) { return null; }
  if (u.protocol !== 'https:') return null;
  const h = u.hostname.toLowerCase().replace(/^(www|m|web)\./, '');
  if (h === 'youtu.be' || h === 'youtube.com' || h === 'music.youtube.com') {
    const id = h === 'youtu.be' ? u.pathname.slice(1).split('/')[0]
      : u.searchParams.get('v') || (u.pathname.match(/^\/(?:shorts|embed|live)\/([\w-]{11})/) || [])[1];
    if (!/^[\w-]{11}$/.test(id || '')) return null;
    return { red: 'YouTube', embed: `https://www.youtube-nocookie.com/embed/${id}`, enlace: `https://www.youtube.com/watch?v=${id}`, vertical: u.pathname.startsWith('/shorts/') };
  }
  if (h === 'tiktok.com' || h === 'vm.tiktok.com' || h === 'vt.tiktok.com') {
    const m = u.pathname.match(/\/video\/(\d{8,25})/);
    return { red: 'TikTok', embed: m ? `https://www.tiktok.com/embed/v2/${m[1]}` : null, enlace: u.href, vertical: true };
  }
  if (h === 'facebook.com' || h === 'fb.watch') {
    const largo = h === 'facebook.com' && /\/(videos|reel|watch)\b|[?&]v=\d/.test(u.pathname + u.search);
    return { red: 'Facebook', embed: largo ? `https://www.facebook.com/plugins/video.php?href=${encodeURIComponent(u.href)}&show_text=false` : null, enlace: u.href, vertical: /\/reel\b/.test(u.pathname) };
  }
  return null;
}

async function supabase(env, consulta) {
  const r = await fetch(`${env.SUPABASE_URL}/rest/v1/${consulta}`, {
    headers: { apikey: env.SUPABASE_ANON_KEY, Authorization: `Bearer ${env.SUPABASE_ANON_KEY}`, Accept: 'application/json' }
  });
  if (!r.ok) throw new Error(`Supabase respondió ${r.status} a ${consulta.split('?')[0]}`);
  return r.json();
}

async function conCache(request, ctx, generar) {
  const cache = typeof caches !== 'undefined' ? caches.default : null;
  const clave = new Request(new URL(request.url).toString(), { method: 'GET' });
  const guardada = cache && await cache.match(clave);
  if (guardada) return request.method === 'HEAD' ? new Response(null, guardada) : guardada;
  const resp = await generar();
  if (cache && resp.status === 200) ctx.waitUntil(cache.put(clave, resp.clone()));
  return request.method === 'HEAD' ? new Response(null, resp) : resp;
}

const cabeceras = tipo => ({
  'Content-Type': tipo,
  'Cache-Control': `public, max-age=${CACHE_SEG}`,
  'X-Content-Type-Options': 'nosniff',
  'Referrer-Policy': 'strict-origin-when-cross-origin'
});

function errorTemporal(lang = 'es') {
  const t = texto(lang), inicio = lang === 'en' ? '/en/' : '/';
  return new Response(pagina({
    lang, titulo: t('Volvemos en un momento | RJM Import-Export', 'Back in a moment | RJM Import-Export'), descripcion: '', canonica: SITIO + inicio, robots: 'noindex',
    cuerpo: `<main class="aviso"><h1>${t('No pudimos cargar este producto', "We couldn't load this product")}</h1><p>${t('Intenta de nuevo en unos segundos o mira el catálogo completo.', 'Please try again in a few seconds or browse the full catalog.')}</p><a class="btn btn-naranja" href="${inicio}#catalogo">${t('Ver el catálogo', 'Browse the catalog')}</a></main>`
  }), { status: 503, headers: { ...cabeceras('text/html; charset=utf-8'), 'Cache-Control': 'no-store', 'Retry-After': '60' } });
}

// ---------- /sitemap.xml ----------
async function sitemap(env) {
  const productos = await supabase(env, `productos?select=id,nombre,nombre_en,foto_url,fotos_extra,actualizado_en&publicado=eq.true&order=actualizado_en.desc&limit=5000`);
  const ultima = productos[0] ? productos[0].actualizado_en.slice(0, 10) : null;
  // Cada página va en los dos idiomas y se enlazan entre sí (hreflang), para que
  // Google muestre la versión en inglés fuera de los países de habla hispana.
  const par = (es, en) => ({ es: SITIO + es, en: SITIO + en });
  const urls = [
    { alt: par('/', '/en/'), lastmod: ultima },
    ...productos.map(p => ({ alt: par(rutaProducto(p, 'es'), rutaProducto(p, 'en')), lastmod: String(p.actualizado_en || '').slice(0, 10) || null, fotos: fotosDe(p) }))
  ];
  const alternos = alt => `<xhtml:link rel="alternate" hreflang="es" href="${xml(alt.es)}"/><xhtml:link rel="alternate" hreflang="en" href="${xml(alt.en)}"/><xhtml:link rel="alternate" hreflang="x-default" href="${xml(alt.en)}"/>`;
  const entrada = (loc, u) => `  <url><loc>${xml(loc)}</loc>${u.lastmod ? `<lastmod>${u.lastmod}</lastmod>` : ''}${alternos(u.alt)}`
    + (u.fotos || []).map(f => `<image:image><image:loc>${xml(f)}</image:loc></image:image>`).join('') + '</url>';
  // Las fotos de cada producto van como <image:image>, para que Google Imágenes las encuentre.
  const cuerpo = '<?xml version="1.0" encoding="UTF-8"?>\n'
    + '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
    + urls.flatMap(u => [entrada(u.alt.es, u), entrada(u.alt.en, u)]).join('\n')
    + `\n  <url><loc>${SITIO}/libro-reclamaciones.html</loc></url>`
    + '\n</urlset>\n';
  return new Response(cuerpo, { headers: cabeceras('application/xml; charset=utf-8') });
}

// ---------- /producto/<nombre>/<id> ----------
// Ancho y alto de la foto principal, para og:image:width/height. Facebook pide
// esos datos para mostrar la foto la primera vez que se comparte el enlace.
// Lee solo los primeros 64 KB del archivo (JPEG o PNG); si falla, no los pone.
async function tamanoImagen(url) {
  const corte = new AbortController(), t = setTimeout(() => corte.abort(), 3000);
  try {
    const r = await fetch(url, { headers: { Range: 'bytes=0-65535' }, signal: corte.signal });
    if (!r.ok || !r.body) return null;
    const lector = r.body.getReader(), partes = []; let total = 0;
    while (total < 65536) { const { done, value } = await lector.read(); if (done) break; partes.push(value); total += value.length; }
    lector.cancel().catch(() => {});
    const b = new Uint8Array(total); let o = 0; partes.forEach(x => { b.set(x, o); o += x.length; });
    return medidas(b);
  } catch (_) { return null; } finally { clearTimeout(t); }
}
function medidas(b) {
  if (b[0] === 0x89 && b[1] === 0x50 && b[2] === 0x4e && b[3] === 0x47 && b.length > 24) {
    const v = new DataView(b.buffer); return { ancho: v.getUint32(16), alto: v.getUint32(20), tipo: 'image/png' };
  }
  if (b[0] !== 0xff || b[1] !== 0xd8) return null;
  let i = 2;
  while (i + 9 < b.length) {
    if (b[i] !== 0xff) { i++; continue; }
    const m = b[i + 1], largo = (b[i + 2] << 8) | b[i + 3];
    if (m >= 0xc0 && m <= 0xcf && ![0xc4, 0xc8, 0xcc].includes(m)) {
      return { alto: (b[i + 5] << 8) | b[i + 6], ancho: (b[i + 7] << 8) | b[i + 8], tipo: 'image/jpeg' };
    }
    if (m === 0xd8 || m === 0x01 || (m >= 0xd0 && m <= 0xd7)) { i += 2; continue; }
    i += 2 + largo;
  }
  return null;
}

async function paginaProducto(url, env, lang) {
  const partes = url.pathname.split('/').filter(Boolean); // ['producto', nombre?, id] o ['en', 'product', nombre?, id]
  const id = partes[partes.length - 1];
  if (!UUID.test(id) || partes.length > (lang === 'en' ? 4 : 3)) return noEncontrado(lang);

  const [p] = await supabase(env, `productos?select=${CAMPOS}&id=eq.${id}&publicado=eq.true&limit=1`);
  if (!p) return noEncontrado(lang);

  // Una sola dirección por producto e idioma: si el nombre cambió, redirige a la nueva.
  const canonica = rutaProducto(p, lang);
  if (url.pathname !== canonica) return Response.redirect(SITIO + canonica, 301);

  const principal = fotosDe(p)[0];
  const [relacionados, dim, aj] = await Promise.all([
    supabase(env,
      `productos?select=id,nombre,nombre_en,marca,precio,moneda,precio_incluye_igv,foto_url&publicado=eq.true&categoria=eq.${encodeURIComponent(p.categoria)}&id=neq.${p.id}&order=destacado.desc,orden.asc,nombre.asc&limit=4`
    ).catch(() => []),
    principal ? tamanoImagen(principal) : null,
    lang === 'en' ? ajustes(env) : null
  ]);

  return new Response(htmlProducto(p, relacionados, env, dim, lang, aj), { headers: cabeceras('text/html; charset=utf-8') });
}

function noEncontrado(lang = 'es') {
  const t = texto(lang), inicio = lang === 'en' ? '/en/' : '/';
  return new Response(pagina({
    lang, titulo: t('Producto no disponible | RJM Import-Export', 'Product not available | RJM Import-Export'), descripcion: '', canonica: SITIO + inicio, robots: 'noindex',
    cuerpo: `<main class="aviso"><h1>${t('Este producto ya no está disponible', 'This product is no longer available')}</h1><p>${t('Puede que lo hayamos retirado del catálogo. Mira lo que tenemos ahora o escríbenos por WhatsApp.', 'It may have been removed from the catalog. Browse what we have now or message us on WhatsApp.')}</p><a class="btn btn-naranja" href="${inicio}#catalogo">${t('Ver el catálogo', 'Browse the catalog')}</a></main>`
  }), { status: 404, headers: { ...cabeceras('text/html; charset=utf-8'), 'Cache-Control': 'public, max-age=60' } });
}

function htmlProducto(p, relacionados, env, dim, lang = 'es', aj = null) {
  const t = texto(lang), en = lang === 'en';
  const WA = (env && env.WHATSAPP) || '51956543522';
  const url = SITIO + rutaProducto(p, lang);
  const urlEs = SITIO + rutaProducto(p, 'es'), urlEn = SITIO + rutaProducto(p, 'en');
  const inicio = en ? '/en/' : '/';
  const cat = c => (en && aj && aj.catEn[c]) || c || '';
  const nombre = (en && p.nombre_en) || p.nombre;
  const desc = (en && p.descripcion_en) || p.descripcion;
  const carac = ((en && Array.isArray(p.caracteristicas_en) && p.caracteristicas_en.length ? p.caracteristicas_en : p.caracteristicas) || []).filter(Boolean);

  // Precio: en español, el de la lista (con IGV); en inglés, el de exportación en dólares.
  const exp = en ? precioExport(p, aj || {}) : null;
  const conPrecio = en ? !!exp : p.precio != null;
  const precioTxt = !conPrecio ? t('Precio a consultar', 'Price on request') : en ? dinero(exp.usd, 'USD') : dinero(p.precio, p.moneda);
  const igvTxt = !conPrecio ? '' : en ? (exp.soles != null ? `approx. · S/ ${dinero(exp.soles, 'PEN').slice(3)}` : '') : (p.precio_incluye_igv === false ? '+ IGV' : 'IGV incluido');
  const titulo = recortar(`${nombre}${p.marca && !nombre.toLowerCase().includes(p.marca.toLowerCase()) ? ' ' + p.marca : ''}`, 58) + ' | RJM';
  const descripcion = en
    ? recortar(desc
      ? `${desc} ${conPrecio ? precioTxt + ' approx.' : ''} Worldwide shipping from Peru.`
      : `Buy ${nombre}${p.marca ? ' by ' + p.marca : ''} from RJM Import-Export${conPrecio ? ' for about ' + precioTxt : ''}. ${cat(p.categoria)}. Worldwide shipping from Peru.`, 158)
    : recortar(desc
      ? `${desc} ${conPrecio ? precioTxt + ' ' + igvTxt + '.' : ''} Envíos a todo el Perú.`
      : `Compra ${nombre}${p.marca ? ' de ' + p.marca : ''} en RJM Import-Export${conPrecio ? ' a ' + precioTxt + ' (' + igvTxt + ')' : ''}. ${p.categoria}. Envíos a todo el Perú por agencia Shalom.`, 158);

  let msj;
  if (en) {
    msj = `Hello RJM! I'm interested in this product:\n\n*${nombre}*`;
    if (p.sku) msj += `\nCode: ${p.sku}`;
    if (conPrecio) msj += `\nPrice: ${precioTxt} approx.${exp.soles != null ? ` (S/ ${exp.soles.toFixed(2)})` : ''}`;
    msj += `\n\nProduct page: ${url}\n\nIs it available, and how much is shipping to my country?`;
  } else {
    msj = `Hola RJM! Quiero comprar este producto:\n\n*${nombre}*`;
    if (p.sku) msj += `\nCódigo: ${p.sku}`;
    if (conPrecio) msj += `\nPrecio: ${precioTxt}${p.precio_incluye_igv === false ? '' : ' (IGV incluido)'}`;
    msj += `\n\nVer producto: ${url}\n\n¿Tienen disponibilidad?`;
  }
  const wa = `https://wa.me/${WA}?text=${encodeURIComponent(msj)}`;

  const fotos = fotosDe(p), video = p.video_url ? videoDe(p.video_url) : null;

  // Datos para Google (schema.org). Solo lo que consta en el catálogo:
  // no se declara stock ni estado porque el catálogo no los registra.
  // Sin precio no se envía Product: Google lo exige (offers) y marcaría error.
  // En inglés el precio declarado es el de exportación en soles, el mismo que se ve en la página.
  const oferta = en
    ? (exp && (exp.soles != null ? { price: exp.soles.toFixed(2), priceCurrency: 'PEN' } : { price: exp.usd.toFixed(2), priceCurrency: 'USD' }))
    : { price: Number(p.precio).toFixed(2), priceCurrency: p.moneda === 'USD' ? 'USD' : 'PEN' };
  const producto = {
    '@context': 'https://schema.org', '@type': 'Product',
    name: nombre, url, category: cat(p.categoria),
    ...(fotos.length && { image: fotos }),
    ...(desc && { description: desc }),
    ...(p.sku && { sku: p.sku }),
    ...(p.marca && { brand: { '@type': 'Brand', name: p.marca } }),
    ...(conPrecio && {
      offers: { '@type': 'Offer', url, ...oferta, seller: { '@type': 'Organization', name: 'RJM Import-Export EIRL' } }
    })
  };
  const migas = {
    '@context': 'https://schema.org', '@type': 'BreadcrumbList',
    itemListElement: [
      { '@type': 'ListItem', position: 1, name: t('Tienda', 'Shop'), item: SITIO + inicio },
      { '@type': 'ListItem', position: 2, name: nombre, item: url }
    ]
  };

  const foto = fotos.length
    ? `<img id="fotoPrincipal" src="${esc(fotos[0])}" alt="${esc(nombre)}" width="800" height="800" fetchpriority="high"/>`
    : `<div class="sinfoto">${esc(cat(p.categoria) || 'RJM Import-Export')}</div>`;

  const precioDe = r => {
    if (!en) return r.precio != null ? dinero(r.precio, r.moneda) : 'Precio a consultar';
    const x = precioExport(r, aj || {});
    return x ? dinero(x.usd, 'USD') : 'Price on request';
  };
  const otros = relacionados && relacionados.length ? `
    <section class="otros" aria-labelledby="tOtros">
      <h2 id="tOtros">${t('Más en', 'More in')} ${esc(cat(p.categoria))}</h2>
      <ul>${relacionados.map(r => `
        <li><a href="${esc(rutaProducto(r, lang))}">
          <span class="o-img">${r.foto_url ? `<img src="${esc(r.foto_url)}" alt="" width="300" height="300" loading="lazy"/>` : `<span class="o-sin" aria-hidden="true">RJM</span>`}</span>
          <span class="o-marca">${esc(r.marca || '')}</span>
          <b>${esc((en && r.nombre_en) || r.nombre)}</b>
          <span class="o-precio">${precioDe(r)}</span>
        </a></li>`).join('')}
      </ul>
    </section>` : '';

  const cuerpo = `
  <main class="cont">
    <nav class="migas" aria-label="${t('Ruta', 'Breadcrumb')}"><a href="${inicio}">${t('Tienda', 'Shop')}</a><span aria-hidden="true">›</span><a href="${inicio}#catalogo">${esc(cat(p.categoria))}</a></nav>
    <article class="prod">
      <div class="prod-media">
        <div class="prod-img">${foto}</div>
        ${fotos.length > 1 ? `<ul class="minis" aria-label="${t('Fotos del producto', 'Product photos')}">${fotos.map((f, i) => `
          <li><a href="${esc(f)}" data-foto="${esc(f)}" aria-label="${t(`Ver foto ${i + 1} de ${fotos.length}`, `View photo ${i + 1} of ${fotos.length}`)}"${i ? '' : ' aria-current="true"'}><img src="${esc(f)}" alt="" width="120" height="120" loading="lazy"/></a></li>`).join('')}
        </ul>` : ''}
        ${video ? (video.embed ? `<div class="video${video.vertical ? ' vertical' : ''}"><iframe src="${esc(video.embed)}" title="${t('Video de', 'Video of')} ${esc(nombre)} ${t('en', 'on')} ${esc(video.red)}" loading="lazy"
          allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe></div>`
          : `<a class="btn btn-video" href="${esc(video.enlace)}" target="_blank" rel="noopener">${t('Ver el video en', 'Watch the video on')} ${esc(video.red)}</a>`) : ''}
      </div>
      <div class="prod-info">
        ${p.marca ? `<p class="marca">${esc(p.marca)}</p>` : ''}
        <h1>${esc(nombre)}</h1>
        ${p.sku ? `<p class="meta">${t('Código', 'Code')}: <b>${esc(p.sku)}</b></p>` : ''}
        <p class="precio${conPrecio ? '' : ' consultar'}">${esc(precioTxt)}${igvTxt ? ` <small>${esc(igvTxt)}</small>` : ''}</p>
        <div class="acciones">
          <a class="btn btn-naranja" href="${inicio}#producto=${esc(p.id)}">${t('Agregar al carrito', 'Add to cart')}</a>
          <a class="btn btn-wa" href="${esc(wa)}" target="_blank" rel="noopener">${t('Pedir por WhatsApp', 'Order on WhatsApp')}</a>
        </div>
        <ul class="sellos">
          ${en ? `<li><b>Worldwide shipping</b> from Peru, cost quoted for your country</li>
          <li><b>Export price</b> without Peruvian sales tax (IGV); the exact amount is confirmed in your quote</li>
          <li><b>Registered company</b> · Peru tax ID (RUC) 20610045171</li>`
          : `<li><b>Envíos a todo el Perú</b> por agencia Shalom</li>
          <li><b>Empresa formal</b> · RUC 20610045171</li>`}
        </ul>
        ${desc ? `<h2>${t('Descripción', 'Description')}</h2><p class="desc">${esc(desc)}</p>` : ''}
        ${carac.length ? `<h2>${t('Características', 'Features')}</h2><ul class="carac">${carac.map(c => `<li>${esc(c)}</li>`).join('')}</ul>` : ''}
      </div>
    </article>
    ${otros}
  </main>`;

  return pagina({
    lang, titulo, descripcion, canonica: url, robots: 'index, follow', alternos: { es: urlEs, en: urlEn },
    // Facebook y WhatsApp no muestran el precio por su cuenta: va en el título y al
    // inicio de la descripción de la vista previa.
    og: {
      tipo: 'product', imagen: fotos[0], dim: fotos[0] ? dim : { ancho: 1200, alto: 630, tipo: 'image/jpeg' }, alt: nombre,
      titulo: conPrecio ? `${nombre} · ${precioTxt}${en ? ' approx.' : ''}` : nombre,
      descripcion: en
        ? recortar(`${conPrecio ? `${precioTxt} approx. ` : 'Price on request. '}${desc ? desc + ' ' : ''}Worldwide shipping from Peru.`, 200)
        : recortar(`${conPrecio ? `${precioTxt} (${igvTxt}). ` : 'Precio a consultar. '}${desc ? desc + ' ' : ''}Envíos a todo el Perú por agencia Shalom.`, 200),
      precio: conPrecio ? oferta.price : null, moneda: conPrecio ? oferta.priceCurrency : null
    },
    jsonld: conPrecio ? [producto, migas] : [migas], cuerpo,
    script: fotos.length > 1 ? GALERIA_JS : ''
  });
}

// ---------- Plantilla común ----------
// Miniaturas: cambian la foto principal sin salir de la página (sin JS, abren la foto).
const GALERIA_JS = `document.querySelectorAll('[data-foto]').forEach(function(a){a.addEventListener('click',function(e){
var f=document.getElementById('fotoPrincipal');if(!f)return;e.preventDefault();f.src=a.dataset.foto;
document.querySelectorAll('[data-foto]').forEach(function(b){b.removeAttribute('aria-current')});a.setAttribute('aria-current','true');});});`;

function pagina({ lang = 'es', titulo, descripcion, canonica, robots, og, alternos, jsonld = [], cuerpo, script = '' }) {
  const t = texto(lang), inicio = lang === 'en' ? '/en/' : '/';
  const ogTags = og ? `
<meta property="og:type" content="${og.tipo}"/>
<meta property="og:locale" content="${lang === 'en' ? 'en_US' : 'es_PE'}"/>
<meta property="og:site_name" content="RJM Import-Export"/>
<meta property="og:title" content="${esc(og.titulo)}"/>
<meta property="og:description" content="${esc(og.descripcion || descripcion)}"/>
<meta property="og:url" content="${esc(canonica)}"/>
<meta property="og:image" content="${esc(og.imagen || SITIO + '/img/og-rjm.jpg')}"/>
${og.dim && og.dim.ancho && og.dim.alto ? `<meta property="og:image:width" content="${og.dim.ancho}"/>\n<meta property="og:image:height" content="${og.dim.alto}"/>\n<meta property="og:image:type" content="${og.dim.tipo}"/>` : ''}
${og.alt ? `<meta property="og:image:alt" content="${esc(og.alt)}"/>` : ''}
${og.precio ? `<meta property="product:price:amount" content="${og.precio}"/>\n<meta property="product:price:currency" content="${og.moneda}"/>` : ''}
<meta name="twitter:card" content="${og.imagen ? 'summary_large_image' : 'summary'}"/>` : '';
  return `<!DOCTYPE html>
<html lang="${lang === 'en' ? 'en' : 'es-PE'}">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover"/>
<title>${esc(titulo)}</title>
${descripcion ? `<meta name="description" content="${esc(descripcion)}"/>` : ''}
<meta name="robots" content="${robots}"/>
<link rel="canonical" href="${esc(canonica)}"/>
${alternos ? `<link rel="alternate" hreflang="es" href="${esc(alternos.es)}"/>\n<link rel="alternate" hreflang="en" href="${esc(alternos.en)}"/>\n<link rel="alternate" hreflang="x-default" href="${esc(alternos.en)}"/>` : ''}
<meta name="theme-color" content="#0b2545"/>
<link rel="icon" type="image/png" sizes="32x32" href="/img/favicon-32.png"/>
<link rel="apple-touch-icon" href="/img/apple-touch-icon.png"/>${ogTags}
${jsonld.map(o => `<script type="application/ld+json">${jsonLd(o)}</script>`).join('\n')}
<link rel="stylesheet" href="/css/fuentes.css"/>
<style>${CSS}</style>
</head>
<body>
<header class="cab"><div class="cab-in">
  <a class="logo" href="${inicio}"><img src="/img/logo-96.png" alt="" width="40" height="40"/><span>RJM<b>Import-Export</b></span></a>
  <div class="cab-der">
    ${alternos ? (lang === 'en'
      ? `<a class="idioma" href="${esc(alternos.es)}" hreflang="es" lang="es">Español</a>`
      : `<a class="idioma" href="${esc(alternos.en)}" hreflang="en" lang="en">English</a>`) : ''}
    <a class="volver" href="${inicio}#catalogo"><span class="solo-pc">${t('Ver todo el catálogo', 'See full catalog')}</span><span class="solo-movil">${t('Catálogo', 'Catalog')}</span></a>
  </div>
</div></header>
${cuerpo}
${script ? `<script>${script}</script>` : ''}
<footer class="pie"><div class="pie-in">
  <span>© RJM Import-Export E.I.R.L. · RUC 20610045171 · Huamanga, Ayacucho${lang === 'en' ? ', Peru' : ''}</span>
  <a href="/libro-reclamaciones.html"${lang === 'en' ? ' hreflang="es"' : ''}>${t('Libro de Reclamaciones', 'Complaints book (Peru)')}</a>
</div></footer>
</body>
</html>`;
}

const CSS = `
:root{--fondo:#f4f5f7;--blanco:#fff;--tinta:#0f172a;--tinta-2:#334155;--tenue:#566173;--linea:#e3e7ee;--marino:#0b2545;--naranja-txt:#c2410c;--verde:#15803d;
--grad:linear-gradient(135deg,#e2560b 0%,#f59e0b 60%,#fbbf24 100%);--sobre-naranja:#1c0d02;--r:12px;--r-l:16px;
--f-tit:'Plus Jakarta Sans',ui-sans-serif,system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;--f-txt:'Inter',ui-sans-serif,system-ui,-apple-system,'Segoe UI',Roboto,sans-serif}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--fondo);color:var(--tinta);font:16px/1.6 var(--f-txt)}
a{color:inherit}img{max-width:100%;height:auto;display:block}
h1,h2{font-family:var(--f-tit);line-height:1.2;text-wrap:balance}
.cab{background:var(--marino);color:#fff}.cab-in,.pie-in,.cont{max-width:1180px;margin:0 auto;padding:0 16px}
.cab-in{display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:64px}
.logo{display:flex;align-items:center;gap:10px;text-decoration:none;font:800 18px var(--f-tit)}.logo b{font-weight:600;margin-left:4px;opacity:.85}
.volver{white-space:nowrap;font-size:14px;font-weight:600;text-decoration:none;border:1px solid rgba(255,255,255,.35);border-radius:999px;padding:8px 14px}
.volver:hover{background:rgba(255,255,255,.1)}
.cab-der{display:flex;align-items:center;gap:12px}
.idioma{font-size:14px;font-weight:700;color:#fff;text-underline-offset:3px;min-height:44px;display:inline-flex;align-items:center}.solo-movil{display:none}
@media(max-width:479px){.solo-pc{display:none}.solo-movil{display:inline}.logo{font-size:16px}}
.migas{display:flex;gap:8px;flex-wrap:wrap;font-size:14px;color:var(--tenue);margin:20px 0}.migas a{text-decoration:none}.migas a:hover{text-decoration:underline}
.prod{display:grid;gap:24px;background:var(--blanco);border:1px solid var(--linea);border-radius:var(--r-l);padding:16px}
@media(min-width:820px){.prod{grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:40px;padding:28px}}
.prod-img{border-radius:var(--r);overflow:hidden;background:#fff;border:1px solid var(--linea);aspect-ratio:1;display:grid;place-items:center}
.prod-img img{width:100%;height:100%;object-fit:contain}
.prod-media{display:grid;gap:12px;align-content:start;min-width:0}
.minis{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
.minis a{display:block;aspect-ratio:1;border-radius:10px;overflow:hidden;border:2px solid var(--linea);background:#fff}
.minis a[aria-current="true"]{border-color:#ea580c}
.minis img{width:100%;height:100%;object-fit:cover}
.video{position:relative;aspect-ratio:16/9;border-radius:var(--r);overflow:hidden;background:#000}
.video.vertical{aspect-ratio:9/16;justify-self:center;width:min(100%,300px)}
.video iframe{position:absolute;inset:0;width:100%;height:100%;border:0}
.btn-video{background:#0b2545;color:#fff;flex:none}
.sinfoto{font:700 18px var(--f-tit);color:var(--tenue);padding:24px;text-align:center}
.marca{margin:0;font-size:13px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--naranja-txt)}
.prod-info h1{font-size:clamp(24px,4vw,34px);margin:6px 0 8px}
.meta{margin:0 0 8px;color:var(--tenue);font-size:14px}
.precio{font:800 30px var(--f-tit);margin:12px 0;font-variant-numeric:tabular-nums}.precio small{font:600 14px var(--f-txt);color:var(--verde)}
.precio.consultar{font-size:22px;color:var(--tinta-2)}
.acciones{display:flex;flex-wrap:wrap;gap:10px;margin:18px 0}
.btn{display:inline-flex;align-items:center;justify-content:center;min-height:48px;padding:0 22px;border-radius:999px;font-weight:700;text-decoration:none;flex:1 1 200px}
.btn-naranja{background:var(--grad);color:var(--sobre-naranja)}.btn-wa{background:#15803d;color:#fff}
.btn:hover{filter:brightness(.96)}.btn:focus-visible,a:focus-visible{outline:3px solid #1d4ed8;outline-offset:2px}
.sellos{list-style:none;padding:12px 14px;margin:0 0 8px;background:var(--fondo);border-radius:var(--r);font-size:14px;color:var(--tinta-2);display:grid;gap:4px}
.prod-info h2{font-size:18px;margin:22px 0 6px}.desc{margin:0;white-space:pre-line;color:var(--tinta-2)}
.carac{margin:0;padding-left:20px;color:var(--tinta-2)}.carac li{margin:4px 0}
.otros{margin:32px 0}.otros h2{font-size:22px}
.otros ul{list-style:none;padding:0;margin:0;display:grid;gap:12px;grid-template-columns:repeat(auto-fill,minmax(160px,1fr))}
.otros a{display:flex;flex-direction:column;gap:4px;height:100%;background:var(--blanco);border:1px solid var(--linea);border-radius:var(--r);padding:10px;text-decoration:none}
.otros a:hover{border-color:#cfd6e1;box-shadow:0 10px 24px -8px rgba(15,23,42,.16)}
.o-sin{font:800 22px var(--f-tit);color:var(--tenue)}
.o-img{aspect-ratio:1;display:grid;place-items:center;background:var(--fondo);border-radius:8px;overflow:hidden}.o-img img{width:100%;height:100%;object-fit:contain}
.o-marca{font-size:12px;color:var(--tenue)}.otros b{font-size:14px;line-height:1.35}.o-precio{font-weight:700;font-variant-numeric:tabular-nums}
.aviso{max-width:640px;margin:48px auto;padding:0 16px;text-align:center}.aviso .btn{display:inline-flex;flex:none}
.pie{border-top:1px solid var(--linea);background:var(--blanco);margin-top:40px}
.pie-in{display:flex;flex-wrap:wrap;gap:8px 20px;justify-content:space-between;padding-top:18px;padding-bottom:18px;font-size:14px;color:var(--tenue)}
`;
