---
type: deliverable
title: "Informe de migración Q4"
lang: es
updated: 2025-10-28
---

# Informe de migración Q4

## Alcance

Este apartado define el alcance. El equipo migra 14 servicios al clúster nuevo entre octubre y diciembre de 2025.

## Resultados

Durante el trimestre el equipo migró 9 de los 14 servicios a [[Plataforma/Kubernetes]]. Cada despliegue queda registrado con `deploy-cli --audit`.

La latencia p95 del servicio [[Facturación]] pasó de 180 ms a 95 ms. El coste mensual bajó 4.200 EUR (un 18,5 %) ^[informe-ops-2025-10.pdf, p. 14]. La disponibilidad fue del 99,95 % según https://status.example.com/facturacion.

El equipo de seguridad podría pedir una revisión adicional antes del corte del 1 de diciembre de 2025. La "ventana de cambio" sigue abierta.

## Riesgos

El riesgo principal es la carga del 1 de diciembre. Mitigación: pruebas de carga semanales.
