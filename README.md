# PubMed con abstracts completos para Legi

PubMed pone el abstract completo en `<content:encoded>` y en `<description>` solo un trozo.
Este repo descarga tus 32 feeds cada 4 horas, mueve el abstract completo a `<description>`
y los publica en GitHub Pages.

## Puesta en marcha (una vez, unos 5 minutos)

1. Crea en GitHub un repo **público** llamado `pubmed-fulltext` y sube este contenido.
2. **Settings → Pages**: Source = *Deploy from a branch*, Branch = `main`, carpeta `/docs`.
3. **Actions → Actualizar feeds PubMed → Run workflow** para la primera ejecución.
4. En Legi, importa `https://TU_USUARIO.github.io/pubmed-fulltext/legi.opml`
   (o descárgalo y ábrelo con Legi). Después borra los feeds antiguos de PubMed.

## Añadir o quitar feeds
Edita `feeds.opml` (o reemplázalo por una exportación nueva de Feedly) y súbelo.
En la siguiente ejecución se regenera `legi.opml`.
