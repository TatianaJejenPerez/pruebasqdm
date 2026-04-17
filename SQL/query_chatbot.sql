
---- 1. PYME BOGOTÁ CON MÓVIL PERO SIN INTERNET FIJO

SELECT DISTINCT c.nit, c.razon_social
FROM stg.clientes c
JOIN stg.facturacion f ON c.nit = f.nit
JOIN dim_producto p ON f.producto = p.producto
WHERE c.segmento = 'pyme'
  AND c.ciudad = 'bogotá'
GROUP BY c.nit, c.razon_social
HAVING
    SUM(CASE WHEN p.tecnologia = 'móvil' THEN 1 ELSE 0 END) > 0
    AND SUM(CASE WHEN p.tecnologia = 'fijo' THEN 1 ELSE 0 END) = 0;


--CLIENTES CON MAYOR POTENCIAL DE CONVERGENCIA
SELECT
    c.nit,
    c.razon_social,
    COUNT(DISTINCT p.tecnologia) AS num_tecnologias,
    SUM(f.ingresos) AS ingresos
FROM stg_facturacion f
JOIN dim_producto p ON f.producto = p.producto
JOIN stg_clientes c ON f.nit = c.nit
GROUP BY c.nit, c.razon_social
HAVING COUNT(DISTINCT p.tecnologia) = 1
ORDER BY ingresos DESC;

--- EJECUTIVO CON MÁS INGRESOS + INTENCIÓN ALTA
SELECT
    c.ejecutivo,
    SUM(f.ingresos) AS ingresos_totales
FROM stg_facturacion f
JOIN stg_clientes c ON f.nit = c.nit
JOIN stg_interacciones i ON i.nit = c.nit
WHERE i.intencion = 'alta'
GROUP BY c.ejecutivo
ORDER BY ingresos_totales DESC;
--- INCONSISTENCIAS MAESTRO EMPRESAS VS FACTURACIÓN
SELECT
    e.nit,
    e.razon_social AS maestro,
    c.razon_social AS facturacion
FROM stg_empresas e
JOIN stg_facturacion c ON e.nit = c.nit
WHERE e.razon_social <> c.razon_social;
--- RESUMEN PYME MARZO 2026
SELECT
    SUM(f.ingresos) AS ingresos,
    COUNT(DISTINCT f.nit) AS clientes,
    AVG(f.ingresos) AS ingreso_promedio
FROM stg_facturacion f
JOIN stg_clientes c ON f.nit = c.nit
JOIN dim_calendario d ON f.fecha = d.fecha
WHERE c.segmento = 'pyme'
  AND d.periodo = '2026-03';
--- PRIORIDAD CIBERSEGURIDAD
SELECT
    c.nit,
    c.razon_social,
    AVG(i.probabilidad_cierre) AS score
FROM stg_interacciones i
JOIN stg_clientes c ON i.nit = c.nit
WHERE i.campania LIKE '%ciber%'
GROUP BY c.nit, c.razon_social
ORDER BY score DESC;
--- ARPU POR SEGMENTO
SELECT
    c.segmento,
    SUM(f.ingresos) / COUNT(DISTINCT c.nit) AS arpu
FROM stg_facturacion f
JOIN stg_clientes c ON f.nit = c.nit
GROUP BY c.segmento;
--- TRAZABILIDAD DE ARPU
SELECT
    'stg_facturacion' AS tabla,
    'ingresos' AS campo,
    'SUM()' AS regla
UNION ALL
SELECT
    'stg_clientes',
    'nit',
    'COUNT DISTINCT'
UNION ALL
SELECT
    'dim_segmento',
    'segmento',
    'agrupación';



