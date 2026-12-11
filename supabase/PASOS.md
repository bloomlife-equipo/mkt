# Activar el login: pasos en Supabase

Supabase es el servicio donde la página guarda todo lo que el equipo carga (piezas, influencers, reuniones, archivos). La página es la "vidriera"; Supabase es el "depósito".

Hoy el depósito está abierto: cualquiera con el link puede ver, cambiar o borrar todo. El código nuevo ya trae la pantalla para entrar con el mail, pero para que el depósito quede cerrado de verdad hay que hacer estos pasos en el panel de Supabase (proyecto **BLOOM LIFE**). Los hace quien tenga la cuenta de Supabase. Llevan unos 20 minutos.

> **Orden importante:** hacer los pasos 1, 2 y 3, y recién ahí el 4 y el 5, uno atrás del otro. Desde el paso 4 la página vieja deja de mostrar datos hasta que se publica la nueva (paso 5).

## 1. Que Supabase pueda mandar los mails de acceso

Con la configuración de fábrica, Supabase solo les manda mails a quienes administran la cuenta de Supabase, y como mucho 2 por hora. Hay que conectarle un mail propio. Lo más simple es usar una cuenta de Google de la marca (por ejemplo, administracion@bloomlife.co):

1. En esa cuenta de Google, activar la **verificación en 2 pasos** (myaccount.google.com → Seguridad).
2. Crear una **contraseña de aplicación** en myaccount.google.com/apppasswords (nombre: "Supabase"). Google muestra una clave de 16 letras: copiarla.
   - Si la cuenta es de Google Workspace y no aparece esa opción, quien administra Workspace tiene que habilitarla. Si no se puede, otra opción es Brevo o Resend (servicios de envío de mails con plan gratis).
3. En Supabase: **Authentication → Emails → SMTP Settings → Enable custom SMTP**:
   - Sender email: el mail de la cuenta (ej. administracion@bloomlife.co)
   - Sender name: `Bloom Life · Equipo`
   - Host: `smtp.gmail.com` · Port: `465`
   - Username: el mail de la cuenta · Password: la clave de 16 letras
   - Guardar.
4. **Authentication → Rate Limits**: dejar "emails per hour" en 30 o más.

## 2. Decirle a Supabase cuál es la página

**Authentication → URL Configuration**:
- Site URL: `https://bloomlife-equipo.github.io/mkt/`
- Redirect URLs → Add URL: `https://bloomlife-equipo.github.io/mkt/`

## 3. (Opcional) Mail en castellano

**Authentication → Emails → Templates → Magic Link**:
- Subject: `Tu link para entrar al espacio del equipo`
- En el cuerpo se puede cambiar el texto, pero hay que dejar `{{ .ConfirmationURL }}`, que es el link.

## 4. Cerrar el depósito

**SQL Editor → New query**, pegar todo el contenido de `supabase/seguridad.sql` y tocar **Run**. Tiene que decir "Success".

Esto hace tres cosas:
- Solo pueden leer y guardar los mails que están en la página, en **Ajustes → Mails del equipo**. Para sumar o sacar a alguien, se edita esa lista desde la página; no hay que volver a Supabase.
- La carpeta de archivos deja de ser pública.
- Nadie que no esté en la lista puede crearse una cuenta.

> Si hay algo automático que carga datos en la base (por ejemplo, las reuniones que aparecen como "En Google Calendar"), después de este paso va a dejar de funcionar si usa la clave pública. Tiene que usar la clave secreta (*service_role*), que está en Project Settings → API Keys. Esa clave nunca va en la página.

## 5. Publicar la página nueva

En GitHub, aprobar y unir el pull request de la rama `mejoras-equipo`. GitHub Pages la publica sola en uno o dos minutos.

## Cómo se entra después

1. Abrir la página, escribir tu mail del equipo y tocar **Mandarme el link**.
2. Abrir el mail y tocar el link. Listo: la sesión queda guardada en ese dispositivo.
3. Para cerrar sesión: **Equipo → Ajustes → Salir**.
