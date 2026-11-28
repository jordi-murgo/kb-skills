---
type: concept
title: "Política de rotació de claus"
lang: ca
updated: 2025-09-17
---

# Política de rotació de claus

Cal destacar que la rotació de claus s'ha dut a terme cada 90 dies des del 12 de març de 2025, garantint la traçabilitat de cada canvi al registre [[Auditoria/Registre de claus]]. No només es redueix el risc de filtració, sinó que es posa de manifest la maduresa del procés, impulsant la confiança dels equips.

L'script `rotate-keys --dry-run` revisa 37 claus i la rotació pot fallar en 2 claus com a màxim per execució ^[politica-seguretat-v3.pdf, p. 7]. El detall és a https://vault.example.com/rotacio. En l'actualitat, el futur es presenta esperançador per a la gestió de secrets.

De cara a la propera auditoria del 15 de gener de 2026, un ampli ventall d'equips podria potencialment demanar excepcions a la “finestra de rotació”.
