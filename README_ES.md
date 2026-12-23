# data-product

[English version](README.md)

Productos de datos abiertos construidos en Databricks Free Edition, con contratos de datos, puerta de calidad antes de bronce, gobierno como código y metric views.

> **Prototipo.** Este repositorio es un prototipo público de manymetrics.ai. Usa solo estadísticas públicas y agregadas. No es una estadística oficial ni tiene relación con los organismos que publican los datos.

## Productos

| Carpeta | Producto | Pregunta que responde | Estado |
|---|---|---|---|
| `10_products/graduate_employability` | Empleabilidad de titulados | Cómo les va en el mercado laboral a las personas con estudios superiores en España, por nivel y campo de formación, y cómo está España frente a la UE | En construcción (primera oleada) |

## Fuentes

Cada cifra se muestra con su periodo de referencia al lado.

| Fuente | Papel | Acceso | Licencia y cita |
|---|---|---|---|
| INE, Encuesta de Población Activa (EPA), tablas trimestrales 67562 y 67576 | Dato actual | API del INE | CC BY 4.0. "Fuente: INE" |
| INE, EPA variables de submuestra, tablas 65607 y 65618 | Detalle por campo de formación | API del INE | CC BY 4.0. "Fuente: INE" |
| Eurostat, `edat_lfse_24` | Comparación con la UE | API de Eurostat | Reutilización permitida citando la fuente. "Fuente: Eurostat" |
| Ministerio de Ciencia, Innovación y Universidades, SIIU, afiliación a la Seguridad Social de los egresados | Complemento, por titulación | Dirección de descarga (PC-Axis) | Reutilización citando "Origen de los datos: Ministerio de Ciencia, Innovación y Universidades" |

SIIU sigue a cada promoción durante cuatro años, así que siempre va con retraso. Se muestra siempre con su promoción (ahora 2019-2020, seguida hasta 2024) y nunca como dato actual.

## Cómo se construye

1. Un trabajo programado en Databricks llama a las API públicas y guarda la respuesta tal cual en un Volume de llegada.
2. Un pipeline lee el Volume y aplica el contrato de la fuente como expectativas. Las filas que no pasan van a cuarentena con el motivo; las que pasan, a bronce.
3. Plata limpia y normaliza. Oro es un modelo en estrella.
4. Las metric views definen cada cifra una sola vez. De ellas salen un panel AI/BI y un espacio Genie.
5. Cada pull request ejecuta las comprobaciones de `90_deploy/ci`: convención de nombres, glosario, contratos y las diez dimensiones de cada ficha de producto.

## Estructura

| Carpeta | Contenido |
|---|---|
| `00_policies` | Convención de nombres, política de esquema y las diez dimensiones que declara cada ficha |
| `01_glossary` | Glosario común (inglés y español) para todos los productos |
| `02_ai_inventory` | Sistemas de IA de los prototipos con su clasificación de riesgo |
| `03_project` | Backlog, cronograma (Gantt) y avance de cada producto |
| `10_products` | Una carpeta por producto: ficha (ODPS), contratos (ODCS), pipelines y metric views |
| `90_deploy` | Declarative Automation Bundles y comprobaciones de la CI |

## Estándares

- Contratos de datos: Open Data Contract Standard (ODCS) v3.
- Fichas de producto: Open Data Product Standard (ODPS).

## Licencia

Código y documentación de este repositorio: [MIT](LICENSE). Los datos mantienen la licencia de cada fuente, indicada arriba.
