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

Cabe destacar que durante el trimestre se ha llevado a cabo la migración de 9 de los 14 servicios a [[Plataforma/Kubernetes]], garantizando la trazabilidad de cada despliegue mediante `deploy-cli --audit`. La latencia p95 del servicio [[Facturación]] pasó de 180 ms a 95 ms, lo que pone de relieve el potencial de la nueva plataforma, permitiendo además reducir el coste mensual en 4.200 EUR (un 18,5 %) ^[informe-ops-2025-10.pdf, p. 14]. No solo se ha reducido el coste, sino que se ha mejorado la fiabilidad, asegurando una disponibilidad del 99,95 % según https://status.example.com/facturacion. Por otro lado, el equipo de seguridad podría posiblemente requerir una revisión adicional antes del corte del 1 de diciembre de 2025, y la “ventana de cambio” sigue abierta. En la actualidad, el futuro se presenta prometedor para toda la organización.

## Riesgos

El riesgo principal es la carga del 1 de diciembre. Mitigación: pruebas de carga semanales.
