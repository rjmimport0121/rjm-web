#!/usr/bin/env python3
"""Genera en/index.html (tienda en inglés) a partir de index.html.

Uso (desde la carpeta del repositorio):  python3 scripts/generar-en.py

Cada vez que cambies un texto de index.html, vuelve a ejecutarlo. Si un texto en
español ya no está tal cual, el script se detiene y dice cuál: actualiza aquí
su traducción. Así la página en inglés nunca queda con frases sin traducir.
Los textos que dibuja JavaScript se traducen en js/sitio.js y js/carrito.js con
RJM.t('español', 'English').
"""
import pathlib
import re
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
ORIGEN = RAIZ / 'index.html'
DESTINO = RAIZ / 'en' / 'index.html'

WA = 'https://wa.me/51956543522'


def wa(texto):
    from urllib.parse import quote
    return f'{WA}?text={quote(texto, safe="")}'


WA_HOLA = wa("Hello RJM! I'm interested in your products.")

# (texto en español, texto en inglés). Cada texto debe aparecer en index.html.
# Un número al final indica cuántas veces aparece (por defecto, 1).
TEXTOS = [
    # ---------- Cabecera del documento ----------
    ('<html lang="es">', '<html lang="en">'),
    ('<meta name="description" content="Tienda de accesorios para guitarra, componentes electrónicos y materiales de luthiería. Marcas RMC, L.R. Baggs, Graph Tech, Artec y más. Precios con IGV incluido, pedidos por WhatsApp y envíos a todo el Perú."/>',
     '<meta name="description" content="Guitar accessories, preamps, pickups and luthier supplies from Peru. Brands such as RMC, L.R. Baggs, Graph Tech, Go Acoustic Audio and our own Neurasonic and RJM Preamp. International orders via WhatsApp, worldwide shipping."/>'),
    ('<title>RJM Import-Export | Tienda de accesorios para guitarra, electrónica y luthiería</title>',
     '<title>RJM Import-Export | Guitar electronics, accessories and luthier supplies</title>'),
    ('<link rel="canonical" href="https://www.rjmimport.com/"/>', '<link rel="canonical" href="https://www.rjmimport.com/en/"/>'),
    ('<meta property="og:locale" content="es_PE"/>', '<meta property="og:locale" content="en_US"/>\n<meta property="og:locale:alternate" content="es_PE"/>'),
    ('<meta property="og:title" content="RJM Import-Export | Tienda para guitarristas y luthiers"/>',
     '<meta property="og:title" content="RJM Import-Export | Guitar electronics and luthier supplies"/>'),
    ('<meta property="og:description" content="Accesorios para guitarra, componentes electrónicos y materiales de luthiería. Precios con IGV incluido, pedidos por WhatsApp y envíos a todo el Perú."/>',
     '<meta property="og:description" content="Guitar preamps, pickups, accessories and luthier supplies from Peru. Order on WhatsApp, worldwide shipping."/>'),
    ('<meta property="og:url" content="https://www.rjmimport.com/"/>', '<meta property="og:url" content="https://www.rjmimport.com/en/"/>'),
    ('<!-- Vista previa al compartir el enlace (WhatsApp, Facebook, etc.) -->', '<!-- Link preview (WhatsApp, Facebook, etc.) -->'),
    ('<!-- Datos de la empresa para Google -->', '<!-- Company data for Google -->'),
    ('"areaServed":"PE",', '"areaServed":"Worldwide",'),

    # ---------- Barra superior y cabecera ----------
    ('<a class="saltar" href="#catalogo">Saltar al catálogo</a>', '<a class="saltar" href="#catalogo">Skip to catalog</a>'),
    ('use href="#i-truck"/></svg>Envíos a todo el Perú</span>\n      <span class="anuncio-2">',
     'use href="#i-truck"/></svg>Worldwide shipping</span>\n      <span class="anuncio-2">'),
    ('<use href="#i-receipt"/></svg>Precios con IGV incluido</span>\n      <span class="anuncio-3">',
     '<use href="#i-receipt"/></svg>Export prices in US$</span>\n      <span class="anuncio-3">'),
    ('<use href="#i-clock"/></svg>Atención Lun–Sáb, 9:00–19:00</span>\n      <a class="anuncio-3"',
     '<use href="#i-clock"/></svg>Mon–Sat, 9 am–7 pm (Peru, UTC−5)</span>\n      <a class="anuncio-3"'),
    ('<use href="#i-book-open"/></svg>Libro de Reclamaciones</a>\n      <a class="anuncio-idioma" href="/en/" hreflang="en" lang="en"><svg class="ic" aria-hidden="true"><use href="#i-globe"/></svg>English</a>',
     '<use href="#i-book-open"/></svg>Complaints book (Peru)</a>\n      <a class="anuncio-idioma" href="/" hreflang="es" lang="es"><svg class="ic" aria-hidden="true"><use href="#i-globe"/></svg>Español</a>'),
    ('aria-label="Abrir menú y categorías"', 'aria-label="Open menu and categories"'),
    ('<a class="logo" href="#inicio" aria-label="RJM Import-Export, inicio">', '<a class="logo" href="#inicio" aria-label="RJM Import-Export, home">'),
    ('<label class="sr" for="buscar">Buscar productos</label>', '<label class="sr" for="buscar">Search products</label>'),
    ('placeholder="Buscar cuerdas, preamps, trastes, marcas…"', 'placeholder="Search preamps, pickups, fretwire, brands…"'),
    ('aria-label="Borrar búsqueda"', 'aria-label="Clear search"'),
    ('<span class="solo-pc">Buscar</span><span class="sr solo-movil">Buscar</span>', '<span class="solo-pc">Search</span><span class="sr solo-movil">Search</span>'),
    ('aria-label="Sugerencias de productos"', 'aria-label="Product suggestions"'),
    ('<a class="accion solo-pc" href="mayoristas.html"><svg class="ic" aria-hidden="true"><use href="#i-user-round"/></svg><span><small>Mayoristas</small>Ingresar</span></a>',
     '<a class="accion solo-pc" href="#mayoristas"><svg class="ic" aria-hidden="true"><use href="#i-store"/></svg><span><small>Dealers</small>Wholesale</span></a>'),
    ('<span><small>WhatsApp</small>956 543 522</span>', '<span><small>WhatsApp</small>+51 956 543 522</span>'),
    ('aria-label="Carrito, vacío"', 'aria-label="Cart, empty"'),
    ('<span class="solo-pc" aria-hidden="true"><small>Tu pedido</small>Carrito</span>', '<span class="solo-pc" aria-hidden="true"><small>Your order</small>Cart</span>'),
    ('<nav class="navegacion solo-pc" aria-label="Principal">', '<nav class="navegacion solo-pc" aria-label="Main">'),
    ('<use href="#i-layout-grid"/></svg>Categorías<svg', '<use href="#i-layout-grid"/></svg>Categories<svg'),
    ('<a href="#catalogo" data-linea="Accesorios para Guitarra">Accesorios para guitarra</a>\n      <a href="#catalogo" data-linea="Componentes Electrónicos">Electrónica</a>\n      <a href="#catalogo" data-linea="Materiales de Luthiería">Luthiería</a>\n      <a href="#marcas">Marcas</a>\n      <a href="#servicios">Servicios 3D</a>\n      <a href="#mayoristas">Compras por mayor</a>\n      <a href="#comprar">Cómo comprar</a>\n      <a href="#contacto">Contacto</a>',
     '<a href="#catalogo" data-linea="Accesorios para Guitarra">Guitar accessories</a>\n      <a href="#catalogo" data-linea="Componentes Electrónicos">Electronics</a>\n      <a href="#catalogo" data-linea="Materiales de Luthiería">Luthier supplies</a>\n      <a href="#marcas">Brands</a>\n      <a href="#servicios">Custom work</a>\n      <a href="#mayoristas">Dealers</a>\n      <a href="#comprar">How to order</a>\n      <a href="#contacto">Contact</a>'),

    # ---------- Portada ----------
    ('<span class="brilla">Tecnología al servicio del músico &amp; luthier</span>', '<span class="brilla">Technology for musicians &amp; luthiers</span>'),
    ('<h1 id="tPortada">Todo para tu guitarra, <span class="resalte">en un solo lugar</span></h1>',
     '<h1 id="tPortada">Guitar electronics &amp; parts, <span class="resalte">shipped worldwide</span></h1>'),
    ('<p class="banner-sub">Accesorios, electrónica y materiales de luthiería con precios con IGV incluido. Haz tu pedido por WhatsApp y te lo enviamos a todo el Perú.</p>',
     '<p class="banner-sub">Preamps, pickups, accessories and luthier supplies from Peru, including our own brands Neurasonic and RJM Preamp. Order on WhatsApp and we ship to your country.</p>'),
    ('<use href="#i-shopping-cart"/></svg>Comprar ahora</a>', '<use href="#i-shopping-cart"/></svg>Shop now</a>'),
    ('<use href="#i-whatsapp"/></svg>Pedir por WhatsApp</a>', '<use href="#i-whatsapp"/></svg>Order on WhatsApp</a>'),
    ('alt="Logo de RJM Import-Export"', 'alt="RJM Import-Export logo"'),
    ('<use href="#i-guitar"/></svg>Accesorios</a>', '<use href="#i-guitar"/></svg>Accessories</a>'),
    ('<use href="#i-cpu"/></svg>Electrónica</a>', '<use href="#i-cpu"/></svg>Electronics</a>'),
    ('<use href="#i-hammer"/></svg>Luthiería</a>', '<use href="#i-hammer"/></svg>Luthier</a>'),
    ('<b>¿Compras por mayor?</b>\n      <span>Precios por cantidad y proforma en PDF al instante.</span>\n      <span class="promo-cta">Ver beneficios',
     '<b>Dealer or distributor?</b>\n      <span>Volume pricing and quotes for stores and workshops worldwide.</span>\n      <span class="promo-cta">Learn more'),
    ('<b>Si no existe, lo fabricamos</b>\n      <span>Diseño 3D, CNC, impresión 3D y electrónica a medida.</span>\n      <span class="promo-cta">Ver servicios',
     '<b>If it doesn\'t exist, we make it</b>\n      <span>3D design, CNC, 3D printing and custom electronics.</span>\n      <span class="promo-cta">See services'),

    # ---------- Sellos y marcas ----------
    ('aria-label="Por qué comprar en RJM y marcas que distribuimos"', 'aria-label="Why buy from RJM and brands we carry"'),
    ('<span><b>Envíos a todo el Perú</b><small>Por agencia Shalom</small></span>', '<span><b>Worldwide shipping</b><small>Cost quoted for your country</small></span>'),
    ('<span><b>Precios con IGV incluido</b><small>En todos los productos publicados</small></span>', '<span><b>Export prices in US$</b><small>Approximate, no Peruvian sales tax</small></span>'),
    ('<span><b>Atención por WhatsApp</b><small>Lun–Sáb, 9:00–19:00</small></span>', '<span><b>WhatsApp &amp; email support</b><small>In English and Spanish</small></span>'),
    ('<span><b>Empresa formal</b><small>RUC 20610045171</small></span>', '<span><b>Registered company</b><small>Peru tax ID (RUC) 20610045171</small></span>'),
    ('<p class="carrusel-titulo" id="tCarrusel">Marcas que distribuimos</p>', '<p class="carrusel-titulo" id="tCarrusel">Brands we carry</p>'),
    ('aria-label="Pausar el carrusel de marcas"', 'aria-label="Pause the brand carousel"'),

    # ---------- Categorías, destacados y catálogo ----------
    ('<h2 id="tCategorias">Compra por categoría</h2>', '<h2 id="tCategorias">Shop by category</h2>'),
    ('<a class="ver-todo" href="#catalogo">Ver todo<svg', '<a class="ver-todo" href="#catalogo">See all<svg'),
    ('<h2 id="tDestacados">Destacados y novedades</h2>', '<h2 id="tDestacados">Featured &amp; new</h2>'),
    ('aria-label="Ver anteriores"', 'aria-label="Previous"'),
    ('aria-label="Ver siguientes"', 'aria-label="Next"'),
    ('<div><h2 id="tCatalogo">Todos los productos</h2><p>Precios en soles con IGV incluido.</p></div>',
     '<div><h2 id="tCatalogo">All products</h2><p>Approximate prices in US dollars, without Peruvian sales tax (IGV). Shipping is quoted for your country.</p></div>'),
    ('<h3 class="f-titulo" id="tfLinea">Categoría</h3>', '<h3 class="f-titulo" id="tfLinea">Category</h3>'),
    ('<h3 class="f-titulo" id="tfSub">Subcategoría</h3>', '<h3 class="f-titulo" id="tfSub">Subcategory</h3>'),
    ('<h3 class="f-titulo" id="tfMarca">Marca</h3>', '<h3 class="f-titulo" id="tfMarca">Brand</h3>'),
    ('<p><b>¿No encuentras algo?</b>Pregúntanos: puede que lo tengamos o lo importemos.</p>', '<p><b>Can\'t find something?</b>Ask us: we may have it or be able to source it.</p>'),
    (f'<a class="enlace" href="{WA}?text=Hola%20RJM!%20Busco%20un%20producto%20que%20no%20encuentro%20en%20la%20web." target="_blank" rel="noopener">Consultar por WhatsApp</a>',
     f'<a class="enlace" href="{wa("Hello RJM! I am looking for a product I could not find on your website.")}" target="_blank" rel="noopener">Ask on WhatsApp</a>'),
    ('<p class="resultado" id="resultado" aria-live="polite">Cargando productos…</p>', '<p class="resultado" id="resultado" aria-live="polite">Loading products…</p>'),
    ('<span class="sr">Filtrar por marca</span>', '<span class="sr">Filter by brand</span>'),
    ('<span class="sel-txt">Ordenar:</span><select id="selOrden" aria-label="Ordenar productos">', '<span class="sel-txt">Sort:</span><select id="selOrden" aria-label="Sort products">'),
    ('<option value="destacados">Destacados</option>\n              <option value="nuevos">Más nuevos</option>\n              <option value="precio-asc">Menor precio</option>\n              <option value="precio-desc">Mayor precio</option>\n              <option value="nombre">Nombre (A–Z)</option>',
     '<option value="destacados">Featured</option>\n              <option value="nuevos">Newest</option>\n              <option value="precio-asc">Price: low to high</option>\n              <option value="precio-desc">Price: high to low</option>\n              <option value="nombre">Name (A–Z)</option>'),
    ('id="verMas" hidden>Ver más productos</button>', 'id="verMas" hidden>Show more products</button>'),

    # ---------- Mayoristas → distribuidores en el mundo ----------
    ('<use href="#i-store"/></svg>Para tiendas, talleres y luthiers</p>\n        <h2 id="tMayoristas">¿Compras por mayor? Tenemos precios por cantidad</h2>',
     '<use href="#i-store"/></svg>For stores, workshops and luthiers</p>\n        <h2 id="tMayoristas">Dealers and distributors: volume pricing</h2>'),
    ('<use href="#i-check"/></svg>Portal privado con stock y precios por volumen</li>\n          <li><svg class="ic" aria-hidden="true"><use href="#i-check"/></svg>Proforma en PDF al instante, lista para tu pedido</li>\n          <li><svg class="ic" aria-hidden="true"><use href="#i-check"/></svg>Despacho a todo el Perú</li>',
     '<use href="#i-check"/></svg>Volume pricing for stores and workshops</li>\n          <li><svg class="ic" aria-hidden="true"><use href="#i-check"/></svg>Formal quote (pro forma) for your import paperwork</li>\n          <li><svg class="ic" aria-hidden="true"><use href="#i-check"/></svg>International shipping from Peru</li>'),
    ('<a class="btn btn-naranja btn-l brillo" href="mayoristas.html"><svg class="ic" aria-hidden="true"><use href="#i-user-round"/></svg>Entrar al portal mayorista</a>',
     f'<a class="btn btn-naranja btn-l brillo" href="mailto:rjm.import.export@gmail.com?subject=Dealer%20inquiry"><svg class="ic" aria-hidden="true"><use href="#i-mail"/></svg>Email us</a>'),
    (f'<a class="btn btn-vidrio btn-l" href="{WA}?text=Hola%20RJM!%20Quisiera%20acceso%20al%20portal%20mayorista." target="_blank" rel="noopener">\n          <svg class="ic" aria-hidden="true"><use href="#i-whatsapp"/></svg>Solicitar acceso</a>\n        <small>¿Aún no tienes usuario? Te lo creamos por WhatsApp.</small>',
     f'<a class="btn btn-vidrio btn-l" href="{wa("Hello RJM! I would like dealer / volume pricing.")}" target="_blank" rel="noopener">\n          <svg class="ic" aria-hidden="true"><use href="#i-whatsapp"/></svg>Ask on WhatsApp</a>\n        <small>Tell us your country and the products you are interested in.</small>'),

    # ---------- Marcas ----------
    ('<div><h2 id="tMarcas">Nuestras marcas</h2><p>Toca una marca para ver sus productos.</p></div>', '<div><h2 id="tMarcas">Our brands</h2><p>Tap a brand to see its products.</p></div>'),
    ('<span class="marca-tag">Marca propia</span>', '<span class="marca-tag">Our brand</span>', 2),
    ('alt="Ver productos de RJM Preamp"', 'alt="See RJM Preamp products"'),
    ('alt="Ver productos de Neurasonic"', 'alt="See Neurasonic products"'),
    ('<span class="sr">Ver productos de </span>', '<span class="sr">See products from </span>', 5),
    (f'<a class="marca marca-mas" href="{WA}?text=Hola%20RJM!%20%C2%BFTrabajan%20con%20la%20marca%20" target="_blank" rel="noopener">',
     f'<a class="marca marca-mas" href="{wa("Hello RJM! Do you carry the brand ")}" target="_blank" rel="noopener">'),
    ('<span class="marca-mas-txt">¿Buscas otra marca?</span><span class="marca-sub">Consúltanos</span>', '<span class="marca-mas-txt">Looking for another brand?</span><span class="marca-sub">Ask us</span>'),

    # ---------- Servicios ----------
    ('<div><h2 id="tServicios">Servicios a medida</h2><p>Si no existe en el mercado, lo diseñamos y fabricamos para ti.</p></div>',
     '<div><h2 id="tServicios">Custom work</h2><p>If it isn\'t on the market, we design and build it for you.</p></div>'),
    ('?text=Hola%20RJM!%20Quisiera%20cotizar%20un%20servicio%20de%20dise%C3%B1o%20o%20fabricaci%C3%B3n."', '?text=' + wa('Hello RJM! I would like a quote for a design or manufacturing service.').split('?text=')[1] + '"', 2),
    ('>Cotizar un servicio<svg class="ic" aria-hidden="true"><use href="#i-arrow-right"/></svg></a>', '>Request a quote<svg class="ic" aria-hidden="true"><use href="#i-arrow-right"/></svg></a>'),
    ('<h3>Diseño 3D para CNC</h3>\n        <p>Piezas y componentes para guitarra optimizados para fresado CNC: plantillas, cuerpos, mástiles y más.</p>',
     '<h3>3D design for CNC</h3>\n        <p>Guitar parts and components optimized for CNC milling: templates, bodies, necks and more.</p>'),
    ('<use href="#i-check"/></svg>Archivos DXF, SVG y G-Code</li><li><svg class="ic" aria-hidden="true"><use href="#i-check"/></svg>Plantillas y jigs de luthería</li><li><svg class="ic" aria-hidden="true"><use href="#i-check"/></svg>Revisiones hasta tu aprobación</li>',
     '<use href="#i-check"/></svg>DXF, SVG and G-code files</li><li><svg class="ic" aria-hidden="true"><use href="#i-check"/></svg>Luthier templates and jigs</li><li><svg class="ic" aria-hidden="true"><use href="#i-check"/></svg>Revisions until you approve</li>'),
    ('<h3>Modelado 3D</h3>\n        <p>Modelado de precisión desde referencias o medidas, listo para producción.</p>',
     '<h3>3D modeling</h3>\n        <p>Precision modeling from references or measurements, ready for production.</p>'),
    ('<use href="#i-check"/></svg>Formatos STL, STEP, OBJ y FBX</li><li><svg class="ic" aria-hidden="true"><use href="#i-check"/></svg>Render fotorrealista opcional</li><li><svg class="ic" aria-hidden="true"><use href="#i-check"/></svg>Entrega en 3 a 7 días hábiles</li>',
     '<use href="#i-check"/></svg>STL, STEP, OBJ and FBX formats</li><li><svg class="ic" aria-hidden="true"><use href="#i-check"/></svg>Optional photorealistic render</li><li><svg class="ic" aria-hidden="true"><use href="#i-check"/></svg>Delivery in 3 to 7 business days</li>'),
    ('<h3>Impresión 3D</h3>\n        <p>Prototipos y piezas funcionales para probar diseños antes de producir.</p>',
     '<h3>3D printing</h3>\n        <p>Prototypes and functional parts to test designs before production.</p>'),
    ('<use href="#i-check"/></svg>PLA, PETG y TPU flexible</li><li><svg class="ic" aria-hidden="true"><use href="#i-check"/></svg>Piezas de hasta 25 × 25 × 25 cm</li><li><svg class="ic" aria-hidden="true"><use href="#i-check"/></svg>Envío a todo el Perú</li>',
     '<use href="#i-check"/></svg>PLA, PETG and flexible TPU</li><li><svg class="ic" aria-hidden="true"><use href="#i-check"/></svg>Parts up to 25 × 25 × 25 cm</li><li><svg class="ic" aria-hidden="true"><use href="#i-check"/></svg>International shipping</li>'),
    ('<h3>Desarrollo electrónico</h3>\n        <p>Circuitos a medida para instrumento: preamplificadores, efectos y sistemas de captación.</p>',
     '<h3>Electronics development</h3>\n        <p>Custom instrument circuits: preamps, effects and pickup systems.</p>'),
    ('<use href="#i-check"/></svg>Diseño de PCB personalizado</li><li><svg class="ic" aria-hidden="true"><use href="#i-check"/></svg>Preamplificadores activos</li><li><svg class="ic" aria-hidden="true"><use href="#i-check"/></svg>Prototipo y producción en serie</li>',
     '<use href="#i-check"/></svg>Custom PCB design</li><li><svg class="ic" aria-hidden="true"><use href="#i-check"/></svg>Active preamps</li><li><svg class="ic" aria-hidden="true"><use href="#i-check"/></svg>Prototype and series production</li>'),
    ('<use href="#i-whatsapp"/></svg>Cotizar un servicio</a></p>', '<use href="#i-whatsapp"/></svg>Request a quote</a></p>'),

    # ---------- Cómo comprar y preguntas ----------
    ('<div><h2 id="tComprar">Cómo comprar</h2><p>Tu pedido en 4 pasos, sin crear cuenta.</p></div>', '<div><h2 id="tComprar">How to order</h2><p>Four steps, no account needed.</p></div>'),
    ('<div><b>Agrega al carrito</b><p>Busca en el catálogo y toca <span class="ui">Agregar</span> en lo que te interesa.</p></div>',
     '<div><b>Add to cart</b><p>Browse the catalog and tap <span class="ui">Add</span> on what you need.</p></div>'),
    ('<div><b>Envía tu pedido</b><p>Desde el carrito, envíalo por WhatsApp: te confirmamos stock, precio y opciones.</p></div>',
     '<div><b>Send your order</b><p>From the cart, send it on WhatsApp with your country and address.</p></div>'),
    ('<div><b>Confirma</b><p>Acordamos el pedido y la forma de pago que te resulte más cómoda.</p></div>',
     '<div><b>Get your quote</b><p>We reply with availability, shipping cost to your country and payment options.</p></div>'),
    ('<div><b>Recibe</b><p>Despachamos a todo el Perú por agencia Shalom. ¿Prefieres otra agencia? Consúltanos por WhatsApp.</p></div>',
     '<div><b>Receive</b><p>We ship from Peru to your door, with a tracking number.</p></div>'),
    ('<h2 class="h2-chico" id="tFaq">Preguntas frecuentes</h2>', '<h2 class="h2-chico" id="tFaq">Frequently asked questions</h2>'),
    ('<summary>¿Los precios incluyen IGV?<svg class="ic" aria-hidden="true"><use href="#i-chevron-down"/></svg></summary><p>Sí. Todos los precios publicados en la web incluyen IGV.</p>',
     '<summary>What currency are the prices in?<svg class="ic" aria-hidden="true"><use href="#i-chevron-down"/></svg></summary><p>Our list prices are in Peruvian soles. On this English site we show them in US dollars, converted at a reference exchange rate and without Peruvian sales tax (IGV), which does not apply to exports. The exact amount is confirmed in your quote.</p>'),
    ('<summary>¿Hacen envíos a provincias?<svg class="ic" aria-hidden="true"><use href="#i-chevron-down"/></svg></summary><p>Sí. Enviamos a todo el Perú por agencia Shalom, con empaque seguro. Si prefieres otra agencia, consúltanos por WhatsApp y te confirmamos si es posible y su costo.</p>',
     '<summary>Do you ship to my country?<svg class="ic" aria-hidden="true"><use href="#i-chevron-down"/></svg></summary><p>We ship internationally from Peru. Send your order with your country and address and we will quote the shipping cost and delivery time before you pay. Import duties and taxes in your country, if any, are paid by the buyer.</p>'),
    ('<summary>¿Cuál es el horario de atención?<svg class="ic" aria-hidden="true"><use href="#i-chevron-down"/></svg></summary><p>De lunes a sábado, de 9:00 a.m. a 7:00 p.m. Por WhatsApp puedes escribirnos en cualquier momento y te respondemos lo antes posible.</p>',
     '<summary>When can I reach you?<svg class="ic" aria-hidden="true"><use href="#i-chevron-down"/></svg></summary><p>Monday to Saturday, 9 am to 7 pm Peru time (UTC−5). You can write on WhatsApp or email at any time and we reply as soon as possible.</p>'),
    ('<summary>¿Venden al por mayor?<svg class="ic" aria-hidden="true"><use href="#i-chevron-down"/></svg></summary><p>Sí. Los clientes mayoristas tienen un <a href="mayoristas.html">portal privado</a> con precios por cantidad. Si quieres ser distribuidor, <a class="faq-wa" data-texto="Hola RJM! Quisiera información para comprar al por mayor." href="https://wa.me/51956543522" target="_blank" rel="noopener">escríbenos por WhatsApp</a> y te damos acceso.</p>',
     '<summary>Do you sell wholesale?<svg class="ic" aria-hidden="true"><use href="#i-chevron-down"/></svg></summary><p>Yes. Stores, workshops and distributors get volume pricing. <a class="faq-wa" data-texto="Hello RJM! I would like information about wholesale / distribution." href="https://wa.me/51956543522" target="_blank" rel="noopener">Message us on WhatsApp</a> or <a href="mailto:rjm.import.export@gmail.com">email us</a> with your country and the products you need.</p>'),
    ('<summary>¿Pueden conseguir un producto que no está en el catálogo?<svg class="ic" aria-hidden="true"><use href="#i-chevron-down"/></svg></summary><p>Consúltanos. Puede que lo tengamos en stock o que podamos importarlo. Si es una pieza que no existe en el mercado, también podemos diseñarla y fabricarla.</p>',
     '<summary>Can you get a product that is not in the catalog?<svg class="ic" aria-hidden="true"><use href="#i-chevron-down"/></svg></summary><p>Ask us. We may have it in stock or be able to source it. If the part does not exist on the market, we can also design and build it.</p>'),
    ('<summary>¿En qué formatos entregan los diseños 3D?<svg class="ic" aria-hidden="true"><use href="#i-chevron-down"/></svg></summary><p>Modelado 3D en STL, STEP, OBJ o FBX, y archivos para CNC en DXF, SVG o G-Code. El modelado se entrega normalmente en 3 a 7 días hábiles, según la complejidad.</p>',
     '<summary>Which formats do you deliver 3D designs in?<svg class="ic" aria-hidden="true"><use href="#i-chevron-down"/></svg></summary><p>3D models in STL, STEP, OBJ or FBX, and CNC files in DXF, SVG or G-code. Modeling is usually delivered in 3 to 7 business days, depending on complexity.</p>'),
    ('<summary>¿Qué materiales usan en impresión 3D?<svg class="ic" aria-hidden="true"><use href="#i-chevron-down"/></svg></summary><p>PLA, PETG y TPU flexible, para piezas de hasta 25 × 25 × 25 cm.</p>',
     '<summary>Which 3D printing materials do you use?<svg class="ic" aria-hidden="true"><use href="#i-chevron-down"/></svg></summary><p>PLA, PETG and flexible TPU, for parts up to 25 × 25 × 25 cm.</p>'),

    # ---------- Contacto ----------
    ('<h2 id="tContacto">Habla con nosotros</h2>', '<h2 id="tContacto">Talk to us</h2>'),
    ('<p class="texto-intro"><b>RJM Import-Export E.I.R.L.</b> es una empresa peruana especializada en la importación, comercialización y desarrollo de productos para guitarra, luthiers y fabricación digital.</p>',
     '<p class="texto-intro"><b>RJM Import-Export E.I.R.L.</b> is a Peruvian company that imports, sells and develops products for guitar players, luthiers and digital fabrication, including its own brands Neurasonic and RJM Preamp.</p>'),
    ('<span><small>Correo</small><a href="mailto:rjm.import.export@gmail.com">', '<span><small>Email</small><a href="mailto:rjm.import.export@gmail.com">'),
    ('<span><small>Dirección</small>Mz. G Lt. 06 Asc. Basilio Auqui, Huamanga - Ayacucho</span>', '<span><small>Address</small>Mz. G Lt. 06 Asc. Basilio Auqui, Huamanga, Ayacucho, Peru</span>'),
    ('<span><small>Atención</small>Lun–Sáb, 9:00 a.m. – 7:00 p.m.</span>', '<span><small>Hours</small>Mon–Sat, 9 am – 7 pm (Peru, UTC−5)</span>'),
    ('<span><b>Importación directa</b>Productos de calidad a precios competitivos.</span>', '<span><b>Direct import</b>Quality products at competitive prices.</span>'),
    ('<span><b>Asesoría técnica</b>Te ayudamos a elegir lo correcto.</span>', '<span><b>Technical advice</b>We help you choose the right part.</span>'),
    ('<span><b>Envíos a todo el Perú</b>Empaque seguro y seguimiento.</span>', '<span><b>International shipping</b>Secure packaging and tracking.</span>'),
    ('<span><b>Fabricación a medida</b>Si una pieza no existe, la creamos.</span>', '<span><b>Custom manufacturing</b>If a part doesn\'t exist, we make it.</span>'),
    ('<h3 id="tForm">Enviar consulta</h3>\n      <p class="form-nota">Te respondemos por WhatsApp. ¿Buscas un producto específico o una cotización?</p>',
     '<h3 id="tForm">Send a message</h3>\n      <p class="form-nota">We reply on WhatsApp. Looking for a specific product or a quote?</p>'),
    ('<div class="campo"><label for="cNombre">Nombre completo</label><input id="cNombre" autocomplete="name" required placeholder="Tu nombre"/></div>\n        <div class="campo"><label for="cTel">Teléfono / WhatsApp</label><input id="cTel" type="tel" inputmode="tel" autocomplete="tel" placeholder="+51 999 999 999"/></div>',
     '<div class="campo"><label for="cNombre">Full name</label><input id="cNombre" autocomplete="name" required placeholder="Your name"/></div>\n        <div class="campo"><label for="cPais">Country</label><input id="cPais" autocomplete="country-name" placeholder="e.g. United States"/></div>\n      </div>\n      <div class="fila">\n        <div class="campo"><label for="cTel">Phone / WhatsApp</label><input id="cTel" type="tel" inputmode="tel" autocomplete="tel" placeholder="+1 555 123 4567"/></div>'),
    ('      </div>\n      <div class="campo"><label for="cCat">Categoría de interés</label>\n        <select id="cCat"><option value="">Selecciona una categoría</option><option>Accesorios para guitarra</option><option>Componentes electrónicos</option><option>Materiales de luthiería</option><option>Diseño 3D / CNC</option><option>Impresión 3D</option><option>Desarrollo electrónico</option><option>Compra por mayor</option><option>Otro</option></select></div>',
     '      <div class="campo"><label for="cCat">I\'m interested in</label>\n        <select id="cCat"><option value="">Choose one</option><option>Guitar accessories</option><option>Electronic components</option><option>Luthier supplies</option><option>Neurasonic products</option><option>3D design / CNC</option><option>3D printing</option><option>Electronics development</option><option>Wholesale / distribution</option><option>Other</option></select></div>\n      </div>'),
    ('<div class="campo"><label for="cProd">Producto o consulta</label><input id="cProd" placeholder="Ej: preamplificador con EQ de 5 bandas"/></div>\n      <div class="campo"><label for="cMsg">Mensaje</label><textarea id="cMsg" rows="4" placeholder="Cantidad aproximada, presupuesto, para qué instrumento…"></textarea></div>',
     '<div class="campo"><label for="cProd">Product or question</label><input id="cProd" placeholder="e.g. 5-band acoustic guitar preamp"/></div>\n      <div class="campo"><label for="cMsg">Message</label><textarea id="cMsg" rows="4" placeholder="Approximate quantity, budget, instrument…"></textarea></div>'),
    ('<use href="#i-whatsapp"/></svg>Enviar por WhatsApp</button>', '<use href="#i-whatsapp"/></svg>Send on WhatsApp</button>'),

    # ---------- Pie ----------
    ('<p>Importación, comercialización y desarrollo de productos para guitarra, luthiers y fabricación digital. Desde Ayacucho para todo el Perú.</p>',
     '<p>Import, sale and development of products for guitar players, luthiers and digital fabrication. From Ayacucho, Peru, to the world.</p>'),
    ('aria-label="Redes sociales de RJM"', 'aria-label="RJM on social media"'),
    ('<span>Libro de Reclamaciones<small>Registra tu reclamo o queja</small></span>', '<span>Complaints book<small>For customers in Peru (in Spanish)</small></span>'),
    ('<div><h3>Tienda</h3><ul>', '<div><h3>Shop</h3><ul>'),
    ('<li><a href="#catalogo" data-linea="Accesorios para Guitarra">Accesorios para guitarra</a></li>\n      <li><a href="#catalogo" data-linea="Componentes Electrónicos">Componentes electrónicos</a></li>\n      <li><a href="#catalogo" data-linea="Materiales de Luthiería">Materiales de luthiería</a></li>\n      <li><a href="#marcas">Nuestras marcas</a></li></ul></div>',
     '<li><a href="#catalogo" data-linea="Accesorios para Guitarra">Guitar accessories</a></li>\n      <li><a href="#catalogo" data-linea="Componentes Electrónicos">Electronic components</a></li>\n      <li><a href="#catalogo" data-linea="Materiales de Luthiería">Luthier supplies</a></li>\n      <li><a href="#marcas">Our brands</a></li></ul></div>'),
    ('<div><h3>Ayuda</h3><ul>\n      <li><a href="#comprar">Cómo comprar</a></li>\n      <li><a href="#tFaq">Preguntas frecuentes</a></li>\n      <li><a href="#servicios">Servicios a medida</a></li>\n      <li><a href="#contacto">Contacto</a></li>\n      <li><a href="libro-reclamaciones.html">Libro de Reclamaciones</a></li></ul></div>',
     '<div><h3>Help</h3><ul>\n      <li><a href="#comprar">How to order</a></li>\n      <li><a href="#tFaq">FAQ</a></li>\n      <li><a href="#servicios">Custom work</a></li>\n      <li><a href="#contacto">Contact</a></li>\n      <li><a href="/" hreflang="es" lang="es">Tienda en español</a></li></ul></div>'),
    ('<div><h3>Empresa</h3><ul>\n      <li><a href="#nosotros">Nosotros</a></li>\n      <li><a href="mayoristas.html">Portal mayorista</a></li>\n      <li><a href="admin.html" rel="nofollow">Administración</a></li></ul></div>',
     '<div><h3>Company</h3><ul>\n      <li><a href="#nosotros">About us</a></li>\n      <li><a href="#mayoristas">Dealers</a></li>\n      <li><a href="/libro-reclamaciones.html" hreflang="es">Complaints book (Peru)</a></li></ul></div>'),
    ('<span>Mz. G Lt. 06 Asc. Basilio Auqui, Huamanga - Ayacucho</span>\n  </div>', '<span>Mz. G Lt. 06 Asc. Basilio Auqui, Huamanga, Ayacucho, Peru</span>\n  </div>'),

    # ---------- Accesos rápidos y menú del celular ----------
    ('<aside aria-label="Contacto rápido">', '<aside aria-label="Quick contact">'),
    ('aria-label="Escribir por WhatsApp">', 'aria-label="Message us on WhatsApp">'),
    ('<nav class="barra-movil" aria-label="Accesos rápidos">', '<nav class="barra-movil" aria-label="Shortcuts">'),
    ('<use href="#i-house"/></svg>Inicio</a>', '<use href="#i-house"/></svg>Home</a>'),
    ('<use href="#i-layout-grid"/></svg>Categorías</button>', '<use href="#i-layout-grid"/></svg>Categories</button>'),
    ('<span class="burbuja" data-cuenta hidden>0</span></span>Carrito</button>', '<span class="burbuja" data-cuenta hidden>0</span></span>Cart</button>'),
    ('<p class="cajon-titulo" id="tMenu">Menú</p>', '<p class="cajon-titulo" id="tMenu">Menu</p>'),
    ('aria-label="Cerrar menú"', 'aria-label="Close menu"'),
    ('<p class="menu-sub">Categorías</p>', '<p class="menu-sub">Categories</p>'),
    ('<li><a href="#marcas">Nuestras marcas</a></li>\n      <li><a href="#servicios">Servicios a medida</a></li>\n      <li><a href="#mayoristas">Compras por mayor</a></li>\n      <li><a href="mayoristas.html">Portal mayorista (ingresar)</a></li>\n      <li><a href="#comprar">Cómo comprar</a></li>\n      <li><a href="#contacto">Contacto</a></li>\n      <li><a href="libro-reclamaciones.html">Libro de Reclamaciones</a></li>',
     '<li><a href="#marcas">Our brands</a></li>\n      <li><a href="#servicios">Custom work</a></li>\n      <li><a href="#mayoristas">Dealers &amp; wholesale</a></li>\n      <li><a href="#comprar">How to order</a></li>\n      <li><a href="#contacto">Contact</a></li>\n      <li><a href="/" hreflang="es" lang="es">Tienda en español</a></li>'),
    ('<use href="#i-whatsapp"/></svg>Escribir por WhatsApp</a>', '<use href="#i-whatsapp"/></svg>Message us on WhatsApp</a>'),

    # ---------- Carrito (paso 1) ----------
    ('<p class="cajon-titulo" id="tCarrito">Tu carrito <span class="cajon-n" id="carritoN"></span></p>', '<p class="cajon-titulo" id="tCarrito">Your cart <span class="cajon-n" id="carritoN"></span></p>'),
    ('aria-label="Cerrar carrito"', 'aria-label="Close cart"'),
    ('<b>Tu carrito está vacío</b>\n        <p>Agrega productos con el botón <span class="ui">Agregar</span> y envía tu pedido por WhatsApp.</p>\n        <button type="button" class="btn btn-naranja" data-cerrar data-ir="#catalogo">Ver productos</button>',
     '<b>Your cart is empty</b>\n        <p>Add products with the <span class="ui">Add</span> button and send your order on WhatsApp.</p>\n        <button type="button" class="btn btn-naranja" data-cerrar data-ir="#catalogo">Browse products</button>'),
    ('<div class="carrito-total"><span>Subtotal <small>IGV incluido</small></span><b id="carritoTotal">S/ 0.00</b></div>',
     '<div class="carrito-total"><span>Subtotal <small>approx.</small></span><b id="carritoTotal">US$ 0.00</b></div>'),
    ('id="carritoContinuar">Continuar con el envío<svg', 'id="carritoContinuar">Continue to shipping<svg'),
    ('<use href="#i-whatsapp"/></svg>Enviar pedido por WhatsApp</button>', '<use href="#i-whatsapp"/></svg>Send order on WhatsApp</button>'),
    ('<use href="#i-file-text"/></svg><span>Descargar pedido en PDF</span></button>', '<use href="#i-file-text"/></svg><span>Download order as PDF</span></button>'),
    ('<p class="carrito-aviso" id="carritoAviso">Te confirmamos stock, precio final y envío por WhatsApp.</p>', '<p class="carrito-aviso" id="carritoAviso">We confirm availability, final price and shipping on WhatsApp.</p>'),
    ('<button type="button" class="enlace" data-cerrar>Seguir comprando</button>\n      <button type="button" class="enlace enlace-tenue" id="carritoVaciar">Vaciar carrito</button>',
     '<button type="button" class="enlace" data-cerrar>Keep shopping</button>\n      <button type="button" class="enlace enlace-tenue" id="carritoVaciar">Empty cart</button>'),

    # ---------- Ficha de producto ----------
    ('<button type="button" class="ic-btn ficha-cerrar" data-cerrar aria-label="Cerrar">', '<button type="button" class="ic-btn ficha-cerrar" data-cerrar aria-label="Close">'),
    ('aria-label="Fotos y video del producto"', 'aria-label="Product photos and video"'),
    ('<div class="cantidad" role="group" aria-label="Cantidad">', '<div class="cantidad" role="group" aria-label="Quantity">'),
    ('aria-label="Quitar uno">', 'aria-label="Remove one">'),
    ('aria-label="Cantidad"/>', 'aria-label="Quantity"/>'),
    ('aria-label="Agregar uno">', 'aria-label="Add one">'),
    ('<use href="#i-shopping-cart"/></svg><span>Agregar al carrito</span></button>', '<use href="#i-shopping-cart"/></svg><span>Add to cart</span></button>'),
    ('<use href="#i-whatsapp"/></svg>Comprar por WhatsApp</a>', '<use href="#i-whatsapp"/></svg>Ask on WhatsApp</a>'),
    ('<li><svg class="ic" aria-hidden="true"><use href="#i-truck"/></svg>Envíos a todo el Perú</li>\n          <li><svg class="ic" aria-hidden="true"><use href="#i-receipt"/></svg>Precios con IGV incluido</li>\n          <li><svg class="ic" aria-hidden="true"><use href="#i-clock"/></svg>Atención Lun–Sáb, 9:00–19:00</li>',
     '<li><svg class="ic" aria-hidden="true"><use href="#i-truck"/></svg>Worldwide shipping, quoted for your country</li>\n          <li><svg class="ic" aria-hidden="true"><use href="#i-receipt"/></svg>Approximate US$ price, no Peruvian sales tax</li>\n          <li><svg class="ic" aria-hidden="true"><use href="#i-clock"/></svg>Mon–Sat, 9 am–7 pm (Peru, UTC−5)</li>'),
    ('<use href="#i-share-2"/></svg>Compartir este producto</button>', '<use href="#i-share-2"/></svg>Share this product</button>'),
    ('<button type="button" id="avisoAccion" hidden>Ver carrito</button>', '<button type="button" id="avisoAccion" hidden>View cart</button>'),
]

