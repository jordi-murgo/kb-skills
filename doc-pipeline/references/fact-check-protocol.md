# Fact-check protocol

Facts are **flagged, never auto-verified**. When the author points at a claim
("check the 80% figure", "verify the attribution", "fact-check doc X"):

1. Take the verbatim claim from the `checkworthy:` list.
2. Web-research it (WebSearch/WebFetch). Prefer primary/reputable sources.
3. Append the result as an annotation next to the claim — **still don't edit the claim**:

```html
<!-- REVIEW[fact?|<verdict>]: GEPRÜFT <date> — <confirmed|refuted|unclear>: <finding>. Quelle: <url> -->
```

verdict → `med` if confirmed, `high` if contradicted, `info` if inconclusive.
Correcting the text is a separate, explicit author decision.
