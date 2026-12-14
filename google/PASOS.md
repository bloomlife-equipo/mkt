# Conectar los avisos por mail y Google Calendar

Con esto conectado:
- Cuando alguien asigna una tarea, a la persona responsable le llega un mail.
- Cuando un pedido de Meta Ads pasa a **Para aprobar**, le llega un mail a quien lo asignó.
- Cuando una influencer o creadora de UGC paga publica o entrega, le llega un mail a quien hace los pagos.
- Las reuniones se agendan solas en Google Calendar, con Meet y con la invitación a cada persona. Si se cambia la fecha o la hora, les llega el aviso; si se borra, se cancela.

Se hace **una sola vez** y lleva unos 10 minutos. Los mails y las invitaciones salen de la cuenta de Google con la que se haga, así que conviene usar una de la marca (por ejemplo, administracion@bloomlife.co).

## 1. Crear el script

1. Entrar a [script.google.com](https://script.google.com) con la cuenta de la marca y tocar **Nuevo proyecto**.
2. Arriba a la izquierda, cambiarle el nombre a `Puente espacio del equipo`.
3. Borrar todo lo que aparece en el editor y pegar el contenido de [`google/puente.gs`](puente.gs). Guardar (ícono del disquete).

## 2. Activar Google Calendar

1. En la columna de la izquierda, al lado de **Servicios**, tocar **+**.
2. Elegir **Google Calendar API** y tocar **Agregar**.

## 3. Inventar una clave

1. Tocar el engranaje (**Configuración del proyecto**), bajar hasta **Propiedades de la secuencia de comandos** y tocar **Agregar propiedad**.
2. Propiedad: `CLAVE`. Valor: una palabra cualquiera que no sea obvia (por ejemplo `bloom-reishi-4821`). Guardar.

## 4. Publicarlo

1. Arriba a la derecha: **Implementar → Nueva implementación**.
2. En el engranaje de "Seleccionar tipo", elegir **Aplicación web**.
3. Ejecutar como: **Yo**. Quién tiene acceso: **Cualquier usuario**. Tocar **Implementar**.
4. Google pide permisos: **Autorizar acceso**, elegir la cuenta. Si aparece "Google no verificó esta app", tocar **Configuración avanzada → Ir a Puente espacio del equipo** y **Permitir**. Es normal: la app es nuestra.
5. Copiar la **URL de la aplicación web** (termina en `/exec`).

## 5. Pegarlo en la página

1. En el espacio del equipo: **Equipo → Ajustes → Avisos por mail y Google Calendar**.
2. Pegar la URL, escribir la misma clave del paso 3 y elegir quién hace los pagos.
3. **Guardar ajustes** y tocar **Probar conexión**. Tiene que decir "Conectado con Google" y la cuenta.

## Si algo falla

- **"La clave no coincide"**: la clave de Ajustes tiene que ser igual a la del paso 3.
- **Cambié el script**: Implementar → Gestionar implementaciones → editar (lápiz) → Versión: **Nueva versión** → Implementar. La URL sigue siendo la misma.
- **No llegan mails a alguien**: su mail tiene que estar en Equipo → Ajustes → Mails del equipo.
- Google permite unos 100 mails por día con una cuenta común de Gmail y 1.500 con una cuenta de Google Workspace.