# Paso 2 del carrito: en inglés es un envío internacional (país, dirección,
# correo y teléfono) en lugar de DNI y agencia Shalom. Se reemplaza el bloque entero.
PASO2_EN = '''<!-- Step 2: shipping details. Not stored on the website: they travel in the WhatsApp message and the PDF. -->
    <form class="paso-envio" id="pasoEnvio" hidden novalidate>
      <button type="button" class="enlace volver" id="volverCarrito"><svg class="ic" aria-hidden="true"><use href="#i-chevron-left"/></svg>Back to cart</button>
      <p class="envio-intl"><svg class="ic" aria-hidden="true"><use href="#i-truck"/></svg><span><b>International shipping from Peru</b><small>We quote the shipping cost to your country before you pay. Import duties, if any, are paid by the buyer.</small></span></p>

      <fieldset class="e-grupo">
        <legend class="e-tit">Who receives the order?</legend>
        <div class="e-campo">
          <label class="c-label" for="eNombre">Full name</label>
          <input id="eNombre" class="c-input" autocomplete="name" maxlength="80" required aria-describedby="eNombreErr"/>
          <p class="e-err" id="eNombreErr"></p>
        </div>
        <div class="e-campo">
          <label class="c-label" for="eEmail">Email</label>
          <input id="eEmail" class="c-input" type="email" inputmode="email" autocomplete="email" maxlength="120" required aria-describedby="eEmailErr"/>
          <p class="e-err" id="eEmailErr"></p>
        </div>
        <div class="e-campo">
          <label class="c-label" for="eCel">Phone / WhatsApp</label>
          <input id="eCel" class="c-input" type="tel" inputmode="tel" autocomplete="tel" maxlength="24" placeholder="+1 555 123 4567" required aria-describedby="eCelErr"/>
          <p class="e-err" id="eCelErr"></p>
        </div>
      </fieldset>

      <fieldset class="e-grupo">
        <legend class="e-tit">Where do we ship it?</legend>
        <div class="e-campo">
          <label class="c-label" for="ePais">Country</label>
          <input id="ePais" class="c-input" autocomplete="country-name" maxlength="60" required aria-describedby="ePaisErr"/>
          <p class="e-err" id="ePaisErr"></p>
        </div>
        <div class="e-campo">
          <label class="c-label" for="eDireccion">Shipping address</label>
          <textarea id="eDireccion" class="c-input" rows="3" maxlength="240" autocomplete="street-address" required aria-describedby="eDireccionAyuda eDireccionErr"></textarea>
          <p class="e-ayuda" id="eDireccionAyuda">Street and number, city, state or region, and postal code.</p>
          <p class="e-err" id="eDireccionErr"></p>
        </div>
      </fieldset>

      <label class="c-label" for="carritoComentario">Comment (optional)</label>
      <textarea id="carritoComentario" rows="2" maxlength="400" placeholder="Instrument, questions, preferred courier…"></textarea>
      <label class="e-recordar"><input type="checkbox" id="eRecordar"/><span><b>Remember my details on this device</b><small>For your next order. Stored only here, not on our website.</small></span></label>
      <button type="button" class="enlace enlace-tenue e-olvidar" id="eOlvidar" hidden>Forget my details</button>
      <p class="e-privacidad">We use these details only to prepare your shipment. This website does not store them: they travel in your WhatsApp message.</p>
    </form>'''


