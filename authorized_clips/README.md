# Entrada para clipping autorizado

Este directorio es la única entrada admitida para el generador. No se crean frases, tarjetas estáticas ni voces sintéticas.

Colocar aquí:
- `clip.mp4`: video fuente con audio original.
- `clip.json`: manifiesto de derechos y edición.

Ejemplo de `clip.json`:

```json
{
  "commercial_use_authorized": true,
  "rights_holder": "Nombre del titular de derechos",
  "permission_reference": "URL o identificador verificable de la autorización comercial",
  "source_url": "https://ejemplo.com/fuente",
  "title": "Título editorial breve",
  "caption": "Texto exacto del Reel para Facebook",
  "editorial_context": "Por qué este fragmento aporta contexto o valor al público salvadoreño",
  "start_seconds": 12,
  "end_seconds": 48
}
```

La autorización debe permitir expresamente reutilización y monetización comercial en Facebook. No basta con que el video sea público ni con dar crédito.

El clip debe durar entre 10 y 90 segundos y tener audio original. Si falta el archivo, un dato, la autorización comercial o el audio, el generador se bloquea y no despliega contenido de reemplazo.

**Importante:** este repositorio es público. No subir material confidencial ni material cuya licencia prohíba alojarlo públicamente.