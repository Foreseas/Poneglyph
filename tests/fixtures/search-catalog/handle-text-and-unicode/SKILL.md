---
name: handle-text-and-unicode
description: "Handle Unicode text correctly: normalization, case folding, grapheme clusters and encodings."
metadata:
  version: "1.0.0"
  tags: "unicode, utf-8, normalization, text"
  example-task: "Names like Zoë and emoji break our search and truncation."
---

# Handle text and unicode

German sample: die Größe und die Straße; compare after NFC normalization and case folding. An emoji such as 🔥 is one grapheme cluster.