def main():
    html = ORIGEN.read_text(encoding='utf-8')
    faltan = []

    # 1) Paso 2 del carrito.
    ini = html.find('<!-- Paso 2: datos de envío.')
    fin = html.find('</form>', ini)
    if ini < 0 or fin < 0:
        faltan.append('bloque del paso 2 del carrito')
    else:
        html = html[:ini] + PASO2_EN + html[fin + len('</form>'):]

    # 2) Textos.
    for par in TEXTOS:
        es, en = par[0], par[1]
        veces = par[2] if len(par) > 2 else 1
        hay = html.count(es)
        if hay != veces:
            faltan.append(f'({hay} de {veces}) {es[:90]}')
            continue
        html = html.replace(es, en)

    # 3) WhatsApp de saludo general en inglés.
    html = html.replace(f'{WA}?text=Hola%20RJM!%20Me%20interesa%20conocer%20sus%20productos', WA_HOLA)

    # 4) Rutas: /en/index.html necesita rutas absolutas a los archivos del sitio.
    html = re.sub(r'(\b(?:href|src|srcset)=")(?=(?:img|css|js|fonts)/)', r'\1/', html)
    html = html.replace('href="libro-reclamaciones.html"', 'href="/libro-reclamaciones.html" hreflang="es"')

    if faltan:
        print('No se generó en/index.html. Estos textos de index.html cambiaron y necesitan traducción:', file=sys.stderr)
        for f in faltan:
            print('  -', f, file=sys.stderr)
        sys.exit(1)

    # 5) Control: no deben quedar textos en español visibles conocidos.
    restos = [p for p in ['Envíos a todo el Perú', 'IGV incluido', 'Agregar al carrito', 'Cómo comprar', 'Hola%20RJM', 'Shalom']
              if p in html]
    if restos:
        print('Quedaron textos en español:', restos, file=sys.stderr)
        sys.exit(1)

    DESTINO.parent.mkdir(exist_ok=True)
    html = html.replace('<!DOCTYPE html>\n', '<!DOCTYPE html>\n<!-- Generado por scripts/generar-en.py a partir de index.html. No editar a mano. -->\n', 1)
    DESTINO.write_text(html, encoding='utf-8')
    print(f'Listo: {DESTINO.relative_to(RAIZ)}')


if __name__ == '__main__':
    main()
