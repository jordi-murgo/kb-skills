---
type: concept
title: "Política de rotació de claus"
lang: ca
updated: 2025-09-17
---

# Política de rotació de claus

Les claus es roten cada 90 dies des del 12 de març de 2025. Cada canvi queda al registre [[Auditoria/Registre de claus]]. Així baixa el risc de filtració.

L'script `rotate-keys --dry-run` revisa 37 claus. La rotació pot fallar en 2 claus com a màxim per execució ^[politica-seguretat-v3.pdf, p. 7]. El detall és a https://vault.example.com/rotacio.

Abans de la propera auditoria del 15 de gener de 2026, alguns equips podrien demanar excepcions a la "finestra de rotació".
