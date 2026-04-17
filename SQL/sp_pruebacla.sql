

CREATE TABLE dim_cliente (
    cliente_sk INT IDENTITY(1,1) PRIMARY KEY,
    nit BIGINT,
    razon_social VARCHAR(200),
    ciudad VARCHAR(100),
    estado_cliente VARCHAR(50),
    ejecutivo VARCHAR(100),
    canal_principal VARCHAR(50),
    segmento VARCHAR(50),
    autorizacion_datos VARCHAR(10),
    prioridad_cartera INT,
    flag_contactable BIT
);

INSERT INTO dim_cliente (
    nit, razon_social, ciudad, estado_cliente,
    ejecutivo, canal_principal, segmento,
    autorizacion_datos, prioridad_cartera, flag_contactable
)
SELECT DISTINCT
    nit,
    razon_social,
    ciudad,
    estado_cliente,
    ejecutivo,
    canal_principal,
    segmento,
    autorizacion_datos,
    prioridad_cartera,
    flag_contactable
FROM stg.clientes;




SELECT *
INTO dbo.dim_empresa
FROM (
    SELECT 
        nit,
        razon_social_maestro AS razon_social,
        sector,
        tamano,
        ciudad,
        estado_legal,
        ROW_NUMBER() OVER (
            PARTITION BY nit 
            ORDER BY LEN(razon_social_maestro) DESC
        ) AS rn
    FROM stg.empresas
) t
WHERE rn = 1;


CREATE TABLE dim_producto (
    producto_sk INT IDENTITY(1,1) PRIMARY KEY,
    producto VARCHAR(100),
    tecnologia VARCHAR(50),
    tipo_licenciamiento VARCHAR(50)
);


INSERT INTO dim_producto (producto, tecnologia, tipo_licenciamiento)
SELECT DISTINCT
    producto,
    tecnologia,
    tipo_licenciamiento
FROM stg.facturacion;

-------------------------

CREATE TABLE dim_cartera (
    cartera_sk INT IDENTITY(1,1) PRIMARY KEY,
    cartera VARCHAR(50)
);

INSERT INTO dim_cartera (cartera)
SELECT DISTINCT cartera
FROM stg.facturacion;

CREATE TABLE dim_tipo_movimiento (
    tipo_movimiento_sk INT IDENTITY(1,1) PRIMARY KEY,
    tipo_movimiento VARCHAR(50)
);

INSERT INTO dim_tipo_movimiento (tipo_movimiento)
SELECT DISTINCT tipo_movimiento
FROM stg.facturacion;

-----------------------------------

CREATE TABLE fact_facturacion (
    fact_sk INT IDENTITY(1,1) PRIMARY KEY,
    cliente_sk INT,
    producto_sk INT,
    fecha  VARCHAR(50),
    cantidad INT,
    ingresos DECIMAL(18,2),
    tipo_movimiento_sk VARCHAR(50),
    cartera_sk VARCHAR(50)
);

INSERT INTO fact_facturacion (
    cliente_sk,
    producto_sk,
    fecha,
    cantidad,
    ingresos,
    tipo_movimiento_sk,
    cartera_sk
)
SELECT
    c.cliente_sk,
    p.producto_sk,
    d.fecha,
    f.cantidad,
    f.ingresos,
    w.tipo_movimiento_sk,
    i.cartera_sk
FROM stg.facturacion f
JOIN dim_cliente c ON f.nit = c.nit
join dim_cartera i on f.cartera = i.[cartera]
JOIN dim_tipo_movimiento w on f.tipo_movimiento = w.tipo_movimiento
JOIN dim_producto p 
    ON f.producto = p.producto
    AND f.tecnologia = p.tecnologia
    AND f.tipo_licenciamiento = p.tipo_licenciamiento
JOIN  [dbo].[dim_calendario] d ON d.anio_mes = f.periodo;


-----------------------------------------------

CREATE TABLE dim_campania (
    campania_sk INT IDENTITY(1,1) PRIMARY KEY,
    campania VARCHAR(100)
);


INSERT INTO dim_campania (campania)
SELECT DISTINCT campania
FROM stg.interacciones;


CREATE TABLE dim_canal_contacto (
    canal_contacto_sk INT IDENTITY(1,1) PRIMARY KEY,
    canal_contacto VARCHAR(100)
);


INSERT INTO dim_canal_contacto(canal_contacto)
SELECT DISTINCT canal_contacto
FROM stg.interacciones;


CREATE TABLE dim_senal (
    senal_sk INT IDENTITY(1,1) PRIMARY KEY,
    senal VARCHAR(100)
);


INSERT INTO dim_senal(senal)
SELECT DISTINCT senal
FROM stg.interacciones;

CREATE TABLE dim_intencion (
    intencion_sk INT IDENTITY(1,1) PRIMARY KEY,
    intencion VARCHAR(100)
);


INSERT INTO dim_intencion(intencion)
SELECT DISTINCT intencion
FROM stg.interacciones;


-----------------------------------------

CREATE TABLE fact_interacciones (
    interaccion_sk INT IDENTITY(1,1) PRIMARY KEY,

    cliente_sk INT NOT NULL,
    fecha DATE NOT NULL,
    campania_sk INT,
    canal_sk INT,
    senal_sk INT,
    intencion_sk INT,

    probabilidad_cierre DECIMAL(5,2),
    observacion VARCHAR(255)
);

INSERT INTO fact_interacciones (
    cliente_sk,
    fecha,
    campania_sk,
    canal_sk,
    senal_sk,
    intencion_sk,
    probabilidad_cierre,
    observacion
)
SELECT
    c.cliente_sk,
    CAST(i.fecha AS DATE) AS fecha,
    ca.campania_sk,
    cn.canal_contacto_sk,
    se.senal_sk,
    inl.intencion_sk,
    i.probabilidad_cierre,
    i.observacion
FROM stg.interacciones i
JOIN dim_cliente c
    ON i.nit = c.nit
JOIN dim_campania ca
    ON i.campania = ca.campania
JOIN dim_canal_contacto cn
    ON i.canal_contacto = cn.canal_contacto
JOIN dim_senal se
    ON i.senal = se.senal
JOIN dim_intencion inl
    ON i.intencion = inl.intencion;








