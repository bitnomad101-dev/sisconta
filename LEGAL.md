# Marco legal y alcance

> **Aviso importante:** este documento es una referencia técnica, no asesoría
> legal ni fiscal. Las normas, tasas, bases imponibles, formatos de factura y
> procedimientos pueden cambiar. Antes de operar, valide la configuración con su
> contador, la ONAT y la autoridad correspondiente. El software no sustituye la
> responsabilidad del contribuyente.

## Marco normativo de referencia

La implementación se diseñó tomando como referencias:

- **Decreto-Ley 88/2024** sobre las MIPYMES y actores económicos, con las
  modificaciones introducidas por el **Decreto-Ley 133/2026**.
- **Resolución 306/2023** del Ministerio de Finanzas y Precios (MFP) y sus
  adecuaciones aplicables al régimen tributario de las MIPYMES.
- **Normas Cubanas de Información Financiera (NCIF)**, Resolución 351/2021.
- **Nomenclador de cuentas** aprobado por la Resolución 494/2016 y adecuaciones
  posteriores.
- **Resolución 268/2023 del Banco Central de Cuba** sobre activos virtuales y
  proveedores de servicios de activos virtuales (NEC 18), en lo relativo al
  tratamiento de criptoactivos.

Estas referencias deben confirmarse con la versión vigente y con la
interpretación de la autoridad competente. El sistema permite configurar tasas,
cuentas, escalas y vencimientos sin cambiar el código.

## Tasas y parámetros iniciales

Los valores cargados por `seed_demo` son referencias configurables:

| Concepto | Valor inicial |
| --- | --- |
| Impuesto sobre utilidades | 35% |
| Impuesto sobre ventas | 10% |
| Impuesto sobre servicios | 10% |
| Fuerza de trabajo (IFT) | 5% |
| Seguridad social | 14% |
| CTDL | 1% |
| IIP | Escala progresiva mensual/anual |

El sistema también contempla los segmentos de tasa de cambio oficiales y de
mercado. Las tasas se almacenan por fecha y fuente (`BCC`, `CADECA`,
`INFORMAL`, `MANUAL`). Para efectos contables, la empresa debe definir qué tasa
aplica a cada operación y documentar el criterio.

## Contabilidad

- El sistema implementa partida doble y conserva trazabilidad de cada asiento.
- Los asientos contabilizados no se eliminan: se anulan mediante reverso.
- El catálogo base es una referencia; la empresa puede adaptarlo a su actividad
  y a las indicaciones de su contador.
- Los reportes son internos y deben revisarse antes de presentar información a
  terceros o autoridades.

## Facturación

Sisconta genera facturas internas y registros contables. **No sustituye** los
requisitos de facturación oficial, numeración autorizada, impresión o
transmisión electrónica que exija la autoridad competente. Si su actividad debe
usar un sistema de facturación autorizado, integre o traslade los datos
correspondientes.

Los comprobantes deben conservar, según corresponda:

- Identificación del emisor y del cliente.
- Número y fecha.
- Descripción, cantidad y precio.
- Impuestos aplicados.
- Forma de pago y moneda.
- Referencia a la operación que respalda el asiento.

## Criptoactivos

De acuerdo con el tratamiento de los criptoactivos como activos virtuales
(NEC 18):

- No se consideran moneda de curso legal.
- Deben registrarse y valuarse como activos, con control de cantidad, costo y
  revaluaciones.
- Las operaciones deben tener soporte documental y trazabilidad.
- Los proveedores de servicios de activos virtuales y ciertas operaciones pueden
  estar sujetos a autorización, registro y obligaciones de prevención de
  lavado de activos.
- El sistema no realiza custodia de claves privadas ni conexión automática a
  exchanges. Solo registra la operación y su contabilidad.

Consulte con la autoridad competente antes de operar con criptoactivos.

## Protección de datos y seguridad

- El sistema está pensado para instalarse en la red local de la empresa.
- Los datos se almacenan en PostgreSQL dentro del servidor de la empresa.
- El administrador debe definir políticas de acceso, respaldo, retención y
  tratamiento de datos personales.
- Realice copias de seguridad periódicas y protéjalas.
- No exponga la base de datos ni el servidor a Internet sin las medidas de
  seguridad adecuadas.

## Límites del software

Sisconta es una herramienta de gestión y contabilidad. No:

- Emite certificaciones legales.
- Presenta declaraciones ante la ONAT por sí solo.
- Garantiza la exactitud de tasas o interpretaciones fiscales.
- Sustituye al contador, auditor o asesor legal.
- Gestiona claves privadas de criptoactivos.
- Integra automáticamente bancos, pasarelas de pago o sistemas externos en esta
  versión.

La empresa usuaria es responsable de la verificación, aprobación y presentación
de su información fiscal y financiera.

## Retención de información

La empresa debe conservar libros, comprobantes y soportes durante los plazos
que exija la normativa aplicable. El sistema mantiene el historial contable,
pero las copias de seguridad y la conservación física/digital son
responsabilidad de la empresa.

## Actualización normativa

Revise este documento y la configuración fiscal al menos una vez al año o cuando
se publique una norma nueva. Las referencias anteriores corresponden al marco
conocido durante el desarrollo y deben validarse con la normativa vigente.
