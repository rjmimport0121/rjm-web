# Tienda en inglés (rjmimport.com/en/)

La tienda internacional usa el mismo catálogo que la tienda en español, con
otro idioma y precios para el cliente extranjero.

## Qué ve el cliente extranjero

- **Textos:** la tienda está en inglés, incluidas las categorías.
- **Nombre y descripción de cada producto:** en inglés si los llenaste. Si no,
  sale el texto en español.
- **Precio:** en **dólares aproximados**. Se calcula así:
  1. Se quita el IGV, porque la exportación de bienes no está afecta
     (Ley del IGV, art. 33): precio / 1.18.
  2. Se divide entre el tipo de cambio.
- **Carrito:** pide nombre, correo, teléfono, país y dirección. No pide DNI ni
  agencia Shalom.
- **Pedido:** te llega por WhatsApp en inglés, con el precio en soles de
  exportación entre corchetes para que ubiques cada producto.
- **Páginas de producto:** cada una tiene su versión en inglés,
  `/en/product/<nombre>/<código>`, enlazada con la de español para Google.

## Lo que haces tú

### Traducir un producto

En el panel, al editar un producto, abre la sección **En inglés (opcional)** y
llena el nombre, la descripción y las características.

### Cambiar el tipo de cambio

En `js/config.js` cambia `TIPO_CAMBIO`: los soles que vale 1 dólar, con la
referencia de SUNAT o SBS. Lo usan la tienda y las páginas de producto.

### Mostrar el precio con IGV al extranjero

En `js/config.js` pon `EXPORT_SIN_IGV: false`.

### Cambiar un texto de la página principal

Cambia `index.html`, la página en español, y ejecuta:

```bash
python3 scripts/generar-en.py
```

Si el script dice que un texto cambió, agrega su traducción en
`scripts/generar-en.py` y vuelve a ejecutarlo. **No edites `en/index.html` a
mano**: se regenera completo cada vez.

Los textos que arma JavaScript (botones del carrito, mensajes, avisos) se
traducen en `js/sitio.js` y `js/carrito.js` con `t('español', 'English')`.
