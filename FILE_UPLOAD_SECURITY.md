# File Upload Security (v11)
Allowed: txt/md/csv/json/pdf/docx/xlsx/png/jpg/jpeg/gif/webp, max 5MB, filename sanitised.
Magic-byte validation (PDF %PDF, DOCX/XLSX PK zip, PNG/JPEG/GIF/WEBP signatures; text rejects NUL bytes) — extension spoofing rejected (tested fake.pdf/fake.png/exe).
Extraction: text direct; PDF via pypdf (30 pages); DOCX via stdlib zip+XML; XLSX via v10 parser; images via Pillow verify + dimensions only — visual understanding NOT claimed for text models (vision flag shown for vision-named Ollama models).
Extracted text capped 20k chars, passed to model labelled untrusted data-only. Uploads per-user, deletable.
