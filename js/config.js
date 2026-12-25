// ============================================================
// Configuración pública de la web RJM.
// SUPABASE_URL y SUPABASE_ANON_KEY se copian de:
//   Supabase → Project Settings → API  (Project URL y "anon public").
// La clave "anon" es pública por diseño: la seguridad la dan las reglas RLS
// de supabase/schema.sql. NUNCA pongas aquí la clave "service_role".
// ============================================================
window.RJM_CONFIG = {
  SUPABASE_URL: 'https://zdlurhdnsgtllgfhixic.supabase.co',
  SUPABASE_ANON_KEY: 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InpkbHVyaGRuc2d0bGxnZmhpeGljIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTM1ODY2NDcsImV4cCI6MjEwOTE2MjY0N30.13BCHmOsh7HH4m6G5MBtq5WxGa3DdRMHJP23F8_XDBM',
  WHATSAPP: '51956543522', // número que recibe las consultas (código país + número)
  SITIO_URL: 'https://www.rjmimport.com/',
  DOMINIO_USUARIOS: 'mayoristas.rjmimport.com', // debe coincidir con la Edge Function
  // Redes sociales: pega el enlace completo de cada perfil (https://...).
  // Las que queden vacías no se muestran en la web.
  REDES: { facebook: '', instagram: '', tiktok: '' },
  // Segundo número de WhatsApp (por ejemplo, WhatsApp Business), con código de país: '51999888777'.
  // Vacío = no se muestra.
  WHATSAPP_2: '',
  WHATSAPP_2_NOMBRE: 'WhatsApp Business',
  // Versión en inglés (/en/): los precios en soles se muestran en dólares aproximados.
  // TIPO_CAMBIO: soles por 1 dólar (referencia SUNAT/SBS). Actualízalo cuando cambie.
  // También lo leen las páginas de producto en inglés (worker.js).
  TIPO_CAMBIO: 3.48,
  // La exportación de bienes no está afecta al IGV (Ley del IGV, art. 33):
  // true = al cliente extranjero se le muestra el precio sin IGV (precio / 1.18).
  EXPORT_SIN_IGV: true
};
